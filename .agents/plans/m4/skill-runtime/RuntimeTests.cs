using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

public static class RuntimeTests
{
    const string Wind = "swordsman_whirlwind", Parry = "swordsman_parry";
    const string Sky = "swordsman_skyfall", Storm = "swordsman_edge_storm";
    static CombatConfig config;
    static CombatBuild learned;

    static void Check(bool value, string why)
    {
        if (!value) throw new InvalidOperationException(why);
    }

    static void Near(float got, float expected, string why) =>
        Check(Math.Abs(got - expected) < .01f, $"{why}: expected {expected}, got {got}");

    static void Wait(BattleSimulation b, int count)
    {
        for (int i = 0; i < count; ++i) b.Tick(default);
    }

    static CombatCommand Press(string id) => new CombatCommand(equippedSkillId: id);

    static List<CombatEvent> Drain(BattleSimulation b)
    {
        var result = new List<CombatEvent>();
        while (b.TryDrainEvent(out var e)) result.Add(e);
        return result;
    }

    static BattleSimulation Battle(bool ai, params string[] ids) =>
        new BattleSimulation(config, ai, learned, ids);

    // Force only the opening state. Actual incoming damage runs through EnemyBrain and ResolveArea.
    static void Incoming(BattleSimulation b, bool fromBehind = false, int index = 0)
    {
        CombatEnemy e = b.Enemies[index];
        e.X = b.X + (fromBehind ? -40 : 40);
        e.Y = b.Y;
        e.TargetX = b.X;
        e.TargetY = b.Y;
        e.State = EnemyState.Attacking;
        e.StateMs = 0;
        e.CurrentAttack = config.EnemyAttack("thrower_stone");
        e.StateDurationMs = e.CurrentAttack.activeMs;
        e.AttackResolved = false;
    }

    static void Guard(BattleSimulation b)
    {
        Incoming(b);
        b.Tick(new CombatCommand(guard: true));
        Check(Drain(b).Count(e => e.Type == CombatEventType.PerfectBlocked) == 1, "missing perfect block");
        Wait(b, 48);
        Check(b.Action == CombatAction.Guard && b.SegmentId == "recovery", "guard ended before tick 50");
        b.Tick(default);
        Check(b.Action == CombatAction.None && b.GetSkillCooldownMs(Parry) == 0, "automatic parry");
    }

    static void CheckCast(string id, int mp, int cd, int dx, int total, int stop, int[] ticks, int[] damages)
    {
        var build = learned.Clone();
        build.cooldownScale = .75f;
        build.attackScale = 1.25f;
        var b = new BattleSimulation(config, id == Parry, build, new[] { id });
        b.StartRoom(1);
        if (id == Parry) Guard(b);
        CombatEnemy target = b.Enemies[0];
        target.X = b.X + dx;
        target.Y = b.Y;
        target.State = EnemyState.Warning;
        target.CurrentAttack = config.EnemyAttack("thrower_stone");
        target.StateDurationMs = 20000;
        target.StateMs = 0;
        b.Enemies[1].State = EnemyState.Dead;
        float before = b.Mp;
        int n = 0, hits = 0, starts = 0;
        do
        {
            ++n;
            b.Tick(n == 1 ? Press(id) : default);
            if (n == 1)
            {
                Check(b.EquippedSkillId == id && b.Action == CombatAction.EquippedSkill, "no start " + id);
                Near(b.GetSkillCooldownMs(id), cd * .75f - BattleSimulation.TickMs, "scaled cooldown");
            }
            Near(b.Mp, before - mp, id + " MP");
            foreach (var e in Drain(b))
            {
                if (e.Type == CombatEventType.ActionStarted && e.Detail == id) ++starts;
                if (e.Type != CombatEventType.Hit) continue;
                Check(e.Detail == id && hits < ticks.Length && ticks[hits] == n, id + " hit tick " + n);
                Near(e.Damage, damages[hits++] * 1.25f, id + " hit damage");
            }
            Check(n <= 150, "cast hung " + id);
        } while (b.Action != CombatAction.None);
        Check(starts == 1 && hits == ticks.Length && n == total, $"{id}: {starts} starts, {hits} hits, {n} ticks");
        Near(target.MaxHealth - target.Health, damages.Sum() * 1.25f, id + " target health");
        Check(target.IsInterruptible, id + " wrongly broke a warning");
        Near(b.GetSkillCooldownMs(id), cd * .75f - n * BattleSimulation.TickMs + stop, id + " hitstop");
        Check(b.GetSkillAvailability(id) == SkillAvailability.Cooldown, "cooldown state");
        b.Tick(Press(id));
        Check(b.Action == CombatAction.None && b.Mp == before - mp, id + " repeated on cooldown");
        Console.WriteLine($"PASS {id}: hits={string.Join(",", ticks)} end={n} MP=-{mp} CD={cd}x0.75 stop={stop}");
    }

    static BattleSimulation Riposte()
    {
        var build = learned.Clone();
        build.attackScale = 1; // Keep the Lv1 target alive for post-attack eligibility checks.
        var b = new BattleSimulation(config, true, build, new[] { Parry, Wind });
        b.StartRoom(1);
        b.Enemies[1].State = EnemyState.Dead;
        return b;
    }

    static void CheckWindow()
    {
        foreach (int delay in new[] { 0, 35, 36, 37 })
        {
            var b = Riposte();
            Guard(b);
            Check(b.GetSkillAvailability(Parry) == SkillAvailability.Ready, "full window not granted");
            Wait(b, delay);
            b.Tick(Press(Parry));
            Check((b.EquippedSkillId == Parry) == (delay < 36), "window boundary tick " + delay);
            Near(b.Mp, b.MaxMp - (delay < 36 ? 12 : 0), "boundary cost");
        }

        // First input opportunity after guard tick 50: a 10-tick (83.33 ms) buffer survives; 11 does not.
        foreach (int lead in new[] { 1, 10, 11 })
        {
            var b = Riposte();
            Incoming(b);
            b.Tick(new CombatCommand(guard: true));
            Wait(b, 49 - lead);
            b.Tick(Press(Parry));
            Wait(b, lead - 1);
            Check(b.Action == CombatAction.None && b.Mp == b.MaxMp && b.GuardCooldownMs > 4500,
                "guard tail cancelled or cast early");
            b.Tick(default);
            Check((b.EquippedSkillId == Parry) == (lead <= 10), "tail buffer lead " + lead);
        }

        foreach (string mode in new[] { "normal", "mixed", "rear", "clearEarly", "pause", "hurt", "jump", "attack", "skill" })
        {
            var b = Riposte();
            if (mode != "normal") Incoming(b);
            b.Tick(new CombatCommand(guard: true));
            Wait(b, 21);
            if (mode == "normal" || mode == "mixed" || mode == "rear") Incoming(b, mode == "rear");
            if (mode == "clearEarly") b.ClearPendingInput();
            Wait(b, 28);
            if (mode == "normal" || mode == "mixed")
                Check(Drain(b).Any(e => e.Type == CombatEventType.Blocked), "normal block not exercised");
            if (mode == "pause") b.ClearPendingInput();
            if (mode == "hurt") { Incoming(b); b.Tick(default); }
            if (mode == "jump") b.Tick(new CombatCommand(jump: true));
            if (mode == "attack") b.Tick(new CombatCommand(basicAttack: true, equippedSkillId: Parry));
            if (mode == "skill") b.Tick(Press(Wind));
            if (mode == "rear" || mode == "hurt") Check(b.HurtMs > 0, mode + " hit missing");
            if (mode == "attack") Check(b.Action == CombatAction.BasicAttack, "old action priority");
            if (mode == "skill") Check(b.EquippedSkillId == Wind, "other skill failed");
            if (mode == "jump") Check(b.IsJumping, "jump failed");
            if (mode == "normal" || mode == "mixed" || mode == "clearEarly" || mode == "pause")
                Check(b.GetSkillAvailability(Parry) == SkillAvailability.NeedsPerfectBlock, "unexpected grant: " + mode);
            b.Tick(Press(Parry));
            Wait(b, 100);
            Check(b.GetSkillAvailability(Parry) == SkillAvailability.NeedsPerfectBlock &&
                  b.GetSkillCooldownMs(Parry) == 0, "parry eligibility leaked: " + mode);
        }
        Console.WriteLine("PASS parry: 0/35 allowed, 36/37 expired; tail 1/10 accepted, 11 rejected; 9 invalidation paths");
    }

    static void CheckInterrupt()
    {
        foreach (string id in new[] { Wind, Parry, Sky, Storm })
        {
            var b = Battle(true, id);
            b.StartRoom(1);
            b.Enemies[1].State = EnemyState.Dead;
            if (id == Parry) Guard(b);
            b.Tick(Press(id));
            Check(b.EquippedSkillId == id, "nothing to interrupt");
            Incoming(b);
            b.Tick(default);
            float cost = config.Skill(id).mp;
            Near(b.Mp, b.MaxMp - cost, id + " charged on interruption");
            Check(b.Action == CombatAction.None && b.EquippedSkillId == null && b.HurtMs > 0 &&
                  b.GetSkillCooldownMs(id) > 4900, "interruption reset cooldown or kept casting: " + id);
            Wait(b, 120);
            var events = Drain(b);
            Check(events.Count(e => e.Type == CombatEventType.Interrupted && e.TargetId == "player" &&
                e.Detail == id) == 1 && !events.Any(e => e.Type == CombatEventType.Hit), "interruption event " + id);
            b.RetryRoom();
            Check(b.Room == 1 && b.Mp == b.MaxMp && b.Hp == b.MaxHp && b.HurtMs == 0 &&
                b.GetSkillCooldownMs(id) == 0 && !Drain(b).Any(), "retry leaked state: " + id);
            Check(b.GetSkillAvailability(id) == (id == Parry ? SkillAvailability.NeedsPerfectBlock :
                SkillAvailability.Ready), "retry eligibility: " + id);
        }
        var setup = learned.Clone();
        setup.attackScale = 1;
        var partial = new BattleSimulation(config, true, setup, new[] { Storm });
        partial.StartRoom(1);
        var target = partial.Enemies[0];
        target.X = partial.X + 110;
        target.Y = partial.Y;
        target.State = EnemyState.Recovering;
        target.StateDurationMs = 2000;
        partial.Tick(Press(Storm));
        Wait(partial, 36);
        Near(target.MaxHealth - target.Health, 11, "first wave");
        Incoming(partial, false, 1);
        partial.Tick(default);
        Wait(partial, 100);
        Near(target.MaxHealth - target.Health, 11, "interrupted later waves");
        Check(Drain(partial).Count(e => e.Type == CombatEventType.Hit) == 1, "ghost hit after partial cast");
        Console.WriteLine("PASS four player interruptions, partial storm, cost retained, no delayed hits, retry reset");
    }

    static void CheckLoadout()
    {
        var locked = new BattleSimulation(config, false);
        Check(locked.GetSkillAvailability(Storm) == SkillAvailability.Locked, "M1 unlock bypass");
        foreach (string[] invalid in new[] { new[] { Wind, Wind }, new[] { "skill." + Sky },
            new[] { "swordsman_guard" }, new[] { Sky, Wind, Parry, Storm }, new[] { Storm } })
        {
            bool rejected = false;
            try { new BattleSimulation(config, false, invalid[0] == Storm ? null : learned, invalid); }
            catch (ArgumentException) { rejected = true; }
            Check(rejected, "accepted invalid loadout " + string.Join(",", invalid));
        }
        var ids = new[] { null, Sky, Wind };
        var build = learned.Clone();
        var b = new BattleSimulation(config, false, build, ids);
        ids[1] = Storm;
        build.maxMp = 1;
        b.Tick(Press(Storm));
        Check(b.Action == CombatAction.None && b.GetSkillAvailability(Storm) == SkillAvailability.NotEquipped,
            "external array mutation");
        b.Tick(new CombatCommand(equippedSkillId: Wind, secondSkillId: Storm, thirdSkillId: Sky));
        Check(b.EquippedSkillId == Sky && b.Mp == learned.maxMp - 46, "snapshot/order");
        var poor = learned.Clone();
        poor.maxMp = 32;
        b = new BattleSimulation(config, false, poor, new[] { Parry, Sky, Wind });
        Check(b.GetSkillAvailability(Sky) == SkillAvailability.LowMp, "MP gate");
        b.Tick(new CombatCommand(equippedSkillId: Wind, secondSkillId: Sky, thirdSkillId: Parry));
        Check(b.EquippedSkillId == Wind && b.Mp == 0 && b.GetSkillCooldownMs(Sky) == 0 &&
              b.GetSkillCooldownMs(Parry) == 0, "first legal slot / equal cost");
        Wait(b, 100);
        Check(b.Mp == 0 && b.GetSkillCooldownMs(Wind) > 5000 && !Drain(b).Any(e => e.Type == CombatEventType.Hit),
            "whiff refunded");
        Console.WriteLine("PASS loadout validation, cloned build, simultaneous intents, exact MP, whiff");
    }

    static void CheckRooms()
    {
        var b = Battle(false, Sky, Wind);
        b.Enemies[0].X = b.X + 116;
        b.Tick(Press(Sky));
        Wait(b, 101);
        Check(b.Phase == BattlePhase.RoomCleared && b.GetSkillAvailability(Sky) == SkillAvailability.Inactive,
            "ordinary transition not reached");
        float remaining = b.GetSkillCooldownMs(Sky);
        for (int i = 0; i < 110 && b.Room == 0; ++i) b.Tick(Press(Wind));
        Check(b.Room == 1 && b.Mp == b.MaxMp - 46 && b.GetSkillCooldownMs(Sky) == remaining,
            "ordinary transition reset resources");
        b.Tick(default);
        Check(b.Action == CombatAction.None, "transition buffered input");
        b.Tick(Press(Wind));
        Wait(b, 70);
        b.Tick(Press(Sky));
        b.RetryRoom();
        b.Tick(default);
        Check(b.Room == 1 && b.Action == CombatAction.None && b.Mp == b.MaxMp &&
            b.GetSkillCooldownMs(Sky) == 0 && b.GetSkillCooldownMs(Wind) == 0, "retry queued input");
        var p = Riposte();
        Guard(p);
        p.RetryRoom();
        p.Tick(Press(Parry));
        Check(p.Action == CombatAction.None && p.Mp == p.MaxMp && p.GuardCooldownMs == 0, "retry carried parry");
        Guard(p);
        p.ResetRun();
        p.Tick(Press(Parry));
        Check(p.Room == 0 && p.Action == CombatAction.None && p.Mp == p.MaxMp, "run reset carried parry");
        Console.WriteLine("PASS ordinary transition carries MP/CD only, retry clears queued input, reset clears parry");
    }

    static void CheckGeometry()
    {
        var build = learned.Clone();
        build.attackScale = 1;
        var b = new BattleSimulation(config, false, build, new[] { Sky, Wind, Storm });
        b.StartRoom(1);
        var left = b.Enemies[0];
        var right = b.Enemies[1];
        left.X = b.X - 110;
        right.X = b.X + 110;
        left.Y = right.Y = b.Y;
        b.Tick(Press(Storm));
        Wait(b, 35);
        b.Tick(new CombatCommand(horizontal: -1));
        Wait(b, 80);
        Near(right.MaxHealth - right.Health, 11, "first facing");
        Near(left.MaxHealth - left.Health, 29, "new facing");
        Near(b.X, 280, "moved mid storm");
        left.X = b.X - 30;
        right.X = b.X - 110;
        right.Y = b.Y + 33;
        b.Tick(Press(Sky));
        Wait(b, 100);
        Near(left.MaxHealth - left.Health, 29, "sky near blind spot");
        Near(right.MaxHealth - right.Health, 11, "depth 33 hit");
        right.X = b.X + 45;
        right.Y = b.Y + 32;
        b.Tick(Press(Wind));
        Wait(b, 100);
        Near(left.MaxHealth - left.Health, 51, "front double sweep");
        Near(right.MaxHealth - right.Health, 33, "rear double sweep, depth 32");
        Wait(b, 640);
        Check(b.GetSkillAvailability(Wind) == SkillAvailability.Ready && b.GetSkillCooldownMs(Storm) > 0,
            "independent cooldowns");
        b.Tick(Press(Wind));
        Check(b.EquippedSkillId == Wind && b.Mp == b.MaxMp - 170, "recast after cooldown");
        Console.WriteLine("PASS per-wave facing, depth 32/33, sky blind spot, front/rear double sweep, recast");
    }

    public static void Run(CombatConfig data)
    {
        config = data;
        var service = new ProgressionService(config, new ProfileStorage("isolated-profile.json"));
        service.AddExperience(service.Profile, 62388);
        learned = service.CreateBuild();
        Check(service.Profile.level == 80 && learned.HasUnlockedSkill(Storm), "real Lv80 snapshot missing");
        CheckCast(Wind, 32, 6000, -40, 83, 70, new[] { 26, 51 }, new[] { 10, 12 });
        CheckCast(Parry, 12, 5000, 40, 42, 45, new[] { 13 }, new[] { 16 });
        CheckCast(Sky, 46, 10000, 116, 102, 85, new[] { 53 }, new[] { 34 });
        CheckCast(Storm, 60, 14000, 110, 115, 95, new[] { 32, 54, 76 }, new[] { 11, 13, 16 });
        CheckWindow();
        CheckInterrupt();
        CheckLoadout();
        CheckRooms();
        CheckGeometry();
    }
}
