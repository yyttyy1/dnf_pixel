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
using System.Runtime.Loader;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure {
internal static class SwordCheck { static void Main(string[] args) {
    AssemblyLoadContext.Default.Resolving += (ctx,name) => name.Name.StartsWith("UnityEngine") ? ctx.LoadFromAssemblyPath(Path.Combine(args.Single(),name.Name+".dll")) : null;
    Run();
}
[System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
static void Run() => M4Game.Tour.Start();
}
public sealed partial class M4Game {
sealed class ScreenProbe : ISettingsScreen {
    public ScreenMode Current => Safe;
    public ScreenMode Safe => new ScreenMode(1280,720);
    public bool Fits(ScreenMode mode) => mode.Same(Safe);
    public void Apply(ScreenMode mode) => throw new InvalidOperationException();
}
static readonly JsonSerializerOptions json = new JsonSerializerOptions { IncludeFields=true };
static byte[] Mask(string name) => File.ReadAllBytes("Assets/Resources/TownV02/" + name + ".bytes");
static QuayWalk LoadQuay() => new QuayWalk(JsonSerializer.Deserialize<QuayMap>(Mask("Quay/bell_quay_objects"),json), Mask("Quay/bell_quay_walkmask"));
static TownWalkV02 LoadTown(bool spawn) {
    var town = new TownWalkV02(Mask("broken"),Mask("repaired"));
    if (!spawn) town.LandWest();
    return town;
}
internal sealed partial class Tour {
    sealed class NetWatch:EventListener {
        internal int Count;
        protected override void OnEventSourceCreated(EventSource s) { if (s.Name.StartsWith("System.Net.")) EnableEvents(s,EventLevel.Verbose); }
        protected override void OnEventWritten(EventWrittenEventArgs e) => System.Threading.Interlocked.Increment(ref Count);
    }
    static readonly byte[] raw=File.ReadAllBytes("Assets/Data/Campaign.json");
    CombatConfig cfg;
    readonly string data=Path.GetFullPath("install/Campaign_Data");
    readonly string user=Path.GetFullPath("mock/DuskBell/TwinJourney15");
    string dir=>Path.Combine(user,"CampaignProfile");
    M4Game host;
    Campaign game=>host.game;
    WorldDriver w=>host.world;
    GameProfile P=>game.P;
    BattleSimulation B=>game.Battle;
    string path,slot,node="create";
    int frame,tick,phase2,interrupts,saved,restarts,main,final,attempts;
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
        Check(!host.openingExpedition && host.expedition==null && w.Party==null && !host.HasCarry && !Directory.EnumerateFiles(dir,"expedition.id",SearchOption.AllDirectories).Any() && !P.world.claimedWorldRewards.Any(s=>s.StartsWith("expedition.v1.")),"network state");
        var preset=CombatBuildFactory.ActivePreset(P);
        Row(journey,++saved,frame,node,action,P.level,XP,P.encounterCounter,P.claimedRewards.Count,P.claimedRewards.LastOrDefault(),P.gold,string.Join("|",P.materials.Select(q=>q.itemId+":"+q.quantity)),string.Join("|",P.inventory.Select(q=>q.itemId+":"+q.rank)),string.Join("|",EquipmentPreset.Slots.Select(s=>CombatBuildFactory.Find(P,preset.Get(s))?.itemId).Where(v=>v!=null)),string.Join("|",P.skillLoadout.Snapshot(game.Service.CreateBuild())),P.echo.Wins,P.echo.Pieces,P.echo.Count,P.echo.Used(preset.id),game.ReadSummit().Ready,game.Ended,game.Pending,game.Service.ActiveAdventures,w.MapId,Hash(path));
        journey.Flush();
    }
    void Open(){
        string before=path==null?null:Hash(path);
        cfg=JsonSerializer.Deserialize<CombatConfig>(raw,json);
        host = new M4Game { config=cfg };
        host.Boot(data,user);
        slot=host.RosterId;
        path=host.RosterSavePath();
        Check(host.DataFolder==dir && slot==CharacterRoster.Original && host.roster.Count==1 && !game.Summoner && w.MapId=="dusk_town", "default");
        game.Signal+=e=>{
            if(e.Type==CombatEventType.EnteredPhase) phase2=tick;
            if(e.Type==CombatEventType.Interrupted && e.SourceId=="player" && e.Detail!="rift_rebound" && e.Detail!="court_echo") ++interrupts;
            if(e.Type==CombatEventType.EnteredPhase || e.Type==CombatEventType.Interrupted || e.Type==CombatEventType.RoomCleared || e.Type==CombatEventType.EnemyDied) Milestone(e.Type.ToString(),e.TargetId+":"+e.Detail);
        };
        UnityKeyboardAdapter.Set(0,0,None);
        Check((before==null || before==Hash(path)) && game.Walking && !game.Pending && !w.AtQuay && game.Service.ActiveAdventures==0,"restart");
        Save(restarts++==0?"default-swordsman":"reopen");
    }
    string last; int first;
    void Flush(){ if(last!=null) Row(ticks,first,frame-first+1,last.Split(',')[0],last.Split(',')[1],last.Split(',')[2],last.Split(',')[3]); last=null; }
    void Frame(int x=0,int y=0,InputKey key=None){
        string input=$"{node},{x},{y},{key}";
        if(input!=last){Flush(); first=frame+1; last=input;}
        ++frame; if(game.Running)++tick;
        UnityKeyboardAdapter.Set(x,y,key);
        host.Update();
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
                Console.WriteLine($"PASS {node} Lv{P.level} XP{XP} wins={main} claims={n}");
            }
        }
        Check(Enumerable.Range(2,3).All(i=>P.world.worldFlags.Contains($"choice:C{i}-A")) && P.world.landmarkChoice=="unselected","standard route");
    }
    void Run(){
        Check(!Directory.Exists(user),"isolated directory");
        Directory.CreateDirectory(data);
        Open(); Chapters(); Finale(false); Finale(true);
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
        // TrialGate.EquippedItem treats both null and an empty saved ID as an empty slot.
        foreach(string k in EquipmentPreset.Slots){
            var id=CombatBuildFactory.ActivePreset(P).Get(k);
            var item=t.EquippedItem(k);
            Check(string.IsNullOrEmpty(id)?item==null:item?.instanceId==id,"trial gear "+k);
        }
        Check(t.EquippedItem("weapon")?.itemId=="worn_sword" && EquipmentPreset.Slots.Count(k=>t.EquippedItem(k)!=null)==1,"starter sword");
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
        Check(game.Ended && P.world.worldFlags.Count(q=>q==TrialGate.CompletionFlag)==1 && P.echo.Wins==0 && P.echo.Count==0 && P.encounterCounter==16 && P.claimedRewards.Count==36 && XP==76433,"lost progression");
        Console.WriteLine($"PASS {node} 6 phases; town, ending and restart");
    }
    internal static void Start(){
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        using var net=new NetWatch();
        using(journey=new StreamWriter("journey.csv"))using(rooms=new StreamWriter("rooms.csv"))using(ticks=new StreamWriter("ticks.csv"))using(events=new StreamWriter("events.csv")){
            journey.WriteLine("index,frame,node,action,level,xp,encounter,claims,lastClaim,gold,materials,inventory,equipped,skills,echoWins,pieces,patterns,reversed,summit,ended,pending,active,map,sha256");
            rooms.WriteLine("attempt,node,level,ticks,hp,phase2,interrupts,result");ticks.WriteLine("first,count,node,x,y,key");events.WriteLine("frame,node,tick,event,detail");
            var tour=new Tour();
            try {tour.Run();tour.Check(net.Count==0,"network");
                var report=$"PASS swordsman AAA Lv{tour.P.level} XP={tour.XP} claims={tour.P.claimedRewards.Count} main={tour.main} trial={tour.final} attempts={tour.attempts} frames={tour.frame} checks={tour.saved} reloads={tour.restarts-1} endings=1 System.Net={net.Count}";
                File.WriteAllText("result.txt",report+"\n");Console.WriteLine(report);}
            catch(Exception e){Console.Error.WriteLine(e);Environment.ExitCode=1;}
            finally{tour.Flush();}
        }
    }
}
}}
