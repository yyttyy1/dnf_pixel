using System;
using DnfPixel.Combat;

namespace M4
{
    // Only exercise the production timeline. The caller supplies hit/miss, not a combat simulation.
    public static class TimelineChecks
    {
        public static void Check(CombatConfig config, string id, float cooldown, float[] hitTimes,
                                 float endTime, bool landed)
        {
            var timeline = new SkillTimeline(config, id);
            const float tick = CombatFrameClock.TickMs;
            void Expect(bool ok, string detail)
            {
                if (!ok) throw new Exception($"{id}, landed={landed}: {detail}");
            }
            bool InTick(int step, float expected) =>
                (step - 1) * tick < expected + .001f && step * tick >= expected - .001f;

            Expect(timeline.TryStart(), "start");
            Expect(Math.Abs(timeline.CooldownMs - cooldown) < .01f, "base cooldown");
            Expect(!timeline.TryStart(), "recast during cooldown");
            int steps = 0, count = 0;
            double active = 0;
            while (timeline.IsCasting)
            {
                steps++;
                Expect(steps * tick < endTime + 2 * tick, "stuck action");
                active += timeline.Advance(tick, hit => {
                    Expect(count < hitTimes.Length && InTick(steps, hitTimes[count]), $"event {count+1}, tick {steps}");
                    count++;
                    return landed;
                });
            }
            Expect(count == hitTimes.Length && InTick(steps, endTime), $"event count or end tick {steps}");
            Expect(Math.Abs(timeline.CooldownMs - Math.Max(0, cooldown - active)) < .01, "active-time cooldown");
            timeline.Reset();
            Expect(timeline.TryStart(.75f) && Math.Abs(timeline.CooldownMs - cooldown * .75f) < .01f,
                   "scaled cooldown");
            timeline.Reset();
            Expect(!timeline.IsCasting && !timeline.IsFrozen && timeline.CooldownMs == 0, "reset");
        }
    }
}
