using System;
using System.Collections.Generic;
using System.Diagnostics.Tracing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure {
internal static class SwordCheck { static void Main() => M4Game.Tour.Start(); }
public sealed partial class M4Game {
internal sealed partial class Tour {
    sealed class NetWatch:EventListener {
        internal int Count;
        protected override void OnEventSourceCreated(EventSource s) { if (s.Name.StartsWith("System.Net.")) EnableEvents(s,EventLevel.Verbose); }
        protected override void OnEventWritten(EventWrittenEventArgs e) => System.Threading.Interlocked.Increment(ref Count);
    }
    static readonly byte[] raw=File.ReadAllBytes(Root+"Data/Campaign.json");
    readonly CombatConfig cfg=JsonSerializer.Deserialize<CombatConfig>(raw,json);
    readonly string dir=Path.GetFullPath("new-roster");
    M4Game host;
    Campaign game=>host.game;
    WorldDriver w=>host.world;
    GameProfile P=>game.P;
    BattleSimulation B=>game.Battle;
    string path,slot,node="create";
    int frame,tick,phase2,interrupts,saved,restarts,main,echo,final,attempts;
    int XP=>cfg.progression.Where(q=>q.level<P.level).Sum(q=>q.expToNext)+P.experience;
    static string Hash(string file)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(file)));
    static StreamWriter journey,rooms,ticks,events;
    static void Row(StreamWriter f,params object[] cols)=>f.WriteLine(string.Join(",",cols.Select(c=>(c?.ToString()??"").Replace(',','，').Replace('\n',' ').Replace('\r',' '))));
    void Check(bool ok,string why) {
        if(!ok) throw new Exception($"{node} {frame} t{tick} {why} | {game?.Message} {game?.Objective} {w?.MapId} {w?.Near} {w?.Quay?.X??w?.Nav.X}/{w?.Quay?.Y??w?.Nav.Y} HP{B?.Hp}");
    }
    void Milestone(string name,string detail="")=>Row(events,frame,node,tick,name,detail);
    void Save(string action){
        var r=new CharacterRoster(dir);
        var disk=new ProfileStorage(path).WithCatalog(r.CatalogFor(slot,cfg)).Load();
        Check(!r.Locked && r.Selected==slot && r.SavePath(slot)==path && P.classId=="swordsman" && disk.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(disk.Profile)==ProfileCodec.Encode(P),"live/disk mismatch "+action);
        Check(!host.openingExpedition && !host.expedition.Active && host.expedition.Seat==null && w.Party==null && !host.HasCarry && !Directory.EnumerateFiles(dir,"expedition.id",SearchOption.AllDirectories).Any() && !P.world.claimedWorldRewards.Any(s=>s.StartsWith("expedition.v1.")),"network state");
        var preset=CombatBuildFactory.ActivePreset(P);
        Row(journey,++saved,frame,node,action,P.level,XP,P.encounterCounter,P.claimedRewards.Count,P.claimedRewards.LastOrDefault(),P.gold,string.Join("|",P.materials.Select(q=>q.itemId+":"+q.quantity)),string.Join("|",P.inventory.Select(q=>q.itemId+":"+q.rank)),string.Join("|",EquipmentPreset.Slots.Select(s=>CombatBuildFactory.Find(P,preset.Get(s))?.itemId).Where(v=>v!=null)),string.Join("|",P.skillLoadout.Snapshot(game.Service.CreateBuild())),P.echo.Wins,P.echo.Pieces,P.echo.Count,P.echo.Used(preset.id),game.ReadSummit().Ready,game.Ended,game.Pending,game.Service.ActiveAdventures,w.MapId,Hash(path));
        journey.Flush();
    }
    void Open(){
        string before=Hash(path);
        host?.canvas.Dispose();
        var roster=new CharacterRoster(dir);
        host=new M4Game { config=cfg, path=roster.SavePath(roster.Selected) };
        host.Host(); host.ConfigureExpedition(dir,raw); host.world.Animate=true;
        game.ShowEchoBoard=host.OpenEchoHunt;
        game.Signal=e=>{
            if(e.Type==CombatEventType.EnteredPhase) phase2=tick;
            if(e.Type==CombatEventType.Interrupted && e.SourceId=="player" && e.Detail!="rift_rebound" && e.Detail!="court_echo") ++interrupts;
            if(e.Type==CombatEventType.EnteredPhase || e.Type==CombatEventType.Interrupted || e.Type==CombatEventType.RoomCleared || e.Type==CombatEventType.EnemyDied) Milestone(e.Type.ToString(),e.TargetId+":"+e.Detail);
        };
        UnityKeyboardAdapter.Set(0,0,None);
        Check(before==Hash(path) && game.Walking && !game.Pending && !w.AtQuay && game.Service.ActiveAdventures==0,"restart");
        Save(restarts++==0?"create-campaign":"reopen");
    }
    string last; int first;
    void Flush(){ if(last!=null) Row(ticks,first,frame-first+1,last.Split(',')[0],last.Split(',')[1],last.Split(',')[2],last.Split(',')[3]); last=null; }
    void Frame(int x=0,int y=0,InputKey key=None){
        string input=$"{node},{x},{y},{key}";
        if(input!=last){Flush(); first=frame+1; last=input;}
        ++frame; if(game.Running)++tick;
        UnityKeyboardAdapter.Set(x,y,key);
        if(!host.TickHomecoming() && !host.TickAtlas() && !host.ExpeditionKeys() && !host.PreferencesFrame()) w.Frame(CombatFrameClock.TickMs,false);
        w.Sync();
    }
    void Tap(InputKey key){ Frame(key:key); Frame(); Frame(); }
    void Gate(int index=0){
        Check(game.Walking && w.Near=="gate", "gate approach");
        Tap(Z);
        Check(game.SiteRoutes && index>=0 && index<game.SiteCount,"gate routes");
        for(int i=0;game.SiteIndex!=index && i<game.SiteCount;i++) Tap(DownArrow);
        Check(game.SiteIndex==index,"select"); Milestone("gate",game.Objective); Tap(Z);
    }
    void Chapters(){
        var ledger=CampaignTables.Ledger.Where(r=>r.Required==1).ToArray();
        Check(ledger.Length==36 && XP==0 && P.level==1 && P.claimedRewards.Count==0 && P.inventory.Single().itemId=="worn_sword","new profile");
        for(int n=1;n<=36;n++){
            string label=game.Objective; node=label.Split(' ')[0];
            int index=0;
            if(label.Contains("选路")) {node=node.Substring(0,3)+"A";index=game.Options.FindIndex(o=>o.name.StartsWith(node+" "));}
            tick=phase2=interrupts=0;ResetMechanics();
            Gate(index);
            if(node=="C1-01"){
                Check(game.Trail.Active,"trail");
                for(int i=0;i<2800 && game.Trail.Near!=TrailStop.Stone;i++) Frame(1);
                Check(game.Trail.Near==TrailStop.Stone,"trail stone "+game.Trail.X); Tap(Z);
            }
            if(label.Contains("出发")){
                int level=P.level;
                Check(game.Running && B.EncounterId==node,"entry"); ++attempts;
                while(game.Running && tick<20000){bool opened=B.CourtCoreOpen;float hp=B.CourtKeeper?.Health??0;Pilot();Observe(opened,hp);}
                Check(game.Cleared && !game.Pending,"chapter combat");ValidateMechanics();
                Row(rooms,attempts,node,level,tick,B.Hp,phase2,interrupts,"win"); ++main;
                var win=Hash(path); Tap(Z);Check(win==Hash(path),"double reward");
            }
            Check(game.Walking && !game.Pending && !game.Ended && P.claimedRewards.Count==n && ledger.Take(n).All(r=>P.claimedRewards.Contains(r.RewardId)) && P.encounterCounter==main && XP==ledger.Take(n).Sum(r=>r.XP),"settlement");
            Check(game.ReadSummit().Ready==(n==36) && game.CanEcho==(n==36),"admission");
            Save(label);
            if(n%9==0){
                Check(main==n/9*4 && P.level==new[]{10,20,35,50}[n/9-1],"chapter level");
                Console.WriteLine($"PASS {node} Lv{P.level} XP{XP} wins={main} claims={n}"); Open();
            }
        }
        Check(Enumerable.Range(2,3).All(i=>P.world.worldFlags.Contains($"choice:C{i}-A")) && P.world.landmarkChoice=="unselected","standard route");
    }
    void Run(){
        Check(!Directory.Exists(dir),"isolated directory");
        var r=new CharacterRoster(dir);
        r.CreateCampaign("试剑","swordsman",cfg); slot=r.Selected;path=r.SavePath(slot);
        Check(slot!=CharacterRoster.Original && r.Count==2 && !File.Exists(r.SavePath(CharacterRoster.Original)),"new character");
        Open(); Chapters(); Grow(); Echoes(); Finale(false); Finale(true);
    }
    void Grow(){
        node="growth";
        void Result(ProgressionResult r,string label){Check(r.Ok,label+" "+r.Message);Save(label);}
        var s=game.Service;
        Check(P.level==50 && P.claimedRewards.Count==36 && game.Walking,"town growth");
        int n=0;
        foreach(var choice in game.SkillChoices){
            int slot=n++%3;
            string old=P.skillLoadout.Snapshot(s.CreateBuild())[slot];
            Check(s.CreateBuild().HasUnlockedSkill(choice.skill.id) && game.SetSkill(Campaign.Slots[slot],old,choice.skill.id),"equip skill");
            Save("SetSkill:"+"FGH"[slot]+":"+choice.skill.id);
        }
        Check(n==4,"choices");
        foreach(string recipe in new[]{"gatebreaker_edge","duelist_charm","forge_steel","rail_trousers","signal_belt","pulley_bracelet","tide_ring","dial_compass","reflection_stone","moon_earring"}){
            Result(s.Craft(recipe,"solo_"+recipe),"Craft:"+recipe);
        }
        var shoulder=P.inventory.Single(q=>q.itemId=="rail_shoulders");
        foreach(string step in new[]{"rift_temper","moon_temper"}) Result(s.Ascend(shoulder.instanceId,step,"solo_"+step),"Ascend:"+step);
        foreach(var item in P.inventory.Where(q=>q.itemId=="ashguard_mail" || q.itemId=="windstep_boots" || P.recipes.Any(r=>r.outputInstanceId==q.instanceId)).GroupBy(q=>q.itemId).Select(g=>g.First()).ToArray()){
            Result(s.Equip(item.instanceId,s.Catalog.Item(item.itemId).slot),"Equip:"+item.itemId);
        }
        foreach(var plan in Refining.Plans){
            Result(s.Refine(P,plan),"Refine:"+plan.Name);
            if(plan.Seal==ForgeSeal.Gate || plan.Seal==ForgeSeal.Tide)Result(s.SetSeal(P,plan,true),"SetSeal:"+plan.Name);
        }
        var preset=P.activePresetId;
        Result(s.SwitchPreset(P.presets.First(i=>i.id!=preset).id),"SwitchPreset:other");
        Result(s.SwitchPreset(preset),"SwitchPreset:return");
        Open();
        Check(P.inventory.Single(q=>q.itemId=="rail_shoulders").rank==2 && EquipmentPreset.Slots.All(k=>!string.IsNullOrEmpty(CombatBuildFactory.ActivePreset(P).Get(k))),"12 pieces");
        Console.WriteLine("PASS gear, seals, build and skills");
    }
    void WalkTo(double x,double y){
        for(int i=0;i<3600;i++){
            double dx=x-(w.Quay?.X??w.Nav.X),dy=y-(w.Quay?.Y??w.Nav.Y);
            int ax=Math.Abs(dx)>1?Math.Sign(dx):0,ay=Math.Abs(dy)>1?Math.Sign(dy):0;
            if(ax==0 && ay==0)return;
            Frame(ax,ay);
        }
        Check(false,"blocked walking "+x+"/"+y);
    }
    void Enter(int id){
        Check(w.AtQuay && game.Walking,"pier");
        // Use the middle of the open walkway, avoiding corners along the mask's shortest path.
        var center=w.Quay.Map.sites[id].center;
        WalkTo(w.Quay.X,160);WalkTo(center[0],160);WalkTo(center[0],center[1]);
        Check(w.Near==QuayMap.Ids[id],"near door "+id);
        Milestone("door",w.Near);Tap(Z);Check(w.Prompt==id,"confirm door");
        tick=phase2=interrupts=0;Tap(Z);
        Check(game.Running && game.Service.ActiveAdventures==1,"admission");
        ++attempts;
    }
    void Cross(){
        Check(w.SouthRingOpen && !w.AtQuay,"ring open");
        WalkTo(720,602);WalkTo(846,602);Check(w.Near=="south_ring","ring");
        Tap(Z);Check(w.Prompt==QuayMap.South,"ring prompt"); Tap(Z);
        for(int i=0;i<100 && w.Departing;i++)Frame();
        Frame();Frame();Check(w.AtQuay && game.Walking,"cross");Milestone("cross",w.MapId);
    }
    void Board(){
        Gate(game.Options.FindIndex(o=>o.name.StartsWith("回响追件")));
        Check(host.atlas==AtlasPage.EchoHunt,"echo board");
    }
    void Echoes(){
        node="echo-board";Board();Tap(Z);Check(w.Destination==0,"echo mark");Cross();
        for(int i=0;i<4;i++){
            node="echo-"+i;Enter(i);var driver=new EchoPilot();
            Check(game.Echo?.Index==i,"echo entry");
            while(game.Running && tick<20000){
                var cmd=driver.Keys(game,tick,false);
                Frame(cmd.x,cmd.y,cmd.key);driver.Held(cmd.key);
            }
            Check(w.DoorResult && game.Cleared && P.echo.Wins==++echo && P.echo.Pieces==echo && P.claimedRewards.Count==36 && !game.Ended,"echo battle "+B.Enemies[0].Health);
            Row(rooms,attempts,node,P.level,tick,B.Hp,phase2,interrupts,"win");Save("echo-win");
            var win=Hash(path);
            if(i==3)Tap(RightArrow);
            Tap(Z);
            Check(w.AtQuay==(i!=3) && game.Walking && Hash(path)==win && game.Service.ActiveAdventures==0,"echo landing");
            Save("echo-return");
        }
        Console.WriteLine("PASS 4 echoes");Open();
        node="echo-buy";Board();
        for(int i=0;i<2;i++){
            if(i==1)Tap(DownArrow);
            Tap(RightArrow);if(i==0)Tap(RightArrow);
            Check(host.echoColumn==2 && host.echoRow==i,"buy selection");
            Tap(Z);Check(host.echoReview==EchoPattern.All[i].Item,"buy review");Tap(RightArrow);Tap(Z);
            Check(P.echo.Pieces==2-2*i && P.echo.Owned(EchoPattern.All[i].Item),"buy");Save("BuyEcho:"+EchoPattern.All[i].Item);
            Check(host.echoColumn==1,"owned column");Tap(Z);Check(P.echo.Reversed(P.activePresetId,EchoPattern.All[i].Item),"turn"); Save("TurnEcho:"+EchoPattern.All[i].Item);
        }
        Tap(Escape);Check(host.atlas==AtlasPage.Closed,"close");Open();
    }
    void Finale(bool rematch){
        node=rematch?"summit-rematch":"summit";
        string previous=Hash(path);
        Gate(game.Options.FindIndex(o=>o.name.Contains("抹平者")));
        Check(host.visitPage==VisitPage.Summit,"summit menu");
        if(rematch){
            for(int i=0;i<7 && host.visitChoices[host.visitIndex].text!="重读尾页";i++)Tap(DownArrow);
            Tap(Z);Check(host.visitPage==VisitPage.SouthGate && previous==Hash(path),"reread");Save("reread");
        }
        Tap(Z);Check(w.Destination==QuayMap.Summit,"mark summit");Cross();Enter(QuayMap.Summit);
        var t=game.Trial;var rules=CampaignTables.Rules.Single();
        Check(t.Sample.Seats.Length==1 && t.Sample.Seats[0].Job==P.classId && t.Build.maxHp==rules.MaxHp && t.Build.maxMp==rules.MaxMp && t.Build.attackScale==rules.AttackScale && t.Build.damageReductionPercent==rules.Defense && t.EquippedSkills.SequenceEqual(P.skillLoadout.Snapshot(game.Service.CreateBuild())),"normalized build");
        Check(EquipmentPreset.Slots.All(k=>t.EquippedItem(k)?.instanceId==CombatBuildFactory.ActivePreset(P).Get(k)),"trial gear");
        Save("solo-admitted");
        int mask=0;
        while(game.Running && tick<10000){
            var f=t.Sample;
            if((mask&(1<<f.Step))==0){Milestone("phase:"+f.Step,$"hp={t.Hp}:mp={t.Mp}");mask|=1<<f.Step;}
            var c=RaidPilot.Next(f,0).Combat;
            InputKey k=c.Guard?D:c.Break?S:c.BasicAttack?X:None;
            Frame(c.Horizontal,c.Depth,UnityKeyboardAdapter.IsHeld(k)?None:k);
        }
        Check(mask==63 && game.Cleared && !game.Pending && game.Ended==rematch && previous==Hash(path),$"trial failed {mask} {t.Sample.Failure} hp={t.Hp}");
        ++final;Row(rooms,attempts,node,P.level,tick,t.Hp,mask,"","win");Save("solo-win-before-confirm");
        if(rematch){Check(w.DoorResult,"return options"); Tap(RightArrow);}
        Tap(Z);
        Check(game.Ended && game.Walking && !game.Pending && !w.AtQuay && host.visitPage==VisitPage.SouthGate && host.storyIndex==host.ReadStory().Pages.Count-1 && (Hash(path)==previous)==rematch,"ending");Save("ending:"+host.ReadStory().Pages.Last().title);
        Tap(Escape);Check(host.visitPage==VisitPage.Closed,"close ending");Open();
        Check(game.Ended && P.world.worldFlags.Count(q=>q==TrialGate.CompletionFlag)==1 && P.echo.Wins==4 && P.echo.Count==2 && P.echo.Used(P.activePresetId)==2 && P.encounterCounter==16 && P.claimedRewards.Count==36 && XP==76433,"lost progression");
        Console.WriteLine($"PASS {node} 6 phases; town, ending and restart");
    }
    internal static void Start(){
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;Time.unscaledDeltaTime=1f/120;
        using var net=new NetWatch();
        using(journey=new StreamWriter("journey.csv"))using(rooms=new StreamWriter("rooms.csv"))using(ticks=new StreamWriter("ticks.csv"))using(events=new StreamWriter("events.csv")){
            journey.WriteLine("index,frame,node,action,level,xp,encounter,claims,lastClaim,gold,materials,inventory,equipped,skills,echoWins,pieces,patterns,reversed,summit,ended,pending,active,map,sha256");
            rooms.WriteLine("attempt,node,level,ticks,hp,phase2,interrupts,result");ticks.WriteLine("first,count,node,x,y,key");events.WriteLine("frame,node,tick,event,detail");
            var tour=new Tour();
            try {tour.Run();tour.Check(net.Count==0,"network");
                var report=$"PASS swordsman AAA Lv{tour.P.level} XP={tour.XP} claims={tour.P.claimedRewards.Count} main={tour.main} echo={tour.echo} trial={tour.final} attempts={tour.attempts} frames={tour.frame} checks={tour.saved} reloads={tour.restarts-1} endings=1 System.Net={net.Count}";
                File.WriteAllText("result.txt",report+"\n");Console.WriteLine(report);}
            catch(Exception e){Console.Error.WriteLine(e);Environment.ExitCode=1;}
            finally{tour.Flush();tour.host?.canvas.Dispose();}
        }
    }
}
}}
