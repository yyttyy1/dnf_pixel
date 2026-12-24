using System;
using DnfPixel.Combat;

public static class CombatCoreTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static void Tick(BattleSimulation battle, int count, CombatCommand command = default)
    {
        for (int i = 0; i < count; i++) battle.Tick(command);
    }

    private static void CheckClock()
    {
        int at120 = 0, at60 = 0, at30 = 0;
        var a = new CombatFrameClock();
        var b = new CombatFrameClock();
        var c = new CombatFrameClock();
        for (int i = 0; i < 120; i++) at120 += a.AccumulateMs(1000f / 120);
        for (int i = 0; i < 60; i++) at60 += b.AccumulateMs(1000f / 60);
        for (int i = 0; i < 30; i++) at30 += c.AccumulateMs(1000f / 30);
        Check(at120 == 120 && at60 == 120 && at30 == 120, "Frame rates did not converge on 120 fixed ticks");
        Check(new CombatFrameClock().AccumulateMs(5000) == 12, "A long stalled frame was allowed to fast-forward combat");
    }

    private static void CheckBasicAndReset(CombatConfig config)
    {
        var battle = new BattleSimulation(config, false);
        var enemy = battle.Enemies[0];
        Tick(battle, 160, new CombatCommand(1, 0));
        Check(Math.Abs(battle.X - 666.67f) < 1, "Expected player to close to sword range");
        battle.Tick(new CombatCommand(basicAttack: true));
        Tick(battle, 90);
        Check(enemy.Health == enemy.MaxHealth - 12, "Basic attack must deal exactly 12 once");
        Check(battle.Mp == BattleSimulation.PlayerMaxMp, "Basic hit overfilled or changed cap");
        battle.RetryRoom();
        Check(battle.Room == 0 && battle.Hp == 100 && battle.Mp == 100 &&
              battle.Action == CombatAction.None && battle.Enemies[0].Health == 70,
            "Room retry leaked combat state");
    }

    private static string Trace(CombatConfig config)
    {
        var battle = new BattleSimulation(config);
        var text = new System.Text.StringBuilder();
        for (int i = 0; i < 700; i++)
        {
            int x = i < 250 ? 1 : i > 500 ? -1 : 0;
            battle.Tick(new CombatCommand(x, i % 90 < 25 ? 1 : 0, i == 320));
            text.Append(battle.X).Append('|').Append(battle.Y).Append('|')
                .Append(battle.Enemies[0].Health).Append(';');
        }
        return text.ToString();
    }

    private static bool HasEvent(BattleSimulation battle, CombatEventType type)
    {
        bool found = false;
        while (battle.TryDrainEvent(out var item)) found |= item.Type == type;
        return found;
    }

    private static void CancelSecondEnemy(CombatEnemy enemy)
    {
        enemy.Health = 0;
        enemy.State = EnemyState.Dead;
    }

    private static void CheckWatcherLine(CombatConfig config)
    {
        var approach = new BattleSimulation(config);
        approach.Tick(default);
        Check(Math.Abs(approach.Enemies[0].X - (760 - 92f / 120f)) < .05f,
            "Enemy approach used frame time in seconds as milliseconds and teleported");

        var dodged = new BattleSimulation(config);
        var watcher = dodged.Enemies[0];
        watcher.X = 460;
        dodged.Tick(default);
        Check(watcher.IsWarning && watcher.IsInterruptible, "Watcher did not lock an interruptible charge warning");
        for (int i = 0; i < 180; i++) dodged.Tick(new CombatCommand(0, 1));
        Check(dodged.Hp == 100, "Changing depth lane did not avoid the locked charge line");

        var hit = new BattleSimulation(config);
        watcher = hit.Enemies[0];
        watcher.X = 460;
        for (int i = 0; i < 180; i++) hit.Tick(default);
        Check(hit.Hp == 76 && HasEvent(hit, CombatEventType.PlayerHurt),
            "Staying in the charge lane did not take 24 damage");
    }

    private static void CheckThrowerLanding(CombatConfig config)
    {
        var dodged = new BattleSimulation(config);
        dodged.StartRoom(1);
        CancelSecondEnemy(dodged.Enemies[1]);
        var thrower = dodged.Enemies[0];
        thrower.X = 620;
        thrower.Y = 500;
        dodged.Tick(default);
        Check(thrower.IsWarning && thrower.CurrentAttack.id == "thrower_stone", "Thrower did not lock a landing point");
        for (int i = 0; i < 100; i++) dodged.Tick(new CombatCommand(0, 1));
        Check(dodged.Hp == 100, "Moving out of the locked stone landing point still took damage");

        var hit = new BattleSimulation(config);
        hit.StartRoom(1);
        CancelSecondEnemy(hit.Enemies[1]);
        thrower = hit.Enemies[0];
        thrower.X = 620;
        thrower.Y = 500;
        for (int i = 0; i < 105; i++) hit.Tick(default);
        Check(hit.Hp == 78, "Standing in the stone landing point did not take 22 damage");
    }

    private static void CheckBossPhase(CombatConfig config)
    {
        var battle = new BattleSimulation(config, false);
        battle.StartRoom(2);
        var boss = battle.Enemies[0];
        boss.X = 360;
        for (int i = 0; i < 10; i++)
        {
            battle.Tick(new CombatCommand(basicAttack: true));
            Tick(battle, 70);
        }
        Check(boss.Health == 120 && boss.Phase == 2, "Boss did not enter phase two at half health");
        for (int i = 0; i < 3; i++)
        {
            battle.Tick(new CombatCommand(basicAttack: true));
            Tick(battle, 70);
        }
        int phaseEvents = 0;
        while (battle.TryDrainEvent(out var item))
            if (item.Type == CombatEventType.EnteredPhase) phaseEvents++;
        Check(phaseEvents == 1 && boss.Phase == 2, "Boss phase transition was repeated");
    }

    private static void CheckWallStun(CombatConfig config)
    {
        var battle = new BattleSimulation(config, false);
        battle.StartRoom(2);
        var boss = battle.Enemies[0];
        boss.Phase = 2;
        boss.PhaseChanged = true;
        boss.AttackSequence = 0;
        boss.X = 1040;
        int wallEvents = 0;
        for (int i = 0; i < 180 && wallEvents == 0; i++)
        {
            EnemyBrain.Update(boss, 1150, boss.Y, BattleSimulation.TickMs,
                (e, a, from, to) => false, (e, a) => false, null, null, (e, a) => wallEvents++);
        }
        Check(wallEvents == 1 && boss.State == EnemyState.Staggered,
            "Phase-two wall charge did not become staggered on reaching the boundary");
    }

    private static void CheckChaseRules(CombatConfig config)
    {
        var noWindow = new BattleSimulation(config, false);
        noWindow.Tick(new CombatCommand(chase: true));
        Tick(noWindow, 20);
        Check(noWindow.Action == CombatAction.None && noWindow.Mp == 100,
            "Chase started without a confirmed basic-attack window");

        var battle = new BattleSimulation(config, false);
        var enemy = battle.Enemies[0];
        enemy.X = 360;
        battle.Tick(new CombatCommand(basicAttack: true));
        Tick(battle, 35);
        float before = battle.X;
        battle.Tick(new CombatCommand(chase: true));
        Tick(battle, 50);
        Check(Math.Abs(battle.X - (before + 90)) < 1, "Chase did not move 90 pixels in the facing direction");
        Check(battle.Mp == 80, "Chase did not spend 20 MP exactly once");
        Check(enemy.Health == 40 && HasEvent(battle, CombatEventType.Hit),
            "Basic-to-chase damage was not 12 + 18");
        battle.Tick(new CombatCommand(basicAttack: true));
        Tick(battle, 35);
        battle.Tick(new CombatCommand(chase: true));
        Tick(battle, 8);
        Check(battle.Mp == 88 && battle.Action != CombatAction.Chase,
            "Chase ignored its four-second cooldown after a second confirmed hit");

        var recovery = new BattleSimulation(config, false);
        recovery.Enemies[0].X = 600;
        recovery.Tick(new CombatCommand(@break: true));
        Tick(recovery, 75);
        recovery.Enemies[0].X = 360;
        recovery.Tick(new CombatCommand(basicAttack: true));
        Tick(recovery, 40);
        Check(recovery.Mp == 83, "A confirmed basic hit must restore 8 MP once");
    }

    private static CombatEnemy Arm(BattleSimulation battle, CombatConfig config, string attackId)
    {
        var enemy = battle.Enemies[0];
        enemy.State = EnemyState.Warning;
        enemy.StateMs = 0;
        enemy.StateDurationMs = 900;
        enemy.CurrentAttack = config.EnemyAttack(attackId);
        enemy.AttackResolved = false;
        return enemy;
    }

    private static void CheckBreakRules(CombatConfig config)
    {
        var interrupt = new BattleSimulation(config, false);
        var watcher = Arm(interrupt, config, "watcher_charge");
        watcher.X = 360;
        interrupt.Tick(new CombatCommand(@break: true));
        Tick(interrupt, 75);
        Check(interrupt.Mp == 75 && watcher.Health == 50 && watcher.State == EnemyState.Staggered,
            "Break did not spend 25 MP, deal 20 and interrupt a charging watcher");
        Check(HasEvent(interrupt, CombatEventType.Interrupted), "Missing Interrupted output");

        var armor = new BattleSimulation(config, false);
        armor.StartRoom(2);
        var boss = Arm(armor, config, "gate_slam");
        boss.X = 360;
        armor.Tick(new CombatCommand(@break: true));
        Tick(armor, 75);
        Check(armor.Mp == 100 && armor.BreakCooldownMs == 0 && boss.Health == 240,
            "Uninterruptible boss attack consumed Break MP or cooldown");
        Check(HasEvent(armor, CombatEventType.BreakFailed), "Missing BreakFailed output");
    }

    private static void CheckGuardRules(CombatConfig config)
    {
        var basic = new BattleSimulation(config);
        var watcher = basic.Enemies[0];
        watcher.X = 460;
        basic.Tick(new CombatCommand(@break: true));
        Tick(basic, 75);
        while (!watcher.IsAttacking) basic.Tick(default);
        basic.Tick(new CombatCommand(guard: true, aim: 1));
        Tick(basic, 38);
        Check(basic.Hp == 100 && basic.Mp == 85 && HasEvent(basic, CombatEventType.Blocked),
            "Base block did not prevent frontal damage and restore 10 MP");

        var perfect = new BattleSimulation(config);
        watcher = perfect.Enemies[0];
        watcher.X = 460;
        perfect.Tick(new CombatCommand(@break: true));
        Tick(perfect, 75);
        while (!watcher.IsAttacking) perfect.Tick(default);
        Tick(perfect, 20);
        perfect.Tick(new CombatCommand(guard: true, aim: 1));
        Tick(perfect, 22);
        Check(perfect.Hp == 100 && perfect.Mp == 100 && HasEvent(perfect, CombatEventType.PerfectBlocked),
            "Perfect block did not prevent damage and restore 25 MP");

        var back = new BattleSimulation(config);
        watcher = back.Enemies[0];
        watcher.X = 460;
        back.Tick(new CombatCommand(@break: true, aim: -1));
        Tick(back, 75);
        while (!watcher.IsAttacking) back.Tick(default);
        back.Tick(new CombatCommand(guard: true, aim: -1));
        Tick(back, 38);
        Check(back.Hp == 76 && back.Mp == 75, "Guard incorrectly blocked an attack from behind");

        var cooldown = new BattleSimulation(config, false);
        cooldown.Tick(new CombatCommand(guard: true));
        Tick(cooldown, 55);
        cooldown.Tick(new CombatCommand(guard: true));
        Check(cooldown.Action == CombatAction.None && cooldown.GuardCooldownMs > 4000,
            "Guard restarted before its five-second cooldown");
        Tick(cooldown, 600);
        cooldown.Tick(new CombatCommand(guard: true));
        Check(cooldown.Action == CombatAction.Guard, "Guard did not become available after cooldown");
    }

    private static void CheckFixedRoomReplay(CombatConfig config)
    {
        var battle = new BattleSimulation(config, false);
        battle.Enemies[0].X = 360;
        for (int i = 0; i < 6; i++)
        {
            battle.Tick(new CombatCommand(basicAttack: true));
            Tick(battle, 75);
        }
        Check(battle.Phase == BattlePhase.RoomCleared && battle.Room == 0,
            "Fixed replay did not clear room one");
        Tick(battle, 110);
        Check(battle.Room == 1 && battle.Enemies.Length == 2, "Room two did not load after its transition");
        foreach (var enemy in battle.Enemies) { enemy.X = 360; enemy.Y = 500; }
        for (int i = 0; i < 5; i++)
        {
            battle.Tick(new CombatCommand(basicAttack: true));
            Tick(battle, 75);
        }
        Tick(battle, 110);
        Check(battle.Room == 2 && battle.Enemies[0].Definition.kind == "boss",
            "Boss room did not load after clearing both stone throwers");
        battle.Enemies[0].X = 360;
        for (int i = 0; i < 20; i++)
        {
            battle.Tick(new CombatCommand(basicAttack: true));
            Tick(battle, 75);
        }
        Check(battle.Phase == BattlePhase.RoomCleared, "Fixed replay did not defeat the boss");
        Tick(battle, 110);
        Check(battle.Phase == BattlePhase.Completed && HasEvent(battle, CombatEventType.Victory),
            "Fixed replay did not produce exactly one victory state");
        battle.ResetRun();
        Check(battle.Room == 0 && battle.X == 280 && battle.Y == 500 && battle.Hp == 100 &&
              battle.Enemies[0].Health == battle.Enemies[0].MaxHealth,
            "Completed replay reset leaked prior room state");
    }

    public static void Run(CombatConfig config)
    {
        CheckClock();
        CheckBasicAndReset(config);
        Check(Trace(config) == Trace(config), "Identical commands did not reproduce identical state");
        CheckWatcherLine(config);
        CheckThrowerLanding(config);
        CheckBossPhase(config);
        CheckWallStun(config);
        CheckChaseRules(config);
        CheckBreakRules(config);
        CheckGuardRules(config);
        CheckFixedRoomReplay(config);
    }
}
