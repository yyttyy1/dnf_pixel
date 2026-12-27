using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.SideHunts;

// Input only: no write access to simulation, marks, buffs or damage.
static class Replay
{
    static readonly HashSet<int> poses = new HashSet<int>();
    static readonly List<string> trace = new List<string>();
    static int checks;

    static void Check(bool ok, string name)
    {
        if (!ok) throw new Exception(name);
        checks++;
    }

    static void Step(HuntBattle b, CombatCommand c = default)
    {
        b.Step(c);
        if (b.State == HuntState.Fighting) poses.Add(b.Frame.Pose);
    }

    static void To(HuntBattle b, int tick, CombatCommand c = default)
    {
        while (b.Frame.Tick < tick && b.State == HuntState.Fighting) Step(b, c);
        Check(b.Frame.Tick == tick, "expected live tick " + tick);
    }

    static HuntMark Mark(HuntBattle b, string kind) => b.Frame.Marks.Single(m => m.Kind == kind);

    static void Shot(HuntBattle b)
    {
        var f = b.Frame;
        trace.Add(string.Join("\t", f.Tick, f.X, f.Y, f.Hp, f.EnemyX, f.EnemyY, f.EnemyHp, f.Facing, f.Pose, f.DamageScale,
            f.Cue, string.Join(";", f.Marks.Select(m => string.Join(",", m.Kind, m.X, m.Y, m.HalfWidth, m.HalfDepth)))));
    }

    static void CopyPrevious(bool summon)
    {
        var b = new HuntBattle(new Elite4(), summon);
        var f = b.Frame;
        To(b, 72); Shot(b);
        var first = Mark(b, "target");
        To(b, 144);
        Check(f.Marks.Count == 1 && Mark(b, "target").X == first.X, "no early slit");
        To(b, 145); Shot(b);
        var gap = Mark(b, "safe");
        Check(f.Marks.Count(m => m.Kind == "danger") == 2 && gap.X > first.X, "split warning");
        To(b, 183, new CombatCommand(1));
        To(b, 216); Shot(b);
        Check(f.Hp == f.MaxHp && f.DamageScale == 1 && Mark(b, "safe").X == gap.X, "72 ticks locked");
        To(b, 217); Shot(b);
        Check(f.Hp == f.MaxHp && f.DamageScale == 2, "slit counters on impact");
        To(b, 295); Shot(b);
        To(b, 396);
        Check(f.DamageScale == 2, "last boosted command available");
        To(b, 397);
        Check(f.DamageScale == 1, "boost expired");
        To(b, 504, new CombatCommand(1, 1)); Shot(b);
        var second = Mark(b, "target");
        Check(first.X != second.X && first.Y != second.Y, "new footprint recorded");
        To(b, 505); Shot(b);
        Check(Mark(b, "target").X == first.X && Mark(b, "target").Y == first.Y, "old footprint recalled");
        To(b, 577); Shot(b);
        Check(Mark(b, "safe").X == gap.X && Mark(b, "safe").Y == gap.Y, "repeat gap on old footprint");
        To(b, 649); Shot(b);
        Check(f.Hp == f.MaxHp && f.DamageScale == 1, "escaping is not a counter");
        To(b, 937);
        Check(Mark(b, "target").X == second.X && Mark(b, "target").Y == second.Y, "exactly one footprint behind");
        To(b, 1081);
        Check(f.Hp < f.MaxHp, "staying on copied print takes damage");
        float hp = f.Hp;
        To(b, 1296);
        Check(f.Hp == hp && f.Marks.Count == 0, "strike only once");
        Console.WriteLine($"copy first={first.X},{first.Y} second={second.X},{second.Y} hp={hp} fallback=no-boost");
    }

    static void ExitPaths(bool summon)
    {
        var b = new HuntBattle(new Elite4(), summon);
        To(b, 145);
        Check(b.Retreat() && b.State == HuntState.Retreated && b.Frame.Marks.Count == 0, "retreat in preview");
        Step(b, new CombatCommand(1));
        Check(b.Frame.Tick == 145 && !b.Retry(), "retreat terminal");
        b = new HuntBattle(new Elite4(), summon);
        for (int i = 0; i < 4000 && b.State == HuntState.Fighting; i++) Step(b);
        Check(b.State == HuntState.Lost && b.Frame.EnemyHp == new Elite4().MaxHp, "idle defeat");
        Console.WriteLine("idle lost tick=" + b.Frame.Tick);
        Check(b.Retry() && b.Frame.Hp == b.Frame.MaxHp && b.Frame.Tick == 0 && b.Frame.DamageScale == 1, "clean retry");
        To(b, 72, new CombatCommand(1));
        float fresh = b.Frame.X;
        To(b, 73);
        Check(Mark(b, "target").X == fresh && fresh > 400, "retry cleared copied footprint");
        for (int i = 0; i < 4000 && b.State == HuntState.Fighting; i++) Step(b);
        Check(b.State == HuntState.Lost && b.Retreat(), "leave after loss");
    }

    static void Borders(bool summon)
    {
        // With normal movement, reach each corner during recovery. The following
        // cast repeats the opening mark; the third must hit the corner, facing in.
        foreach (int side in new[] { -1, 1 })
        {
            var b = new HuntBattle(new Elite4(), summon);
            var f = b.Frame;
            To(b, 72);
            To(b, 132, new CombatCommand(depth: side));
            To(b, 504, new CombatCommand(side));
            Check(f.Y == (side > 0 ? 582 : 424) && f.X == (side > 0 ? 1126 : 68), "foot at edge");
            To(b, 1009);
            var slit = Mark(b, "safe");
            Check(Math.Sign(slit.X - f.X) == -side && f.Marks.All(m =>
                m.X - m.HalfWidth >= 68 && m.X + m.HalfWidth <= 1126 &&
                m.Y - m.HalfDepth >= 424 && m.Y + m.HalfDepth <= 582), "visible slit into arena");
            To(b, 1047, new CombatCommand(-side));
            To(b, 1081);
            Check(f.Hp == f.MaxHp && f.DamageScale == 2, "both corners reachable");
        }

        // Adjacent walk samples just outside and just inside both boundaries.
        foreach (int steps in new[] { 19, 20, 57, 58 })
        {
            var b = new HuntBattle(new Elite4(), summon);
            To(b, 145);
            To(b, 145 + steps, new CombatCommand(1));
            To(b, 217);
            bool safe = steps == 20 || steps == 57;
            Check((b.Frame.Hp == b.Frame.MaxHp) == safe && (b.Frame.DamageScale > 1) == safe, "gap boundaries");
        }

        var guard = new HuntBattle(new Elite4(), summon);
        To(guard, 211);
        Step(guard, new CombatCommand(guard: !summon, ward: summon));
        To(guard, 217);
        Check(guard.Frame.Hp == guard.Frame.MaxHp && guard.Frame.DamageScale == 1,
            "front guard or ward protects but does not stop the clock");
    }

    static void Main()
    {
        foreach (bool summon in new[] { false, true })
        {
            Console.WriteLine(summon ? "summoner" : "sword");
            trace.Clear();
            CopyPrevious(summon);
            File.WriteAllLines(summon ? "summon.tsv" : "sword.tsv", trace);
            ExitPaths(summon);
            Borders(summon);
            Win(summon);
        }
        Check(poses.SetEquals(Enumerable.Range(0, 48)), "all and only atlas poses reached");
        Console.WriteLine($"PASS {checks} checks, {poses.Count} poses");
    }

    static void Win(bool summon)
    {
        var b = new HuntBattle(new Elite4(), summon);
        var f = b.Frame;
        int counters = 0, skillHits = 0, boosted = 0;
        var log = new List<string>();
        for (int i = 0; i < 5000 && b.State == HuntState.Fighting; i++)
        {
            int t = i % 432 + 1;
            int dir = 0;
            bool basic = false, skill = false;
            if (t is > 145 and <= 217)
            {
                float dx = Mark(b, "safe").X - f.X;
                if (Math.Abs(dx) > 2) dir = Math.Sign(dx);
            }
            else if (t is > 217 and <= 395)
            {
                if (Math.Abs(f.EnemyX - f.X) > 84 || b.Battle.Facing != Math.Sign(f.EnemyX - f.X))
                    dir = Math.Sign(f.EnemyX - f.X);
                else if (t == 260 && f.Mp >= 32) skill = true;
                else if (t % (summon ? 42 : 68) == 0) basic = true;
            }
            float scale = f.DamageScale;
            Step(b, new CombatCommand(dir, basicAttack: basic, @break: skill));
            if (f.HitDamage > 0 && (f.HitSource & (summon ? HuntHit.Owl : HuntHit.Break)) != 0) skillHits++;
            if (t == 217 && f.DamageScale > 1) counters++;
            if (scale > 1 && f.HitDamage > 0) boosted++;
            log.Add($"{dir},{(basic ? 1 : 0)},{(skill ? 1 : 0)}");
        }
        Console.WriteLine($"{b.State} tick={f.Tick} hp={f.Hp} enemy={f.EnemyHp} counters={counters} skillHits={skillHits} boosted={boosted}");
        Check(b.State == HuntState.Won && f.Hp == f.MaxHp && counters >= 2 && skillHits > 0 && boosted > 0, "counter and manual win");
        Check(!b.Retry() && !b.Retreat() && f.Marks.Count == 0, "victory terminal");
        File.WriteAllLines(summon ? "summon-input.csv" : "sword-input.csv", log);
    }
}
