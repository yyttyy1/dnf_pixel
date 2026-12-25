using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;
using M4.Journey;

namespace M4.Balance
{
    public sealed class Variant
    {
        public string Id, Field;
        public int Step, Base, Value;

        public (TrialRules, Cue[]) Apply(TrialRules source, Cue[] cues)
        {
            var json = new JsonSerializerOptions { IncludeFields = true };
            T Copy<T>(T value) => JsonSerializer.Deserialize<T>(JsonSerializer.Serialize(value, json), json);
            var r = Copy(source);
            var c = Copy(cues);
            switch (Field)
            {
                case "Baseline" when Id == "live" && Step == -1 && Base == 0 && Value == 0: break;
                case "LastTick" when c[Step].LastTick == Base: c[Step].LastTick = Value; break;
                case "PulseEvery" when c[Step].PulseEvery == Base: c[Step].PulseEvery = Value; break;
                case "PulseDamage" when Step == -1 && r.PulseDamage == Base: r.PulseDamage = Value; break;
                case "BossHp" when Step == -1 && r.BossHp == Base: r.BossHp = Value; break;
                default: throw new InvalidOperationException("Check variant field or baseline: " + Id);
            }
            return (r, c);
        }
    }

    public static class Probe
    {
        static readonly List<object> stages = new(), ranges = new(), mistakes = new(), variants = new(), retries = new(), profiles = new();
        static int attempts;
        static void Check(bool ok, string why)
        {
            if (!ok) throw new InvalidOperationException(why);
        }
        static double R(float value) => Math.Round(value, 3);
        static object Standard(CombatBuild b) => new { b.maxHp, b.maxMp, b.attackScale, b.damageReductionPercent };
        static object Traits(CombatBuild b) => new { b.damageTakenPercent, b.cooldownScale, b.basicHitMpBonus,
            b.basicHitHighHpBonus, b.highHpThresholdPercent, b.chaseHitCooldownRefundMs, b.perfectBlockBreakBonusPercent };

        sealed record Result(string outcome, int tick, int step, int local, double hp, double mp, double boss,
            int hits, int enemyHits, string pulse, int coreHits, string lane, string digest)
        {
            internal bool Won => outcome == "Cleared";
        }

        sealed class Session
        {
            readonly TrialGate gate;
            readonly TrialRules rules;
            readonly Cue[] cues;
            readonly string id;
            readonly ulong seed;
            readonly int limit;
            readonly CombatBuild before;
            readonly string[] equipped;

            internal Session(string template, ProgressionService service, ChapterRoute route, TrialRules r, Cue[] c)
            {
                gate = new TrialGate(service, route, service.Catalog.Config, r, c);
                rules = r; cues = c; id = template;
                seed = (ulong)service.Profile.seed;
                limit = c.Sum(row => row.LastTick);
                before = service.CreateBuild();
                equipped = service.Profile.skillLoadout.Snapshot(before);
            }

            internal Result Play(int stage = -1, int delay = 0, string change = "", int value = 0,
                bool detail = false, bool hold = false, bool retry = false, ulong? alternate = null)
            {
                attempts++;
                Check(retry ? gate.Retry() : gate.Enter(alternate ?? seed), "Entry or retry refused: " + id);
                Check(gate.Step == 0 && gate.LocalTick == 0 && gate.Elapsed == 0 && gate.Failure == null &&
                    gate.Hp == rules.MaxHp && gate.Mp == rules.MaxMp && gate.BossHp == rules.BossHp &&
                    gate.X == rules.SpawnX && gate.Y == rules.CenterY && gate.Action == CombatAction.None &&
                    gate.EquippedSkills.SequenceEqual(equipped) && gate.ExtraSkills == TrialDecision.PendingReview,
                    "Room or skill snapshot was not reset");
                if (detail)
                {
                    var b = gate.Build;
                    Check(b.attackScale == rules.AttackScale && b.damageReductionPercent == rules.Defense &&
                        b.maxHp == rules.MaxHp && b.maxMp == rules.MaxMp && Traits(before).Equals(Traits(b)), "Sync");
                    profiles.Add(new { id, gate.PresetId, gate.EquippedSkills, extraSkills = gate.ExtraSkills.ToString(),
                        original = Standard(before), synced = Standard(b), retained = Traits(b) });
                }
                var pilot = new TrialInputs(id);
                var queue = new Queue<CombatCommand>();
                var events = new List<string>();
                var pulse = new List<string>();
                var contacts = new List<int>();
                var resources = new List<string>();
                var tape = detail || retry || hold ? new Tape("ENDGAME_TRIAL", null) : null;
                int hits = 0, damage = 0, victories = 0, core = 0, firstInput = 0;
                string lane = "";
                void Drain()
                {
                    while (gate.TryDrain(out var e))
                    {
                        events.Add(e);
                        string type = e.Split(':')[1];
                        tape?.Record(type, e);
                        if (type == "Beat" || type == "Fold") hits++;
                        if (type == "Hurt") damage++;
                        if (type == "Victory") victories++;
                        if (type == "Hurt" || type == "PerfectBlock" || type == "Block" || type == "Evade")
                            pulse.Add(type);
                    }
                }
                Drain();
                Check(events.SequenceEqual(new[]{ "0:Cue:" + cues[0].Name }), "Stale events");
                float entryMp = gate.Mp, entryHp = gate.Hp;
                int lastStep = 0, lastTick = 0;
                while (gate.State == TrialState.Fighting)
                {
                    Check(gate.Elapsed < limit, "Runaway trial");
                    int i = lastStep = gate.Step, t = lastTick = gate.LocalTick + 1;
                    if (i == 3 && t == 1) lane = gate.TargetY < gate.CenterY ? "up" : "down";
                    var cmd = pilot.Next(gate);
                    if (stage == i || stage == -2)
                    {
                        if (delay != 0)
                        {
                            queue.Enqueue(cmd);
                            cmd = queue.Count <= delay ? default : queue.Dequeue();
                        }
                        cmd = Alter(change, value, cmd, t);
                    }
                    if (detail && firstInput == 0 && (cmd.Horizontal != 0 || cmd.Depth != 0 || cmd.BasicAttack ||
                        cmd.Break || cmd.Guard || cmd.Chase)) firstInput = t;
                    int count = hits;
                    float mp = gate.Mp, boss = gate.BossHp;
                    if (tape != null) tape.Next(() => cmd);
                    gate.Tick(cmd);
                    Drain();
                    if (i == 5 && boss > gate.BossHp) core++;
                    if (detail && (count < hits || boss > gate.BossHp)) contacts.Add(t);
                    if (detail && gate.Mp != mp) resources.Add(t + ":" + R(gate.Mp));
                    if (gate.Step == i && gate.State == TrialState.Fighting) continue;
                    if (i == 1 && gate.Step == 2) Check(gate.Mp == 0, "Missed drain");
                    if (detail)
                    {
                        var c = cues[i];
                        stages.Add(new { id, step = i, c.Name, c.OpenTick, c.LastTick, inclusive = c.LastTick - c.OpenTick + 1,
                            c.PulseEvery, c.TargetX, c.FarX, c.DepthOffset, firstInput, contacts = string.Join("|", contacts),
                            spent = t, spare = c.LastTick - t, hpIn = R(entryHp), hpOut = R(gate.Hp), mpIn = R(entryMp),
                            mpOut = R(gate.Mp), mpChanges = string.Join("|", resources), bossOut = R(gate.BossHp),
                            pulses = i == 2 ? string.Join("|", pulse) : "" });
                        contacts.Clear(); resources.Clear(); firstInput = 0; entryHp = gate.Hp; entryMp = gate.Mp;
                    }
                    queue.Clear();
                }
                bool won = gate.State == TrialState.Cleared;
                Check(victories == (won ? 1 : 0) && (won ? gate.Ending == TrialDecision.PendingReview &&
                    gate.BossHp == 0 && hits == 8 && events.Contains(gate.Elapsed + ":Victory:ENDGAME_TRIAL") :
                    gate.State == TrialState.Failed && gate.Ending == TrialDecision.Unavailable), "Trial result");
                var result = new Result(gate.Failure ?? "Cleared", gate.Elapsed, lastStep, lastTick, R(gate.Hp), R(gate.Mp),
                    R(gate.BossHp), hits, damage, string.Join("|", pulse), core, lane,
                    tape == null ? "" : Tape.Encode(tape.Summary()));
                if (!hold) Check(gate.ReturnToTown(), "Lost route");
                return result;
            }

            static CombatCommand Alter(string change, int value, CombatCommand c, int t) => change switch
            {
                "idle" => default,
                "omit" when t == value => default,
                "faceAway" when t == value => new CombatCommand(-1, guard: c.Guard),
                "wrongLane" => new CombatCommand(c.Horizontal, -c.Depth, c.BasicAttack, c.Chase, c.Break, c.Guard, c.Jump),
                "lateGuard" => new CombatCommand(c.Horizontal, c.Depth, c.BasicAttack, c.Chase, c.Break, t == value, c.Jump),
                "moveFirstX" => new CombatCommand(c.Horizontal, c.Depth, t == value || (t != 65 && c.BasicAttack),
                    c.Chase, c.Break, c.Guard, c.Jump),
                "extraWaitS" => new CombatCommand(c.Horizontal, c.Depth, c.BasicAttack, c.Chase, t == value, c.Guard, c.Jump),
                "holdBreak" => new CombatCommand(c.Horizontal, c.Depth, c.BasicAttack, c.Chase, t >= value, c.Guard, c.Jump),
                _ => c
            };
        }

        static string Runs(bool[] b, bool value)
        {
            var list = new List<string>();
            for (int i = 0, j; i < b.Length; i = j)
            {
                j = i + 1;
                while (j < b.Length && b[j] == b[i]) j++;
                if (b[i] == value) list.Add(i == j - 1 ? i.ToString() : i + "-" + (j - 1));
            }
            return string.Join("|", list);
        }

        static void CaseTable(List<object> rows, string id, string variant, string change, int step, int value, Result r)
        {
            rows.Add(new { id, variant, change, step, value, r.outcome, endStep = r.step, r.local, r.tick, r.hp, r.mp, r.boss,
                mechanicsContacts = r.hits, r.enemyHits, r.pulse, r.coreHits });
        }

        static void CheckFile(string path, string memory, ProgressionService service, string current, string backup) =>
            Check(ProfileCodec.Encode(service.Profile) == memory && File.ReadAllText(path) == current &&
                File.ReadAllText(path + ".bak") == backup && !File.Exists(path + ".tmp"), "Trial touched progress or storage");

        public static void Run(string root, RewardRow[] ledger, RegionLink[] regions, NodeLink[] nodes, TrialRules rules,
            Cue[] cues, Variant[] proposals)
        {
            var json = new JsonSerializerOptions { IncludeFields = true };
            var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(root, "Assets/Data/CombatConfig.json")), json);
            using var journey = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "result.json")));
            Check(journey.RootElement.GetProperty("ok").GetBoolean(), "Journey build failed");
            Check(proposals.Select(x => x.Id).Distinct().Count() == proposals.Length && proposals[0].Id == "live", "Bad proposals");
            foreach (var route in journey.RootElement.GetProperty("runs").EnumerateArray())
            {
                var id = route.GetProperty("template").GetString();
                var path = Path.Combine(root, id + "-record.json");
                var original = File.ReadAllText(path);
                var backup = File.ReadAllText(path + ".bak");
                var service = new ProgressionService(config, new ProfileStorage(path));
                var memory = ProfileCodec.Encode(service.Profile);
                var region = RegionalClaims.Open(service, regions, nodes, ledger,
                    (node, branch) => throw new InvalidOperationException("Probe entered mainline: " + node));
                int seed = journey.RootElement.GetProperty("seed").GetInt32();
                Check(service.Profile.seed == seed && service.Profile.level == 90, "Wrong journey profile");
                var expected = route.GetProperty("rooms").EnumerateArray().Single(x => x.GetProperty("node").GetString() == "ENDGAME_TRIAL");
                var live = new Session(id, service, region, rules, cues);
                var exact = live.Play(detail: true);
                Check(exact.Won && exact.tick == expected.GetProperty("ticks").GetInt32() &&
                    Math.Abs(exact.hp - expected.GetProperty("Hp").GetDouble()) < .001 && exact.mp == expected.GetProperty("Mp").GetDouble() &&
                    exact.digest == JsonSerializer.Serialize(expected.GetProperty("trace")),
                    "Probe pilot changed the reference");

                var alternate = Enumerable.Range(0, 16).Select(x => (ulong)x).First(x => {
                    ulong s = x, main = (ulong)seed;
                    return DeterministicRng.Range(ref s, 2) != DeterministicRng.Range(ref main, 2);
                });
                var mirror = live.Play(alternate: alternate);
                Check(mirror.Won && mirror.tick == exact.tick && mirror.hp == exact.hp && mirror.lane != exact.lane,
                    "Mirror differs beyond layout");
                foreach (var proposal in proposals)
                {
                    var (r, c) = proposal.Apply(rules, cues);
                    var test = new Session(id, service, region, r, c);
                    var undelayed = test.Play();
                    if (proposal.Id == "live") Check(undelayed.Won, "Baseline stopped clearing");
                    CaseTable(variants, id, proposal.Id, "original", -1, 0, undelayed);
                    var monitored = proposal.Id == "live" ? new[]{ -2, 0, 1, 2, 3, 4, 5 } : proposal.Field switch {
                        "LastTick" => new[]{ -2, 1 },
                        "PulseEvery" or "PulseDamage" => new[]{ -2, 2 },
                        "BossHp" => new[]{ -2, 5 },
                        _ => throw new InvalidOperationException("Missing probe: " + proposal.Field)
                    };
                    foreach (int s in monitored)
                    {
                        // Shift every command in the affected phase(s) by the same delay. Stop at phase transitions.
                        int n = s == -2 ? 120 : c[s].LastTick;
                        var passed = new bool[n + 1];
                        var phase = new bool[n + 1];
                        for (int shift = 0; shift <= n; shift++)
                        {
                            var result = test.Play(s, shift);
                            passed[shift] = result.Won;
                            phase[shift] = result.Won || result.step > s;
                            if ((s == -2 || s == 1 || s == 2) && (shift == 60 || shift == 69 || shift == 70 || shift == 72 || shift == 90 || shift == 120))
                                CaseTable(variants, id, proposal.Id, "phaseDelay", s, shift, result);
                        }
                        ranges.Add(new { id, variant = proposal.Id, step = s, scannedTo = n,
                            stagePassed = s < 0 ? "" : Runs(phase, true), fullWin = Runs(passed, true),
                            firstFail = Array.IndexOf(passed, false), baseOutcome = undelayed.outcome, baseTicks = undelayed.tick,
                            baseHp = undelayed.hp, baseCoreHits = undelayed.coreHits });
                    }
                    if (proposal.Id == "live" || proposal.Field is "PulseEvery" or "PulseDamage")
                    {
                        if (id == "guard")
                        {
                            foreach (int d in new [] { 130, 160, 168, 180, 181 })
                                CaseTable(mistakes, id, proposal.Id, "lateGuard", 2, d, test.Play(2, change:"lateGuard", value:d));
                            CaseTable(mistakes, id, proposal.Id, "faceAway", 2, 168, test.Play(2, change:"faceAway", value:168));
                        }
                        else
                        {
                            foreach (int d in new [] { 4, 25, 40, 64, 65, 72, 90 })
                                CaseTable(mistakes, id, proposal.Id, "moveFirstX", 2, d, test.Play(2, change:"moveFirstX", value:d));
                            foreach (int d in new [] { 215, 222, 224, 244, 260, 450, 600 })
                                CaseTable(mistakes, id, proposal.Id, "extraWaitS", 2, d, test.Play(2, change:"extraWaitS", value:d));
                        }
                        CaseTable(mistakes, id, proposal.Id, "holdBreak", 2, 215, test.Play(2, change:"holdBreak", value:215));
                    }
                }

                for (int s = 0; s < cues.Length; s++)
                {
                    var bad = live.Play(s, change: s is 3 or 4 ? "wrongLane" : "idle", hold:true);
                    Check(!bad.Won && bad.step == s, "Mistake did not stall the intended phase");
                    var good = live.Play(retry:true);
                    Check(good == exact, "Retry differs including input, mirrored lane or events");
                    CheckFile(path, memory, service, original, backup);
                    retries.Add(new { id, step = s, mistake = s is 3 or 4 ? "wrongLane" : "idle", bad.outcome,
                        failTick = bad.tick, failLocal = bad.local, failHp = bad.hp, failMp = bad.mp,
                        retryTick = good.tick, retryHp = good.hp, totalTicks = bad.tick + good.tick, sameTrace = true,
                        saveUnchanged = true });
                }
                foreach (var (s, t) in new [] { (0,190), (1,195), (3,125), (4,330), (5,115) })
                    CaseTable(mistakes, id, "live", "omit", s, t, live.Play(s, change:"omit", value:t));
                CheckFile(path, memory, service, original, backup);
            }
            File.WriteAllText(Path.Combine(root, "metrics.json"), JsonSerializer.Serialize(new {
                scope = "TrialGate via 3 fresh journeys; deterministic input probes; no manual or Unity play",
                attempts, retryCount = retries.Count, ticksPerSecond = 120, profiles, stages, ranges, mistakes, variants, retries
            }));
        }
    }
}
