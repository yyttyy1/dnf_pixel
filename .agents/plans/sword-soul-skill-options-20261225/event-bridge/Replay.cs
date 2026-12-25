using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;

namespace CandidateReplay
{
    public static class Replay
    {
        static void Require(bool ok, string msg)
        {
            if (!ok) throw new InvalidOperationException(msg);
        }

        static object Trace(CombatConfig cfg, bool contact, float step)
        {
            var skill = cfg.skills.Single();
            var control = new SkillTimeline(cfg, skill.id);
            var bridge = new EventBridge(cfg, skill.id);
            var seen = new HashSet<(long, int, int)>();
            var deliveries = new List<object>();
            var hits = new Queue<SkillEvent>();
            double wall = 0, paused = 0;
            int iterations = 0;
            string tag = skill.id + " " + step + " " + contact;

            void Record(EventBridge.Delivery d, bool hit)
            {
                var seg = skill.segments[d.SegmentIndex - 1];
                Require(seg.id == bridge.SegmentId && seg.events[d.Index - 1] == d.Source &&
                        (d.Source.type == "hitbox") == hit, tag + " wrong source/route");
                Require(d.Cast == bridge.Cast && seen.Add((d.Cast,d.SegmentIndex,d.Index)), tag + " repeated");
                if (hit) Require(hits.Dequeue() == d.Source, tag + " native hit drift");
                deliveries.Add(new { cast = d.Cast, segmentIndex = d.SegmentIndex, index = d.Index,
                    d.Source.type, d.Source.@ref, activeMs = d.ActiveMs, wallMs = d.WallMs,
                    observedMs = wall, localMs = bridge.ElapsedMs });
            }
            void Advance(float delta)
            {
                Require(++iterations <= 60000, tag + " timeout");
                wall += delta;
                float reference = control.Advance(delta, h => { hits.Enqueue(h); return contact; });
                float actual = bridge.Advance(delta, d => { Record(d,true); return contact; }, d => Record(d,false));
                paused += delta - actual;
                Require(hits.Count == 0 && reference == actual && control.IsCasting == bridge.IsCasting &&
                        control.IsFrozen == bridge.IsFrozen && control.SegmentId == bridge.SegmentId &&
                        control.ElapsedMs == bridge.ElapsedMs && control.FrameName == bridge.FrameName &&
                        control.MoveAllowed == bridge.MoveAllowed && control.CooldownMs == bridge.CooldownMs,
                        tag + " differs from original at " + wall);
            }
            void Start(long expected)
            {
                Require(control.TryStart() && bridge.TryStart() && bridge.Cast == expected, tag + " start");
                wall = 0;
            }
            Start(1);
            while (control.IsCasting) Advance(step);
            var full = deliveries.ToArray();
            var end = wall;
            var freeze = paused;
            var checks = iterations;
            if (step != 1) return new { contact, step, full, end, freeze, checks };

            // Exercise zero-length calls, ignored restart, cancellation (in hitstop if possible),
            // same-instance replay, a successful window/idle restart and reset in mid-cast.
            deliveries.Clear();
            Start(2);
            Advance(0); Advance(0);
            Require(!control.TryStart() && !bridge.TryStart() && bridge.Cast == 2, tag + " early retry");
            while (!bridge.IsFrozen && wall < end / 2) Advance(1);
            bool inFreeze = bridge.IsFrozen;
            var cutoff = wall;
            control.CancelCurrent(); bridge.CancelCurrent();
            Advance(0); Advance((float)end + 1);
            Start(3);
            int window = (int)Math.Round(skill.segments.Last().cancelWindow * 1000);
            Advance((float)end - window - 1);
            Require(!control.TryStart() && !bridge.TryStart() && bridge.Cast == 3, tag + " before window");
            Advance(1);
            Require(bridge.IsCasting == (window > 0), tag + " window boundary");
            Start(4);
            Advance(0); Advance(0);
            control.Reset(); bridge.Reset();
            Advance((float)end + 1);
            Start(5);
            Advance((float)end); Advance(0); Advance(1);
            Require(!bridge.IsCasting, tag + " retry did not finish");
            return new { contact, step, full, end, freeze, checks, cutoff, inFreeze, window, lifecycle = deliveries };
        }

        public static object Run(CombatConfig cfg)
        {
            var samples = new List<object>();
            foreach (bool contact in new[] { false, true })
                foreach (float step in new[] { 1f, CombatFrameClock.TickMs, 60000f })
                    samples.Add(Trace(cfg,contact,step));
            return new { cfg.skills[0].id, samples };
        }
    }
}
