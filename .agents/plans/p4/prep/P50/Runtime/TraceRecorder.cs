using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.MirrorHall;
using DnfPixel.SummonTactics;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal MirrorTrace.TraceRecorder Review;
    }
}

namespace DnfPixel.MirrorTrace
{
    // One subscription per seat and attempt. No event draining, simulated hits or command injection.
    public sealed class TraceRecorder : IDisposable
    {
        readonly BattleSimulation battle;
        readonly long run;
        readonly int seat;
        readonly List<TraceFrame> frames = new List<TraceFrame>();
        readonly List<TraceEvent> events = new List<TraceEvent>();
        readonly Dictionary<int, MirrorFrame> mirrors = new Dictionary<int, MirrorFrame>();
        readonly Dictionary<(long pact, long command), Origin> orders = new Dictionary<(long, long), Origin>();
        readonly List<(string target, float amount)> contacts = new List<(string, float)>();
        readonly List<Origin> waiting = new List<Origin>();
        long serial, swing;
        Origin sword, feather;
        string segment;
        bool canMove, disposed;
        int tick, firstEvent, attempt = -1;
        ReviewTrack sealedTrack;

        public TraceRecorder(BattleSimulation battle, long run, int seat)
        {
            this.battle = battle ?? throw new ArgumentNullException(nameof(battle));
            if (run <= 0 || seat < 0 || seat > 1) throw new ArgumentOutOfRangeException();
            if (battle.Review != null || !battle.RoomActive || battle.Action != CombatAction.None)
                throw new InvalidOperationException("请在本席开场时记录一次");
            this.run = run; this.seat = seat;
            battle.Review = this;
            battle.SummonSignal += Summon;
            battle.OrderSignal += Leg;
        }

        internal void BeginTick()
        {
            ++tick;
            canMove = false;
            contacts.Clear();
        }

        // Use the actual movement gate before enemies act. Blink strips axes in SummonInput.
        internal void Movement(bool allowed) => canMove = allowed && !(battle.Summon?.Blink > 0);

        void Add(Origin source, string actor, string kind, string phase = null, string part = null,
            long? pet = null, long attack = 0, string target = null, float amount = 0, float x = 0, float y = 0)
        {
            // Focus changes or a platform callback between two simulation steps belong to
            // the next published frame. The previous frame must remain immutable.
            events.Add(new TraceEvent(run, seat, frames.Count + 1, source, actor, kind, phase, part,
                pet ?? source.Pet, attack, target, amount, x, y));
        }

        void ObserveSegment(SkillTimeline time)
        {
            if (time?.SegmentId == null || segment == time.SegmentId || sword.Skill == null) return;
            segment = time.SegmentId;
            Add(sword, "owner", "segment", part: segment);
        }

        void EndSword(string reason)
        {
            if (sword.Skill == null) return;
            Add(sword, "owner", reason == null ? "expire" : "cancel", reason ?? "end", segment);
            if (reason != "chain") waiting.Add(sword);
            sword = default; segment = null;
        }

        internal void Signal(CombatEventType type, string target, string detail, SkillTimeline time)
        {
            if (type == CombatEventType.PlayerHurt) EndFeather("hurt");
            if (type == CombatEventType.Interrupted && target == "player") EndSword("hurt");
            if (type != CombatEventType.ActionStarted || time == null || detail == "updraft") return;
            string id = battle.Action switch {
                CombatAction.BasicAttack => "swordsman_basic_attack", CombatAction.Chase => "swordsman_chase",
                CombatAction.Break => "swordsman_break", CombatAction.Guard => "swordsman_guard",
                _ => battle.EquippedSkillId
            };
            if (id == null) return;
            EndSword("chain");
            sword = new Origin(id, ++serial); swing = 0;
            Add(sword, "owner", "accept", part: time.SegmentId);
            ObserveSegment(time);
        }

        internal void Swing(SkillTimeline time)
        {
            if (sword.Skill == null) return;
            ObserveSegment(time);
            Add(sword, "owner", "swing", part: segment, attack: ++swing);
        }

        // DamageEnemy has already excluded dead targets, armour and misses and capped overkill.
        // A summon group is resolved by its following SummonEvent, never by the latest input.
        internal void Damage(string target, float amount, string detail)
        {
            if (detail?.StartsWith("summon.hit.", StringComparison.Ordinal) == true)
                contacts.Add((target, amount));
            else if (sword.Skill != null && swing > 0 && (detail == null || detail == "break"))
                Add(sword, "owner", "hit", part: segment, attack: swing, target: target, amount: amount);
        }

        void EndFeather(string reason)
        {
            if (feather.Skill == null) return;
            Add(feather, "pet", reason == "miss" || reason == "timeout" ? "expire" : "cancel", reason);
            feather = default;
        }

        void Summon(SummonEvent e)
        {
            const string prefix = "summon.command.";
            var key = (e.RunId, e.CommandSequence);
            if (e.Kind.StartsWith(prefix, StringComparison.Ordinal))
            {
                var source = new Origin("summoner_" + e.Kind.Substring(prefix.Length), ++serial,
                    e.RunId, e.CommandSequence, e.PetInstanceId);
                orders.Add(key, source);
                Add(source, "command", "accept", e.Outcome, amount: e.Amount);
                waiting.Add(source);
                if (source.Skill == "summoner_recall") EndFeather("recall");
                if (source.Skill == "summoner_feather")
                {
                    feather = source;
                    Add(source, "command", "lock", x: battle.Summon.FeatherX, y: battle.Summon.FeatherY);
                }
                return;
            }
            if (!e.Kind.StartsWith("summon.hit.", StringComparison.Ordinal)) return;
            if (orders.TryGetValue(key, out var from) && from.Skill != OrderState.Arc && from.Skill != OrderState.Wall)
            {
                foreach (var hit in contacts)
                    Add(from, e.PetInstanceId == 0 ? "owner" : "pet", "hit", e.Outcome,
                        pet: e.PetInstanceId, attack: e.AttackSequence, target: hit.target, amount: hit.amount);
                if (from.Skill == "summoner_feather") feather = default;
            }
            contacts.Clear();
        }

        // P39 owns per-target order events. The group ticket still reaches gear, never this list twice.
        void Leg(OrderEvent e)
        {
            if (!orders.TryGetValue((e.RunId, e.CommandSequence), out var from)) return;
            string kind = e.Phase switch {
                "cast" => "lock", "cancel" => "cancel", "expire" => "expire", "block" => "block",
                _ => e.TargetId == null ? "swing" : "hit"
            };
            Add(from, kind == "lock" ? "command" : "pet", kind, e.Phase, pet: e.PetInstanceId,
                attack: e.AttackSequence, target: e.TargetId, amount: kind == "hit" ? e.Amount : 0,
                x: e.X, y: e.Y);
        }

        internal void EndTick(SkillTimeline time)
        {
            if (time == null) EndSword(null);
            else ObserveSegment(time);
            var pact = battle.Summon;
            if (feather.Skill != null && pact?.Feather == 0)
                EndFeather(pact.RunId != feather.Pact ? "focus" : !pact.IsActive(1) ? "timeout" : "miss");
            if (canMove)
            {
                foreach (var source in waiting) Add(source, "owner", "free");
                waiting.Clear();
            }
            frames.Add(new TraceFrame(battle, tick, canMove, time, firstEvent, events.Count - firstEvent));
            firstEvent = events.Count;
        }

        // Only accept a local immutable frame for this tick. Replays and retries cannot overwrite it.
        public bool Mirror(MirrorFrame frame)
        {
            if (disposed || tick == 0 || frame.Tick != tick || (frame.ActiveMask & (1 << seat)) == 0 ||
                (attempt >= 0 && frame.Attempt != attempt) || mirrors.ContainsKey(tick)) return false;
            attempt = frame.Attempt;
            mirrors.Add(tick, frame);
            return true;
        }

        public ReviewTrack Finish()
        {
            Dispose();
            return sealedTrack;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            battle.SummonSignal -= Summon;
            battle.OrderSignal -= Leg;
            battle.Review = null;
            if (events.Count > firstEvent) events.RemoveRange(firstEvent, events.Count - firstEvent);
            sealedTrack = new ReviewTrack(run, seat, frames, events, mirrors);
        }
    }
}
