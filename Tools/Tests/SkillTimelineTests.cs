using System;
using DnfPixel.Combat;

public static class SkillTimelineTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    public static void Run(CombatConfig config)
    {
        var attack = new SkillTimeline(config, "swordsman_basic_attack");
        int hits = 0;
        Func<SkillEvent, bool> land = hit => { hits++; return true; };
        Check(attack.TryStart() && !attack.MoveAllowed, "Basic attack should lock movement");
        attack.Advance(248, land);
        Check(hits == 0 && attack.SegmentId == "strike", "Strike triggered early");
        attack.Advance(1, land);
        Check(hits == 1 && attack.IsFrozen, "Expected impact at exactly 249 ms");
        Check(attack.Advance(69, land) == 0 && !attack.TryStart(), "Hitstop did not lock action");
        Check(attack.Advance(151, land) == 150 && hits == 1, "Hitstop carried into next frame incorrectly");
        Check(attack.CooldownMs == 0 && !attack.TryStart(), "Canceled before the recovery window");
        attack.Advance(1, land);
        Check(attack.TryStart(), "Cannot chain at the beginning of the recovery window");

        attack.Reset();
        Check(attack.TryStart(), "Reset left cooldown or cast active");
        float active = attack.Advance(520, hit => { hits++; return false; });
        Check(active == 520 && hits == 2 && !attack.IsCasting, "A miss should not add hitstop");
        Check(attack.TryStart() && attack.Advance(600, land) == 530 && hits == 3 && !attack.IsCasting,
            "A large step must cross all phases and only hit once");
        CheckScaledEdges();
    }

    private static void CheckScaledEdges()
    {
        var clip = new AnimationData { id = "cut", frames = new[] { "a", "b" }, frameMs = 100 };
        var scaled = new SkillSegment
        {
            anim = clip.id, durationScale = 0.5f, chain = "end",
            events = new[] {
                new SkillEvent { type = "hitbox", at = 1, active = true, damage = 4 },
                new SkillEvent { type = "hitbox", at = 0, active = true, damage = 1 },
                new SkillEvent { type = "hitbox", at = 0.1f, active = false, damage = 100 },
                new SkillEvent { type = "hitbox", at = 0.5f, active = true, damage = 2, hitstopMs = 10 },
                new SkillEvent { type = "hitbox", at = 0.5f, active = true, damage = 3, hitstopMs = 20 }
            }
        };
        var skill = new SkillDefinition { id = "edge", segments = new[] { scaled }, cooldown = 0.3f };
        var config = new CombatConfig { animations = new[] { clip }, skills = new[] { skill } };
        var timeline = new SkillTimeline(config, skill.id);
        int order = 0;
        Func<SkillEvent, bool> hit = e => { order = order * 10 + (int)e.damage; return true; };
        timeline.TryStart();
        timeline.Advance(0, hit);
        Check(order == 1 && timeline.FrameName == "a", "Skipped event at zero");
        timeline.Advance(50, hit);
        Check(order == 123 && timeline.FrameName == "b", "Wrong event order, filter or scaling");
        Check(timeline.Advance(20, hit) == 0 && !timeline.IsFrozen, "Simultaneous hitstop should use max");
        timeline.Advance(50, hit);
        Check(order == 1234 && !timeline.IsCasting && !timeline.TryStart(), "Lost final hit or cooldown");
        timeline.Advance(200, hit);
        Check(timeline.TryStart(), "Cooldown did not expire outside the cast");
    }
}
