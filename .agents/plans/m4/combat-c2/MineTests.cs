using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;

public static class MineTests
{
    static CombatConfig c;
    static BattleSimulation b;
    static readonly List<CombatEvent> events = new List<CombatEvent>();
    static void Check(bool pass, string message) { if (!pass) throw new Exception(message); }
    static void Room(int n, string branch = null)
    {
        var level = c.progression.Single(l => l.level == new[] { 10, 15, 23, 30 }[n - 1]);
        b = new BattleSimulation(c, true, new CombatBuild {
            maxHp = level.baseHp, maxMp = level.baseMp,
            attackScale = level.baseAttack / c.progression.Single(l => l.level == 1).baseAttack
        });
        b.StartMineEncounter("C2-0" + n, branch);
        events.Clear();
    }
    static void Tick(CombatCommand input = default)
    {
        b.Tick(input);
        while (b.TryDrainEvent(out var e)) events.Add(e);
        if (b.EncounterId == "C2-03")
            Check(b.Enemies.Count(e => e.Definition.id == "mine_shield" && (e.IsWarning || e.IsAttacking)) <= 1,
                "Simultaneous cart rails");
    }
    static void Wait(int count) { for (int i = 0; i < count; i++) Tick(); }
    static void Tape(string tape)
    {
        foreach (var cmd in tape.Split(' '))
        {
            int ticks = int.Parse(cmd.TrimStart('U','D','L','R','X','S','A','_'));
            for (int i = 0; i < ticks; i++)
                Tick(new CombatCommand(cmd.Contains('R') ? 1 : cmd.Contains('L') ? -1 : 0,
                    cmd.Contains('U') ? -1 : cmd.Contains('D') ? 1 : 0,
                    cmd.Contains('X') && i % 60 == 0, cmd.Contains('A') && i == 0, cmd.Contains('S') && i == 0));
            if (Environment.GetEnvironmentVariable("MINE_TRACE") == "1")
                Console.WriteLine($"{cmd} {b.ElapsedMs:F0} {b.Hp} ({b.X:F0},{b.Y:F0}) " +
                    string.Join(" / ", b.Enemies.Select(e => $"{e.InstanceId} {e.Health:F0} ({e.X:F0},{e.Y:F0}) {e.State} {e.StateMs:F0} {e.Facing}")));
        }
    }
    static void Until(Func<bool> ready)
    {
        for (int i = 0; !ready() && i < 480; i++) Tick();
        Check(ready(), "Unreachable state " + b.EncounterId);
    }

    static void Timing(int room, int index)
    {
        Room(room);
        var actor = b.Enemies[index];
        foreach (var other in b.Enemies) if (other != actor) other.NextDecisionMs = 6000;
        Until(() => actor.IsWarning);
        var attack = actor.CurrentAttack;
        var warning = events.Single(e => e.Type == CombatEventType.EnemyWarning);
        Check(warning.SourceId == actor.InstanceId && warning.X == actor.TargetX && warning.Y == actor.TargetY, "Warning target");
        Check(actor.StateDurationMs == attack.warningMs && actor.IsInterruptible, "Bad tell");
        Until(() => actor.IsAttacking);
        Check(b.Hp == b.MaxHp && events.Count(e => e.Type == CombatEventType.EnemyAttack) == 1, "Warning dealt damage");
        Check(actor.StateDurationMs == attack.activeMs, "Bad active duration");
        Until(() => actor.State == EnemyState.Recovering);
        Check(actor.StateDurationMs == attack.recoveryMs && !b.MineShieldRaised(actor), "Recovery not exposed");
        Until(() => actor.State == EnemyState.Approaching);
        Check(events.Count(e => e.Type == CombatEventType.PlayerHurt) == 1 && b.MaxHp - b.Hp == attack.damage, "Wrong hits");
    }

    static void Responses()
    {
        Room(1);
        Tape("R60 X40 A30");
        Check(b.Enemies[0].Health == 260 && events.Any(e => e.Detail == "mine.guard") &&
            !events.Any(e => e.Type == CombatEventType.Hit) && b.Mp == b.MaxMp, "Front guard enabled chase");
        Room(1);
        b.Enemies[0].X = 350;
        Tape("RU22 R26 RD22 LX31");
        Check(b.Enemies[0].IsWarning && b.X > b.Enemies[0].X && b.Enemies[0].Health == 224, "Back hit");
        Room(1);
        Tape("R64 S45");
        Check(!b.MineShieldRaised(b.Enemies[0]) && b.Enemies[0].Health == 200, "Shield break");
        Room(2);
        Tape("U46 _21");
        var ore = b.Enemies[1];
        float y = ore.TargetY;
        Tape("D100");
        Check(ore.IsWarning && ore.TargetY == y && b.Y - y > 100, "Ore tracked player");
        Wait(30);
        Check(b.Hp == b.MaxHp && ore.State == EnemyState.Recovering, "Sidestep failed");
    }

    static void Link()
    {
        Room(4);
        // Fixture only: the worker is in sword range but the foreman isn't.
        b.Enemies[1].X = 350;
        Tape("X40");
        Check(b.MineLinkActive && b.Enemies[1].Health == 180 && events.Any(e => e.Detail == "mine.link"), "Covered hit");
        Room(4);
        Tape("R69 S40");
        Check(b.MineLinkActive && b.Enemies[0].IsInterruptible, "Already severed");
        Wait(4);
        Check(!b.MineLinkActive && events.Any(e => e.Type == CombatEventType.Interrupted && e.Detail == "mine_hammer"), "Break did not sever");
        Room(4);
        Tape("U50");
        Check(!b.MineLinkActive && b.Enemies[0].State == EnemyState.Approaching, "Lane pull failed");
        Room(4);
        Until(() => b.Enemies[0].IsWarning);
        Check(b.MineLinkActive, "No warning protection");
        Until(() => !b.MineLinkActive);
        Check(b.Enemies[0].IsWarning, "Link still up on hammer");
        Tape("D46 _32");
        Check(!events.Any(e => e.Type == CombatEventType.PlayerHurt), "Hammer or stone followed target");
    }
    static void FailAndRetry()
    {
        var old = b.Enemies;
        Tape("R69 S84 R119 X420 L77 X1080");
        Check(old[0].Phase == 2 && !old[1].IsAlive && !b.MineLinkActive, "Need a dirty retry");
        Wait(3000);
        Check(b.Phase == BattlePhase.Defeated && b.Hp == 0 && events.Count(e => e.Type == CombatEventType.Defeated) == 1 &&
            !events.Any(e => e.Type == CombatEventType.RoomCleared || e.Type == CombatEventType.Victory), "Death paid out");
        events.Clear();
        b.RetryRoom();
        Check(b.RoomActive && b.EncounterId == "C2-04" && old != b.Enemies && b.MineLinkActive && b.ElapsedMs == 0 &&
            b.Enemies.All(e => e.Health == e.MaxHealth && e.Phase == 1 && e.CurrentAttack == null) &&
            b.Hp == b.MaxHp && b.Mp == b.MaxMp && b.BreakCooldownMs == 0 && b.BasicCooldownMs == 0 && b.HurtMs == 0 &&
            b.Action == CombatAction.None && !b.TryDrainEvent(out _), "Retry kept state");
    }
    public static void Run(CombatConfig config, string path)
    {
        c = config;
        Timing(1, 0); Timing(2, 1); Timing(4, 0);
        Responses();
        Link();
        Console.WriteLine("PASS attack timings, guarded front, rear hit, shield break, locked targets, protected worker, three link releases");
        foreach (var line in File.ReadAllLines(Path.Combine(path, "tapes.txt")))
        {
            var parts = line.Split(':');
            Room(int.Parse(parts[0].Substring(0, 1)), parts[0].Length == 2 ? "C2-" + parts[0][1] : null);
            if (parts[0] == "4") FailAndRetry();
            if (parts[0].Length == 2)
            {
                Tape("U32");
                b.RetryRoom();
                Check(b.Y == (parts[0] == "3A" ? 458 : 544), "Wrong switch after retry");
                events.Clear();
            }
            Tape(parts[1]);
            Wait(180);
            Check(b.Phase == BattlePhase.Completed && events.Single(e => e.Type == CombatEventType.RoomCleared).Detail == b.EncounterId &&
                events.Count(e => e.Type == CombatEventType.Victory) == 1, "No single victory " + parts[0]);
            var deaths = events.Where(e => e.Type == CombatEventType.EnemyDied).Select(e => e.TargetId).ToArray();
            Check(deaths.Length == b.Enemies.Length && (deaths.Length == 1 || deaths[0] == "ore-1"), "Rear order");
            Console.WriteLine($"PASS {parts[0]} {b.Phase} {b.Hp}/{b.MaxHp}HP at {b.ElapsedMs:F0}ms: {string.Join(">", deaths)}");
        }
    }
}
