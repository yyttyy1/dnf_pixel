using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.Input.InputKey;

internal static class Keys {
    internal static readonly HashSet<InputKey> Down=new(), Held=new();
    internal static void Set(int x,int y,InputKey k) {
        var previous=new HashSet<InputKey>(Held);
        Held.Clear(); Down.Clear();
        if (x!=0) Held.Add(x>0?RightArrow:LeftArrow);
        if (y!=0) Held.Add(y>0?DownArrow:UpArrow);
        if (k!=None) Held.Add(k);
        Down.UnionWith(Held); Down.ExceptWith(previous);
    }
}

internal sealed partial class Replay {
    readonly string root,selected;
    readonly Offline host;
    Replay(string way,bool restart) {
        route=way; job="summoner"; mage=true; id=job+"-"+way; forks=route=="bridge"?"BBB":"ABA";
        var data=Directory.CreateDirectory("install/Campaign_Data").FullName;
        var user=Directory.CreateDirectory("mock/DuskBell/TwinJourney15").FullName;
        Check(Directory.Exists(Path.Combine(user,"CampaignProfile"))==restart,"fresh root");
        root=CampaignDataFolder.Open(data,user,false,out string notice);
        Check(root==Path.Combine(user,"CampaignProfile") && notice==null,"data folder");
        var r=new CharacterRoster(root);
        var sword=CharacterRoster.Original;
        if (!restart) {
            Check(r.Count==1 && !r.Locked && r.Selected==sword && r.Get(sword).ClassId=="swordsman","default");
            var first=Open(sword);
            Check(first.P.level==1 && !first.Summoner && first.P.inventory.Single().itemId=="worn_sword","new sword");
            var original=r.SavePath(sword);
            File.WriteAllText("default.sha256",Stamp(original));
            File.WriteAllText("owners.csv","station,default,job,level,claims,encounters,weapon,sha256,mtime,bak,selected\n");
            Sword(r,"before-create");
            r.CreateCampaign("铃枝",job,cfg);
        }
        selected=r.Selected; path=r.SavePath(selected);
        Check(selected!=sword && path!=r.SavePath(sword) && File.Exists(path),"new file");
        game=Open(selected);
        host=new Offline(game,root); controls=host.Pad;
        Keys.Set(0,0,None); game.Signal=Signal;
        Campaign Open(string slot) {
            CampaignDataFolder.UpgradeAdventures(root,cfg,15);
            var c=new Campaign(cfg,r.SavePath(slot),r.Get(slot).ClassId);
            CampaignDataFolder.MarkFirstCampaign(root,15);
            c.Sides=new SideStore(c.Service,slot,15);
            return c;
        }
    }
    static string Stamp(string file) {
        string Digest(string f)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(f)));
        return $"{Digest(file)},{File.GetLastWriteTimeUtc(file).Ticks},{(File.Exists(file+".bak")?Digest(file+".bak"):"-")}";
    }
    bool Sword(CharacterRoster r,string station) {
        const string key=CharacterRoster.Original;
        string stamp=Stamp(r.SavePath(key));
        var slot=r.Get(key); var p=r.Preview(key,cfg);
        var weapon=p.inventory.Single().itemId;
        Check(slot.Name=="初行剑士" && slot.ClassId=="swordsman" && !slot.Archived && p.classId==slot.ClassId &&
              p.level==1 && p.experience==0 && p.claimedRewards.Count==0 && p.encounterCounter==0 && weapon=="worn_sword" &&
              stamp==File.ReadAllText("default.sha256"),"default crossed: "+station);
        File.AppendAllText("owners.csv",$"{station},{key},{slot.ClassId},{p.level},{p.claimedRewards.Count},{p.encounterCounter},{weapon},{stamp},{r.Selected}\n");
        return true;
    }
    static string scenario;
    bool Direct=>scenario=="direct";
    const string BadRound="市场轮次、货架或订单数量异常";
    void Projection() {
        if(!File.Exists("projection.csv")) File.WriteAllText("projection.csv","wins,echo,profileRound,projectedRound,wireSha256,read\n");
        var before=Snapshot;
        var wire=RaidBuildLock.Pack(P);
        string result="OK";
        try {
            var view=RaidBuildWire.Read(wire);
            Check(view.encounterCounter==0 && view.echo.Wins==P.echo.Wins && view.market.Round==P.echo.Wins/3 &&
                  view.market.Stock.Count+view.market.Orders.Count+view.market.Mails.Count==0 && RaidBuildLock.Pack(view)==wire,
                  "projection fields or canonical bytes");
        } catch(ArgumentException ex) when(ex.Message==BadRound) { result=BadRound; }
        Check((result==BadRound)==(scenario=="repro" && P.echo.Wins>=3) && before==Snapshot,"unexpected wire status");
        string hash=Convert.ToHexString(SHA256.HashData(System.Text.Encoding.ASCII.GetBytes(wire)));
        File.AppendAllText("projection.csv",$"{P.encounterCounter},{P.echo.Wins},{P.market.Round},{P.echo.Wins/3},{hash},{result}\n");
    }
    void EnterSummit() {
        host.Cross(); var before=Hash;
        host.Door(QuayMap.Summit);
        if(scenario!="repro") { Summit(); return; }
        Check(!game.InTrial && game.ReadSummit().Ready && game.Walking && game.Service.ActiveAdventures==0 &&
              game.Message=="山门未开放，请核对主线交付。" && before==Hash,"expected gate refusal");
        Save("admission-refused");
        using var admission=new RaidBuildLock(new ProgressionCatalog(cfg),ExpeditionHall.Version,"solo");
        Check(!admission.TryEnter(0,"solo",ExpeditionHall.Version,P,out _,out var why) && why==BadRound,"gate diagnostic");
        Console.WriteLine($"REPRO {game.Message} Ready={game.ReadSummit().Ready} active={game.Service.ActiveAdventures} reason={why}");
    }
}

namespace DnfPixel.Adventure {
    // Managed scene boundary; the second copy of Homecoming.cs changes only the class name.
    internal sealed partial class Offline {
        readonly Campaign game;
        readonly CampaignControls controls;
        readonly InputRouter keys;
        readonly WorldDriver world;
        readonly byte[] broken=Mask("broken"),repaired=Mask("repaired");
        internal WorldDriver Map=>world;
        internal CampaignControls Pad=>controls;
        static byte[] Mask(string key)=>File.ReadAllBytes("Assets/Resources/TownV02/"+key+".bytes");
        internal Offline(Campaign game,string root) {
            this.game=game;
            keys=new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
            controls=new CampaignControls(game,keys);
            world=controls.OpenWorld(broken,repaired);
            world.LoadQuay=()=>new QuayWalk(JsonSerializer.Deserialize<QuayMap>(Mask("Quay/bell_quay_objects"),
                new JsonSerializerOptions{IncludeFields=true}),Mask("Quay/bell_quay_walkmask"));
            world.LoadTown=spawn=>{
                var nav=new TownWalkV02(broken,repaired);
                if(!spawn) nav.LandWest();
                return nav;
            };
            world.TravelFence=Fence;
            world.SouthGate=OpenHomecoming;
            game.ShowHomecoming=world.OnHomecoming;
            game.ShowSummit=OpenSummit;
            if(!File.Exists("travel.csv")) File.WriteAllText("travel.csv","event,map,x,y,near,level,landmark,claims,ended,walkFrames\n");
            Record("boot");
        }
        int storyIndex,rosterPage,walkFrames;
        bool rosterArchive,settingsOpen;
        enum AtlasPage { Closed,Roster,Residents }
        AtlasPage atlas;
        string RosterId=>throw new InvalidOperationException();
        void RosterPick(string id)=>throw new InvalidOperationException();
        void SetAtlas(AtlasPage page)=>throw new InvalidOperationException();
        void Shortcut(int i)=>throw new InvalidOperationException();
        void ToggleSfx()=>throw new InvalidOperationException();
        void SyncPanel()=>throw new InvalidOperationException();
        void ReturnExpedition(DnfPixel.Expedition.ExpeditionDestination mode)=>throw new InvalidOperationException();
        partial void OpenEchoHunt()=>throw new InvalidOperationException();
        bool PreferencesFrame()=>false;
        void Fence()=>world.Freeze();
        void DrawStage()=>world.Sync();
        StoryBook ReadStory()=>new StoryBook(game.P.claimedRewards,game.P.world.worldFlags,game.P.world.landmarkChoice,
            game.TownVisualState.LamplighterRescued,game.Ended);
        double Xpos=>world.Quay?.X??world.Nav.X;
        double Ypos=>world.Quay?.Y??world.Nav.Y;
        void Must(bool ok,string label) {
            if(!ok) throw new Exception($"{label} at {world.MapId} {Xpos},{Ypos} near={world.Near} {game.Message}");
        }
        void Record(string label)=>File.AppendAllText("travel.csv",$"{label},{world.MapId},{Xpos:F3},{Ypos:F3},{world.Near},"+
            $"{game.P.level},{game.P.world.landmarkChoice},{game.P.claimedRewards.Count},{game.Ended},{walkFrames}\n");

        void Input(int dx,int dy,InputKey key) {
            Keys.Set(dx,dy,key);
            if (!TickHomecoming()) world.Frame(50,false);
            world.Sync();
            if (dx!=0 || dy!=0) ++walkFrames;
        }
        internal void Tap(InputKey key) { Input(0,0,None); Input(0,0,key); }
        void Walk(string goal,int gate=-1) {
            world.Sync();
            if(world.Near==goal) return;
            bool quay=world.AtQuay;
            var guide=new GuidePath();
            // A stride may finish past a one-pixel corner. Replan from the actual feet.
            for(int n=0;n<32 && world.Near!=goal;n++) {
                int width=quay?640:1536;
                // A home marker belongs to a journal pin and clears on the next world frame.
                if(quay) world.Quay.PointTo(gate);
                else {
                    var site=TownWalkV02.Sites.FirstOrDefault(s=>s.id==goal);
                    Must(guide.Find(world.Visual.BridgeOpen?repaired:broken,Xpos,Ypos,
                        goal=="south_ring"?846:site.x,goal=="south_ring"?602:site.y),"path "+goal);
                }
                var path=(quay?world.Quay.Route():guide.Points).ToArray();
                int start=0;
                while(start+1<path.Length && world.Near!=goal) {
                    int end=start+1,delta=path[end]-path[start];
                    while(end+1<path.Length && path[end+1]-path[end]==delta) ++end;
                    int dx=Math.Sign(path[end]%width-path[start]%width),dy=Math.Sign(path[end]/width-path[start]/width);
                    double Remaining()=>dx*(path[end]%width+.5-Xpos)+dy*(path[end]/width+.5-Ypos);
                    int stuck=0;
                    while(Remaining()>0 && world.Near!=goal && stuck<15) {
                        var before=Remaining(); Input(dx,dy,None);
                        stuck=before==Remaining()?stuck+1:0;
                    }
                    if(stuck>=15) { Input(0,0,None); break; }
                    start=end;
                }
            }
            Must(world.Near==goal,"walk "+goal);
        }
        internal bool Open(string site) {
            Walk(site); Record("near-"+site); Tap(Z);
            return game.ActiveSite==site && game.SiteRoutes;
        }
        internal void Pick(int row) {
            for(int i=0;i<game.SiteCount && game.SiteIndex!=row;i++) Tap(DownArrow);
            Must(game.SiteIndex==row,"select row "+row); Tap(Z);
        }
        internal void Trail() {
            Must(game.Trail.Active,"trail");
            for(int i=0;i<1600 && game.Trail.Near!=TrailStop.Stone;i++) Input(1,0,None);
            Must(game.Trail.Near==TrailStop.Stone,"white stone"); Tap(Z);
        }
        internal void Cross() {
            Walk("south_ring"); Record("before-transfer"); Tap(Z);
            Must(world.Prompt==QuayMap.South,"south prompt"); Tap(Z);
            Must(world.AtQuay && game.Walking && Xpos==320 && Ypos==224,"quay"); Record("arrival");
        }
        internal void Door(int n) {
            Walk(QuayMap.Ids[n],n); Record("near-"+n); Tap(Z);
            Must(world.Prompt==n && game.Walking,"door prompt"); Tap(Z); Record("confirm-"+n);
        }
        internal void ExitDoor(int n) {
            Must(world.DoorResult && world.Option==1,"exit"); Tap(Z);
            var q=world.Quay; var p=q.Map.sites[n].solo;
            Must(game.Walking && q.X==p[0] && q.Y==p[1] && world.Near==null,"exit landing"); Record("landing-"+n);
        }
        internal void Home() {
            Must(visitPage==VisitPage.SouthGate && storyIndex==ReadStory().Pages.Count-1 &&
                 !world.AtQuay && Xpos==720 && Ypos==728,"homecoming");
            Record("south-gate"); Tap(Escape); Must(visitPage==VisitPage.Closed,"dismiss"); Record("town");
        }
        internal void Reread() {
            Must(ReadStory().Pages.Last().title.StartsWith("尾声"),"epilogue");
            OpenSummit(); int index=visitChoices.FindIndex(c=>c.text=="重读尾页");
            Must(index>=0,"reread choice");
            for(int i=0;i<index;i++) Tap(DownArrow);
            Tap(Z); Must(visitPage==VisitPage.SouthGate && storyIndex==ReadStory().Pages.Count-1,"reread");
            Tap(Escape); Record("reread");
        }
    }
}
