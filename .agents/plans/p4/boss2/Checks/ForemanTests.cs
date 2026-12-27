using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;

// All controls go through the fixed tick. No teleport, HP assignment, clocks or private hooks.
public static class ForemanTests
{
    static BattleSimulation b;
    static CombatConfig cfg;
    static CombatEnemy Boss => b.MineForeman;
    static readonly List<CombatEvent> events = new List<CombatEvent>();
    static void Test(bool ok, string why)
    {
        if (!ok) throw new Exception($"{why}: {b.ElapsedMs:F0}ms HP={b.Hp} Y={b.Y} boss={Boss?.Health} {Boss?.State} {Boss?.CurrentAttack?.id} {Boss?.StateMs:F0}ms");
    }
    static void Begin(string branch="C2-A", CombatBuild build=null)
    {
        b = new BattleSimulation(cfg, true, build ?? new CombatBuild { maxHp=390, maxMp=221, attackScale=5.2f });
        b.StartEncounter("C2-04", branch);
        events.Clear();
    }
    static void Tick(CombatCommand c=default)
    {
        b.Tick(c);
        while (b.TryDrainEvent(out var e)) events.Add(e);
    }
    static void Wait(Func<bool> condition, int n=1200)
    {
        while (!condition() && n-->0 && !b.Finished) Tick();
        Test(condition(), "condition timed out");
    }
    static void WalkY(float y)
    {
        for (int i=0; Math.Abs(b.Y-y)>1 && i<200; ++i) Tick(new CombatCommand(depth: Math.Sign(y-b.Y)));
        Test(Math.Abs(b.Y-y)<=1, "missed lane");
    }
    static void Pin(string branch)
    {
        Begin(branch);
        Test(b.MineLinkActive && b.MinePinPresent, "missing initial link");
        WalkY(b.MinePinY);
        Wait(()=>Boss.IsWarning && b.Enemies[1].IsWarning);
        float target = Boss.TargetY;
        Test(b.MinePinLocked, "failed to bait hammer");
        WalkY(500);
        Test(Boss.TargetY==target && b.MinePinLocked, "unfair retarget");
        Wait(()=>b.MineExposed);
        Test(b.Hp==b.MaxHp && b.MineChainCut && !b.MineLinkActive && !b.MinePinPresent, "pin did not break cleanly");
        Test(b.Enemies[1].State==EnemyState.Staggered && Boss.Health==1739, "rear or recoil");
        Test(events.Count(e=>e.Detail=="mine.pin")==1 && Boss.StateDurationMs==2500, "double recoil");
        Wait(()=>Boss.IsWarning);
        Test(!b.MineLinkActive && !b.MineExposed, "shield returned");
        b.RetryRoom();
        Test(!b.MineChainCut && b.MinePinPresent && b.MineLinkActive && !b.MineVenting, "dirty retry");
    }
    static void ReachHeat(bool stay = false)
    {
        Begin();
        for (int i=0; i<5000 && Boss.Phase<2; ++i) Tick(BattlePilot.Next(b,i));
        Test(Boss.Phase==2 && !b.Enemies[1].IsAlive && !b.MinePinPresent, "phase transition");
        Wait(()=>Boss.IsWarning);
        float aim = Boss.TargetY;
        if (!stay) WalkY(aim<=500 ? aim+50 : aim-50);
        Wait(()=>b.MineVenting);
        Test(b.MineInnerVent==stay && b.MineVentHits(b.Y) && Boss.TargetY==aim, "vent target");
        Test(b.MineVentHits(aim+36)==stay && b.MineVentHits(aim-36.1f)!=stay, "inner/outer boundary");
        events.Clear();
    }
    static void Response(string tactic)
    {
        ReachHeat();
        float hp=b.Hp, before=Boss.Health;
        if (tactic=="safe") WalkY(Boss.TargetY);
        if (tactic=="jump" || tactic=="block" || tactic=="perfect" || tactic=="back")
        {
            int lead = tactic=="perfect" || tactic=="back" ? 80 : 235;
            Wait(()=>Boss.StateDurationMs-Boss.StateMs<=lead);
            int face = Math.Sign(Boss.X-b.X) * (tactic=="back" ? -1 : 1);
            Tick(new CombatCommand(face,guard:tactic!="jump",jump:tactic=="jump"));
        }
        Wait(()=>!b.MineVenting);
        bool struck=tactic=="idle" || tactic=="back", won=tactic=="jump" || tactic=="perfect";
        Test(hp-b.Hp==(struck?45:0), tactic+" damage");
        Test(b.MineExposed==won && before-Boss.Health==(won?148:0), tactic+" bonus");
        Test(events.Count(e=>e.Type==CombatEventType.EnemyAttack && e.Detail=="mine_vent")==1, "vent pulse count");
        if (tactic=="perfect") Test(events.Any(e=>e.Type==CombatEventType.PerfectBlocked), "missing parry");
        if (tactic=="block") Test(events.Any(e=>e.Type==CombatEventType.Blocked), "missing block");
        if (tactic=="safe")
        {
            Wait(()=>b.MineVenting);
            Test(b.MineInnerVent && b.MineVentHits(b.Y) && !b.MineVentHits(Boss.TargetY+37), "no reversal");
        }
        b.RetryRoom();
        Test(!b.MineVenting && !b.MineInnerVent && !b.MineExposed && b.MineLinkActive && !b.TryDrainEvent(out _), "dirty vent retry");
    }
    public static void Run(CombatConfig c)
    {
        cfg=c;
        Pin("C2-A"); Pin("C2-B");
        Begin();
        for (int tick=0;tick<69;tick++) Tick(new CombatCommand(horizontal:1));
        Tick(new CombatCommand(@break:true));
        Wait(()=>Boss.State==EnemyState.Staggered);
        Test(!b.MineChainCut && !b.MineExposed && events.Any(e=>e.Type==CombatEventType.Interrupted && e.Detail=="mine_hammer"), "break");
        foreach (string s in new[]{"safe","idle","jump","perfect","block","back"}) Response(s);
        ReachHeat(true);
        var hp = b.Hp;
        WalkY(Boss.TargetY>=500 ? Boss.TargetY-55 : Boss.TargetY+55);
        Wait(()=>!b.MineVenting);
        Test(hp==b.Hp, "stationary player: failed to escape vent");
        Begin(); Wait(()=>b.Finished,7200);
        Test(b.Phase==BattlePhase.Defeated && events.All(e=>e.Type!=CombatEventType.Victory), "inactivity rewarded");
        b.StartRoom(1);
        Test(Boss==null && !b.MineLinkActive && !b.MineVenting && !b.MinePinPresent, "state leaked to old room");
        Console.WriteLine("PASS two branch baits, chain, break, jump, front/back guards, perfect, vent damage, lane inversion, defeat, reset");
    }
    public static void RunPreset(string key, float hp, float attack, float reduction, float taken)
    {
        float minHp=hp;
        int wins=0, vents=0;
        for (int late=0;late<=24;late+=2)
        {
            Begin("C2-"+key.Split('/')[1],new CombatBuild{ maxHp=hp, maxMp=221, attackScale=attack, damageReductionPercent=reduction, damageTakenPercent=taken });
            for (int t=0; t<120*90 && !b.Finished; ++t) Tick(t<late? default : BattlePilot.Next(b,t-late));
            if (b.Phase==BattlePhase.Completed) wins++;
            vents+=events.Count(e=>e.Type==CombatEventType.EnemyWarning && e.Detail=="mine_vent");
            minHp=Math.Min(minHp,b.Hp);
        }
        Console.WriteLine($"{key} {wins}/13 wins; min HP {minHp:0.0}; vents {vents}");
        Test(wins==13, "regression on recorded loadout "+key);
    }
}
