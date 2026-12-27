using System;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.Adventure;
using UnityEngine;

public static class RiftChecks
{
    static CombatConfig cfg;
    static BattleSimulation b;
    static CombatEnemy boss => b.Enemies[0];
    static string branch, gear;
    static int side => branch == "C3-A" ? -1 : 1;
    static int tick, sampled;
    static readonly M4Game hud = new();
    static readonly BattleReport report = new();
    static readonly List<CombatEvent> events = new();
    static RiftCues view;
    static bool Warning(string id)=>boss.IsWarning && boss.CurrentAttack?.id == id;
    static int Count(CombatEventType type,string detail)=>events.Count(x=>x.Type==type && x.Detail==detail);
    static void Need(bool ok,string why)
    {
        if(!ok) throw new Exception($"{branch} {gear}: {why} / tick={tick}, hero={b.X},{b.Y} ({b.Hp},{b.Mp}), boss={boss.X},{boss.Y}, hp={boss.Health}, {boss.State} {boss.StateMs} {boss.CurrentAttack?.id}");
    }
    static CombatBuild Gear(int level)
    {
        var p = new GameProfile {level=level};
        var cat = new ProgressionCatalog(cfg);
        cat.BackfillLegacySlots(p);
        var set = new EquipmentPreset { id=p.activePresetId };
        p.presets.Add(set);
        foreach(var id in gear switch {
            "low"=>new[]{"worn_sword","scout_jacket","pit_shoulders"},
            "guard"=>new[]{"gatebreaker_edge","ashguard_mail","rail_shoulders","duelist_charm"},
            "chase"=>new[]{"tempered_blade","rail_shoulders","pulley_bracelet","reckless_boots"},
            _=>new[]{"watchman_blade","rail_shoulders","echo_charm","tide_ring"} })
        {
            if (level<cat.Item(id).requiredLevel) continue;
            p.inventory.Add(new ItemInstance { instanceId=id,itemId=id });
            set.Set(cat.Item(id).slot,id);
        }
        return new CombatBuildFactory(cat).Create(p);
    }
    static void Start(int room=4)
    {
        b=new BattleSimulation(cfg,true,Gear(new[]{0,35,40,50,58}[room]));
        b.StartEncounter("C3-0"+room,room<3 ? null : branch);
        tick=0; events.Clear(); report.Bind(b);
        view.Draw(b,true);
        Need(b.Enemies.Min(e=>e.X-b.X)>=140,"opening gap");
        if(room>=3) Need(b.OnDryBank(side<0 ? 458 : 548) && !b.OnDryBank(side<0 ? 458.01f : 547.99f),"bank boundary");
    }
    static void Step(CombatCommand c=default)
    {
        Need(b.RoomActive && tick<9000,"unexpected room end or timeout");
        b.Tick(c); tick++;
        while(b.TryDrainEvent(out var e)) { report.Read(e); events.Add(e); }
    }
    static void Until(Func<bool> done,CombatCommand cmd=default) { while(!done()) Step(cmd); }
    static void Move(int n,int x=0,int y=0) { for(int i=0;i<n;i++) Step(new(x,y)); }
    static void Resolve() => Until(()=>!boss.IsWarning && !boss.IsAttacking);
    static void First()
    {
        Start();
        Until(()=>Warning("rift_flash"));
        Need(tick>=120 && tick<=150,"unreadable approach");
        Move(45,y:side); Resolve(); Move(45,y:-side);
        Until(()=>Warning("rift_reflux"));
        Need(b.Hp==b.MaxHp && !b.RiftStamp && hud.Read(b).Contains("V"),"flash dodge/remapped break");
    }
    static void Half()
    {
        Start();
        // Play through phase one at real gear strength. Never alter HP, state, position or clocks.
        while(boss.Phase==1)
        {
            int dir=Math.Sign(boss.X-b.X);
            if(Math.Abs(boss.X-b.X)>84) Step(new(horizontal:dir));
            else Step(new(horizontal:dir,basicAttack:tick%7==0));
        }
        Need(Count(CombatEventType.EnteredPhase,"2")==1 && !b.RiftSealed && !b.RiftRebounded,"cross-phase reset");
    }
    static void Stamp()
    {
        Half();
        Until(()=>Warning("rift_flash"));
        Need(boss.StateDurationMs==680 && boss.TargetY==b.Y,"leap duration");
        float hp=b.Hp,y=b.Y;
        Move(42,y:side);
        Need(boss.TargetY==y,"landing retarget");
        Resolve(); Move(42,y:-side);
        Until(()=>Warning("rift_reflux"));
        Need(b.Hp==hp && b.RiftStamp && b.RiftLinked,"baitable seal after leap");
    }
    static void CheckMask(bool full=false)
    {
        view.Draw(b,false);
        var water=SpriteRenderer.Seen("Rift water").Single();
        int l=(int)(597+water.transform.position.x*32), top=(int)(336-water.transform.position.y*32);
        var tex=water.sprite.texture;
        for(int y=424;y<582;y++) for(int x=68;x<1126;x++)
        {
            int u=x-l,v=y-top;
            bool lit=u>=0 && v>=0 && u<tex.width && v<tex.height && tex.Pixels[(tex.height-v-1)*tex.width+u].a>0;
            Need(lit==(!b.OnDryBank(y+.5f) && (full || b.InsideRiftStamp(x+.5f,y+.5f))),"hazard coverage");
            sampled++;
        }
        if(!full) Need(SpriteRenderer.Seen("Rift current").Any(r=>b.OnDryBank(338-r.transform.position.y*32)),"missing bank boundary");
        string text=hud.Read(b);
        view.Draw(b,true);
        Need(SpriteRenderer.Seen("Rift water").Single().sprite.texture==tex && text==hud.Read(b),"paused draw changed");
    }
    static void Samples()
    {
        Start(); Until(()=>b.Phase==BattlePhase.Defeated);
        Need(Count(CombatEventType.PlayerHurt,"rift_flash")>0 && Count(CombatEventType.MpDrained,"rift_reflux")>0,"standstill should fail");
        int death=tick;
        First(); Until(()=>b.OnDryBank(b.Y),new(depth:side)); Until(()=>b.RiftSealed); CheckMask(true); Resolve();
        Need(!b.RiftRebounded && b.Hp==b.MaxHp && b.Mp==b.MaxMp,"walk-only bank");
        First(); Until(()=>b.RiftLinked,new(horizontal:1)); Until(()=>b.RiftSealed); Resolve();
        Need(b.RiftRebounded && b.RiftRestored==0 && b.Hp==b.MaxHp && b.Mp==b.MaxMp,"cross counter at full MP");
        First(); Step(new(@break:true)); Resolve();
        Need(Count(CombatEventType.Interrupted,"rift_reflux")==1 && boss.StateDurationMs==1800 && !b.RiftLinked && !b.RiftSealed,"break leaves no mark");
        Stamp(); int half=tick;
        int red=0, blue=0;
        for(int n=0;boss.IsWarning;n++)
        {
            if(n%12==0) { view.Draw(b,false); if(b.RiftSealed) red++; else blue++; }
            if(!b.RiftSealed) { Step(); continue; }
            if(!b.RiftEscaped) Step(new(depth:side)); else Step();
        }
        Need(red>=5 && blue>=7 && b.RiftCounterReady,"10 fps locked/track visibility");
        float mp=b.Mp,hp=b.Hp;
        Resolve(); view.Draw(b,false);
        Need(b.RiftRebounded && b.Hp==hp && boss.StateDurationMs==2350 && b.Mp==Math.Min(mp+24,b.MaxMp) && Count(CombatEventType.Interrupted,"rift_rebound")==1,"sealed rebound once");
        Need(SpriteRenderer.Seen("Rift spray").Single().sprite.rect.width==192,"missing counter impact");
        Need(hud.Read(b).Contains("反噬"),"no counter feedback");
        float restored=b.RiftRestored;
        b.RetryRoom(); view.Draw(b,true);
        Need(!b.RiftSealed && !b.RiftLinked && !b.RiftStamp && !b.RiftRebounded && b.RiftRestored==0 && b.RiftAimX==0 && b.RiftAimY==0 && !SpriteRenderer.Seen("Rift spray").Any(),"reward leaked on retry");
        Console.WriteLine($"PASS six {branch} {gear}: standstill death={death}, walk dry, cross +0, break 1800, natural stamp={half} +{restored} MP 2350ms, retry clean; 10fps track/locked={blue}/{red}");
    }
    static void Edges()
    {
        Start(3);
        Until(()=>b.OnDryBank(b.Y),new(depth:side));
        Until(()=>Count(CombatEventType.PlayerHurt,"rift_hammer")!=0);
        Need(events.All(e=>e.Type!=CombatEventType.MpDrained) && b.Hp<b.MaxHp,"dry bank cannot stop ram");

        Half(); Until(()=>Warning("rift_flash"),new(depth:side));
        Need(b.OnDryBank(b.Y) && hud.Read(b).Contains("干岸"),"missing leap warning");
        float hp=b.Hp,mp=b.Mp;
        int hits=Count(CombatEventType.PlayerHurt,"rift_flash");
        Resolve();
        Need(b.Hp<hp && b.Mp==mp && Count(CombatEventType.PlayerHurt,"rift_flash")==hits+1,"dry bank cannot stop a leap");
        Until(()=>b.RiftSealed);
        Need(b.RiftStamp && b.RiftLinked && b.RiftExitDepth==-side,"exit points outside arena");
        hp=b.Hp; Resolve();
        Need(b.Hp==hp && b.Mp==mp && !b.RiftRebounded && !b.RiftCounterReady,"dry and inside is not a counter");
        Until(()=>Warning("rift_reflux"));
        Need(!b.RiftStamp,"next phase two attack should flood");

        Stamp(); Move(22,y:side); Until(()=>b.RiftSealed); CheckMask();
        Need(b.RiftLinked && b.RiftExitDepth==-side,"near boundary seal");
        Move(15,y:side);
        Need(b.OnDryBank(b.Y) && !b.RiftEscaped && hud.Read(b).Contains("仍在印内"),"shore is still in seal");
        hp=b.Hp; mp=b.Mp; Resolve();
        Need(b.Hp==hp && b.Mp==mp && !b.RiftRebounded,"inside dry band");

        Stamp(); Until(()=>b.RiftSealed,new(depth:side));
        Need(!b.RiftLinked && b.OnDryBank(b.Y),"unlinked edge mark");
        CheckMask(); hp=b.Hp; mp=b.Mp; Move(45,y:-side);
        Need(b.RiftEscaped && !b.RiftCounterReady,"misplaced seal rewarded"); Resolve();
        Need(!b.RiftRebounded && b.Hp==hp && b.Mp==mp,"escape with unlinked seal");

        Stamp(); Until(()=>b.RiftSealed); hp=b.Hp; mp=b.Mp;
        int sign=b.X<597 ? 1 : -1;
        Need(b.InsideRiftStamp(b.RiftAimX+104,b.RiftAimY) && !b.InsideRiftStamp(b.RiftAimX+104.1f,b.RiftAimY),"rim not inclusive");
        Move(46,x:sign);
        Need(b.RiftCounterReady && hud.Read(b).Contains("等反噬"),"escape not shown");
        Move(11,x:-sign);
        Need(!b.RiftCounterReady && !hud.Read(b).Contains("等反噬"),"stale escape on re-entry");
        int drains=Count(CombatEventType.MpDrained,"rift_reflux"); Resolve();
        Need(!b.RiftRebounded && b.RiftStampHit && b.Hp<hp && b.Mp==mp-70 && Count(CombatEventType.MpDrained,"rift_reflux")==drains+1,"return before pulse");
        Need(report.Advice("D","V","C").Contains("潮印"),"wrong defeat advice");

        Stamp(); Until(()=>b.RiftSealed); view.Draw(b,false);
        b.RetryRoom(); view.Draw(b,true);
        Need(!b.RiftStamp && !b.RiftLinked && !b.RiftSealed && !b.RiftStampHit && !SpriteRenderer.Seen("Rift water").Any() && !SpriteRenderer.Seen("Rift current").Any(),"retry on live seal");

        Stamp(); Until(()=>b.RiftSealed); Step(new(horizontal:Math.Sign(boss.X-b.X),@break:true)); Resolve();
        Need(boss.State==EnemyState.Staggered && boss.StateDurationMs==1800 && !b.RiftRebounded && !b.RiftSealed && !b.RiftStamp,"interrupted seal");
        Console.WriteLine($"PASS edge {branch}: dry ram/leap hit, shore+inside, P2 alternation, miss+escape, reentry -70 once, live retry, late break");
    }

    static void Route()
    {
        var pose=new EnemyPose();
        var duration=new List<int>();
        int leaps=0, stamps=0, complete=0;
        for(int room=1;room<=4;room++)
        {
            Start(room);
            while(b.RoomActive)
            {
                var target=b.Enemies.FirstOrDefault(e=>e.IsAlive);
                if(target==null){ Step(); continue; }
                if(room==4 && boss.Phase==2)
                {
                    pose.Read(boss,b.ElapsedMs);
                    if(Warning("rift_flash") && boss.StateMs==0) leaps++;
                    if(Warning("rift_reflux") && b.RiftStamp)
                    {
                        Need(pose.Path.EndsWith("_p2_reflux") && pose.Row==2,"missing phase-two cast art");
                        if(boss.StateMs==0) stamps++;
                    }
                    if(boss.IsAttacking && !boss.AttackResolved && b.RiftStamp) complete++;
                }
                if(tick%12==0)
                {
                    view.Draw(b,false);
                    string hint=hud.Read(b);
                    if(room<3) Need(!hint.Contains("干岸"),"advice refers to unavailable shore");
                    if(room<4 && b.Enemies.All(e=>!e.IsAlive || e.Definition.id!="rift_siphon"))
                        Need(!hint.Contains("汲能"),"stale water advice after final post");
                }
                int dx=Math.Sign(target.X-b.X), dy=Math.Abs(target.Y-b.Y)>12 ? Math.Sign(target.Y-b.Y) : 0;
                bool near=Math.Abs(target.X-b.X)<=65+target.Radius && Math.Abs(target.Y-b.Y)<25;
                if(!near) Step(new(Math.Abs(target.X-b.X)>52 ? dx : 0,dy));
                else if(target.IsInterruptible && b.Action==CombatAction.None && b.HurtMs<=0 && b.BreakCooldownMs<=0 && b.Mp>=25 && target.StateDurationMs-target.StateMs>370)
                    Step(new(horizontal:dx,@break:true));
                else Step(new(dx,dy,basicAttack:tick%7==0));
            }
            Need(b.Hp>0 && b.Enemies.All(e=>!e.IsAlive),"normal route"); duration.Add(tick);
        }
        Need(leaps>=1 && stamps>=1,"no natural phase-two cast");
        Console.WriteLine($"PASS combat {branch} {gear}: ticks={string.Join('/',duration)}, P2 leap/stamp/active={leaps}/{stamps}/{complete}, final HP={b.Hp:0.0}");
    }

    public static void Run(CombatConfig config)
    {
        cfg=config; view=new RiftCues(new GameObject("C3").transform);
        foreach(string r in new[]{"C3-A","C3-B"})
        {
            branch=r;
            foreach(string g in new[]{"low","guard"}) { gear=g; Samples(); }
            Edges();
            foreach(string g in new[]{"guard","flow","chase"}) { gear=g; Route(); }
        }
        view.Dispose(); Console.WriteLine("PASS pixels="+sampled);
    }
}
