using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.P53
{
    // Offline only. Local input drives both lanes; clients never supply a shape or health delta.
    public sealed class EchoBench
    {
        public const string Skill = "swordsman_edge_storm", Segment = "wave";
        public const int TickQ = 25; // q = 1/3 ms, exact 120 Hz boundaries
        public const bool Authorized = false;
        public sealed record CastId(string RunId, int Seat, string Owner, int Cast);
        public sealed record HitId(CastId Source, string Segment, int Event, string Target);
        public sealed record Contact(HitId Id, int AtQ, float Damage, string SourceSkill);
        public sealed record Pulse(int Event, int AtQ, int StopQ, float Center, float Depth, int Facing);
        public sealed record Dummy(string Id, float X, float Y, float Radius, float Hp);
        public sealed record Pose(float X, float Y, int Facing);
        public sealed record View(CastId Source, bool Simulated, int WallQ, string Phase, int Transfers,
            Pose Origin, Pose Actor, int? ReleaseQ, int? FreeQ, int? WaveEndQ, int? FirstWalkTick,
            int? BasicTick, int HurtQ, int FrozenQ, int[] Remaining, Pulse[] Pulses, Contact[] Hits,
            Dummy[] Targets, float Mp, float CooldownMs, string Cleared);

        readonly SkillTimeline clock;
        readonly SkillEvent[] wave;
        readonly int recoveryQ;
        readonly float attackScale;
        readonly SortedDictionary<string, Dummy> targets = new(StringComparer.Ordinal);
        readonly List<Pulse> pulses = new();
        readonly List<Contact> hits = new();
        readonly HashSet<HitId> resolved = new();
        readonly CastId source;
        readonly bool simulate;
        readonly float mp;
        Pose actor, origin;
        int wall, transfers, hurtUntil, frozenUntil, bufferUntil;
        int? release, free, waveEnd, firstWalk, basicTick;
        string cleared;
        HitId open;

        public EchoBench(CombatConfig config, CombatBuild build, string[] slots, string job, int level,
            CastId id, bool simulateHandoff, IEnumerable<Dummy> dummies, Pose start)
        {
            if (id == null || string.IsNullOrWhiteSpace(id.RunId) || string.IsNullOrWhiteSpace(id.Owner)
                || id.Cast < 1 || id.Seat < 0 || id.Seat > 1 || Math.Abs(start.Facing) != 1)
                throw new ArgumentException("Invalid cast");
            var def = config.Skill(Skill);
            var parts = def.segments;
            if (job != "swordsman" || def.@class != job || level < 44 || level > 50 || !build.HasUnlockedSkill(Skill)
                || build.HasUnlockedSkill("summoner_basic") || build.maxMp < def.mp || slots.Length != 3
                || !slots.Contains(Skill) || slots.Where(x => !string.IsNullOrEmpty(x)).GroupBy(x => x)
                    .Any(g => g.Count() != 1 || !build.HasUnlockedSkill(g.Key) || !SkillLoadout.IsChoice(g.Key))
                || !def.overrideSlots.Contains("segments[].carrier") || !def.interruptible || def.moveAllowed
                || !parts.Select(s => s.id).SequenceEqual(new[] { "windup", Segment, "recovery" })
                || parts.Any(s => s.carrier != "actor") || parts[1].events.Length != 3
                || parts[1].events.Any(e => !e.active || e.type != "hitbox" || e.shape != "rect"))
                throw new ArgumentException("Outside the pinned P29 sample");
            source = id;
            simulate = simulateHandoff;
            actor = start;
            foreach (var item in dummies) targets.Add(item.Id, item);
            wave = parts[1].events;
            var animation = config.Animation(parts[2].anim);
            recoveryQ = (int)Math.Round(animation.frames.Length * animation.frameMs * parts[2].durationScale * 3);
            attackScale = Math.Max(0, build.attackScale);
            clock = new SkillTimeline(config, Skill);
            if (!clock.TryStart(build.cooldownScale)) throw new InvalidOperationException("Cannot cast");
            mp = build.maxMp - def.mp;
        }

        // A duplicate release notification, even within the release tick, cannot fork a second writer.
        public bool TryTransfer(CastId id)
        {
            if (id != source || !simulate || cleared != null || release != null || clock.SegmentId != Segment)
                return false;
            origin = actor;
            release = wall;
            transfers++;
            return true;
        }

        // Only a host collision can open a ticket; a replay can never invent a hit.
        public bool TrySettle(HitId id)
        {
            if (id == null || id != open || !resolved.Add(id)) return false;
            var target = targets[id.Target];
            float damage = Math.Min(target.Hp, wave[id.Event].damage * attackScale);
            targets[id.Target] = target with { Hp = target.Hp - damage };
            hits.Add(new Contact(id, wall, damage, Skill));
            return true;
        }

        bool Strike(SkillEvent e)
        {
            int index = Array.IndexOf(wave, e);
            if (index != pulses.Count || index < 0 || (simulate && transfers != 1))
                throw new InvalidOperationException("Wrong event source/order");
            var pose = origin ?? actor;
            float center = pose.X + pose.Facing * e.offset[0];
            bool landed = false;
            // J26 ordinary room checks foot depth <= 32, then reach + enemy radius.
            foreach (var target in targets.Values.ToArray())
            {
                if (target.Hp <= 0 || Math.Abs(pose.Y - target.Y) > 32 ||
                    Math.Abs(center - target.X) > e.size[0] * .5f + target.Radius) continue;
                open = new HitId(source, Segment, index, target.Id);
                landed |= TrySettle(open);
                open = null;
            }
            int stop = landed ? (int)Math.Round(e.hitstopMs * 3) : 0;
            frozenUntil = wall + stop;
            pulses.Add(new Pulse(index, wall, stop, center, pose.Y, pose.Facing));
            return landed;
        }

        // The original timeline is the only event producer and the only owner of this skill's CD.
        // After handoff it continues through wave including hitstop. Only recovery runs in parallel.
        public void Advance(int q)
        {
            if (q < 0) throw new ArgumentOutOfRangeException(nameof(q));
            if (cleared != null) return;
            for (int i = 0; i < q; ++i)
            {
                ++wall;
                string before = clock.SegmentId;
                clock.Advance(1f / 3, Strike);
                if (before == "windup" && clock.SegmentId == Segment && simulate && !TryTransfer(source))
                    throw new InvalidOperationException("Missing transfer");
                if (before == Segment && clock.SegmentId == "recovery")
                {
                    waveEnd = wall;
                    if (simulate) clock.CancelCurrent(); // phantom recovery cannot hold the actor twice
                }
                if (free == null && wall >= hurtUntil && (!clock.IsCasting || wall >= release + recoveryQ))
                    free = wall;
            }
        }

        // Input probe stops at the next basic's acceptance. It never resolves that basic's damage.
        public void Tick(CombatCommand input)
        {
            if (wall % TickQ != 0) throw new InvalidOperationException("Input between tick boundaries");
            if (cleared != null) return;
            int tick = wall / TickQ + 1;
            if (input.Horizontal != 0) actor = actor with { Facing = input.Horizontal };
            if (input.BasicAttack) bufferUntil = wall + 140 * 3;
            if (free != null && wall >= hurtUntil && bufferUntil > wall && basicTick == null)
                basicTick = tick;
            Advance(TickQ);
            if (free == null || wall < hurtUntil || basicTick != null ||
                (input.Horizontal == 0 && input.Depth == 0)) return;
            firstWalk ??= tick;
            float dt = BattleSimulation.TickMs * (input.Horizontal != 0 && input.Depth != 0 ? .707107f : 1);
            actor = new Pose(
                Math.Clamp(actor.X + input.Horizontal * dt * .29f, BattleSimulation.Left, BattleSimulation.Right),
                Math.Clamp(actor.Y + input.Depth * dt * .17f, BattleSimulation.Back, BattleSimulation.Front),
                actor.Facing);
        }

        // Phase order is explicit: Advance through q first, then receive the enemy hit.
        public void Hurt()
        {
            if (cleared != null || wall < hurtUntil) return;
            hurtUntil = wall + 360 * 3;
            if (free != null) free = null;
            actor = actor with { X = Math.Max(BattleSimulation.Left, actor.X - 34) };
            if (release != null) return;
            clock.CancelCurrent();
            frozenUntil = wall;
        }

        public void Clear(string reason)
        {
            if (reason != "defeat" && reason != "leave" && reason != "retry")
                throw new ArgumentException(nameof(reason));
            if (cleared != null) return;
            clock.CancelCurrent();
            frozenUntil = wall;
            cleared = reason;
            open = null;
        }

        public View Capture() => new(source, simulate, wall, clock.SegmentId, transfers, origin, actor,
            release, free, waveEnd, firstWalk, basicTick, Math.Max(0, hurtUntil - wall),
            Math.Max(0, frozenUntil - wall), clock.IsCasting ?
                Enumerable.Range(pulses.Count, wave.Length - pulses.Count).ToArray() : Array.Empty<int>(),
            pulses.ToArray(), hits.ToArray(), targets.Values.ToArray(), mp, clock.CooldownMs, cleared);

        // Host owns the cast descriptor and accepted input log. A checkpoint is evidence, not authority.
        // Recreate the (private) SkillTimeline cursor and applied tickets without publishing hits again.
        public static EchoBench Reconnect(View checkpoint, Func<EchoBench> fromHostLog, int latestWallQ)
        {
            if (checkpoint == null || checkpoint.Cleared != null || checkpoint.WallQ != latestWallQ)
                throw new InvalidOperationException("Closed, missing or stale checkpoint");
            var rebuilt = fromHostLog();
            var expected = rebuilt.Capture();
            if (expected != (checkpoint with { Pulses = expected.Pulses, Hits = expected.Hits,
                    Targets = expected.Targets, Remaining = expected.Remaining }) ||
                checkpoint.Pulses == null || !expected.Pulses.SequenceEqual(checkpoint.Pulses) ||
                checkpoint.Hits == null || !expected.Hits.SequenceEqual(checkpoint.Hits) ||
                checkpoint.Targets == null || !expected.Targets.SequenceEqual(checkpoint.Targets) ||
                checkpoint.Remaining == null || !expected.Remaining.SequenceEqual(checkpoint.Remaining))
                throw new InvalidOperationException("Checkpoint differs from authoritative replay");
            return rebuilt;
        }
    }
}
