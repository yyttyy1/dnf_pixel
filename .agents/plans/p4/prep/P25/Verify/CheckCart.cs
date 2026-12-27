using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.SideHunts;
using Phase = DnfPixel.SideHunts.Elite2.Motion;

// Offline commands only. No spawned player, modified poses, forced hits or edited stats.
internal static class CheckCart
{
    static void Check(bool ok, string detail)
    {
        if (!ok) throw new Exception(detail);
    }

    static int Go(float diff) => Math.Abs(diff) < 2 ? 0 : Math.Sign(diff);

    static CombatCommand Counter(Elite2 cart, HuntFrame f)
    {
        int dir = f.Facing;
        float y = cart.ShieldY;
        int dx = Go(cart.ShieldX - 140 * dir - f.X);
        switch (cart.Phase)
        {
            case Phase.Raise:
            case Phase.Read:
                return new CombatCommand(dx, Go(y - f.Y));
            case Phase.Lock:
            case Phase.Run:
                // The marks have stopped moving. Leave via the centre aisle.
                return new CombatCommand(dx, Go(500 - f.Y));
            case Phase.Open:
                if (Math.Abs(f.EnemyY - f.Y) > 15) return new CombatCommand(depth: Go(f.EnemyY - f.Y));
                if (Math.Abs(f.EnemyX - f.X) > 92) return new CombatCommand(horizontal: Go(f.EnemyX - f.X));
                if (cart.Age % 44 == 2) return new CombatCommand(horizontal: dir, basicAttack: true);
                if (cart.Age == 66) return new CombatCommand(horizontal: dir, @break: true);
                if (cart.Age == 104) return new CombatCommand(horizontal: dir, chase: true);
                break;
        }
        return default;
    }

    static void Trial(bool mage)
    {
        var cart = new Elite2();
        var run = new HuntBattle(cart, mage);
        HuntFrame f = run.Frame;
        string key = mage ? "summoner" : "sword";
        int hits = 0, stop = 0;
        while (run.State == HuntState.Fighting && f.Tick < 3000)
        {
            var hp = f.Hp;
            run.Step(default);
            if (hp > f.Hp) hits++;
            if (cart.Phase == Phase.BrakeOnly) stop++;
            Check(cart.Phase != Phase.Open, "missed shield created an opening");
        }
        Check(run.State == HuntState.Lost && hits == 3 && stop == 96, "idle must lose after three passes");
        Check(f.Marks.Count == 0 && !run.Frame.Cue.Any(), "stale death marks");
        int death = f.Tick;
        Check(run.Retry() && !run.Retry(), "retry from failure only");
        f = run.Frame;
        Check(f.Tick == 0 && f.Hp == f.MaxHp && f.Mp == f.MaxMp && f.EnemyHp == cart.MaxHp &&
            f.EnemyX == 860 && f.EnemyY == 500 && f.Facing == -1 && f.Marks.Count == 0,
            "dirty reset");

        var trace = new List<object>();
        var tape = new List<string> { "tick,horizontal,depth,basic,chase,break" };
        CombatCommand last = default;
        var poses = new HashSet<int>();
        int openings = 0, firstWindow = 0, attacks = 0;
        float locked = 0, dealt = 0;
        while (run.State == HuntState.Fighting && f.Tick < 6000)
        {
            CombatCommand input = Counter(cart, f);
            if (input.Horizontal != last.Horizontal || input.Depth != last.Depth || input.BasicAttack || input.Chase || input.Break)
                tape.Add($"{f.Tick+1},{input.Horizontal},{input.Depth},{(input.BasicAttack?1:0)},{(input.Chase?1:0)},{(input.Break?1:0)}");
            last = input;
            var was = cart.Phase;
            run.Step(input);
            if (input.BasicAttack || input.Break || input.Chase) attacks++;
            if (f.HitDamage > 0 && was == Phase.Open) dealt += f.HitDamage;
            if (run.State != HuntState.Fighting) break;
            poses.Add(f.Pose);
            if (cart.Phase == Phase.Lock && cart.Age == 1)
            {
                locked = f.EnemyY;
                Check(cart.Aligned && Math.Abs(locked - cart.ShieldY) <= Elite2.ShieldDepth,
                    $"{key} missed lure t={f.Tick}, cart={locked}, shield={cart.ShieldY}, feet={f.X}/{f.Y}");
            }
            if (cart.Phase == Phase.Lock || cart.Phase == Phase.Run)
                Check(locked == f.EnemyY, "post-lock tracking");
            if (cart.Phase == Phase.Open)
            {
                if (cart.Age == 1) openings++;
                if (openings == 1) firstWindow++;
                Check(f.DamageScale == 2 && Math.Abs(cart.ShieldX - f.EnemyX) == 58, "exposure off bumper");
            }
            else Check(f.DamageScale == .5f, "stale exposure");
            Check(f.Marks.All(m => m.X - m.HalfWidth >= BattleSimulation.Left &&
                m.X + m.HalfWidth <= BattleSimulation.Right), "out-of-bounds track");
            trace.Add(new { f.Tick, f.EnemyX, f.EnemyY, f.Facing, f.Pose, f.Cue, f.X, f.Y, f.Hp, f.Mp,
                f.EnemyHp, f.HitDamage, Marks = f.Marks.ToArray(), Phase = cart.Phase.ToString(), cart.Age, input });
        }
        Console.WriteLine($"{key} idle lost t={death}; retry: {run.State} t={f.Tick}, hero={f.Hp}, enemy={f.EnemyHp}, open={openings}, dealtInOpen={dealt}, attacks={attacks}");
        Check(run.State == HuntState.Won && !run.Retry() && !run.Retreat(), "counter did not win");
        Check(f.Hp == f.MaxHp && openings >= 2 && firstWindow == 240 && dealt > 0 && poses.Count == 24,
            "must bait both directions, avoid both hits and strike in window");
        File.WriteAllText(key + ".json", JsonSerializer.Serialize(trace, new JsonSerializerOptions { IncludeFields = true }));
        File.WriteAllLines(key + ".csv", tape);
        // Repeat on an independent room with a static input tape, no pose/HP queries.
        var replay = new HuntBattle(new Elite2(), mage);
        int x = 0, depth = 0;
        foreach (var row in tape.Skip(1))
        {
            var cmd = row.Split(',').Select(int.Parse).ToArray();
            while (replay.Frame.Tick + 1 < cmd[0] && replay.State == HuntState.Fighting)
                replay.Step(new CombatCommand(x, depth));
            x = cmd[1]; depth = cmd[2];
            replay.Step(new CombatCommand(x, depth, cmd[3] == 1, cmd[4] == 1, cmd[5] == 1));
        }
        while (replay.Frame.Tick < f.Tick && replay.State == HuntState.Fighting)
            replay.Step(new CombatCommand(x, depth));
        Check(replay.State == HuntState.Won && replay.Frame.Tick == f.Tick && replay.Frame.Hp == f.MaxHp,
            "fixed input replay deviated");
    }

    static void Escape(bool mage, bool jump)
    {
        var cart = new Elite2();
        var run = new HuntBattle(cart, mage);
        HuntFrame f = run.Frame;
        while (f.Tick < 310)
        {
            float xBeforeKnockback = f.X;
            run.Step(new CombatCommand(jump: jump && f.Tick == 231));
            if (f.Tick == 262) Check(f.Hp == f.MaxHp, "ram damage before bumper reaches player");
            if (f.Tick == 263) Check(f.Marks.Any(m => m.Kind == "ram" && Math.Abs(m.X - xBeforeKnockback) <= m.HalfWidth),
                "missing contact pose");
        }
        Check(f.Hp == f.MaxHp - (jump ? 0 : Elite2.RamDamage), "one ram / jump");
        Check(run.Retreat() && !run.Retry() && run.State == HuntState.Retreated, "retreat");
        run.Step(new CombatCommand(chase: true));
        Check(f.Tick == 310 && f.Marks.Count == 0 && f.Cue == "", "retreat left active cues");
    }

    static void Edges(bool mage)
    {
        // One depth input changes both decisions. The cart locks the original row
        // even if the player turns away before the first solid tell frame ends.
        foreach (int aim in new[] { 21, 22 })
        foreach (int dodge in new[] { 19, 20 })
        {
            var cart = new Elite2();
            var run = new HuntBattle(cart, mage);
            HuntFrame f = run.Frame;
            for (int t = 0; t < 300; ++t)
                run.Step(new CombatCommand(depth: t < aim ? -1 : t >= 144 && t < 144 + dodge ? 1 : 0));
            Check((cart.Phase == Phase.Open) == (aim == 22), "shield lip");
            Check((f.Hp == f.MaxHp) == (dodge == 20), "lane lip");
        }
        var ward = new HuntBattle(new Elite2(), mage);
        for (int t = 0; t < 270; ++t)
            ward.Step(new CombatCommand(guard: !mage && t == 253, ward: mage && t == 253));
        Check(ward.Frame.Hp == ward.Frame.MaxHp, "frontal guard");
        var cancel = new HuntBattle(new Elite2(), mage);
        for (int t = 0; t < 168; ++t) cancel.Step(default);
        Check(cancel.Frame.Marks.Any(m => m.Kind == "danger") && cancel.Retreat() &&
            cancel.Frame.Marks.Count == 0 && !cancel.Retreat(), "cancel during lock");
    }

    static void CompareBasic(bool mage)
    {
        var cart = new Elite2();
        var run = new HuntBattle(cart, mage);
        var f = run.Frame;
        while (f.Tick < 650 && run.State == HuntState.Fighting)
        {
            var cmd = f.Tick < 321 ? Counter(cart, f) :
                new CombatCommand(horizontal: f.Tick == 323 || f.Tick == 521 ? -1 : 0,
                                  basicAttack: f.Tick == 323 || f.Tick == 521);
            run.Step(cmd);
            if (f.Tick == 500) Check(f.EnemyHp == cart.MaxHp - 24, "open basic");
        }
        Check(f.EnemyHp == cart.MaxHp - 30, "armour restored after opening");
        Console.WriteLine($"{(mage ? "summoner" : "sword")} basic: open 24, closed 6; lock-edge, guard, jump and retreat passed");
    }

    static void Main()
    {
        foreach (bool mage in new[] { false, true })
        {
            Escape(mage, true);
            Escape(mage, false);
            Edges(mage);
            CompareBasic(mage);
            Trial(mage);
        }
    }
}
