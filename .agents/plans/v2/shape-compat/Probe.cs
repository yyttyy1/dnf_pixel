using System;
using System.Collections.Generic;
using DnfPixel.Combat;

// Advance only the original, detached skill timeline. No game loop, profile or clock.
public static class ShapeProbe
{
    public static object Run(CombatConfig config, SkillDefinition skill, bool connect)
    {
        var events = new List<object>();
        var cast = new SkillTimeline(config, skill.id);
        if (!cast.TryStart()) throw new Exception("Cannot start " + skill.id);
        float wall = 0, paused = 0;
        const float step = .125f;
        while (cast.IsCasting)
        {
            if (wall > 60000) throw new Exception("Probe timeout: " + skill.id);
            wall += step;
            paused += step - cast.Advance(step, hit => {
                var segment = Array.Find(skill.segments, s => s.id == cast.SegmentId);
                events.Add(new { segment = segment.id, index = Array.IndexOf(segment.events, hit) + 1,
                    wall, local = cast.ElapsedMs, duration = cast.DurationMs, hit.hitstopMs });
                return connect;
            });
        }
        // Also cross the entire cast in a single Advance, checking for skipped or duplicate hits.
        var burst = new SkillTimeline(config, skill.id);
        var order = new List<string>();
        burst.TryStart();
        burst.Advance(wall + 1, hit => {
            var segment = Array.Find(skill.segments, s => s.id == burst.SegmentId);
            order.Add(segment.id + ":" + (Array.IndexOf(segment.events, hit) + 1));
            return connect;
        });
        if (burst.IsCasting) throw new Exception("Advance incomplete: " + skill.id);
        return new { skill.id, connect, wall, paused, events, order };
    }
}
