using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Adventure.CampaignTables;

// Runs with the unmodified campaign rules. There are no writes to an avatar or to the simulation.
public static class Replay
{
    const int Seed = 20261226;
    static readonly JsonSerializerOptions Opt = new JsonSerializerOptions { IncludeFields = true };
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), Opt);
    static void Require(bool value, string reason) { if (!value) throw new Exception(reason); }
    sealed class Memory : IProfileStore
    {
        public GameProfile Snapshot;
        public ProfileLoad Load() => new ProfileLoad { Profile = Snapshot.Clone(), Status = ProfileLoadStatus.Current };
        public void Save(GameProfile p) { Snapshot = ProfileCodec.Decode(ProfileCodec.Encode(p), SaveEnvelope.CurrentVersion); }
        public void MoveToTrash() => throw new InvalidOperationException();
        public string Description => "G07 in-memory";
    }

    static ProgressionService Profile(string node, string variant)
    {
        bool main = variant == "L" || variant == "H" || variant == "W";
        var p = new GameProfile { seed = Seed };
        p.weaponForge.salt = Seed;
        p.world.worldFlags.Add(ProgressionService.ChapterFlag);
        foreach (var row in Ledger.Where(r => r.Required == 1))
        {
            if (main && row.Trigger == "clear:" + node) break;
            p.claimedRewards.Add(row.RewardId);
            if (row.Trigger.StartsWith("clear:")) { p.world.worldFlags.Add(row.Trigger); ++p.encounterCounter; }
            p.experience += row.XP;
        }
        foreach (var row in Config.progression)
        {
            p.level = row.level;
            foreach (var token in row.unlocks)
                if (token.StartsWith("skill.")) p.unlockedSkills.Add(token.Substring(6));
                else p.unlockedFeatures.Add(token);
            if (row.expToNext == 0 || p.experience < row.expToNext) break;
            p.experience -= row.expToNext;
        }
        for (int i=2; i<=4; ++i)
            if (p.world.worldFlags.Contains($"clear:C{i}-02")) p.world.worldFlags.Add($"choice:C{i}-A");
        var catalog = new ProgressionCatalog(Config);
        foreach (var def in Config.items.Where(d => d.kind == "equipment"))
        {
            if (main && !("worn_sword tempered_blade pit_shoulders rail_shoulders ashguard_mail".Split(' ').Contains(def.id))) continue;
            if (main && def.id == "rail_shoulders" && p.level < 30) continue;
            if (main && def.id == "pit_shoulders" && p.level < 10) continue;
            if (!main && (def.id == "scout_jacket" || def.id == "watch_charm")) continue;
            p.inventory.Add(new ItemInstance { instanceId = def.id, itemId = def.id });
        }
        p.itemSequence = p.inventory.Count;
        foreach (var plan in FixedOutfit.Plans)
        {
            var preset = new EquipmentPreset { id = plan.Id, name = plan.Name, weapon = "worn_sword" };
            p.presets.Add(preset);
            if (!main) preset.shoulder = "rail_shoulders";
        }
        if (main)
        {
            var preset = CombatBuildFactory.ActivePreset(p);
            int chapter = node[1] - '0';
            preset.top = "ashguard_mail";
            preset.weapon = variant == "W" || (chapter == 1 && variant == "L") ? "worn_sword" : "tempered_blade";
            if (chapter >= 2) preset.shoulder = chapter == 2 && variant == "L" ? "pit_shoulders" : "rail_shoulders";
            if (chapter >= 3) CombatBuildFactory.Find(p, preset.shoulder).rank = chapter - 3 + (variant == "L" ? 0 : 1);
        }
        else
        {
            if (variant.EndsWith("2")) CombatBuildFactory.Find(p,"rail_shoulders").rank = 2;
            if (variant.EndsWith("F")) p.weaponForge.level = 3;
        }
        var store = new Memory();
        store.Save(p);
        var s = new ProgressionService(Config, store);
        if (!main)
        {
            foreach (var plan in FixedOutfit.Plans) Require(s.ApplyOutfit(plan.Id).Ok, plan.Name);
            Require(s.SwitchPreset("build_" + char.ToLowerInvariant(variant[0])).Ok, variant);
        }
        s.Catalog.ValidateProgress(s.Profile);
        ProfileCodec.Validate(s.Profile);
        Require(s.Profile.echo.Faces.Count == 0 && s.Profile.refining == ForgeSeal.None, "non-empty customization");
        return s;
    }

    // Compressed, open-loop input. Each tick consumes exactly one combat command.
    static CombatCommand[] Tape(int length, IEnumerable<string> tokens)
    {
        var result = new CombatCommand[length+1];
        foreach (var token in tokens)
        {
            var part = token.Split(':');
            var span = part[0].Split('-');
            string key = part[1];
            int start = int.Parse(span[0]), stop = int.Parse(span.Last());
            Require(start > 0 && start <= stop && stop <= length, token);
            for (int i=start; i<=stop; ++i)
            {
                var o = result[i];
                result[i] = new CombatCommand(o.Horizontal + (key.Contains('>') ? 1 : key.Contains('<') ? -1 : 0),
                    o.Depth + (key.Contains('v') ? 1 : key.Contains('^') ? -1 : 0), o.BasicAttack || key.Contains('X'),
                    o.Chase || key.Contains('A'), o.Break || key.Contains('S'), o.Guard || key.Contains('D'), o.Jump || key.Contains('C'));
            }
        }
        return result;
    }

    static void Simulate(StreamWriter log, ProgressionService service, string node, CombatCommand[] tape)
    {
        string branch = node.StartsWith("C1-") || node.EndsWith("01") || node.EndsWith("02") ? "" : node.Substring(0,2)+"-A";
        var b = ChapterBattle.Start(service, node, branch);
        for (int t=0; t<tape.Length; ++t)
        {
            if (t>0) b.Tick(tape[t]);
            var events = new List<object>();
            while (b.TryDrainEvent(out var e)) events.Add(new { kind=e.Type.ToString(), src=e.SourceId, to=e.TargetId, value=e.Damage, detail=e.Detail });
            var enemies = b.Enemies.Select(e => new { id=e.InstanceId, hp=e.Health, x=e.X, y=e.Y, mode=e.State.ToString(), attack=e.CurrentAttack?.id, e.Phase });
            log.WriteLine(JsonSerializer.Serialize(new {
                t, b.X, b.Y, b.Hp, b.Mp, b.Facing, action=b.Action.ToString(), b.CanChase, cd=b.ChaseCooldownMs, scd=b.BreakCooldownMs,
                b.EmpoweredBreakReady, b.BellX, b.BellY, bell=b.BellStep.ToString(), b.MineExposed, b.MineCounterExposure, b.HurtMs,
                b.RiftRebounded, b.RiftRestored, b.CourtCoreOpen, b.CourtCounter, phase=b.Phase.ToString(), enemies, events
            }));
        }
    }

    static void Trial(StreamWriter log, ProgressionService service, CombatCommand[] tape)
    {
        var route = RegionalClaims.Open(service, Regions, Nodes, Ledger, (node, path) => throw new Exception("unexpected route"));
        var room = new TrialGate(service, route, Config, Rules.Single(), Cues);
        Require(room.Enter(Seed), "trial gate rejected fixture");
        var build = room.Build;
        Require(build.attackScale == 1 && build.maxHp == 100 && build.maxMp == 100 && build.damageReductionPercent == 0, "projection");
        for (int t=0; t<tape.Length; ++t)
        {
            if (t>0) room.Tick(tape[t]);
            var events = new List<string>();
            while (room.TryDrain(out string signal)) events.Add(signal);
            log.WriteLine(JsonSerializer.Serialize(new { t, room.Step, room.LocalTick, room.TargetX, room.TargetY, room.X, room.Y, room.Hp, room.Mp,
                room.BossHp, action=room.Action.ToString(), phase=room.State.ToString(), events }));
            if (room.State != TrialState.Fighting) break;
        }
        Require(room.State == TrialState.Cleared && room.BossHp == 0 && room.PendingEndingId != null, "trial not cleared");
        var before = service.Profile.Clone();
        Require(room.TryRecordEnding(room.PendingEndingId, out string reason), reason);
        before.world.worldFlags.Add(TrialGate.CompletionFlag);
        Require(ProfileCodec.Encode(before) == ProfileCodec.Encode(service.Profile), "unexpected trial payout");
    }

    public static void Run()
    {
        foreach (string raw in File.ReadLines("inputs.txt"))
        {
            var tokens = raw.Split('#')[0].Split(' ',StringSplitOptions.RemoveEmptyEntries);
            if (tokens.Length == 0) continue;
            string name=tokens[0], node=tokens[1];
            var tape = Tape(int.Parse(tokens[2]), tokens.Skip(4));
            File.WriteAllText(name+".tape", JsonSerializer.Serialize(tape.Skip(1), Opt));
            foreach (var variant in tokens[3].Split(','))
            {
                var s = Profile(node, variant);
                var encoded = ProfileCodec.Encode(s.Profile);
                var id = name + "-" + variant;
                File.WriteAllText(id+".profile", encoded);
                File.WriteAllText(id+".build", JsonSerializer.Serialize(s.CreateBuild(),Opt));
                using (var log = new StreamWriter(id+".jsonl"))
                {
                    if (node == "ENDGAME_TRIAL") Trial(log, s, tape);
                    else Simulate(log, s, node, tape);
                }
                if (node != "ENDGAME_TRIAL") Require(ProfileCodec.Encode(s.Profile) == encoded, "mutation during battle");
            }
        }
    }
}
