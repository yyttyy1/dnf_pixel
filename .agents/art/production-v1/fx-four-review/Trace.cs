using System;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Combat;

// The combat clock and its events are the project's. Only the collision result is supplied.
public static class FxTrace
{
    public static string Run(CombatConfig config)
    {
        var rows = new List<object>();
        const float step = 1000f / 120f;
        foreach (var suffix in new[] { "whirlwind", "parry", "skyfall", "edge_storm" })
        {
            var id = "swordsman_" + suffix;
            int count = config.Skill(id).segments.SelectMany(s => s.events).Count(e => e.active && e.type == "hitbox");
            for (int mask = 0; mask < (1 << count); ++mask)
            {
                var clock = new SkillTimeline(config, id);
                if (!clock.TryStart()) throw new Exception("Cannot start " + id);
                int tick = 0;
                double stopped = 0;
                var events = new List<object>();
                while (clock.IsCasting)
                {
                    if (++tick > 240) throw new Exception("Timeout " + id);
                    stopped += step - clock.Advance(step, hit => {
                        bool landed = (mask & (1 << events.Count)) != 0;
                        events.Add(new { tick, landed, segment = clock.SegmentId, withinMs = clock.ElapsedMs,
                            hit.damage, hit.hitstopMs, hit.offset, hit.size });
                        return landed;
                    });
                }
                rows.Add(new { id, mask, events, endTick = tick, stoppedMs = Math.Round(stopped, 4) });
            }
        }
        return JsonSerializer.Serialize(rows);
    }
}
