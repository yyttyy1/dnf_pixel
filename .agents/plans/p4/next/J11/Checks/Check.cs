using System;
using System.IO;
using System.Text.Json;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.Adventure;

public static class MineCheck
{
    static BattleSimulation b;
    static CombatEnemy boss => b.MineForeman;
    static CombatConfig cfg;
    static string dir, branch, type, id;
    static bool strong;
    static int tick;
    static readonly M4Game ui = new();
    static EnemyPose[] poses;
    static readonly BattleHeroPose hero=new();
    static readonly List<string> events = new(){"case,tick,signal,detail,playerHP,bossHP,y,aimY,inner,exit,jump,guard,focus,source,target"};
    static readonly List<string> results = new(){"case,ticks,hpMax,attack,hpLeft,bossHP,ventWarnings,ventPulses,counters,outcome"};
    static readonly List<CombatEvent> signals = new();
    static readonly List<object> frames = new();
    static readonly JsonSerializerOptions json = new(){IncludeFields=true};

    static void Verify(bool pass,string why)
    {
        if(!pass) throw new Exception($"{id}/{tick} {why} hero={b.X},{b.Y} hp={b.Hp} boss={boss?.Health} {boss?.State} {boss?.CurrentAttack?.id} rear={b.MineSlinger?.Health}");
    }
    static CombatBuild Setup(int level)
    {
        var p = new GameProfile { level=level };
        var catalog = new ProgressionCatalog(cfg);
        catalog.BackfillLegacySlots(p);
        var preset = new EquipmentPreset{id=p.activePresetId};
        p.presets.Add(preset);
        var picks = new [] {
            type=="guard"?"gatebreaker_edge":type=="chase"?"tempered_blade":"watchman_blade",
            type=="guard"?"duelist_charm":"echo_charm", type=="chase"?"reckless_boots":"windstep_boots",
            "rail_trousers", "signal_belt", "ashguard_mail", strong && level>=30 ? "rail_shoulders":"pit_shoulders"
        };
        foreach (var item in picks)
        {
            p.inventory.Add(new ItemInstance { itemId=item, instanceId=item });
            preset.Set(catalog.Item(item).slot,item);
        }
        return new CombatBuildFactory(catalog).Create(p);
    }
    static void Start(string name,bool carts=false)
    {
        id=$"{branch}-{(strong?"steel":"pit")}-{type}-{name}";
        b=new BattleSimulation(cfg,true,Setup(carts?23:30));
        b.StartEncounter(carts?"C2-03":"C2-04",branch);
        tick=0; signals.Clear();
        poses=b.Enemies.Select(_=>new EnemyPose()).ToArray();
        ui.Rebound = branch=="C2-B";
        Log("Start",name);
    }
    static void Log(string tag,string detail,string from=null,string to=null)=>events.Add(FormattableString.Invariant($"{id},{tick},{tag},{detail},{b.Hp:F2},{boss?.Health:F1},{b.Y:F2},{boss?.TargetY:F2},{b.MineInnerVent},{b.MineExitDirection},{b.JumpHeight:F2},{b.PerfectGuardActive},{b.MinePriority?.InstanceId},{from},{to}"));
    static int Count(CombatEventType t,string detail)=>signals.Count(s=>s.Type==t && s.Detail==detail);
    static void End(string outcome)=>results.Add(FormattableString.Invariant($"{id},{tick},{b.MaxHp},{b.AttackScale:F1},{b.Hp:F2},{boss?.Health:F1},{Count(CombatEventType.EnemyWarning,"mine_vent")},{Count(CombatEventType.EnemyAttack,"mine_vent")},{Count(CombatEventType.WallStunned,"mine.recoil")},{outcome}"));
    static void Capture(string name)
    {
        Log("Capture",name);
        var overlay=ui.Capture(b);
        var actors=b.Enemies.Select((e,i)=>new { e.X,e.Y,e.Facing,e.IsAlive,poses[i].Path,poses[i].Row,poses[i].Column,
            e.TargetX,e.TargetY,e.Radius,e.IsWarning,e.CurrentAttack }).ToArray();
        frames.Add(new {id,tick,name,overlay,actors,b.X,b.Y,b.Hp,b.JumpHeight,b.EncounterId,b.Facing,hero.Clip,hero.Ms,response=b.MineVentResponse.ToString()});
    }
    static void Tick(CombatCommand command=default)
    {
        Verify(!b.Finished && ++tick<18000,"timeout or terminal state");
        var response=b.MineVentResponse;
        bool wasOpen=b.MineExposed;
        b.Tick(command);
        hero.Sample(b);
        for(int i=0;i<poses.Length;i++) poses[i].Read(b.Enemies[i],b.ElapsedMs);
        while(b.TryDrainEvent(out var s))
        {
            signals.Add(s);
            if (s.Type!=CombatEventType.Swing && s.Type!=CombatEventType.Hit) Log(s.Type.ToString(),s.Detail,s.SourceId,s.TargetId);
        }
        if (b.MineVentResponse!=response) Log("Resolution",b.MineVentResponse.ToString());
        if (wasOpen && !b.MineExposed) Log("WindowClosed",boss.State.ToString());
    }
    static void Until(Func<bool> done,int limit=1400)
    {
        while(!done() && !b.Finished && limit-->0) Tick();
        Verify(done(),"wait");
    }
    static void Walk(float target)
    {
        for (int i=0;i<240 && Math.Abs(b.Y-target)>1;i++) Tick(new CombatCommand(depth:Math.Sign(target-b.Y)));
        Verify(Math.Abs(b.Y-target)<=1,"walk");
    }
    static CombatCommand Fight(CombatEnemy target,bool combo=false)
    {
        float dx=target.X-b.X,dy=target.Y-b.Y;
        bool reach=Math.Abs(dx)<78 && Math.Abs(dy)<25;
        return new CombatCommand(Math.Sign(dx),Math.Abs(dy)>2?Math.Sign(dy):0,basicAttack:reach,
            chase:combo && b.CanChase && Math.Abs(dx)>25 && type=="chase");
    }
    static void Carts()
    {
        Start("carts",true);
        Verify(b.MinePriority==b.MineSlinger,"target");
        var first=b.Enemies[branch=="C2-A"?0:2];
        var second=b.Enemies[branch=="C2-A"?2:0];
        Until(()=>first.IsWarning || second.IsWarning);
        Verify(first.IsWarning && !second.IsWarning && Math.Abs(first.Y-second.Y)>64,"wrong entry or overlap");
        Capture("split");
        while (b.MineSlinger!=null)
        {
            Tick(Fight(b.MineSlinger));
            Verify(b.Enemies.Count(e=>e.Definition.id=="mine_shield" && (e.IsWarning || e.IsAttacking))<=1,"double rush");
        }
        Until(()=>b.MinePriority!=null);
        Verify(!b.MineShieldFacingPlayer(b.MinePriority) && b.MinePriority.Definition.id=="mine_shield","turned toward shield");
        Capture("retarget");
        End("worker-first");
    }
    static void Pin(bool record=false)
    {
        Verify(b.MinePriority==null && b.MineLinkActive && b.MinePinPresent,"link");
        Walk(b.MinePinY);
        Until(()=>boss.IsWarning && b.MineSlinger.IsWarning);
        float aim=boss.TargetY;
        Verify(b.MinePinLocked && b.MinePinY==(branch=="C2-A" ? 450:556),"pin");
        if(record) Capture("lock");
        Walk(500);
        Verify(b.MinePinLocked && boss.TargetY==aim,"lock drift");
        Until(()=>b.MineExposed);
        Verify(b.Hp==b.MaxHp && b.MineChainCut && !b.MineLinkActive && !b.MinePinPresent && b.MinePriority==b.MineSlinger &&
            b.MineSlinger.State==EnemyState.Staggered && boss.StateDurationMs==2500 && Count(CombatEventType.WallStunned,"mine.pin")==1,"pin response");
        if(record) Capture("chain");
    }
    static void Phase(bool record=false)
    {
        Pin(record);
        while (boss.Phase==1) Tick(Fight(b.MineSlinger??boss));
        Verify(!b.MineExposed && !b.MineVenting && b.MineSlinger==null && !b.MinePinPresent && !b.MineHammerStopped,"transition");
        if(record) Capture("phase");
        Until(()=>boss.IsWarning);
        Verify(boss.CurrentAttack.id=="mine_hammer" && !b.MineVenting,"hammer");
    }
    static void Vent(bool stay)
    {
        float aim=boss.TargetY;
        if (!stay) Walk(aim<503?aim+55:aim-55);
        Until(()=>b.MineVenting);
        Verify(b.MineInnerVent==stay && boss.TargetY==aim && b.MineVentHits(b.Y) && b.MineExitDirection!=0,"lock");
        Verify(b.MineVentHits(aim+36)==stay && b.MineVentHits(aim-36.25f)!=stay,"rim");
        Capture(stay?"inner":"outer");
        Verify(ui.Hint.Contains(stay?"内轨":"外轨") && ui.Hint.Contains(ui.Rebound?"V":"C") && ui.Hint.Contains(ui.Rebound?"L":"D"),"hint");
    }
    static void Exit()
    {
        int exit=b.MineExitDirection;
        for(int n=0; n<110 && b.MineVentHits(b.Y);n++) Tick(new CombatCommand(depth:exit));
        Verify(exit!=0 && b.MineVenting && !b.MineVentHits(b.Y) && b.MineExitDirection==0,"exit");
    }
    static void React(MineResponse response)
    {
        Start(response.ToString()); Phase();
        Vent(response==MineResponse.Parried);
        float hp=b.Hp,core=boss.Health;
        if(response==MineResponse.Escaped) Exit();
        else if(response!=MineResponse.Scalded)
        {
            bool jump=response==MineResponse.Jumped;
            Until(()=>boss.StateDurationMs-boss.StateMs<=(jump || response==MineResponse.Blocked?235:80));
            int face=Math.Sign(boss.X-b.X)*(response==MineResponse.BackTurned?-1:1);
            Tick(new CombatCommand(face,guard:!jump,jump:jump));
        }
        Until(()=>b.MineVentResponse!=MineResponse.None);
        Verify(b.MineVentResponse==response,"response="+b.MineVentResponse);
        Capture("impact");
        bool won=response==MineResponse.Jumped || response==MineResponse.Parried;
        bool hurt=response==MineResponse.Scalded || response==MineResponse.BackTurned;
        Until(()=>!b.MineVenting);
        Verify((hp>b.Hp)==hurt && b.MineCounterExposure==won && core-boss.Health==(won?148:0) &&
            Count(CombatEventType.EnemyAttack,"mine_vent")==1 && Count(CombatEventType.WallStunned,"mine.recoil")== (won?1:0),"payout");
        if (won)
        {
            Verify(boss.StateDurationMs==2220 && b.EmpoweredBreakReady==(response==MineResponse.Parried),"window/empower");
            Capture("open");
            int start=tick;
            Until(()=>!b.MineExposed);
            Verify(tick-start==267,"window length");
        }
        else if(response==MineResponse.Escaped)
        {
            Capture("safe");
            Until(()=>b.MineVenting);
            Verify(b.MineInnerVent,"alternation");
            Exit();
            Until(()=>!b.MineVenting);
            Verify(b.MineVentResponse==MineResponse.Escaped && !b.MineExposed,"inner escape");
        }
        else if(response==MineResponse.Scalded)
        {
            Until(()=>b.Finished,7000);
            Verify(b.Phase==BattlePhase.Defeated,"idle won");
        }
        End(response.ToString());
    }
    static void Stop()
    {
        Start("interrupt"); Phase();
        int before=Count(CombatEventType.EnemyAttack,"mine_hammer");
        Tick(new CombatCommand(Math.Sign(boss.X-b.X),@break:true));
        Until(()=>boss.State==EnemyState.Staggered);
        Verify(b.MineHammerStopped && Count(CombatEventType.Interrupted,"mine_hammer")==1,"interrupt");
        Capture("interrupt");
        Until(()=>boss.IsWarning);
        Verify(!b.MineVenting && !b.MineHammerStopped && !b.MineExposed && Count(CombatEventType.EnemyWarning,"mine_vent")==0 &&
            Count(CombatEventType.EnemyAttack,"mine_hammer")==before,"ghost vent");
        End("interrupt");
    }
    static void Retry()
    {
        Start("retry"); Phase(); Vent(false);
        int time=tick;
        b.RetryRoom();
        signals.Clear();
        Verify(b.Hp==b.MaxHp && b.MineLinkActive && !b.MineInnerVent && !b.MineExposed && b.MineVentResponse==MineResponse.None && !b.TryDrainEvent(out _),"retry");
        Log("Retry","reset");
        Phase(); Vent(false);
        Verify(tick==2*time,"retry deterministic");
        End("reproduced");
    }
    // No phase wait, no forced HP and no intervention on the vent. Three natural attack loops.
    static void Continuous(bool carts)
    {
        Start(carts?"cart-clear":"boss-clear",carts);
        int visible=0,impacts=0;
        while(!b.Finished)
        {
            var target = b.MinePriority ?? b.Enemies.FirstOrDefault(e=>e.IsAlive);
            var command=target==null? default: Fight(target,true);
            if(target!=null && b.MineShieldFacingPlayer(target) && Math.Abs(target.X-b.X)<80 && Math.Abs(target.Y-b.Y)<24 && b.BreakCooldownMs<=0 && b.Mp>=25)
                command=new CombatCommand(Math.Sign(target.X-b.X),@break:true);
            if(b.MineVenting && boss.IsWarning && tick%12==0)
            {
                ui.Capture(b);
                Verify(ui.Hint.Contains("泄压"),"10 Hz hint");
                visible++;
            }
            var previous=b.MineVentResponse;
            Tick(command);
            if(previous==MineResponse.None && b.MineVentResponse!=MineResponse.None) impacts++;
        }
        Verify(b.Phase==BattlePhase.Completed,"continuous clear");
        if (!carts)
        {
            Verify(impacts>=1 && visible>=9,"missing full vent");
            Log("Samples10Hz",visible.ToString());
        }
        End(carts?"cart-clear":$"boss-clear-{impacts}-resolved");
    }
    public static void Run(string root)
    {
        dir=root;
        cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(root,"Assets/Data/Campaign.json")),json);
        type="guard";
        foreach (string route in new[]{"C2-A","C2-B"})
        {
            branch=route;
            strong=false;
            type="guard";
            Carts();
            foreach (bool tier in new[]{false,true})
            {
                strong=tier;
                type="guard";
                Start("phase"); Phase(true); End("phase");
                foreach (MineResponse response in Enum.GetValues<MineResponse>().Skip(1)) React(response);
                Stop(); Retry();
                foreach(string loadout in new[]{"guard","chase","sustain"})
                {
                    type=loadout;
                    if (!strong) Continuous(true);
                    Continuous(false);
                }
            }
        }
        File.WriteAllLines(Path.Combine(dir,"events.csv"),events);
        File.WriteAllLines(Path.Combine(dir,"results.csv"),results);
        File.WriteAllText(Path.Combine(dir,"frames.json"),JsonSerializer.Serialize(frames,json));
        Console.WriteLine($"PASS {results.Count-1} samples / {frames.Count} frames");
    }
}
