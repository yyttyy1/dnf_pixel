using System;
using DnfPixel.Combat;

// Test-only fixture hooks: place a sword within range or stage a boundary in one tick.
namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void At(float x, float y, int facing = 1) { X = x; Y = y; Facing = facing; }
        internal void Mana(float mp) { Mp = mp; }
        internal void ProbeMove(float x, float y) => CourtMove(x, y);
    }
}

public static class CourtTests
{
    static CombatConfig data;
    static readonly CombatCommand X = new CombatCommand(basicAttack: true);
    static readonly CombatCommand S = new CombatCommand(@break: true);
    static readonly CombatCommand D = new CombatCommand(guard: true);

    static BattleSimulation Start(string room, string branch = null)
    {
        int level = room == "C4-01" ? 65 : room == "C4-02" ? 70 : room == "C4-03" ? 80 : 84;
        var row = Array.Find(data.progression, e => e.level == level);
        var b = new BattleSimulation(data, true, new CombatBuild { maxHp = row.baseHp, maxMp = row.baseMp,
            attackScale = row.baseAttack / data.progression[0].baseAttack });
        b.StartEncounter(room, branch);
        return b;
    }

    static void Must(bool ok, string test)
    {
        if (!ok) throw new Exception(test);
    }

    static void Hold(BattleSimulation b, int n, CombatCommand cmd = default)
    {
        for (int i = 0; i < n; i++) b.Tick(cmd);
    }

    static int Advance(BattleSimulation b, Func<bool> reached, int max = 1500)
    {
        int i = 0;
        while (!reached() && !b.Finished && i < max) { b.Tick(default); i++; }
        Must(reached(), $"Timeout {b.EncounterId} {b.ElapsedMs} state={b.Enemies[0].State} {b.Enemies[0].CurrentAttack?.id}");
        return i;
    }

    static int Count(BattleSimulation b, CombatEventType type, string detail = null)
    {
        int count = 0;
        while (b.TryDrainEvent(out var e)) if (e.Type == type && (detail == null || detail == e.Detail)) count++;
        return count;
    }

    static void Mirrors()
    {
        var b = Start("C4-01");
        var e = b.Enemies[0];
        Advance(b, () => e.IsWarning);
        Must(b.CourtReflection(e, out float x, out float y), "missing decoy");
        b.Mana(0);
        b.At(x - 45, y);
        b.Tick(X); Hold(b, 65);
        Must(!b.CourtReflection(e, out _, out _) && e.Health == 920 && b.Mp == 0 &&
             Count(b, CombatEventType.EnemyDied) == 0, "decoy granted resources");
        b.At(e.X - 45, e.Y);
        b.Tick(X); Hold(b, 31);
        Must(e.Health == 920, "warning front should guard");
        Advance(b, () => e.State == EnemyState.Recovering && b.Action == CombatAction.None);
        Must(e.StateDurationMs == 960, "wrong front opening");
        b.Mana(25);
        b.Tick(S); Hold(b, 45);
        Must(e.Health < 920, "open front blocked");
        b.RetryRoom();
        e = b.Enemies[0];
        Advance(b, () => e.IsWarning);
        b.At(e.X + 45, e.Y, -1);
        b.Mana(0);
        b.Tick(X); Hold(b, 35);
        Must(e.Health < 920 && b.Mp == 8 && e.IsWarning && e.Facing == -1, "locked back hit");
        b.Tick(new CombatCommand(chase: true));
        Must(b.Action == CombatAction.BasicAttack && b.Mp == 8 && b.ChaseCooldownMs == 0, "low MP chase");
        Console.WriteLine("PASS mirror: decoy, protected front, 960 ms opening, rear X +8 MP");
    }

    static void Gates(string route)
    {
        var b = Start("C4-03", route);
        b.Tick(default);
        var first = b.CourtWall;
        Must(!first.Active && first.Owner.IsInterruptible && first.Owner.StateDurationMs == 1200, "early wall");
        Must((first.GapTop < 500) == (route == "C4-A") && first.GapBottom - first.GapTop == 56, "route gap");
        Advance(b, () => first.Active);
        int safe = 0;
        for (int i = 424; i <= 582; i++)
        {
            b.At(first.LeftX - 1, i);
            b.ProbeMove(b.X + 90, i);
            bool gap = i >= first.GapTop && i <= first.GapBottom;
            Must(gap ? b.X > first.RightX : b.X == first.LeftX, "forward wall crossing " + i);
            b.At(first.RightX + 1, i, -1);
            b.ProbeMove(b.X - 90, i);
            Must(gap ? b.X < first.LeftX : b.X == first.RightX, "reverse wall crossing " + i);
            if (gap) safe++;
        }
        Must(safe == 57, "wrong integer gap span");
        b.At(first.LeftX - 3, 500);
        Hold(b, 20, new CombatCommand(horizontal: 1));
        Must(b.X == first.LeftX, "walked through wall");
        Hold(b, 35, new CombatCommand(depth: route == "C4-A" ? -1 : 1));
        Hold(b, 16, new CombatCommand(horizontal: 1));
        Must(b.X > first.RightX, "gap not passable on foot");
        Advance(b, () => first.LifeMs <= 0);
        Advance(b, () => b.CourtWall != null && b.CourtWall != first);
        Must((first.GapTop < 500) != (b.CourtWall.GapTop < 500), "gap did not alternate");
        b.RetryRoom();
        b.Tick(default);
        Must(b.CourtWall.GapTop == first.GapTop && !b.CourtWall.Active, "route changed after rotation");
        Console.WriteLine($"PASS {route}: first gap [{first.GapTop},{first.GapBottom}], 318 sweeps, walk & rotate");
    }

    static void Scribe()
    {
        var b = Start("C4-02");
        var e = b.Enemies[0];
        // Intercept the first pair from the real spawn with only normal walking and S.
        Hold(b, 95, new CombatCommand(horizontal: 1));
        b.Tick(S); Hold(b, 50);
        Must(e.State == EnemyState.Staggered && e.StateDurationMs == 1150 && b.CourtWall == null &&
             Count(b, CombatEventType.Interrupted, "court_script") == 1, "scribe interrupt");
        b.RetryRoom();
        e = b.Enemies[0];
        Advance(b, () => b.CourtWall != null && b.CourtWall.Active);
        var w = b.CourtWall;
        Advance(b, () => e.State == EnemyState.Approaching);
        Hold(b, 20);
        Must(b.CourtWall == w && w.Active && !e.IsWarning && Count(b, CombatEventType.EnemyWarning, "court_script") == 1,
             "recast before previous walls expired");
        b.At(w.LeftX - 20, w.GapTop);
        b.Tick(X); Hold(b, 32);
        Must(!w.Upper && w.Lower && w.Active, "single wall cut");
        b.RetryRoom();
        Advance(b, () => b.CourtWall != null && b.CourtWall.Active);
        w = b.CourtWall;
        b.At(w.LeftX - 20, w.GapTop + 28);
        b.Tick(X); Hold(b, 32);
        Must(!w.Upper && !w.Lower && b.CourtWall == null, "both walls cut");
        Console.WriteLine("PASS scribe: interrupt, one pair per room, cut one/both walls");
    }

    static void SharedLimit()
    {
        var b = Start("C4-04");
        int keeper = 0, scribe = 0;
        CourtGate previous = null;
        for (int i = 0; i < 2250; i++)
        {
            b.Tick(default);
            var w = b.CourtWall;
            if (previous != null && previous != w) Must(previous.LifeMs <= 0, "wall overwritten");
            foreach (var enemy in b.Enemies)
                if (enemy.IsWarning && enemy.CurrentAttack.shape == "court_wall")
                    Must(w?.Owner == enemy && !w.Active, "two previews or overlapping casts");
            if (w != null && w != previous)
            {
                if (w.Owner == b.Enemies[0]) keeper++; else scribe++;
            }
            previous = w;
        }
        Must(keeper >= 2 && scribe >= 2, "both casters must be sampled");
        Console.WriteLine($"PASS single shared pair over 2250 ticks: keeper={keeper}, scribe={scribe}");
    }

    static void Cycle(BattleSimulation b, string[] order)
    {
        var boss = b.Enemies[0];
        int[] recover = { 720, 960, 1920 };
        for (int slot = 0; slot < 3; slot++)
        {
            Advance(b, () => boss.IsWarning);
            Must(boss.CurrentAttack.id == order[slot], $"slot {slot}: {boss.CurrentAttack.id}");
            Must(boss.IsInterruptible == (slot == 1), "wrong S slot");
            Must(boss.StateDurationMs == (slot == 1 ? 1350 : 1050), "wrong tell");
            if (order[slot] == "court_arc") b.At(boss.X - boss.Facing * 40, boss.Y);
            if (order[slot] == "court_drain") b.At(boss.TargetX, boss.TargetY > 503 ? 424 : 582);
            if (order[slot] == "court_seal") b.At(b.CourtWall.LeftX - 50, b.CourtWall.GapTop + 28);
            Advance(b, () => boss.State == EnemyState.Recovering);
            Must(b.CourtCoreOpen == (slot == 2) && boss.StateDurationMs == recover[slot], "wrong exposure");
            Must(b.Hp == b.MaxHp && b.Mp == b.MaxMp, "walk-only solution took damage");
            int ticks = Advance(b, () => boss.State == EnemyState.Approaching);
            Must(Math.Abs(ticks * BattleSimulation.TickMs - recover[slot]) <= BattleSimulation.TickMs, "recovery duration");
        }
        Console.WriteLine($"PASS phase {boss.Phase}: {string.Join(",", order)}; openings 720/960/1920 ms");
    }

    static void Half(BattleSimulation b)
    {
        var e = b.Enemies[0];
        Advance(b, () => e.IsWarning && e.CurrentAttack.id == "court_arc");
        e.Health = e.MaxHealth / 2 + 1;
        b.At(e.X - 45, e.Y);
        b.Tick(X); Hold(b, 45);
        Must(e.Phase == 2 && e.State == EnemyState.Staggered && e.CurrentAttack == null && b.CourtWall == null,
             "half health did not cancel pending attacks");
        Must(Count(b, CombatEventType.EnteredPhase, "2") == 1, "phase event");
    }

    static void KeeperCycle()
    {
        var b = Start("C4-04");
        Cycle(b, new[] {"court_arc", "court_drain", "court_seal"});
        Half(b);
        Cycle(b, new[] {"court_seal", "court_drain", "court_arc"});
        Must(Count(b, CombatEventType.EnteredPhase) == 0, "double phase");
    }

    static void Drain()
    {
        foreach (string option in new[] { "hit", "guard", "break" })
        {
            var b = Start("C4-04");
            var boss = b.Enemies[0];
            Advance(b, () => boss.IsWarning);
            b.At(boss.X + 45, boss.Y, -1);
            Advance(b, () => boss.CurrentAttack?.id == "court_drain");
            b.Mana(option == "hit" ? 15 : 50);
            if (option == "break") b.Tick(S);
            if (option == "guard") { Hold(b, 154); b.Tick(D); }
            Advance(b, () => !boss.IsWarning);
            Hold(b, 15);
            if (option == "hit") Must(b.Mp == 0 && b.Hp == b.MaxHp - 82, "drain should floor at zero");
            if (option == "guard") Must(b.Mp == 75 && b.Hp == b.MaxHp, "guard should refund MP");
            if (option == "break") Must(b.Mp == 25 && b.Hp == b.MaxHp && boss.State == EnemyState.Staggered &&
                Count(b, CombatEventType.Interrupted, "court_drain") == 1, "break drain");
            Advance(b, () => boss.IsWarning);
            Must(boss.CurrentAttack.id == "court_seal", "drain repeated");
        }
        Console.WriteLine("PASS drain: floor zero, perfect guard, interrupt and next slot");
    }

    static void Retry()
    {
        var b = Start("C4-03", "C4-B");
        try { b.StartEncounter("C4-03", "C3-A"); throw new Exception("invalid branch"); }
        catch (ArgumentException) {}
        Advance(b, () => b.CourtWall?.Active == true);
        var oldWall = b.CourtWall;
        b.RetryRoom();
        Must(b.CourtWall == null && b.EncounterId == "C4-03", "wall left on retry");
        b.Tick(default);
        Must(b.CourtWall != oldWall && b.CourtWall.GapTop == 508, "retry changed route");
        b.StartEncounter("C4-04");
        Half(b);
        var e = b.Enemies[0];
        Advance(b, () => b.CourtWall?.Active == true);
        b.Tick(S); Hold(b, 4);
        Must(b.BreakCooldownMs > 0 && b.Mp < b.MaxMp, "cooldown precondition");
        b.RetryRoom();
        Must(b.Enemies[0] != e && b.Enemies[0].Health == 4700 && b.Enemies[0].Phase == 1 &&
             b.CourtWall == null && !b.CourtCoreOpen && b.BreakCooldownMs == 0 && b.ElapsedMs == 0 &&
             !b.TryDrainEvent(out _) && b.Mp == b.MaxMp && b.Action == CombatAction.None, "phase retry");
        Advance(b, () => b.Finished, 9000);
        Must(b.Phase == BattlePhase.Defeated, "idle win");
        b.RetryRoom();
        Must(b.Hp == b.MaxHp && b.HurtMs == 0 && !b.TryDrainEvent(out _) && b.RoomActive, "defeat residue");
        Advance(b, () => b.Enemies[0].IsWarning);
        Must(b.Enemies[0].CurrentAttack.id == "court_arc", "retry order");
        b.ResetRun();
        Must(b.CourtWall == null && b.EncounterId == "" && b.Enemies[0].Definition.id == "watcher_guard", "legacy reset");
        Console.WriteLine("PASS retries: branch, wall, phase, action, clock, events, cooldown, defeat, legacy reset");
    }

    static void FixedReplay()
    {
        var b = Start("C4-04");
        Hold(b, 18, new CombatCommand(1, 1));
        Hold(b, 111, new CombatCommand(1));
        Hold(b, 1080, X);
        Hold(b, 45);
        Hold(b, 33, new CombatCommand(1));
        Hold(b, 980, X);
        Hold(b, 70);
        Hold(b, 30, new CombatCommand(1));
        Hold(b, 995, X);
        Hold(b, 72);
        Hold(b, 28, new CombatCommand(1));
        Hold(b, 36);
        b.Tick(S);
        Hold(b, 1100, X);
        int clear = 0, won = 0, phases = 0, dead = 0, cuts = 0;
        while (b.TryDrainEvent(out var ev))
        {
            if (ev.Type == CombatEventType.RoomCleared && ev.Detail == "C4-04") clear++;
            if (ev.Type == CombatEventType.Victory) won++;
            if (ev.Type == CombatEventType.EnteredPhase) phases++;
            if (ev.Type == CombatEventType.EnemyDied) dead++;
            if (ev.Type == CombatEventType.Interrupted && ev.Detail == "court_drain") cuts++;
        }
        Must(b.Phase == BattlePhase.Completed && clear == 1 && won == 1 && phases == 1 && dead == 2 && cuts == 1,
            $"replay {b.Phase}: {clear}/{won}/{phases}/{dead}/{cuts}, keeper hp={b.Enemies[0].Health}");
        Console.WriteLine($"PASS C4-04 Lv84 no items: {b.ElapsedMs / 1000:F2}s HP={b.Hp} MP={b.Mp} drain interrupted={cuts}");
    }

    public static void Run(CombatConfig cfg)
    {
        data = cfg;
        Mirrors();
        Gates("C4-A");
        Gates("C4-B");
        Scribe();
        SharedLimit();
        KeeperCycle();
        Drain();
        Retry();
        FixedReplay();
    }
}
