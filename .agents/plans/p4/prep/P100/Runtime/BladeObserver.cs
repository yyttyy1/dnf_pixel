using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.P53;
using static DnfPixel.P53.EchoBench;

namespace DnfPixel.P100
{
    // One ordinary stationary-target drill per instance. The owner alone drains events.
    public sealed record Sample(Pose Actor, float Hp, float Mp, float CooldownMs, float HurtMs,
        bool Walking, CombatAction Action, string SkillId, string Phase, BattlePhase Room, Dummy[] Targets)
    {
        public static Sample Read(BattleSimulation b) => new(new Pose(b.X, b.Y, b.Facing), b.Hp, b.Mp,
            b.GetSkillCooldownMs(Skill), b.HurtMs, b.Walking, b.Action, b.EquippedSkillId, b.SegmentId,
            b.Phase, b.Enemies.Select(e => new Dummy(e.InstanceId, e.X, e.Y, e.Radius, e.Health)).ToArray());
    }

    public sealed record Beat(int Tick, CombatCommand Command, Sample Before, Sample After, CombatEvent[] Events);

    // No game hooks, damage callbacks, profile or live actor references. Simulation is opt-in only.
    public sealed class BladeObserver
    {
        public const bool DefaultOn = false;
        readonly CombatConfig config;
        readonly CombatBuild build;
        readonly string[] slots;
        readonly int level;
        readonly CastId source;
        readonly bool enabled;
        readonly List<Contact> contacts = new();
        readonly List<int> pulses = new(), stops = new();
        readonly HashSet<HitId> settled = new();
        SkillTimeline clock;
        EchoBench model;
        int last;

        public BladeObserver(CombatConfig config, CombatBuild build, string[] slots, int level, CastId source,
            bool testOnly = DefaultOn)
        {
            enabled = testOnly;
            if (!enabled) return;
            this.config = config;
            this.build = build.Clone();
            this.slots = (string[])slots.Clone();
            this.level = level;
            this.source = source;
        }

        public int? Accepted { get; private set; }
        public int? WaveTick { get; private set; }
        public int? FirstInputTick { get; private set; }
        public int? FirstWalkTick { get; private set; }
        public int? BasicTick { get; private set; }
        public int? SimulationInputTick { get; private set; }
        public int? Interrupted { get; private set; }
        public string Closed { get; private set; }
        public View Simulation => model?.Capture();
        public Contact[] ActualHits => contacts.ToArray();
        public int[] PulseTicks => pulses.ToArray();
        public int[] StopMs => stops.ToArray();

        static void Require(bool condition, string issue)
        {
            if (!condition) throw new InvalidOperationException(issue);
        }

        public void Observe(Beat beat)
        {
            if (!enabled || Closed != null) return;
            Require(beat.Tick == last + 1, "Non-sequential frame");
            last = beat.Tick;
            var before = beat.Before;
            var after = beat.After;
            bool Started(string action) => beat.Events.Any(e => e.SourceId == "player" &&
                e.Type == CombatEventType.ActionStarted && e.Detail == action);
            if (Started(Skill))
            {
                Require(Accepted == null && before.Room == BattlePhase.Fighting &&
                    before.Mp - after.Mp == config.Skill(Skill).mp, "Missing or repeated cast debit");
                Accepted = last;
                clock = new SkillTimeline(config, Skill);
                Require(clock.TryStart(build.cooldownScale), "Cannot index real callbacks");
                var local = build.Clone();
                local.maxMp = before.Mp; // P53 starts with full MP; use actual pre-cast balance.
                model = new EchoBench(config, local, slots, "swordsman", level, source, true,
                    before.Targets, before.Actor);
            }
            if (Accepted == null) return;
            int relative = last - Accepted.Value + 1;
            foreach (var target in before.Targets)
            {
                var next = after.Targets.Single(t => t.Id == target.Id);
                Require(next.X == target.X && next.Y == target.Y, "Moving targets are outside the P53 fixture");
            }
            // EchoBench only models an actor; the J30 room additionally suppresses new
            // commands after the last enemy falls, even while the actor is recovering.
            var prior = model.Capture();
            if (prior.Targets.Any(t => t.Hp > 0))
            {
                if (prior.FreeQ != null && prior.HurtQ == 0) SimulationInputTick ??= relative;
                model.Tick(beat.Command);
            }
            else model.Advance(TickQ);

            // The public Hit is aggregate and has no target id. Index it with the unchanged
            // timeline, then use observed per-target HP losses, including lethal truncation.
            var hits = beat.Events.Where(e => e.Type == CombatEventType.Hit &&
                e.SourceId == "player" && e.Detail == Skill).ToArray();
            int seen = 0;
            clock.Advance(BattleSimulation.TickMs, e => {
                int index = Array.IndexOf(config.Skill(Skill).segments[1].events, e);
                Require(index == pulses.Count && index >= 0, "Unexpected wave callback");
                pulses.Add(relative);
                bool landed = false;
                foreach (var target in before.Targets.OrderBy(t => t.Id, StringComparer.Ordinal))
                {
                    var next = after.Targets.Single(t => t.Id == target.Id);
                    float loss = target.Hp - next.Hp;
                    if (loss == 0) continue;
                    Require(loss > 0 && Math.Abs(loss - Math.Min(target.Hp, e.damage * build.attackScale)) < .001f,
                        "Ambiguous damage source");
                    var id = new HitId(source, Segment, index, target.Id);
                    Require(settled.Add(id), "Duplicate real contact");
                    contacts.Add(new Contact(id, relative * TickQ, loss, Skill));
                    landed = true;
                }
                if (landed) seen++;
                stops.Add(landed ? (int)e.hitstopMs : 0);
                return landed;
            });
            Require(hits.Length == seen, "Real hits and target deltas disagree");
            if (clock.SegmentId == Segment) WaveTick ??= relative;
            if (beat.Events.Any(e => e.Type == CombatEventType.Interrupted && e.TargetId == "player" && e.Detail == Skill))
            {
                Interrupted = relative;
                clock.CancelCurrent();
            }
            if (beat.Events.Any(e => e.Type == CombatEventType.PlayerHurt && e.TargetId == "player")) model.Hurt();
            Require(clock.SegmentId == (after.SkillId == Skill ? after.Phase : null) &&
                Math.Abs(clock.CooldownMs - after.CooldownMs) < .01f, "Original phase or cooldown drift");
            if (after.Walking) FirstWalkTick ??= relative;
            if (Started(nameof(CombatAction.BasicAttack))) BasicTick ??= relative;
            if (after.Room == BattlePhase.Defeated) Close("defeat");
            else if (after.Room == BattlePhase.RoomCleared) Close("clear");
            else if (after.Action == CombatAction.None && after.HurtMs <= 0 && after.Targets.Any(t => t.Hp > 0))
                FirstInputTick ??= relative + 1;
        }

        public bool RejectReplay(HitId old) => model != null && !model.TrySettle(old) && !model.TryTransfer(source);

        // Replay from the fixture's independent host log, never from a supplied HP delta.
        public void Restore(View checkpoint, Func<EchoBench> replayHost)
        {
            Require(model != null && Closed == null && checkpoint?.Source == source, "Wrong session or stale cast");
            model = EchoBench.Reconnect(checkpoint, replayHost, model.Capture().WallQ);
        }

        public void Close(string reason)
        {
            if (!enabled || Closed != null) return;
            if (reason != "defeat" && reason != "leave" && reason != "retry" && reason != "clear")
                throw new ArgumentException(nameof(reason));
            Closed = reason;
            model?.Clear(reason == "clear" ? "leave" : reason);
            clock?.CancelCurrent();
        }
    }
}
