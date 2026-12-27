using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Combat.BattleSimulation;

public sealed class CourtChecks
{
    static readonly CourtCues cues = new CourtCues(new GameObject("Court").transform);
    static readonly M4Game hud = new M4Game();
    static CombatConfig cfg;
    static string folder;
    readonly string route, kit;
    readonly BattleSimulation b;
    readonly BattleHeroPose hero = new BattleHeroPose();
    readonly EnemyPose[] poses;
    readonly List<CombatEvent> seen = new List<CombatEvent>();
    int tick;
    int Count(CombatEventType type, string detail) => seen.Count(e=>e.Type==type && e.Detail==detail);
    void Check(bool ok,string what)
    {
        if (!ok) throw new Exception($"{route} {kit} {b.EncounterId} tick={tick} {what} hp={b.Hp} ({b.X},{b.Y}) {hud.Read(b)}");
    }
    CourtChecks(string route,string kit,string room="C4-04")
    {
        this.route=route; this.kit=kit;
        var catalog = new ProgressionCatalog(cfg);
        var profile = new GameProfile {level=room=="C4-04" ? 84 : 80};
        catalog.BackfillLegacySlots(profile);
        var preset = new EquipmentPreset{id=profile.activePresetId};
        profile.presets.Add(preset);
        string list = kit switch {
            "A" => "tempered_blade reckless_boots pulley_bracelet dial_compass",
            "B" => "gatebreaker_edge ashguard_mail duelist_charm rail_shoulders",
            "C" => "watchman_blade echo_charm tide_ring reflection_stone",
            _ => "worn_sword"
        };
        foreach (string item in list.Split(' ')) {
            profile.inventory.Add(new ItemInstance{itemId=item,instanceId=item});
            preset.Set(catalog.Item(item).slot,item);
        }
        b=new BattleSimulation(cfg,true,new CombatBuildFactory(catalog).Create(profile));
        b.StartEncounter(room,route);
        poses=b.Enemies.Select(_=>new EnemyPose()).ToArray();
    }
    void Step(CombatCommand cmd=default)
    {
        b.Tick(cmd); tick++;
        if (kit=="A") {
            hero.Sample(b);
            for(int i=0;i<b.Enemies.Length;i++) poses[i].Read(b.Enemies[i],b.ElapsedMs);
        }
        while(b.TryDrainEvent(out var e)) seen.Add(e);
    }
    void Until(Func<bool> done,Func<CombatCommand> command=null,int cap=14000)
    {
        while(!done() && !b.Finished && --cap>0) Step(command==null ? default : command());
        Check(done(),"timeout: "+b.Phase+" "+b.CourtKeeper?.CurrentAttack?.id);
    }
    CombatCommand Aim(float x,float y) => new CombatCommand(Math.Abs(x-b.X)>3 ? Math.Sign(x-b.X) : 0,
        Math.Abs(y-b.Y)>2 ? Math.Sign(y-b.Y) : 0);
    CombatCommand Pilot() => BattlePilot.Next(b,tick);
    void Read(params string[] glyphs)
    {
        cues.Draw(b,false);
        int sheets=Sprite.All.Count;
        for(int i=0;i<3;i++) cues.Draw(b,true);
        Check(Sprite.All.Count==sheets,"pause created sprites");
        foreach(var name in glyphs)
            Check(SpriteRenderer.All.Any(r=>r.Visible && r.sprite.texture.name==name),"missing "+name);
    }
    void Fx(int row,int count=1)
    {
        Read();
        Check(SpriteRenderer.All.Count(r=>r.Visible && r.sprite.texture==Resources.Atlas &&
             r.sprite.rect.y==(3-row)*144 && r.sortingOrder>1800)==count,"wrong FX row/count "+row);
    }
    void Snapshot(string label)
    {
        if(kit!="A") return;
        Read();
        var lines = new List<string> { $"{route}\t{label}\t{tick}\t{hud.Read(b)}\t{b.X}\t{b.Y}\t{b.Facing}\t{hero.Clip}\t{hero.Ms}" };
        foreach(var e in b.Enemies.Where(e=>e.IsAlive)) {
            var pose=poses[Array.IndexOf(b.Enemies,e)];
            lines.Add($"enemy\t{pose.Path}\t{pose.Column}\t{pose.Row}\t{e.X}\t{e.Y}\t{e.Facing}");
        }
        foreach(var r in SpriteRenderer.All.Where(r=>r.Visible).OrderBy(r=>r.sortingOrder)) {
            var s=r.sprite; var tex=s.texture; var p=r.transform.position;
            string file=$"{route}-{label}-{lines.Count}.rgba";
            if(tex!=Resources.Atlas)
            {
                using var writer=new BinaryWriter(File.Create(Path.Combine(folder,file)));
                foreach(var c in tex.pixels) {writer.Write(c.r);writer.Write(c.g);writer.Write(c.b);writer.Write(c.a);}
            }
            lines.Add($"marker\t{tex.name}\t{file}\t{tex.width}\t{tex.height}\t{p.x*32+Width/2}\t{Height/2-p.y*32}\t{s.pivot.x}\t{s.pivot.y}\t{r.flipX}\t{r.sortingOrder}\t{s.rect.x}\t{s.rect.y}");
        }
        File.WriteAllLines(Path.Combine(folder,route+"-"+label+".tsv"),lines);
    }
    void Idle()
    {
        Until(()=>b.Finished,cap:30000);
        Check(b.Phase==BattlePhase.Defeated && Count(CombatEventType.EnteredPhase,"2")==0,"idle");
    }
    void Phase()
    {
        Until(()=>b.CourtKeeper.Phase==2,Pilot);
        Check(b.CourtWall==null && !b.CourtEchoPending && !b.CourtCoreOpen && b.CourtKeeper.State==EnemyState.Staggered,
            "phase did not clear cast");
        float hp=b.Hp;
        Until(()=>b.CourtEchoPending);
        Check(hp==b.Hp && Count(CombatEventType.EnteredPhase,"2")==1 && b.CourtKeeper.CurrentAttack.id=="court_seal",
            "phase damage or order");
    }
    void Echo(CourtEchoResult expected,bool stepOff=false)
    {
        Phase();
        float hp=b.Hp, x=b.X, y=b.Y;
        int damage=Count(CombatEventType.PlayerHurt,"court_echo");
        Read("Counter dial","Recorded footprint","Lit edge","Passage","Counter rim");
        var rim=SpriteRenderer.All.Single(r=>r.Visible && r.sprite.texture.name=="Counter rim");
        Check(rim.sortingOrder>Front*3+2 && rim.sprite.texture.pixels.Any(c=>c.a>0) &&
            rim.sprite.texture.pixels[CourtDialRx+CourtDialRy*CourtDialRx*2].a==0,"rim masks feet or hidden behind keeper");
        int samples=0;
        bool touched=false, crossed=false;
        while(b.CourtEchoPending && samples++<480) {
            CombatCommand cmd=default;
            if(expected==CourtEchoResult.Escaped && !stepOff)
                cmd=Aim(x-Math.Sign(b.CourtDialX-x)*95,y);
            else if (stepOff || expected==CourtEchoResult.Reversed)
            {
                var g=b.CourtWall;
                if (!g.Active) cmd=Aim(x,g.GapTop+28);
                else if(stepOff && b.CourtEchoMs<530) cmd=Aim(b.CourtDialX+Math.Sign(b.CourtDialX-x)*66,b.CourtDialY);
                else cmd=Aim(b.CourtDialX,b.CourtDialY);
                if(b.CourtOnDial && samples%12==0) {
                    Read("Charged dial","Hold the dial");
                    Check(!SpriteRenderer.All.Any(r=>r.Visible && r.sprite.texture.name=="Core open"),"early success marker");
                }
                if(g.Active && b.X>=g.LeftX && b.X<=g.RightX && !g.SealedAt(b.Y)) crossed=true;
                if(g.Active && g.LifeMs>2015 && expected==CourtEchoResult.Reversed) Snapshot("gate");
                if (b.CourtOnDial && b.CourtEchoMs>490 && b.CourtEchoMs<500 && expected==CourtEchoResult.Reversed) Snapshot("ready");
            }
            if (expected==CourtEchoResult.Guarded && b.CourtEchoMs<=70 && b.Action==CombatAction.None)
                cmd=new CombatCommand(Math.Sign(b.CourtKeeper.X-b.X),guard:true);
            float before=b.CourtEchoMs;
            touched|=b.CourtOnDial;
            Step(cmd);
            Check(b.CourtEchoMs<=before+.01f,"backwards clock");
        }
        Check(b.CourtResult==expected,"expected "+expected+" got "+b.CourtResult);
        Check(Count(CombatEventType.EnemyWarning,"court_echo")==1 && Count(CombatEventType.EnemyAttack,"court_echo")==1,
            "duplicate pulse");
        bool reverse=expected==CourtEchoResult.Reversed;
        bool hit=expected==CourtEchoResult.Struck;
        Check(touched==(stepOff || reverse) && crossed==touched,"unexpected path");
        Check((hp>b.Hp)==hit && Count(CombatEventType.PlayerHurt,"court_echo")==damage+(hit?1:0),"wrong damage");
        Check(b.CourtCoreOpen==reverse && Count(CombatEventType.Interrupted,"court_echo")== (reverse?1:0),"wrong reward");
        if(reverse) Check(b.CourtKeeper.StateDurationMs==2650 && b.CourtWall==null && b.CourtCounter=="逆转归位","wrong window");
        string text=hud.Read(b);
        Check(text.Contains(reverse ? "逆转归位" : hit ? "旧圈命中" : expected==CourtEchoResult.Escaped ? "已避回刻" : "挡住回刻"),"wrong hint");
        Fx(hit?0:reverse?2:1);
        string label=stepOff?"StepOff":expected.ToString();
        Snapshot(label);
        Console.WriteLine($"{route},{kit},{label},tick={tick},hp_delta={hp-b.Hp:F2},open={b.CourtCoreOpen},pulse=1,{text}");
        Until(()=>b.CourtKeeper.IsWarning);
        Check(b.CourtKeeper.CurrentAttack.id=="court_drain" && !b.CourtCoreOpen,"reversed rotation");
    }
    void Retry()
    {
        Phase();
        Until(()=>b.CourtWall.Active);
        Read("Recorded footprint");
        int first=tick;
        var timeline=seen.ToArray();
        b.RetryRoom(); seen.Clear(); tick=0;
        Read();
        Check(b.CourtResult==CourtEchoResult.None && !b.CourtEchoPending && b.CourtWall==null &&
            !SpriteRenderer.All.Any(r=>r.Visible && r.sprite.texture.name=="Recorded footprint"),"retry left marks");
        Phase(); Until(()=>b.CourtWall.Active);
        Check(tick==first && seen.SequenceEqual(timeline),"retry changed events");
        b.StartEncounter("C1-01"); Read();
        Check(!SpriteRenderer.All.Any(r=>r.Visible) && hud.Read(b)=="","leak to C1");
    }
    void Interrupt()
    {
        Step(); Read("Break the pen");
        Check(hud.Read(b).Contains("V"),"rebind");
        Until(()=>b.CrossingCooldown>0,()=>new CombatCommand(1,traverse:true),180);
        Step(new CombatCommand(1,@break:true));
        Until(()=>b.CourtWall==null,cap:100);
        Check(Count(CombatEventType.Interrupted,"court_script")==1 && Count(CombatEventType.EnemyAttack,"court_script")==0
            && b.CourtShatterMs==0,"early interrupt");
        Snapshot("cut");
    }
    void Pass(bool strike=false)
    {
        Step();
        var wall=b.CourtWall;
        float middle=(wall.GapTop+wall.GapBottom)*.5f;
        Check((middle<500)==(route=="C4-A"),"wrong first slit");
        Until(()=>wall.Active,()=>Aim(wall.LeftX-45,middle),250);
        Check(!wall.Crossed && b.CourtShatterMs==0,"pass before active");
        Snapshot("pass");
        Until(()=>b.X>=wall.RightX,()=>Aim(wall.RightX+10,middle),120);
        Check(wall.Crossed && b.CourtShatterMs>1200 && !b.Enemies.Any(b.CourtMirrorGuarded),"no stagger on pass");
        Fx(3,2); Snapshot("shatter");
        if (strike) {
            var m=b.Enemies.Single(e=>e.InstanceId=="mirror-2");
            Until(()=>Math.Abs(m.Y-b.Y)<20,()=>Aim(b.X,m.Y),60);
            Step(new CombatCommand(1,basicAttack:true));
            Until(()=>m.Health<m.MaxHealth,cap:50);
            Check(m.IsWarning && (b.X-m.X)*m.Facing>0 && b.CourtShatterMs>0,"mirror damage outside front guard window");
            return;
        }
        float left=b.CourtShatterMs;
        Until(()=>b.X<=wall.LeftX,()=>Aim(wall.LeftX-10,middle),150);
        Check(b.CourtShatterMs<left-40,"repeated pass refreshed");
        Until(()=>b.CourtShatterMs==0);
        Until(()=>b.CourtWall!=null && b.CourtWall!=wall);
        Check((b.CourtWall.GapTop<500)!=(route=="C4-A"),"gap did not alternate");
        b.RetryRoom(); Step();
        Check(b.CourtShatterMs==0 && !b.CourtWall.Crossed && b.CourtWall.GapTop==wall.GapTop,"retry wall");
    }
    void Natural()
    {
        Until(()=>b.Finished,Pilot);
        int phases=Count(CombatEventType.EnteredPhase,"2"), echoes=Count(CombatEventType.EnemyAttack,"court_echo");
        Check(b.Phase==BattlePhase.Completed && (b.EncounterId!="C4-04" || phases==1),"route");
        Console.WriteLine($"{route},{kit},{b.EncounterId},complete,ticks={tick},hp={b.Hp:F2},phases={phases},echoes={echoes}");
    }
    public static void Run(CombatConfig config,string path)
    {
        cfg=config;folder=path;
        foreach (string route in new[]{"C4-A","C4-B"}) {
            foreach(string kit in new[]{"A","low"}) {
                new CourtChecks(route,kit).Idle();
                new CourtChecks(route,kit,"C4-03").Interrupt();
                new CourtChecks(route,kit,"C4-03").Pass();
                new CourtChecks(route,kit,"C4-03").Pass(true);
                foreach(var outcome in new[]{CourtEchoResult.Struck,CourtEchoResult.Escaped,CourtEchoResult.Reversed,CourtEchoResult.Guarded})
                    new CourtChecks(route,kit).Echo(outcome);
                new CourtChecks(route,kit).Echo(CourtEchoResult.Escaped,true);
                new CourtChecks(route,kit).Retry();
                Console.WriteLine($"PASS {route}/{kit}: idle, dodge, active counter, interrupt, half health, retry");
            }
            foreach (string kit in new[]{"A","B","C"}) foreach (string room in new[]{"C4-03","C4-04"})
                new CourtChecks(route,kit,room).Natural();
        }
        cues.Dispose();
        if (!Sprite.All.All(s=>s.destroyed && (s.texture==Resources.Atlas || s.texture.destroyed)) || Resources.Atlas.destroyed)
            throw new Exception("leaked or destroyed shared resource");
        Console.WriteLine("PASS release");
    }
}
