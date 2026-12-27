using System;
using System.IO;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.SideHunts;

static class LampChecks
{
    static void Require(bool ok, string why)
    {
        if (!ok) throw new InvalidOperationException(why);
    }

    // No direct placement, HP adjustment, event injection or unlocked skills.
    static HuntBattle Start(bool summoner) => new HuntBattle(new Elite1(), summoner);

    static void Bait(bool summoner, bool returnToOldPoint)
    {
        var run = Start(summoner);
        var f = run.Frame;
        float first = f.X, locked = 0;
        for (int t = 1; t <= 194; ++t)
        {
            int dx = t >= 58 && t < 100 ? 1 : returnToOldPoint && t >= 127 && t < 169 ? -1 : 0;
            run.Step(new CombatCommand(dx));
            if (t == 121) locked = f.X;
            if (t >= 49 && t <= 193)
            {
                Require(f.Marks.Count == 1, "missing/double mark");
                var m = f.Marks[0];
                Require(m.Kind == (t < 121 ? "target" : "danger") && m.X == (t < 121 ? first : locked)
                    && m.Y == 500 && m.HalfWidth == 62 && m.HalfDepth == 25, "moving mark at " + t);
            }
            else Require(f.Marks.Count == 0, "ghost mark");
            if (t < 193) Require(f.Hp == f.MaxHp, "early strike");
        }
        Require(locked - first > 62 && (returnToOldPoint ? f.Hp == f.MaxHp && Math.Abs(f.X - first) < 1 :
            f.Hp == f.MaxHp - 32 && f.DamageScale == 1), "old point or early dodge");
    }

    static void Edge(bool summoner, int steps)
    {
        var run = Start(summoner);
        var f = run.Frame;
        for (int t = 1; t <= 409; ++t)
        {
            run.Step(new CombatCommand(depth: t > 121 && t <= 121 + steps ? 1 : 0));
            if (t < 193) continue;
            bool miss = steps == 18; // 25.5 px; 17 steps = 24.08 px
            Require(f.Hp == f.MaxHp - (miss ? 0 : 32), "one strike, boundary");
            Require(f.DamageScale == (miss && t <= 360 ? 1.5f : 1f), "scale boundary");
        }
    }

    static void Guard(bool summoner)
    {
        var run = Start(summoner);
        for (int t = 1; t <= 193; ++t)
            run.Step(new CombatCommand(guard: !summoner && t == 185, ward: summoner && t == 185));
        var f = run.Frame;
        Require(f.Hp == f.MaxHp && f.Guard && f.DamageScale == 1.5f, "guard or ward");
    }

    static float Counter(bool summoner, int press)
    {
        var run = Start(summoner);
        for (int t = 1; t <= 430; ++t)
        {
            int dy = t >= 141 && t < 172 ? 1 : t >= 201 && t < 232 ? -1 : 0;
            run.Step(new CombatCommand(t <= 42 ? 1 : 0, dy, basicAttack: t == press));
            if (run.Frame.HitDamage > 0) return run.Frame.HitDamage;
        }
        throw new InvalidOperationException("counter missed");
    }

    static void Leave(bool summoner)
    {
        var run = Start(summoner);
        for (int t = 1; t <= 145; ++t) run.Step(default);
        Require(run.Frame.Marks.Count == 1 && run.Retreat(), "retreat during lock");
        for (int i = 0; i < 240; ++i) run.Step(new CombatCommand(basicAttack: true));
        Require(run.State == HuntState.Retreated && run.Frame.Marks.Count == 0 && run.Frame.Tick == 145 &&
            run.Frame.Hp == run.Frame.MaxHp && !run.Retry(), "retreat is final");
    }

    static void Play(bool summoner)
    {
        var run = Start(summoner);
        for (int i = 0; i < 1600 && run.State == HuntState.Fighting; ++i) run.Step(default);
        int loss = run.Frame.Tick;
        Require(run.State == HuntState.Lost && run.Frame.Hp == 0 && run.Frame.Marks.Count == 0, "idle loss");
        Require(run.Retry() && !run.Retry(), "single retry");
        var f = run.Frame;
        Require(f.Tick == 0 && f.Hp == f.MaxHp && f.Mp == f.MaxMp && f.X == 280 && f.Y == 500 &&
            f.EnemyHp == 380 && f.DamageScale == 1 && f.Marks.Count == 0 && f.Pose == 0, "full retry");
        var film = new List<object>();
        int hits = 0, cast = 0;
        for (int i = 0; i < 6500 && run.State == HuntState.Fighting; ++i)
        {
            int t = i % 408 + 1;
            int dx = i < 408 && t >= 58 && t < 100 ? 1 : 0;
            int dy = t >= 141 && t < 172 ? 1 : t >= 201 && t < 232 ? -1 : 0;
            bool press = t == 236 || (summoner ? t == 280 || t == 324 : t == 311);
            run.Step(new CombatCommand(dx, dy, basicAttack: press));
            if (t == 193) ++cast;
            Require(f.Hp == f.MaxHp, "failed to evade at " + f.Tick);
            if (f.HitDamage > 0) ++hits;
            if (i < 408) film.Add(new { t, f.Pose, f.X, f.Y, f.EnemyX, f.EnemyY, f.Cue, f.HitDamage, Marks = f.Marks.ToArray(),
                run.Battle.ElapsedMs, run.Battle.Walking, run.Battle.SegmentId, run.Battle.ActionProgress });
        }
        Require(hits > 0 && cast >= 2 && run.State == HuntState.Won && f.EnemyHp == 0, "manual win");
        Require(!run.Retry() && !run.Retreat(), "no re-settling win");
        string job = summoner ? "summoner" : "sword";
        File.WriteAllText(job + ".json", JsonSerializer.Serialize(film, new JsonSerializerOptions { IncludeFields = true }));
        Console.WriteLine($"{job}: idle loss {loss}, retry win {f.Tick}, HP {f.Hp}, hits {hits}, dodges {cast}");
    }

    static void Main()
    {
        foreach (bool summoner in new[] { false, true })
        {
            Bait(summoner, false); Bait(summoner, true);
            Edge(summoner, 17); Edge(summoner, 18);
            float before = Counter(summoner, 236), after = Counter(summoner, 370);
            Require(Math.Abs(before - after * 1.5f) < .001f, "actual damage boost");
            Console.WriteLine($"early/late: {before}/{after}");
            Guard(summoner); Leave(summoner); Play(summoner);
        }
    }
}
