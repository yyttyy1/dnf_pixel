using System;
using System.Linq;
using System.Collections.Generic;
using Delivery = CandidateReplay.EventBridge.Delivery;

namespace CandidateReplay
{
    public sealed class InputSuite
    {
        public CostAdapter.Entry[] rows;
        public Dictionary<string, Spec> actions;
        public decimal fixtureMp;
        public float fixtureSeconds;
        public Trial[] trials;

        public sealed class Spec
        {
            public string id, intent, gesture, movement;
            public bool requiresStance, crossClass, aboveCap;
            public int total, cancel, recovery;
            public Dictionary<string, int> phases;
            public int[][] follow;
        }

        public sealed class Trial
        {
            public string key, unbound;
            public string[] steps;
            public decimal mp;
        }

        public sealed class Record
        {
            public int wall;
            public string skill, kind, detail;
            public double active;
            public long cast;
        }

        public sealed class Trace
        {
            public List<Record> log = new List<Record>();
            public decimal mp;
            public float? cooldown;
            public string current;
            public int occupants;
            public long field;
        }

        public Dictionary<string, Trace> Run()
        {
            var results = new Dictionary<string, Trace>();
            foreach (var trial in trials)
            {
                var actor = new Actor(this, trial);
                foreach (var op in trial.steps)
                    try { actor.Input(op); }
                    catch (Exception e) { throw new InvalidOperationException(trial.key + ": " + op, e); }
                results.Add(trial.key, actor.Snapshot(trial.key.Split(':')[0]));
            }
            return results;
        }

        // All durable gameplay data is outside this isolated actor. The only time source
        // is the delta returned by CostAdapter.Advance, including the original hitstop.
        private sealed class Actor
        {
            private readonly Dictionary<string, Spec> actions;
            private readonly CostAdapter costs;
            private readonly Dictionary<string, CostAdapter.Binding> bindings = new Dictionary<string, CostAdapter.Binding>();
            private readonly HashSet<string> disabled = new HashSet<string>();
            private readonly HashSet<string> occupants = new HashSet<string>();
            private readonly HashSet<string> seen = new HashSet<string>();
            private readonly Trace trace = new Trace();
            private Spec skill => actions[current];
            private string current, movement = "ground", target = "open";
            private bool equipped = true, paused, hurt, qualified, version95, held, landed, grabbed, queued;
            private int wall, facing = 1, lockedFacing, followIndex;
            private long field;
            private double active, tailEnd;
            private Delivery? projectile;
            private const double Epsilon = .0001;

            public Actor(InputSuite suite, Trial trial)
            {
                actions = suite.actions;
                foreach (var pair in actions)
                    if (pair.Key != trial.unbound)
                        bindings.Add(pair.Value.id, pair.Key == "B01" || pair.Key == "B02"
                            ? new CostAdapter.Binding(0, 0)
                            : new CostAdapter.Binding(suite.fixtureMp, suite.fixtureSeconds));
                costs = new CostAdapter(suite.rows, trial.mp, bindings);
            }

            public Trace Snapshot(string number)
            {
                trace.current = current;
                trace.cooldown = costs.CooldownMs(actions[number].id);
                trace.mp = costs.Mp;
                trace.occupants = occupants.Count;
                trace.field = field;
                return trace;
            }

            private void Log(string kind, string detail = null, string number = null, Delivery? delivery = null)
            {
                var code = number ?? current;
                trace.log.Add(new Record { wall = wall, skill = code, kind = kind, detail = detail,
                    active = Math.Round(delivery?.ActiveMs ?? active, 4),
                    cast = delivery?.Cast ?? (code == null ? 0 : costs.Starts(actions[code].id)) });
            }

            private bool InPhase(string start, string end) => active + Epsilon >= skill.phases[start]
                && active + Epsilon < skill.phases[end];

            private void Start(string code, string gesture)
            {
                var next = actions[code];
                void Deny(string why) => Log("Rejected", why, code);
                if (paused) { Deny("PAUSED"); return; }
                if (disabled.Contains(code)) { Deny("DISABLED"); return; }
                if (!equipped) { Deny("UNEQUIPPED"); return; }
                if (hurt) { Deny("HURT"); return; }
                if (gesture != next.gesture) { Deny("GESTURE"); return; }
                if (next.crossClass && !qualified) { Deny("CROSS_CLASS"); return; }
                if (next.aboveCap && !version95) { Deny("ABOVE_CAP"); return; }
                if (movement != next.movement) { Deny("MOVEMENT"); return; }
                if (next.requiresStance)
                {
                    if (current != "B02" || !InPhase("stance", "exit")) { Deny("STANCE"); return; }
                    // CostAdapter refuses a different skill while busy. Do not consume the
                    // stance until every reason for rejecting the derived action is ruled out.
                    if (!bindings.TryGetValue(next.id, out var pair)) { Deny("UNBOUND"); return; }
                    if (costs.CooldownMs(next.id) > 0) { Deny("COOLDOWN"); return; }
                    if (costs.Mp < pair.MpCost.Value) { Deny("INSUFFICIENT_MP"); return; }
                    Log("StanceTaken", code);
                    Stop("derive");
                }
                if (current != null) { Deny("BUSY"); return; }
                var result = costs.TryStart(next.id, Enum.Parse<CostAdapter.Intent>(next.intent));
                if (result != CostAdapter.Result.STARTED)
                {
                    if (next.requiresStance) throw new InvalidOperationException("Stance preflight changed");
                    Deny(result.ToString());
                    return;
                }
                current = code;
                lockedFacing = facing;
                held = code == "A03";
                if (code == "A09") movement = "air";
                Log("ActionStarted", gesture);
                Log("FacingLocked", lockedFacing.ToString());
            }

            private void Stop(string reason)
            {
                if (current == null) return;
                if (reason != null) costs.CancelCurrent();
                Log(reason == null ? "SkillEnded" : "SkillCancelled", reason);
                current = null;
                active = tailEnd = followIndex = 0;
                held = landed = grabbed = queued = false;
                seen.Clear();
            }

            private void Recover(string reason)
            {
                // A failed follow/grab leaves the full-path bridge. Only the existing final
                // recovery duration remains; no skipped events, charges or extra clock ticks.
                costs.CancelCurrent();
                tailEnd = active + skill.recovery;
                queued = held = grabbed = false;
                Log("Recovery", reason);
            }

            private void Follow(string code, string gesture)
            {
                if (paused || code != current || tailEnd > 0 || gesture != skill.gesture || queued ||
                    followIndex >= skill.follow.Length || active + Epsilon < skill.follow[followIndex][0] ||
                    active + Epsilon >= skill.follow[followIndex][1])
                { Log("FollowRejected", gesture, code); return; }
                queued = true;
                Log("FollowQueued", gesture);
            }

            private readonly HashSet<string> waveSeen = new HashSet<string>();
            private string waveOwner;
            private bool breakProbe;

            private bool Resolve(Delivery d, string actor, string victim, bool wave = false)
            {
                string key = $"{d.SkillId}/{d.Cast}/{d.SegmentIndex}/{d.Index}/{victim}";
                void Result(string kind) => Log(kind, victim, actor, wave ? null : d);
                if (!(wave ? waveSeen : seen).Add(key)) { Result("DuplicateIgnored"); return false; }
                if (target == "miss") { Result("Miss"); return false; }
                if (target == "block") { Result("Blocked"); return false; }
                if (target == "perfect") { Result("PerfectBlocked"); return false; }
                if (target == "immune" && (actor == "A08" || actor == "A15"))
                { Result("GrabImmune"); return false; }
                // Capability is an explicit fixture input. No active candidate automatically
                // inherits CombatAction.Break, refunds, perfect guard or damage values.
                if (breakProbe && target == "armored") { Result("BreakFailed"); return false; }
                if (breakProbe && target == "windup") Result("Interrupted");
                Result("Hit");
                if (actor == "A02") Result(target == "stable" ? "LaunchResisted" : "Launch");
                if (actor == "A09") Result(target == "stable" ? "PushResisted" : "Push");
                if (actor == "A08" || actor == "A15") { grabbed = true; Result("Grabbed"); }
                return true;
            }

            private bool OnEvent(Delivery d)
            {
                var e = d.Source;
                if (costs.ActiveId != skill.id || d.Cast != costs.Starts(skill.id))
                    throw new InvalidOperationException("Delivery from inactive action");
                if (((current == "A05" || current == "A09") && !landed &&
                    (e.type == "hitbox" || e.@ref == "impact_ring" || e.@ref == "stone_dust")) ||
                    (e.@ref == "grip_release" && !grabbed))
                { Log("Suppressed", e.@ref ?? e.type, current, d); return false; }
                Log("Delivery", $"{d.SegmentIndex}/{d.Index}/{e.type}", current, d);
                if (e.type == "hitbox") Log("SampleFacing", lockedFacing.ToString(), current, d);
                if (e.type == "projectile")
                {
                    projectile = d;
                    waveOwner = current;
                    waveSeen.Clear();
                    Log("WaveRequested", e.@ref, current, d);
                }
                if (e.@ref == "field_boundary")
                {
                    ClearField("replace");
                    field = d.Cast;
                    Log("FieldPlaced", field.ToString(), current, d);
                }
                if (e.@ref == "grip_release") Log("Burst", null, current, d);
                if (e.type != "hitbox") return false;
                bool hit = Resolve(d, current, "one");
                if (target == "repeat")
                {
                    Resolve(d, current, "one");
                    Resolve(d, current, "two");
                }
                return hit;
            }

            private void Tick()
            {
                if (paused) return;
                ++wall;
                float elapsed = costs.Advance(1, OnEvent, d => OnEvent(d));
                if (current == null) return;
                active += elapsed;
                if (tailEnd > 0)
                {
                    if (active + Epsilon >= tailEnd) Stop(null);
                    return;
                }
                if (costs.ActiveId == null) { Stop(null); return; }
                if (followIndex < skill.follow.Length && active + Epsilon >= skill.follow[followIndex][1])
                {
                    if (!queued) { Recover("missed-follow"); return; }
                    queued = false;
                    ++followIndex;
                    Log("FollowConsumed", (followIndex + 1).ToString());
                }
                if (current == "A08" || current == "A15")
                {
                    int start = skill.phases[current == "A08" ? "rotate" : "burst"];
                    if (active + Epsilon >= start && active - elapsed + Epsilon < start)
                    {
                        if (!grabbed) Recover("no-grab");
                        else if (current == "A08") Log("Rotate");
                    }
                }
            }

            private void Incoming(int from)
            {
                if (current == "A03" && held && from == lockedFacing && InPhase("hold", "lower"))
                { Log("Blocked", "incoming"); return; }
                Log("PlayerHurt", from.ToString());
                hurt = true;
                Stop("hurt");
            }

            private void ClearField(string reason)
            {
                if (field == 0) return;
                Log("FieldCleared", reason, "A07");
                occupants.Clear();
                field = 0;
            }

            private void ChangeField(string operation, long token, string who)
            {
                if (token == 0 || token != field) { Log("StaleField", who, "A07"); return; }
                if (operation == "expire") ClearField("timeout");
                else if (operation == "enter" && occupants.Add(who)) Log("StatusAdded", who, "A07");
                else if (operation == "leave" && occupants.Remove(who)) Log("StatusRemoved", who, "A07");
                else Log("Unchanged", who, "A07");
            }

            public void Input(string op)
            {
                string[] args = op.Split(' ');
                string arg = args.Length > 1 ? args[1] : null;
                if (paused && args[0] != "resume" && args[0] != "press" && args[0] != "follow" &&
                    args[0] != "retry" && args[0] != "wait")
                { Log("PausedIgnored", op); return; }
                switch (args[0])
                {
                    case "press": Start(arg, args[2]); break;
                    case "follow": Follow(arg, args[2]); break;
                    case "release":
                        if (current == "A03" && held) { held = false; Log("Released"); }
                        break;
                    case "facing": facing = int.Parse(arg); break;
                    case "move": movement = arg; break;
                    case "unequip": equipped = false; break;
                    case "qualify": qualified = true; break;
                    case "version95": version95 = true; break;
                    case "breakProbe": breakProbe = true; break;
                    case "target": target = arg; break;
                    case "incoming": Incoming(int.Parse(arg)); break;
                    case "land":
                        movement = "ground";
                        if (current == "A06" && tailEnd == 0 && active < skill.phases["land"]) Recover("land");
                        if (current == "A05" || current == "A09")
                        {
                            if (active >= skill.phases[current == "A05" ? "drop" : "descend"])
                            { landed = true; Log("Landed"); }
                            else Recover("early-land");
                        }
                        break;
                    case "enter": case "leave": case "expire":
                        ChangeField(args[0], long.Parse(arg), args.Length > 2 ? args[2] : null); break;
                    case "wave":
                        if (projectile.HasValue && waveOwner == arg && projectile.Value.Cast == long.Parse(args[2]))
                            Resolve(projectile.Value, waveOwner, "remote", true);
                        else Log("StaleWave", args[2], arg);
                        break;
                    case "wait":
                        for (int i = int.Parse(arg); i > 0; --i) Tick();
                        break;
                    case "at": // Active time, not elapsed wall time; hitstop delays this input.
                        int goal = int.Parse(arg);
                        if (goal < active - Epsilon || current == null || goal >= skill.total)
                            throw new InvalidOperationException("Unreachable active input");
                        int limit = wall + 10000;
                        while (active + Epsilon < goal)
                        {
                            Tick();
                            if (current == null || wall >= limit) throw new InvalidOperationException("Action ended");
                        }
                        break;
                    case "finish":
                        for (int i = 0; current != null; ++i)
                        {
                            if (i >= 10000) throw new InvalidOperationException("Action did not finish");
                            Tick();
                        }
                        break;
                    case "cancel":
                        if (current != null && tailEnd == 0 && skill.cancel > 0 && active + Epsilon >= skill.total - skill.cancel)
                            Stop("window");
                        else Log("CancelDenied");
                        break;
                    case "abort": Stop("abort"); break;
                    case "disable":
                        if (current == arg) Stop("disabled");
                        if (arg == "A07") ClearField("disabled");
                        if (waveOwner == arg) projectile = null;
                        disabled.Add(arg);
                        costs.SetEnabled(actions[arg].id, false);
                        break;
                    case "enable":
                        disabled.Remove(arg);
                        costs.SetEnabled(actions[arg].id, true);
                        break;
                    case "pause":
                        Log("Pause");
                        paused = true;
                        queued = held = false;
                        break;
                    case "resume": paused = false; Log("Resume"); break;
                    case "retry":
                        Stop("retry");
                        ClearField("retry");
                        projectile = null;
                        waveSeen.Clear();
                        paused = hurt = false;
                        movement = "ground";
                        costs.Retry();
                        Log("Retry");
                        break;
                    default: throw new ArgumentException("Unknown input: " + op);
                }
            }
        }
    }
}
