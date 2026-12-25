using System;
using System.IO;
using System.Text;
using DnfPixel.Combat;

public static class WallStep
{
    const string Wall = "gate_wall_charge";
    static CombatConfig config;
    static bool turns, fix;
    static StringBuilder log;
    static int checks, mismatches, asymmetries;

    static void Check(bool ok, string note)
    {
        if (!ok) throw new InvalidOperationException(note);
    }

    static BattleSimulation Setup(int dir, float start, bool phaseHit = false)
    {
        var b = new BattleSimulation(config, true, new CombatBuild { maxHp = 110, attackScale = 1.3f });
        b.StartRoom(2);
        var e = b.Enemies[0];
        e.X = start;
        typeof(BattleSimulation).GetProperty("X").SetValue(b, Math.Clamp(start + dir * 74, 68f, 1126f));
        if (phaseHit) e.Health = 121;
        else { e.Phase = 2; e.PhaseChanged = true; e.Health = 100; }
        return b;
    }

    // Scene trial switched the left sample with a real first hit. The matched
    // pair instead uses phase 2 at rest on BOTH sides and identical commands.
    static int Play(string label, int dir, float start, bool phaseHit = false, bool cross = false)
    {
        var b = Setup(dir, start, phaseHit);
        var e = b.Enemies[0];
        int began = 0, warn = 0, contact = 0, messages = 0, attacks = 0, walls = 0, phase = 0;
        float edge = dir < 0 ? 106 : 1088;
        double distance = Math.Abs((double)start - edge);
        int expected = distance > 310 ? 0 : Math.Max(1, (int)Math.Ceiling(distance * 120 / 620));
        string where = $"{label} {dir} from {start:R}";
        bool trace = label != "sweep";
        for (int t = 1; t < 600; t++)
        {
            var cmd = new CombatCommand(horizontal: cross && warn > 0 && t > warn + 47 && began == 0 ? -dir : 0,
                depth: warn > 0 && t <= warn + 47 ? 1 : 0, basicAttack: t == 1 && phaseHit);
            float oldX = e.X;
            var before = e.State;
            b.Tick(cmd);
            string events = "";
            while (b.TryDrainEvent(out var ev))
            {
                if (trace) events += ev.Type + ":" + ev.Detail + "|";
                if (ev.Type == CombatEventType.EnteredPhase) phase = t;
                if (ev.Type == CombatEventType.EnemyWarning)
                {
                    messages++;
                    Check(e.IsWarning && before != e.State && ev.Detail == e.CurrentAttack.id, where + " warning");
                }
                if (ev.Type == CombatEventType.EnemyAttack)
                {
                    attacks++; began = t;
                    Check(t == warn + 87 && ev.Detail == Wall && e.X == start && ev.X == start,
                        where + " attack start");
                }
                if (ev.Type == CombatEventType.WallStunned)
                {
                    walls++; contact = t;
                    Check(walls == 1 && ev.Detail == Wall && e.X == edge && ev.X == edge && ev.Y == 500 &&
                        e.State == EnemyState.Staggered && e.StateMs == 0 && e.StateDurationMs == 1400 &&
                        e.ChargeHitWall && e.AttackResolved && e.CurrentAttack == null, where + " wall event");
                }
            }
            if (e.IsWarning && e.Phase == 2 && warn == 0) warn = t;
            int n = began == 0 ? -1 : t - began;
            if (trace && (before != e.State || events.Length > 0 || (warn > 0 && t == warn + 48) ||
                (n > 0 && (contact == 0 || t == contact) && (n >= 46 || n % 6 == 0))))
            {
                float raw = n > 0 && before == EnemyState.Attacking ? oldX + dir * 620f * BattleSimulation.TickMs / 1000f : oldX;
                log.AppendLine(FormattableString.Invariant($"{label},{dir},{t},{n},{e.State},{e.StateMs:R},{e.CurrentAttack?.id},{e.AttackSequence},{b.X:R},{b.Y:R},{e.X:R},{oldX:R},{raw:R},{events}"));
            }
            if (warn == 0) continue;
            if (t == warn)
            {
                Check(e.X == start && e.StateMs == 0 && e.AttackSequence == (turns ? phaseHit ? 2 : 1 : 0) &&
                    messages == e.AttackSequence && (!phaseHit || phase == 30), where + " phase/turn");
                if (phaseHit && turns)
                {
                    Check(e.CurrentAttack.id == "gate_charge", "Expected ordinary charge on second turn");
                    return -1;
                }
                Check(e.CurrentAttack.id == Wall && e.StateDurationMs == 720, where + " wall not chosen");
            }
            Check(e.ChargeDirection == dir && e.Facing == dir && e.Y == 500 && e.ChargeAxisY == 500,
                where + " unlocked");
            Check(e.X >= 106 && e.X <= 1088 && dir * (e.X - oldX) >= 0 && b.Hp == 110,
                where + " invalid position/hurt");
            if (t == began && cross) Check((b.X - e.X) * dir < 0, where + " did not cross");
            if (e.State == EnemyState.Recovering || (contact != 0 && e.State != EnemyState.Staggered))
            {
                Check(attacks == 1 && messages == (turns ? 1 : 0), where + " event count");
                if (contact == 0) Check(n == 60 && walls == 0 && !e.ChargeHitWall, where + " recovery");
                else Check(e.State == EnemyState.Approaching && t - contact == 168 && e.X == edge,
                    where + " stun duration");
                int result = contact == 0 ? 0 : contact - began;
                checks++;
                if (result != expected) mismatches++;
                if (fix) Check(result == expected, where + $" contact {result}, expected {expected}");
                return result;
            }
        }
        throw new InvalidOperationException("Timeout " + where);
    }

    static void Natural()
    {
        var b = new BattleSimulation(config);
        b.StartRoom(2);
        var e = b.Enemies[0];
        int phase = 0, wallTick = 0, hurt = 0;
        for (int t = 1; t <= 2120; t++)
        {
            // Same unmodified player inputs as EnemyTurnsTests.TwoPhases.
            int dir = (t >= 380 && t < 407) || (t >= 941 && t < 1040) ? -1 :
                (t >= 520 && t < 560) || (t >= 1495 && t < 1540) ? 1 : 0;
            var oldState = e.State;
            b.Tick(new CombatCommand(dir, t >= 1924 && t < 1980 ? 1 : 0,
                basicAttack: (t >= 634 && t < 956) || (t >= 1040 && t < 1184), @break: t == 560));
            string events = "";
            while (b.TryDrainEvent(out var ev))
            {
                events += ev.Type + ":" + ev.Detail + "|";
                if (ev.Type == CombatEventType.EnteredPhase) phase++;
                if (ev.Type == CombatEventType.PlayerHurt) hurt++;
                if (ev.Type == CombatEventType.WallStunned)
                {
                    Check(wallTick == 0 && ev.Detail == Wall && ev.X == 106 && e.StateDurationMs == 1400,
                        "Natural wall event");
                    wallTick = t;
                }
            }
            if (oldState != e.State || events.Length > 0 || t == 2120)
                log.AppendLine(FormattableString.Invariant($"natural,{e.Facing},{t},-1,{e.State},{e.StateMs:R},{e.CurrentAttack?.id},{e.AttackSequence},{b.X:R},{b.Y:R},{e.X:R},,,{events}"));
        }
        Check(phase == 1 && e.Health == 112 && hurt == 3 && b.Hp == (turns ? 24 : 10), "Natural phase or damage changed");
        Check(wallTick == (turns ? 2065 : fix ? 1813 : 0), "Natural wall tick " + wallTick);
    }

    static void CollisionAndRetry(int dir)
    {
        float edge = dir < 0 ? 106 : 1088;
        float start = edge - dir * 248;
        var b = Setup(dir, start);
        var boss = b.Enemies[0];
        for (int i = 0; i < 88; i++) b.Tick(default);
        Check(boss.IsAttacking && boss.CurrentAttack.id == Wall, "Missing wall attack");
        typeof(BattleSimulation).GetProperty("X").SetValue(b, dir < 0 ? 68f : 1126f);
        for (int i = 0; i < 47; i++) b.Tick(default);
        Check(b.Hp == 110 && boss.IsAttacking, "Premature player hit or wall stun");
        while (b.TryDrainEvent(out _)) { }
        int steps = 0;
        while (boss.IsAttacking && steps++ < 3) b.Tick(default);
        Check(steps == (!fix && dir < 0 ? 2 : 1) && b.Hp == 78 && boss.X == edge &&
            b.TryDrainEvent(out var hit) && hit.Type == CombatEventType.PlayerHurt && hit.Detail == Wall &&
            b.TryDrainEvent(out var wall) && wall.Type == CombatEventType.WallStunned && wall.Detail == Wall &&
            !b.TryDrainEvent(out _), "Wall-step sweep did not hit exactly once before stun");

        b = Setup(dir, start);
        for (int i = 0; i < 111; i++) b.Tick(default);
        boss = b.Enemies[0];
        Check(boss.IsAttacking && boss.X != start, "Missing in-flight attack before retry");
        b.RetryRoom();
        var fresh = b.Enemies[0];
        Check(fresh != boss && fresh.Phase == 1 && fresh.AttackSequence == 0 && !fresh.ChargeHitWall &&
            !b.TryDrainEvent(out _), "Retry retained attack state");
        for (int i = 0; i < 312; i++) b.Tick(default);
        Check(fresh.IsAttacking && fresh.CurrentAttack.id == "gate_charge" && fresh.X > 650,
            "Retry changed normal opener");
    }

    static void PartialStep(int dir)
    {
        float edge = dir < 0 ? 106 : 1088;
        float start = edge - dir * 248;
        var b = Setup(dir, start);
        var e = b.Enemies[0];
        for (int i = 0; i < 88; i++) b.Tick(default);
        int walls = 0;
        void Advance(float ms) => EnemyBrain.Update(e, b.X, b.Y, ms, null, null, null, null, (who, a) => walls++);
        for (int i = 0; i < 47; i++) Advance(BattleSimulation.TickMs);
        Advance(0);
        Advance(3.125f);
        Check(walls == 0 && e.IsAttacking && Math.Abs(Math.Abs(e.X - start) - 47 * 620d / 120 - 1.9375) < .002,
            "Partial step was treated as a full step");
        Advance(5.25f);
        Check(walls == 1 && e.X == edge && e.State == EnemyState.Staggered, "Partial step missed wall");
    }

    public static void Run(CombatConfig cfg, string mode, bool withTurns, bool withFix)
    {
        config = cfg; turns = withTurns; fix = withFix;
        log = new StringBuilder("case,dir,tick,step,state,ms,attack,sequence,playerX,playerY,x,oldX,stockFullStepFromOldX,events\n");
        var a = cfg.EnemyAttack(Wall);
        Check(a.wallStun && a.speed == 620 && a.activeMs == 500 && a.rangeDepth == 62 &&
            BattleSimulation.TickMs == 1000f / 120f, "Unexpected fixture config");
        int scene = Play("scene", -1, 354, phaseHit:true);
        int right = Play("scene", 1, 840);
        int l = Play("mirror", -1, 354), r = Play("mirror", 1, 840);
        Check((turns ? scene == -1 : scene == l) && right == r && l == (fix ? 48 : 49) && r == 48,
            "Scene / mirrored pair diverged");
        foreach (int dir in new[] { -1, 1 })
        {
            CollisionAndRetry(dir);
            PartialStep(dir);
            float edge = dir < 0 ? 106 : 1088;
            Play("cross", dir, edge - dir * 248, cross:true);
            Play("limit", dir, edge - dir * 310);
            for (int n = 1; n <= 60; n++)
            {
                float start = (float)(edge - dir * n * 620d / 120d);
                foreach (var x in new[] { MathF.BitDecrement(start), start, MathF.BitIncrement(start) })
                    Play("sweep", dir, x);
            }
        }
        for (int px = 0; px <= 311; px++)
            if (Play("sweep", -1, 106 + px) != Play("sweep", 1, 1088 - px)) asymmetries++;
        Natural();
        File.WriteAllText(mode + ".csv", log.ToString());
        Console.WriteLine($"{mode}: mirror={l}/{r}, wrong contact={mismatches}/{checks}, unequal integer pairs={asymmetries}/312");
    }
}
