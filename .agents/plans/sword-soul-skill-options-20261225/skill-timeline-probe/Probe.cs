using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;

// Extend batch-flow-mid/replay.ps1 and the v2 shape probe. Use the game types directly.
public static class Probe
{
    static void Check(bool ok, string why)
    {
        if (!ok) throw new InvalidOperationException(why);
    }

    static SkillTimeline Started(CombatConfig config)
    {
        var cast = new SkillTimeline(config, config.skills.Single().id);
        Check(cast.TryStart(), "initial start");
        return cast;
    }

    static object Replay(CombatConfig config, bool contact, float step, out int end)
    {
        var skill = config.skills.Single();
        var cast = Started(config);
        var hits = new List<object>();
        var segments = new List<string>();
        var durations = new List<float>();
        double wall = 0, paused = 0;
        while (cast.IsCasting)
        {
            Check(wall < 60000, "cast did not finish");
            if (segments.LastOrDefault() != cast.SegmentId)
            {
                segments.Add(cast.SegmentId);
                durations.Add(cast.DurationMs);
                Check(cast.FrameName == skill.segments[segments.Count - 1].anim, "wrong animation key");
            }
            Check(cast.MoveAllowed == skill.moveAllowed, "move gate");
            wall += step;
            paused += step - cast.Advance(step, hit => {
                var seg = skill.segments.Single(s => s.id == cast.SegmentId);
                hits.Add(new { seg.id, index = Array.IndexOf(seg.events, hit) + 1,
                    local = cast.ElapsedMs, hit.hitstopMs, wall });
                return contact;
            });
        }
        Check(!cast.IsFrozen && cast.SegmentId == null && cast.FrameName == null,
              "ended timeline retains state");
        end = (int)wall;
        return new { wall, paused, hits, segments, durations };
    }

    // For a zero window, at the exact end this is a fresh cast, not a cancel.
    static void Windows(CombatConfig config, bool contact, int wallEnd, int window)
    {
        var cast = Started(config);
        cast.Advance(wallEnd - window - 1, h => contact);
        string segment = cast.SegmentId;
        float elapsed = cast.ElapsedMs;
        Check(cast.IsCasting && !cast.TryStart() && cast.SegmentId == segment &&
            cast.ElapsedMs == elapsed, "early restart changed state");
        cast.Advance(1, h => contact);
        Check(cast.IsCasting == (window > 0), "cancel vs. idle boundary");
        Check(cast.TryStart() && cast.SegmentId == config.skills[0].segments[0].id &&
            cast.ElapsedMs == 0, "restart at boundary");
        cast.Advance(wallEnd - 1, h => contact);
        Check(cast.IsCasting && cast.TryStart() == (window > 0), "end minus 1ms");
    }

    // Existing combat action: real MP guard and deduction, no candidate registration.
    public static object Control(CombatConfig formal)
    {
        var reference = formal.Skill("swordsman_break");
        var fail = new BattleSimulation(formal, false, new CombatBuild {maxMp = reference.mp - 1});
        var pass = new BattleSimulation(formal, false, new CombatBuild {maxMp = reference.mp});
        var command = new CombatCommand(@break: true);
        fail.Tick(command);
        pass.Tick(command);
        Check(fail.Action == CombatAction.None && fail.Mp == fail.MaxMp && fail.BreakCooldownMs == 0,
              "baseline insufficient MP");
        Check(pass.Action == CombatAction.Break && pass.Mp == 0 && pass.BreakCooldownMs > 0,
              "baseline exact MP");
        return new { reference.id, reference.mp, reference.cooldown, rejectedAt = fail.MaxMp,
                     acceptedAt = pass.MaxMp, tickMs = CombatFrameClock.TickMs };
    }

    // Fixture only. Borrow a known positive MP/CD pair on a separate object; never
    // assign it to the actual candidate or treat this adapter as BattleSimulation.
    static object Gates(CombatConfig config, CombatConfig formal)
    {
        var refSkill = formal.Skill("swordsman_break");
        var test = new SkillDefinition { id = "probe", segments = config.skills[0].segments,
            cooldown = refSkill.cooldown, mp = refSkill.mp };
        var cast = new SkillTimeline(new CombatConfig { animations = config.animations,
            skills = new[] { test } }, test.id);
        float pool = test.mp - 1;
        bool Attempt()
        {
            if (pool < test.mp || !cast.TryStart()) return false;
            pool -= test.mp;
            return true;
        }
        Check(!Attempt() && !cast.IsCasting && cast.CooldownMs == 0 && pool == test.mp - 1,
              "fixture low MP");
        pool = 2 * test.mp;
        Check(Attempt() && pool == test.mp, "fixture charge");
        float cooldown = test.cooldown * 1000;
        float active = cast.Advance(1, h => true);
        cast.CancelCurrent();
        Check(!cast.IsCasting && !cast.IsFrozen && !Attempt() && pool == test.mp &&
            cast.CooldownMs == cooldown - active, "cancel / cooldown lock");
        cast.Advance(cast.CooldownMs - 1, h => throw new Exception("orphan hit"));
        Check(!Attempt() && pool == test.mp && cast.CooldownMs == 1, "cooldown minus 1ms");
        cast.Advance(1, null);
        Check(Attempt() && pool == 0, "expiry retry");
        var elapsed = cast.Advance(cooldown - 1, h => true);
        Check(!cast.IsCasting && cast.CooldownMs == cooldown - elapsed, "hitstop charged to CD");
        var remaining = cast.CooldownMs;
        cast.Reset();
        Check(!cast.IsCasting && !cast.IsFrozen && cast.CooldownMs == 0 && cast.TryStart(), "reset");
        return new { cooldownAfterHitMs = remaining, pool };
    }

    public static object Run(CombatConfig config, CombatConfig formal)
    {
        var skill = config.skills.Single();
        try
        {
            const float tick = CombatFrameClock.TickMs;
            int window = (int)Math.Round(skill.segments.Last().cancelWindow * 1000);
            var traces = new List<object>();
            foreach (bool contact in new[] {false, true})
            {
                var fine = Replay(config, contact, 1, out var end);
                Windows(config, contact, end, window);
                traces.Add(new { contact, fine, ticks = Replay(config, contact, tick, out _),
                    burst = Replay(config, contact, end, out _) });
            }
            return new { skill.id, traces, tick, window, fixture = Gates(config, formal) };
        }
        catch (Exception e) { throw new Exception(skill.id + ": " + e.Message, e); }
    }
}
