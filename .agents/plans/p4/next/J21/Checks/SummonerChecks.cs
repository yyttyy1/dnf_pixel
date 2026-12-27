using System;
using DnfPixel.Combat;

internal static partial class Check
{
    // One stationary target, no incoming damage: isolate command ownership and cooldowns.
    static BattleSimulation Mage(int mana = 100)
    {
        var b = Room(mana);
        b.EnableSummoner();
        b.Enemies[0].X = b.X + 48;
        b.Enemies[0].Y = b.Y;
        b.Enemies[0].Health = 10000;
        return b;
    }

    static void NoSword(BattleSimulation b, string key)
    {
        Need(b.Action != CombatAction.Chase && b.Action != CombatAction.Break &&
            b.Action != CombatAction.Guard && !b.Traversing, key + " invoked a sword action");
    }

    static void CostsAndIdle()
    {
        var fox = Mage();
        fox.Tick(new CombatCommand(chase: true));
        Need(fox.Summon.IsActive(0) && !fox.Summon.IsActive(1) && !fox.Summon.IsActive(2) &&
            fox.Mp == 68, "A fox pact cost");
        NoSword(fox, "A");
        Wait(fox, 120);
        float hp = fox.Enemies[0].Health;
        int bond = fox.Summon.Bond;
        Need(hp == 10000 && bond == 0, "initial fox pact issued an attack");
        Wait(fox, 360);
        Need(fox.Enemies[0].Health == hp && fox.Summon.Bond == bond && fox.Mp == 68,
            "an idle fox attacked or restored mana");
        fox.Tick(new CombatCommand(chase: true));
        Need(fox.Mp == 48 && fox.Summon.FoxCooldown == 480, "fox pursuit cost or cooldown");
        NoSword(fox, "AA");
        Wait(fox, 120);
        Need(fox.Enemies[0].Health < hp && fox.Summon.Bond == 20, "manual fox attack missed stationary target");
        fox.Tick(new CombatCommand(chase: true));
        Need(fox.Mp == 48 && fox.Summon.FoxCooldown == 359, "fox double spend during cooldown");

        var owl = Mage();
        owl.Tick(new CombatCommand(@break: true));
        Need(owl.Summon.IsActive(1) && owl.Mp == 75 && owl.Summon.OwlCooldown == 960,
            "S must summon and intercept for a single 25 MP fee");
        NoSword(owl, "S");
        Wait(owl, 120);
        Need(owl.Enemies[0].Health < 10000 && owl.Summon.Bond == 20, "first owl cast failed to intercept");
        owl.Tick(new CombatCommand(@break: true));
        Need(owl.Mp == 75 && owl.Summon.OwlCooldown == 839, "owl bypassed cooldown");

        var stone = Mage();
        stone.Tick(new CombatCommand(guard: true));
        Need(stone.Mp == 78 && stone.Summon.IsActive(2) && stone.Summon.Ward == 0,
            "D must create a stone pact, not open a ward");
        NoSword(stone, "D");
        foreach (var pair in new[] { (31, new CombatCommand(chase: true)),
            (24, new CombatCommand(@break: true)), (21, new CombatCommand(guard: true)) })
        {
            var poor = Mage(pair.Item1);
            poor.Tick(pair.Item2);
            Wait(poor, 120);
            Need(poor.Mp == poor.MaxMp && poor.Summon.FoxCooldown == 0 && poor.Summon.OwlCooldown == 0 &&
                !poor.Summon.IsActive(0) && !poor.Summon.IsActive(1) && !poor.Summon.IsActive(2),
                "partial cast with insufficient MP: " + pair.Item1);
        }

        var team = Mage();
        team.Tick(new CombatCommand(chase: true));
        Wait(team, 120);
        team.Tick(new CombatCommand(@break: true));
        Wait(team, 120);
        team.Tick(new CombatCommand(guard: true));
        Wait(team, 120);
        Need(team.Summon.IsActive(0) && team.Summon.IsActive(1) && team.Summon.IsActive(2), "three pacts");
        hp = team.Enemies[0].Health;
        bond = team.Summon.Bond;
        Wait(team, 1800);
        Need(team.Enemies[0].Health == hp && team.Summon.Bond <= bond && team.RoomActive &&
            !team.Summon.IsActive(0) && !team.Summon.IsActive(1) && !team.Summon.IsActive(2),
            "uncommanded team dealt damage or auto-renewed");
        Console.WriteLine("A/S/D: manual orders, pact costs, no idle damage, cooldowns, insufficient mana");
    }

    static void MobilityAndWard()
    {
        var b = Mage();
        b.Tick(new CombatCommand(jump: true));
        Need(b.IsJumping && !b.Windborne && b.Summon.Ward == 0, "C normal jump");
        Wait(b, 70);
        b.Tick(new CombatCommand(updraft: true, jump: true));
        Need(b.IsJumping && b.Windborne && b.Summon.Ward == 0, "Q+C updraft jump");
        Wait(b, 100);
        float before = b.X, hp = b.Enemies[0].Health;
        b.Tick(new CombatCommand(traverse: true, traverseX: 1));
        Need(b.Summon.Blink > 0 && b.Summon.BlinkCooldown > 0 && !b.Traversing, "E blink");
        Wait(b, 30);
        Need(b.X > before && b.X <= BattleSimulation.Right && b.Enemies[0].Health == hp,
            "blink must relocate without a crossing strike");
        before = b.X;
        b.Tick(new CombatCommand(traverse: true, traverseX: -1));
        Wait(b, 30);
        Need(b.X == before, "blink repeated during cooldown");
        b.Tick(new CombatCommand(ward: true));
        Need(!b.IsJumping && b.Summon.Ward > 0, "Z ward");
        Wait(b, 108);
        Need(b.Summon.Ward == 0, "ward outlived 0.9 s");
        b.Tick(new CombatCommand(ward: true));
        Need(b.Summon.Ward == 0, "ward cooldown bypassed");
        Console.WriteLine("C/Q/E/Z: independent jump, enhanced jump, non-damaging blink, ward");
    }

    static void Hold(BattleSimulation b, SummonHold key, int ticks)
    {
        for (int i = 0; i < ticks; ++i) b.Tick(new CombatCommand(held: key));
    }

    static BattleSimulation Charged()
    {
        var b = Mage();
        b.Tick(new CombatCommand(chase: true));
        Wait(b, 90);
        for (int i = 1; i <= 9; ++i)
        {
            float before = b.Enemies[0].Health;
            b.Tick(new CombatCommand(basicAttack: true));
            Wait(b, 90);
            Need(b.Enemies[0].Health < before && b.Summon.Bond == Math.Min(100, i * 12), "hand strike " + i);
        }
        return b;
    }

    static void Resonance()
    {
        var start = new CombatCommand(basicAttack: true, held: SummonHold.Attack);
        var b = Charged();
        float hp = b.Enemies[0].Health;
        b.Tick(start);
        Hold(b, SummonHold.Attack, 34);
        Need(b.Summon.Bond == 100 && b.Summon.Burst == 0 && b.Enemies[0].Health == hp, "early X combo");
        b.Tick(default);
        Wait(b, 90);
        Need(b.Summon.Bond == 100 && b.Summon.Burst == 0 && b.Enemies[0].Health < hp,
            "35 tick release did not resolve as a hand strike");
        hp = b.Enemies[0].Health;
        b.Tick(start);
        Hold(b, SummonHold.Attack, 35);
        Need(b.Summon.Bond == 0 && b.Summon.Burst > 0, "36 tick hold did not confirm combo");
        Hold(b, SummonHold.Attack, 90);
        Need(b.Enemies[0].Health < hp, "combo missed stationary target");
        hp = b.Enemies[0].Health;
        Wait(b, 90);
        Need(b.Enemies[0].Health == hp && b.Summon.Bond == 0, "combo release also caused a hand strike");

        b = Charged();
        hp = b.Enemies[0].Health;
        b.Tick(start);
        Hold(b, SummonHold.Attack, 34);
        b.ClearPendingInput();
        Hold(b, SummonHold.Attack, 45);
        Wait(b, 90);
        Need(b.Summon.Bond == 100 && b.Enemies[0].Health == hp && b.Summon.Burst == 0,
            "held X survived clear or fired on recovered focus");
        Console.WriteLine("X: nine hand attacks, 35-tick release, 36-tick combo, no double cast or stale press");
    }

    static void WardBoundary(int tick, CombatEventType expected)
    {
        // Keep the enemy waiting, then place an actual one-shot area attack on the required simulation tick.
        var b = new BattleSimulation(config, true);
        b.StartEncounter("C1-01");
        b.EnableSummoner();
        foreach (var e in b.Enemies) { e.State = EnemyState.Recovering; e.StateDurationMs = 5000; }
        if (tick > 1)
        {
            b.Tick(new CombatCommand(ward: true));
            Wait(b, tick - 2);
        }
        var foe = b.Enemies[0];
        foe.X = b.X + 48; foe.Y = b.Y;
        foe.CurrentAttack = config.EnemyAttack("thrower_stone");
        foe.TargetX = b.X; foe.TargetY = b.Y;
        foe.State = EnemyState.Attacking;
        foe.StateMs = 0; foe.StateDurationMs = foe.CurrentAttack.activeMs;
        foe.AttackResolved = false;
        b.Tick(new CombatCommand(ward: tick == 1));
        int outcomes = 0;
        while (b.TryDrainEvent(out var e))
            if (e.Type == CombatEventType.PerfectBlocked || e.Type == CombatEventType.Blocked ||
                e.Type == CombatEventType.PlayerHurt)
            {
                Need(e.Type == expected, $"ward tick {tick}: {e.Type} instead of {expected}");
                ++outcomes;
            }
        Need(outcomes == 1 && (b.Hp < b.MaxHp) == (expected == CombatEventType.PlayerHurt),
            $"ward tick {tick}: missing or duplicate impact");
    }

    static BattleSimulation RenewWindow()
    {
        var b = Mage();
        b.Tick(new CombatCommand(chase: true));
        Wait(b, 1250);
        Need(b.Summon.Life(0) > 100 && b.Summon.Life(0) <= 360, "expected 13 s pact, last 3 s renewal");
        return b;
    }

    static void RenewalAndReset()
    {
        var b = RenewWindow();
        var start = new CombatCommand(chase: true, held: SummonHold.Fox);
        int old = b.Summon.Life(0);
        b.Tick(start);
        Hold(b, SummonHold.Fox, 34);
        Need(b.Mp == 68 && b.Summon.Life(0) < old, "renewed or attacked before hold threshold");
        Hold(b, SummonHold.Fox, 1);
        Need(b.Summon.Life(0) > 1500 && b.Mp == 36 && b.Summon.FoxCooldown == 0, "36-tick renewal");
        Hold(b, SummonHold.Fox, 60);
        Wait(b, 60);
        Need(b.Mp == 36 && b.Summon.FoxCooldown == 0, "renewal release also cast pursuit");
        b = RenewWindow();
        b.Tick(start);
        Hold(b, SummonHold.Fox, 12);
        b.ClearPendingInput();
        Hold(b, SummonHold.Fox, 50);
        Wait(b, 60);
        Need(b.Mp == 68 && b.Summon.Life(0) < 360 && b.Summon.FoxCooldown == 0,
            "pause/focus clear failed to cancel held renewal");
        b.Tick(start);
        Hold(b, SummonHold.Fox, 10);
        b.Tick(default);
        Need(b.Summon.FoxCooldown > 0 && b.Mp == 48 && b.Summon.Life(0) < 360,
            "short hold inside renewal window must remain pursuit");
        Wait(b, 120);
        b.Tick(new CombatCommand(ward: true));
        b.RetryRoom();
        Hold(b, SummonHold.Fox, 60);
        Need(b.Mp == b.MaxMp && b.Hp == b.MaxHp && b.Summon.Bond == 0 && b.Summon.Ward == 0 &&
            !b.Summon.IsActive(0) && b.Summon.FoxCooldown == 0 && b.Summon.BlinkCooldown == 0,
            "retry retained pact, cooldown or held key");
        Console.WriteLine("Renewal: 35/36 ticks, short release, no replay after input clear or retry");
    }

    static void CheckSummoner()
    {
        CostsAndIdle();
        MobilityAndWard();
        WardBoundary(1, CombatEventType.PerfectBlocked);
        WardBoundary(18, CombatEventType.PerfectBlocked);
        WardBoundary(19, CombatEventType.Blocked);
        WardBoundary(108, CombatEventType.Blocked);
        WardBoundary(109, CombatEventType.PlayerHurt);
        Console.WriteLine("Ward: actual enemy hits at ticks 1/18/19/108/109");
        Resonance();
        RenewalAndReset();
    }
}
