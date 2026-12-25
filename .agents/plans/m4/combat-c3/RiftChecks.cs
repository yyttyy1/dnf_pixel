using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

// Fixed input traces only. No test mutates combat state or chooses commands from enemy AI.
public static class RiftChecks
{
    private static CombatConfig config;
    private static BattleSimulation sim;
    private static int frame;
    private static List<CombatEvent> log = new List<CombatEvent>();

    private static void Check(bool condition, string reason)
    {
        if (!condition) throw new Exception(sim.EncounterId + " tick=" + frame + " " + reason +
            $"; HP={sim.Hp}, MP={sim.Mp}, X={sim.X}, Y={sim.Y}, state={sim.Enemies[0].State}; " +
            string.Join(", ", log.Select(e => e.Type + ":" + e.Detail)));
    }

    private static void Room(string id, string branch = null, CombatBuild build = null)
    {
        sim = new BattleSimulation(config, true, build);
        sim.StartEncounter(id, branch);
        frame = 0;
        log.Clear();
    }

    private static void Until(int end, CombatCommand cmd = default)
    {
        while (frame < end)
        {
            sim.Tick(cmd);
            ++frame;
            while (sim.TryDrainEvent(out var evt)) log.Add(evt);
            Check(sim.Mp >= 0 && sim.Mp <= sim.MaxMp, "MP out of bounds");
        }
    }

    private static void Key(CombatCommand cmd) => Until(frame + 1, cmd);
    private static int Count(CombatEventType kind, string detail = null) =>
        log.Count(e => e.Type == kind && (detail == null || e.Detail == detail));

    private static void Posts()
    {
        Room("C3-01");
        Until(195);
        Check(sim.Enemies[0].IsInterruptible && sim.Mp == 100, "early pulse");
        Until(260); // 360 ms of player hit stun also suspends the enemy clock.
        Check(Count(CombatEventType.MpDrained) == 1 && sim.Mp == 64 && sim.Hp == 65 &&
              sim.Enemies[0].StateDurationMs == 1100, "single pulse");
        Room("C3-01");
        Until(48);
        Key(new CombatCommand(@break:true));
        Until(220);
        Check(Count(CombatEventType.Interrupted, "rift_ebb") == 1 && sim.Mp == 75 && sim.Hp == 100 &&
              sim.Enemies[0].State == EnemyState.Staggered && sim.Enemies[0].StateDurationMs == 1100, "break post");
        Room("C3-01");
        Until(48);
        Until(88, new CombatCommand(horizontal:-1));
        Until(220);
        Check(Count(CombatEventType.EnemyAttack) == 1 && sim.Mp == 100 && sim.Hp == 100, "walk outside ring");
        Console.WriteLine("PASS C3-01 1350 ms tell: stand HP/MP=65/64; S=100/75; exit=100/100; open=1100 ms");

        Room("C3-01", null, new CombatBuild {maxMp=19});
        Until(250);
        Check(sim.Mp == 0 && log.Single(e => e.Type == CombatEventType.MpDrained).Damage == 19, "overdraw");
        Until(275, new CombatCommand(horizontal:1));
        Key(new CombatCommand(basicAttack:true));
        Until(315);
        Check(sim.Mp == 8 && sim.Action == CombatAction.BasicAttack, "X did not restore MP");
        Key(new CombatCommand(chase:true));
        Check(sim.Action == CombatAction.BasicAttack && sim.Mp == 8, "low MP chase cancelled X");
        Until(350);
        Key(new CombatCommand(@break:true));
        Until(375);
        Check(Count(CombatEventType.ActionStarted) == 1 && sim.Mp == 8, "S started below 25");
        Console.WriteLine("PASS MP=19 -> 0 (actual drain 19) -> X=8; A and S rejected; no interrupted X");
    }

    private static void Hammer()
    {
        foreach (int facing in new[] {1, -1})
        {
            Room("C3-02");
            Until(106);
            Key(new CombatCommand(horizontal:facing, guard:true));
            Until(145);
            Check(sim.Hp == (facing == 1 ? 100 : 18) &&
                Count(CombatEventType.PerfectBlocked, "rift_hammer") == (facing == 1 ? 1 : 0), "hammer facing");
            if (facing == 1)
            {
                Check(sim.Enemies[1].StateDurationMs == 930 && sim.Enemies[0].IsWarning, "hammer timing");
                Until(245);
                Check(sim.Hp == 65 && sim.Mp == 64, "guard should not cancel second pulse");
            }
        }
        Room("C3-02");
        Until(12);
        Until(54, new CombatCommand(depth:-1));
        Until(145);
        Check(sim.Hp == 100 && Count(CombatEventType.EnemyAttack, "rift_hammer") == 1, "sidestep hammer");
        Console.WriteLine("PASS C3-02 front D / rear D / sidestep HP=100/18/100; pulse after D HP/MP=65/64");
    }

    private static void Banks()
    {
        foreach (int bank in new[] {-1, 1})
        foreach (int direction in new[] {-1, 1})
        {
            string branch = bank < 0 ? "C3-A" : "C3-B";
            Room("C3-03", branch, new CombatBuild {maxHp=560, maxMp=279, attackScale=7.5f});
            Until(24, new CombatCommand(horizontal:1));
            Until(68, new CombatCommand(depth:direction));
            Check(sim.OnDryBank(sim.Y) == (bank == direction), "wrong bank");
            Until(175);
            Check(sim.Enemies[0].CurrentAttack?.id == "rift_ebb" && sim.Enemies[2].CurrentAttack?.id == "rift_flood" &&
                sim.Enemies[0].WarningProgress > sim.Enemies[2].WarningProgress, "ambiguous post order");
            Until(305);
            Key(new CombatCommand(guard:true));
            Until(336);
            if (bank == direction)
                Check(Count(CombatEventType.EnemyAttack, "rift_flood") == 1 && sim.Mp == 279, "unsafe dry bank");
            else Check(Count(CombatEventType.MpDrained) > 0 && sim.Mp <= 243, "wet bank safe");
            Console.WriteLine($"PASS C3-03 {branch} Y={sim.Y:F1} MP={sim.Mp}, drains={Count(CombatEventType.MpDrained)}");
        }
    }

    private static void OpenGate(string branch = "C3-A", int side = -1, bool returnToCenter = true, float scale=8.4f)
    {
        Room("C3-04", branch, new CombatBuild {maxHp=633, maxMp=305, attackScale=scale});
        Until(48);
        Check(sim.Enemies[0].CurrentAttack?.id == "rift_flash" && !sim.Enemies[0].IsInterruptible, "missing feint");
        Until(90, new CombatCommand(depth:side));
        Until(115);
        if (returnToCenter) Until(157, new CombatCommand(depth:-side));
        Until(180);
        Check(sim.Enemies[0].CurrentAttack?.id == "rift_reflux" && sim.Enemies[0].IsInterruptible &&
              sim.Enemies[0].StateDurationMs == 1460 && sim.Hp == 633 && !sim.RingBell(), "main tell or bell bypass");
    }

    private static void Gate()
    {
        Room("C3-04", "C3-A", new CombatBuild {maxHp=633, maxMp=305});
        Until(48);
        Key(new CombatCommand(@break:true));
        Until(150);
        Check(sim.Mp == 305 && sim.BreakCooldownMs == 0 && Count(CombatEventType.BreakFailed) == 1 &&
              Count(CombatEventType.Interrupted) == 0 && sim.Hp == 585, "feint must resist S and refund");
        OpenGate();
        Key(new CombatCommand(@break:true));
        Until(365);
        Check(sim.Mp == 280 && sim.Hp == 633 && Count(CombatEventType.Interrupted, "rift_reflux") == 1 &&
              Count(CombatEventType.EnemyAttack, "rift_reflux") == 0 && sim.Enemies[0].StateDurationMs == 1800,
              "S must cancel long tell and expose boss");
        Console.WriteLine("PASS C3-04 feint resists S, refunds MP/CD; long tell interrupted HP/MP=633/280, open=1800 ms");
        OpenGate(scale:81.25f); // Edge fixture: the interrupt deals exactly half of max HP.
        Key(new CombatCommand(@break:true));
        Until(300);
        Check(sim.Enemies[0].Health == 1625 && Count(CombatEventType.EnteredPhase) == 1 &&
              sim.Enemies[0].State == EnemyState.Staggered && sim.Enemies[0].StateDurationMs == 1800,
              "half HP overwrote the interrupt opening");
        Console.WriteLine("PASS simultaneous S + half HP: one phase change, full 1800 ms stagger");
        OpenGate();
        Until(330);
        Key(new CombatCommand(guard:true));
        Until(400);
        Check(Count(CombatEventType.MpDrained) == 1 && sim.Hp == 517 && sim.Mp == 235 &&
              Count(CombatEventType.PerfectBlocked) == 0, "D suppressed flood");
        Console.WriteLine("PASS C3-04 D on wet lane HP/MP=517/235, single pulse");
        foreach (int bank in new[] {-1,1})
        foreach (int side in new[] {-1,1})
        {
            string branch = bank < 0 ? "C3-A" : "C3-B";
            OpenGate(branch, side, false);
            Until(410);
            Check(sim.Enemies[0].State == EnemyState.Recovering && sim.Enemies[0].StateDurationMs == 1800 &&
                  Count(CombatEventType.EnemyAttack, "rift_reflux") == 1 && sim.Hp == (bank == side ? 633 : 517) &&
                  sim.Mp == (bank == side ? 305 : 235), "wrong long surge bank");
            Console.WriteLine($"PASS C3-04 {branch} Y={sim.Y:F1} HP/MP={sim.Hp}/{sim.Mp}");
        }
    }

    private static void Retry()
    {
        OpenGate("C3-B", 1);
        foreach (var invalid in new[] {null, "C3-H1", "C4-A"})
        {
            try { sim.StartEncounter("C3-03", invalid); throw new Exception("invalid branch accepted"); }
            catch (ArgumentException) { }
            Check(sim.RiftBranch == "C3-B" && sim.EncounterId == "C3-04" && sim.Enemies[0].IsWarning,
                  "invalid branch mutated active fight");
        }
        var previous = sim.Enemies[0];
        sim.Tick(new CombatCommand(@break:true));
        sim.Tick(new CombatCommand(guard:true));
        Check(sim.BreakCooldownMs > 0 && sim.Mp == 280, "no pending cast");
        sim.RetryRoom();
        Check(!sim.TryDrainEvent(out _) && sim.ElapsedMs == 0 && sim.Mp == 305 && sim.Hp == 633 &&
              sim.BreakCooldownMs == 0 && sim.Action == CombatAction.None && sim.RiftBranch == "C3-B" &&
              sim.Enemies[0] != previous && sim.Enemies[0].CurrentAttack == null && sim.Enemies[0].AttackSequence == 0,
              "stale retry state");
        frame = 0;
        log.Clear();
        Until(48);
        Check(Count(CombatEventType.ActionStarted) == 0 && Count(CombatEventType.EnemyWarning, "rift_flash") == 1,
              "retry skipped feint or fired stale input");
        Until(5000);
        Check(sim.Phase == BattlePhase.Defeated && Count(CombatEventType.Defeated) == 1 &&
              Count(CombatEventType.Victory) == 0 && sim.Mp < sim.MaxMp, "expected defeat");
        sim.RetryRoom();
        Check(sim.RoomActive && sim.Hp == 633 && sim.Mp == 305 && sim.HurtMs == 0 && sim.RiftBranch == "C3-B" &&
              sim.Enemies[0].Health == 3250 && sim.Enemies[0].Phase == 1, "defeat retry");
        sim.StartEncounter("C1-01");
        Check(sim.RiftBranch == null && !sim.OnDryBank(582) && sim.Enemies[0].Definition.id == "watcher_guard",
              "branch leaked beyond C3");
        Console.WriteLine("PASS invalid branches rejected before mutation; cast/defeat retries clear events, MP/CD, sequence and queue; C1 clean");
    }

    private static void Skyfall(int[] entries)
    {
        const string skill = "swordsman_skyfall";
        foreach (int xp in entries)
        {
            var service = new ProgressionService(config, new ProfileStorage("fixture-" + xp + ".json"));
            service.AddExperience(service.Profile, xp);
            CombatBuild before = service.CreateBuild();
            Room("C3-04", "C3-A", before);
            Check(sim.GetSkillAvailability(skill) == SkillAvailability.Locked, "skyfall available early");
            Key(new CombatCommand(equippedSkillId:skill));
            Check(sim.Action == CombatAction.None && sim.Mp == sim.MaxMp, "skyfall bypass via command");
            try { new BattleSimulation(config, true, before, new[] {skill}); throw new Exception("accepted locked skyfall"); }
            catch (ArgumentException) { }
        }
        var control = new ProgressionService(config, new ProfileStorage("fixture-60.json"));
        control.AddExperience(control.Profile, 38906);
        sim = new BattleSimulation(config, true, control.CreateBuild(), new[] { skill });
        sim.Tick(new CombatCommand(equippedSkillId:skill));
        Check(sim.EquippedSkillId == skill && sim.Mp == sim.MaxMp - 46, "Lv60 control");
        Console.WriteLine("PASS 4 pre-C3-04 snapshots: skyfall command ignored + equip rejected; Lv60 control casts (-46 MP)");
    }

    private static void GateReplay()
    {
        var service = new ProgressionService(config, new ProfileStorage("replay.json"));
        service.AddExperience(service.Profile, 36869);
        Room("C3-04", "C3-A", service.CreateBuild());
        Until(40, new CombatCommand(horizontal:1));
        Until(72);
        Key(new CombatCommand(guard:true));
        Until(160);
        Key(new CombatCommand(@break:true));
        Until(250);
        for (int i = 0; i < 98; ++i) { Key(new CombatCommand(basicAttack:true)); Until(frame + 8); }
        Until(1187, new CombatCommand(horizontal:1));
        for (int i = 0; i < 125; ++i) { Key(new CombatCommand(basicAttack:true)); Until(frame + 8); }
        Until(2600);
        Console.WriteLine($"Replay: player HP={sim.Hp}, MP={sim.Mp}, boss HP={sim.Enemies[0].Health}; X={sim.X}, boss X={sim.Enemies[0].X}");
        Check(sim.Phase == BattlePhase.Completed && Count(CombatEventType.EnteredPhase) == 1 &&
              Count(CombatEventType.Interrupted, "rift_reflux") == 1 && Count(CombatEventType.Victory) == 1 &&
              Count(CombatEventType.RoomCleared, "C3-04") == 1, "single room finish");
        Console.WriteLine($"PASS C3-04 Lv{service.Profile.level} D/S/X, half phase once, clear/victory once, elapsed={sim.ElapsedMs:F0} ms");
    }

    public static void Run(CombatConfig input, int[] entries)
    {
        config = input;
        Posts();
        Hammer();
        Banks();
        Gate();
        Retry();
        Skyfall(entries);
        GateReplay();
    }
}
