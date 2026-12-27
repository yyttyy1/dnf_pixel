using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;
using static Accounts;

internal static class Partners
{
    static StreamWriter events, checks;
    static int tick;
    static string test;
    static void Eq(string key,object want,object got)
    {
        checks.WriteLine($"{test},{tick},{key},{want},{got}");
        Need(Equals(want,got),$"{test} tick={tick} {key} expected {want} got {got}");
    }

    static List<SummonEvent> summons=new List<SummonEvent>();
    static List<CombatEvent> combat=new List<CombatEvent>();
    static BattleSimulation Room(string name,CombatConfig config,CombatBuild build,bool ai=false)
    {
        tick=0; test=name;
        summons.Clear(); combat.Clear();
        var b=new BattleSimulation(config,ai,build);
        SummonGear.Attach(b);
        b.SummonSignal+=e=>{
            summons.Add(e);
            events.WriteLine($"{test},{tick},{e.RunId},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.Kind},{e.Outcome},{e.Amount},,");
        };
        return b;
    }

    static void Step(BattleSimulation b,CombatCommand c=default,int count=1)
    {
        for(int i=0;i<count;i++)
        {
            tick++;
            b.Tick(c);
            while(b.TryDrainEvent(out var e))
            {
                combat.Add(e);
                if(e.Type==CombatEventType.Hit || e.Type==CombatEventType.EnemyDied || e.Type==CombatEventType.Defeated || e.Type==CombatEventType.RoomCleared)
                    events.WriteLine($"{test},{tick},{b.Summon.RunId},,,,{e.Type},{e.Detail},{e.Damage},{e.SourceId},{e.TargetId}");
            }
        }
    }

    // Only the target position/health and the three gear modifiers are synthetic.
    static void Target(BattleSimulation b,float hp)
    {
        foreach(var e in b.Enemies){e.X=b.X+45;e.Y=b.Y;e.Health=hp;}
    }

    static void Replace(CombatConfig config,CombatBuild build)
    {
        var b=Room("exchange",config,build); Target(b,10000);
        Step(b,new CombatCommand(chase:true));
        Step(b,new CombatCommand(chase:true));
        Eq("one-refund",360,b.Summon.FoxCooldown);
        float mp=b.Mp;
        Step(b,new CombatCommand(basicAttack:true));
        Eq("one-hand-payment",22f,b.Mp-mp);
        Step(b,new CombatCommand(@break:true));
        Step(b,new CombatCommand(guard:true));
        Step(b,new CombatCommand(guard:true));
        Eq("three-partners",3,b.Summon.Active);
        Step(b,default,40);
        Step(b,new CombatCommand(basicAttack:true));
        Step(b,default,40);
        Step(b,new CombatCommand(basicAttack:true));
        Step(b,default,40);
        Step(b,new CombatCommand(basicAttack:true));
        Eq("full-bond",100,b.Summon.Bond);
        Step(b,new CombatCommand(basicAttack:true,held:SummonHold.Attack));
        Step(b,new CombatCommand(held:SummonHold.Attack),35);
        Eq("rally-pet-hits",3,summons.Count(e=>e.Outcome=="rally"));
        Eq("rally-once",1,summons.Count(e=>e.Kind=="summon.combo.success"));
        long old=b.Summon.Instance[0];
        Step(b,default,b.Summon.Life(0));
        Eq("expired",false,b.Summon.IsActive(0));
        Step(b,new CombatCommand(chase:true));
        Eq("replaced",true,b.Summon.Instance[0]>old);
        Step(b,new CombatCommand(chase:true));
        Eq("new-refund",360,b.Summon.FoxCooldown);
        var replay=new SummonGear(b.Summon.RunId,build);
        int duplicate=0, hand=0,refund=0;
        foreach(var e in summons)
        {
            var bonus=replay.Accept(e,true); hand+=bonus.Mp; refund+=bonus.RefundMs;
            var copy=replay.Accept(e,true); duplicate+=copy.Mp+copy.RefundMs+copy.InterceptPercent;
        }
        Eq("no-double-benefit",0,duplicate);
        Eq("two-distinct-refunds",2000,refund);
        Eq("only-four-hands",56,hand);
        Eq("distinct-attacks",7,replay.PetAttackCount);
        Eq("one-combo",1,replay.ComboCount);
    }

    static void Defeat(CombatConfig config,CombatBuild build)
    {
        var b=Room("retry",config,build,true);
        long prior=b.Summon.RunId;
        int priorLife=0;
        while(b.RoomActive && tick<10000)
        {
            priorLife=b.Summon.Life(0);
            Step(b,new CombatCommand(chase:priorLife==0 && b.Hp<=b.MaxHp*.55f));
        }
        Eq("living-before-defeat",true,priorLife>1);
        Eq("defeat",BattlePhase.Defeated,b.Phase);
        Eq("dismissed",0,b.Summon.Active);
        Eq("no-reward",0,combat.Count(e=>e.Type==CombatEventType.RoomCleared));
        b.RetryRoom();
        Eq("new-run",true,b.Summon.RunId!=prior);
        Eq("no-leftovers",0,b.Summon.Active+b.Summon.Bond+b.Summon.Burst+b.Summon.Ward+b.Summon.FoxCooldown);
        Eq("reset-sequence",0L,b.Summon.Sequence);
        Step(b,new CombatCommand(@break:true));
        Eq("only-new-payment",25f,b.MaxMp-b.Mp);
        Eq("new-owl",1,b.Summon.Active);
        int cd=b.Summon.OwlCooldown;
        b.SuspendSummons();
        Eq("focus-dismiss",0,b.Summon.Active);
        Eq("focus-no-refund",25f,b.MaxMp-b.Mp);
        Eq("focus-cooldown",cd,b.Summon.OwlCooldown);
        var observer=new SummonGear(b.Summon.RunId,build);
        foreach(var e in summons) observer.Accept(e,true);
        Eq("stale-commands",0,observer.CommandCount);
    }

    // Synthetic delayed signals probe a charged ward at the exact retry boundary.
    static void Precision(CombatBuild build)
    {
        test="ward-replay"; tick=0;
        var current=new SummonGear(11,build);
        int Send(long run,int n,string kind,string result,int pet=0,int amount=0)
        {
            tick++;
            events.WriteLine($"{test},{tick},{run},{n},{pet},0,summon.{kind},{result},{amount},,");
            return current.Accept(new SummonEvent(run,n,pet,0,"summon."+kind,result,amount),true).InterceptPercent;
        }
        Send(11,1,"command.ward","cast");
        Send(11,1,"guard.success","perfect",amount:16);
        Send(11,1,"guard.success","perfect",amount:16);
        Eq("one-guard",1,current.GuardCount);
        Eq("not-consumed-by-fox",0,Send(11,2,"command.ember","summon",1,32));
        Eq("one-intercept",100,Send(11,3,"command.mist","cast_and_summon",2,25));
        Eq("no-duplicate",0,Send(11,3,"command.mist","cast_and_summon",2,25));
        Send(11,4,"command.ward","cast");
        Send(11,4,"guard.success","perfect",amount:16);
        Eq("armed-at-reset",2,current.GuardCount);
        current=new SummonGear(12,build);
        Send(11,4,"guard.success","perfect",amount:16);
        Eq("no-prior-guard",0,current.GuardCount);
        Eq("no-prior-bonus",0,Send(12,1,"command.mist","cast_and_summon",1,25));
    }

    static void Kill(CombatConfig config,CombatBuild build,string key)
    {
        var b=Room("kill-"+key,config,build);Target(b,1);
        string target=b.Enemies[0].InstanceId;
        if(key=="ember") Step(b,new CombatCommand(chase:true),2);
        if(key=="mist") Step(b,new CombatCommand(@break:true));
        if(key=="stone") Step(b,new CombatCommand(guard:true),2);
        Step(b,default,8);
        var hit=combat.Single(e=>e.Type==CombatEventType.Hit);
        var death=combat.Single(e=>e.Type==CombatEventType.EnemyDied);
        Eq("single-owner","player",death.SourceId);
        Eq("partner-source","pet."+key+".1",hit.SourceId);
        Eq("same-target",target,hit.TargetId);
        Eq("same-victim",hit.TargetId,death.TargetId);
        Eq("single-strike",1,summons.Count(e=>e.AttackSequence==1));
        Eq("single-clear",1,combat.Count(e=>e.Type==CombatEventType.RoomCleared));
    }

    internal static void Run(CombatConfig config,CombatBuild baseBuild)
    {
        Need(baseBuild.HasUnlockedSkill("summoner_basic"), "new staff snapshot");
        var build=baseBuild.Clone();
        build.basicHitMpBonus=6; build.basicHitHighHpBonus=8; build.highHpThresholdPercent=70;
        build.chaseHitCooldownRefundMs=1000; build.perfectBlockBreakBonusPercent=100;
        using (events=new StreamWriter("signals.csv"){AutoFlush=true})
        using (checks=new StreamWriter("partners.csv"){AutoFlush=true})
        {
            events.WriteLine("case,tick,run,command,instance,attack,kind,outcome,amount,source,target");
            checks.WriteLine("case,tick,check,expected,actual");
            Replace(config,build);
            Defeat(config,build);
            Precision(build);
            foreach(string key in new[]{"ember","mist","stone"}) Kill(config,build,key);
        }
    }
}
