using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace CandidateReplay
{
    // One instance per actor and skill. Callbacks are synchronous, read-only observers.
    public sealed class EventBridge
    {
        public readonly struct Delivery
        {
            public readonly string SkillId;
            public readonly long Cast;
            public readonly int SegmentIndex, Index;
            public readonly SkillEvent Source;
            public readonly double ActiveMs, WallMs;

            internal Delivery(string id, long cast, int segment, int index, SkillEvent source,
                              double activeMs, double previousStops)
            {
                SkillId = id;
                Cast = cast;
                SegmentIndex = segment;
                Index = index;
                Source = source;
                ActiveMs = activeMs;
                WallMs = activeMs + previousStops;
            }
        }

        private readonly string skillId;
        private readonly SkillTimeline timeline;
        private readonly Dictionary<SkillEvent, (int segment, int index, SkillEvent source)> entries =
            new Dictionary<SkillEvent, (int, int, SkillEvent)>();
        private readonly double[] starts;
        private int groupSegment;
        private float groupAt;
        private double previousStops, groupStop;
        private bool advancing;
        public long Cast { get; private set; }
        public bool IsCasting => timeline.IsCasting;
        public bool IsFrozen => timeline.IsFrozen;
        public string SegmentId => timeline.SegmentId;
        public float ElapsedMs => timeline.ElapsedMs;
        public float CooldownMs => timeline.CooldownMs;
        public string FrameName => timeline.FrameName;
        public bool MoveAllowed => timeline.MoveAllowed;

        public EventBridge(CombatConfig source, string id)
        {
            skillId = id;
            var skill = source.Skill(id);
            starts = new double[skill.segments.Length];
            var segments = new SkillSegment[starts.Length];
            double start = 0;
            for (int i = 0; i < segments.Length; ++i)
            {
                var s = skill.segments[i];
                var a = source.Animation(s.anim);
                starts[i] = start;
                start += a.frameMs * a.frames.Length * s.durationScale;
                var markers = new List<SkillEvent>();
                var events = s.events ?? Array.Empty<SkillEvent>();
                for (int j = 0; j < events.Length; ++j)
                {
                    var e = events[j];
                    if (!e.active) continue;
                    bool hit = e.type == "hitbox";
                    if (!(e.at >= 0 && e.at <= 1) ||
                        (hit && (!(e.hitstopMs >= 0) || float.IsInfinity(e.hitstopMs))) ||
                        (!hit && (string.IsNullOrWhiteSpace(e.@ref) ||
                          (e.type != "sfx" && e.type != "vfx" && e.type != "lunge" && e.type != "projectile"))))
                        throw new ArgumentException($"Invalid event: {id}/{i+1}/{j+1}");

                    // SkillTimeline exposes just one boundary callback. These private tokens carry
                    // no collision data. Only original hitbox events can reach the hit resolver.
                    var token = new SkillEvent { type = "hitbox", active = true, at = e.at,
                                                 hitstopMs = hit ? e.hitstopMs : 0 };
                    entries.Add(token, (i + 1, j + 1, e));
                    markers.Add(token);
                }
                segments[i] = new SkillSegment { id = s.id, anim = s.anim, chain = s.chain,
                    carrier = s.carrier, durationScale = s.durationScale, cancelWindow = s.cancelWindow,
                    events = markers.ToArray() };
            }
            var projected = new SkillDefinition { id = id, moveAllowed = skill.moveAllowed,
                cooldown = skill.cooldown, segments = segments };
            timeline = new SkillTimeline(new CombatConfig { animations = source.animations,
                skills = new[] { projected } }, id);
        }

        private void Guard()
        {
            if (advancing) throw new InvalidOperationException("Reentrant advance or transition");
        }

        public bool TryStart(float cooldownScale = 1f)
        {
            Guard();
            if (!timeline.TryStart(cooldownScale)) return false;
            ++Cast;
            groupSegment = 0;
            previousStops = groupStop = 0;
            return true;
        }

        public void CancelCurrent() { Guard(); timeline.CancelCurrent(); }
        public void Reset() { Guard(); timeline.Reset(); }

        // Order and freeze are driven only by the unmodified SkillTimeline.Advance. Group
        // bookkeeping labels callback times even when one step crosses multiple freezes.
        public float Advance(float deltaMs, Func<Delivery, bool> resolveHit, Action<Delivery> dispatch)
        {
            Guard();
            if (dispatch == null) throw new ArgumentNullException(nameof(dispatch));
            advancing = true;
            try
            {
                return timeline.Advance(deltaMs, token => {
                    var e = entries[token];
                    if (e.segment != groupSegment || token.at != groupAt)
                    {
                        previousStops += groupStop;
                        groupStop = 0;
                        groupSegment = e.segment;
                        groupAt = token.at;
                    }
                    var delivery = new Delivery(skillId, Cast, e.segment, e.index, e.source,
                        starts[e.segment - 1] + timeline.ElapsedMs, previousStops);
                    if (e.source.type != "hitbox")
                    {
                        dispatch(delivery);
                        return false;
                    }
                    bool contact = resolveHit != null && resolveHit(delivery);
                    if (contact) groupStop = Math.Max(groupStop, token.hitstopMs);
                    return contact;
                });
            }
            finally { advancing = false; }
        }
    }
}
