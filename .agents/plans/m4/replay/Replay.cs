using System;
using System.Collections.Generic;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace M4.Replay
{
    public static class Replay
    {
        static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields = true };
        static string Encode(object value) => JsonSerializer.Serialize(value, Json);
        static string Hash(string text) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));

        // Compare records directly in order (including multiple events on a single tick).
        // Hashes are compact evidence only; no event stream is written to disk.
        sealed class Trace
        {
            public readonly List<string> rows = new List<string>();
            public readonly List<object> rooms = new List<object>();
            readonly Trace reference;
            public Trace(Trace reference) { this.reference = reference; }

            public void Add(int layer, int tick, string kind, object value)
            {
                string actual = $"layer={layer} tick={tick} {kind} {Encode(value)}";
                if (reference != null)
                {
                    string expected = rows.Count >= reference.rows.Count ? "<end>" : reference.rows[rows.Count];
                    if (expected != actual) throw Difference(rows.Count, expected, actual);
                }
                rows.Add(actual);
            }
            public void Finish()
            {
                if (reference != null && rows.Count < reference.rows.Count)
                    throw Difference(rows.Count, reference.rows[rows.Count], "<end>");
            }
            static InvalidOperationException Difference(int index, string expected, string actual) =>
                new InvalidOperationException($"first difference #{index + 1}: expected {expected}; actual {actual}");
        }

        static object State(BattleSimulation b) => new {
            phase = b.Phase.ToString(), b.Room, b.X, b.Y, b.Facing, b.Hp, b.Mp, b.HurtMs, b.Walking,
            b.IsJumping, b.JumpHeight, b.Action, b.SegmentId, b.ActionProgress, b.EmpoweredBreakReady,
            b.BasicCooldownMs, b.ChaseCooldownMs, b.BreakCooldownMs, b.GuardCooldownMs, b.Build,
            enemies = b.Enemies.Select(e => new {
                e.InstanceId, e.Definition.id, e.X, e.Y, e.Facing, e.Health, e.Phase, e.State,
                e.StateMs, e.StateDurationMs, e.Damage, e.FlashMs, attack = e.CurrentAttack?.id,
                e.TargetX, e.TargetY, e.AttackResolved
            })
        };

        static void Retry(AdventureSession session, ProgressionService service, Room room)
        {
            string initial = Encode(State(session.Battle));
            string profile = ProfileCodec.Encode(service.Profile);
            bool hit = false;
            foreach (var command in room.Commands())
            {
                session.Tick(command);
                while (session.TryDrainEvent(out var e)) hit |= e.Type == CombatEventType.Hit;
                if (hit) break;
            }
            // ElapsedMs is the cumulative run clock. Attempt-local ticks start at zero on retry.
            if (!hit || !session.RetryRoom() || session.TryDrainEvent(out _) ||
                initial != Encode(State(session.Battle)) || profile != ProfileCodec.Encode(service.Profile))
                throw new InvalidOperationException($"layer={room.layer}: retry did not restore initial room + profile");
        }

        static Trace Run(CombatConfig config, Tape tape, IReplayRoute route, Trace reference = null, bool retry = false)
        {
            var service = new ProgressionService(config, new MemoryStore());
            service.Profile.seed = tape.seed;
            var trace = new Trace(reference);
            if (tape.rooms.Length == 0) throw new ArgumentException("Empty tape");
            foreach (Room room in tape.rooms)
            {
                int layer = room.layer;
                var session = route.Enter(service, room);
                var b = session.Battle;
                if (retry) Retry(session, service, room);
                var loadout = route.Loadout(service);
                int startLevel = service.Profile.level;
                trace.Add(layer, 0, "entry", new { loadout, startLevel, room.preset, state = State(b) });
                int tick = 0, eventCount = 0, clearTick = 0;
                var counts = new Dictionary<string, int>();
                foreach (var command in room.Commands())
                {
                    if (b.Finished || session.GateReached || session.RewardBlocked || b.Room + 1 != layer)
                        throw new InvalidOperationException($"layer={layer} tick={tick}: unexpected end {b.Phase}");
                    session.Tick(command);
                    tick++;
                    while (session.TryDrainEvent(out var e))
                    {
                        string name = e.Type.ToString();
                        trace.Add(layer, tick, name, new { e.SourceId, e.TargetId, e.Detail, e.Damage, e.X, e.Y });
                        counts[name] = counts.GetValueOrDefault(name) + 1;
                        eventCount++;
                        if (e.Type == CombatEventType.RoomCleared) clearTick = tick;
                    }
                }
                trace.Add(layer, tick, "result", State(b));
                trace.Add(layer, tick, "reward", session.LastReward);
                trace.Add(layer, tick, "profile", Hash(ProfileCodec.Encode(service.Profile)));
                route.CheckResult(session, service, room);
                trace.rooms.Add(new {
                    layer, room.preset, loadout, startLevel, ticks = tick, inputRuns = room.inputs.Length,
                    clearTick, eventCount, counts, result = b.Phase.ToString(), b.Hp, b.Mp,
                    reward = session.LastReward
                });
                if (!session.LeaveDungeon(out string message)) throw new InvalidOperationException(message);
            }
            trace.Finish();
            return trace;
        }

        static object PendingEventProbe(CombatConfig config)
        {
            var service = new ProgressionService(config, new MemoryStore());
            var session = new AdventureSession(config, service);
            if (!session.Enter(1, out var message)) throw new InvalidOperationException(message);
            session.Tick(new CombatCommand(basicAttack: true));
            // Deliberately omit the ordinary per-tick drain before a retry.
            if (!session.RetryRoom()) throw new InvalidOperationException("Retry rejected");
            var stale = new List<string>();
            while (session.TryDrainEvent(out var e)) stale.Add(e.Type.ToString());
            return new { withoutPerTickDrain = true, staleSessionEvents = stale };
        }

        public static string Verify(CombatConfig config, Tape tape, Tape candidate, IReplayRoute route)
        {
            var baseline = Run(config, tape, route);
            Run(config, tape, route, baseline);
            Run(config, tape, route, baseline, retry: true);
            if (candidate != null) Run(config, candidate, route, baseline);
            return Encode(new {
                scope = "current trials only", tape.seed, tickMs = BattleSimulation.TickMs,
                inputSha256 = Hash(Encode(tape)), traceSha256 = Hash(string.Join("\n", baseline.rows)),
                identicalRepeat = true, identicalAfterRetryWithPerTickDrain = true,
                pendingEventProbe = PendingEventProbe(config), rooms = baseline.rooms,
                m4CampaignBuildsVerified = 0, m4RaidBuildsVerified = 0
            });
        }
    }
}
