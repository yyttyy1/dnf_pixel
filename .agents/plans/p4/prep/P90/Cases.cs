using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using DnfPixel.SideHunts;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedJournal
    {
        internal RecordedJournal(Campaign game, WorldDriver world, InputRouter keys)
        {
            this.game=game;
            this.world=world;
            this.keys=keys;
        }
        internal void CheckOptional(Action<bool,string> need)
        {
            game.StopTracking();
            foreach (var row in game.ReadJournal().Tasks.Where(t=>t.Id.StartsWith("hunt:") || t.Id.StartsWith("sail:")))
            {
                world.Shortcut(4); OpenJournal();
                JournalFilter(row.Category, journal.Tasks.Single(t=>t.Id==row.Id));
                need(Draw() && text.Any(t=>t.Contains(row.Title)) && text.Any(t=>t.Contains(row.Reward)),"UI missing details");
                need(Draw(text.Single(t=>t.Contains("追踪此项"))) && game.OptionalLead?.Id==row.Id && world.Panel==0,"UI pin");
                need(Draw("取消追踪",true) && !game.HasJournalPin,"UI cancel");
            }
        }
    }
}

internal static partial class Check
{
    internal static InputKey Down, Held;
    static bool PhysicalProbe => true;
    static WorldDriver world;
    static InputRouter keys;
    static readonly string[] maps = { FerryBoard.Mist, FerryBoard.Lantern, FerryBoard.Mirror };
    const string Town = "Assets/Resources/TownV02/";
    static string Sail(string map) => "sail:" + map;
    static JournalTask[] Optional => game.ReadJournal().Tasks.Where(t => t.Id.StartsWith("sail:") || t.Id.StartsWith("hunt:")).ToArray();
    static FileStream Block() => new FileStream(file+".writer",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);
    static byte[] Mask(bool bridge) => File.ReadAllBytes(Town + (bridge ? "repaired" : "broken") + ".bytes");
    static QuayWalk Quay(bool blocked)
    {
        string prefix = Town + "Quay/bell_quay_";
        var spec = JsonSerializer.Deserialize<QuayMap>(File.ReadAllText(prefix+"objects.bytes"),new JsonSerializerOptions { IncludeFields = true });
        var floor = File.ReadAllBytes(prefix+"walkmask.bytes");
        if (blocked) floor[FerryBoard.Y*640+FerryBoard.X] = 0;
        return new QuayWalk(spec,floor);
    }

    sealed class Boat : IFerryVisit
    {
        internal FerryTrip trip;
        public string MapId => trip.MapId;
        public FerryExit Step(float ms) => FerryExit.Quay;
        public void Draw() { }
        public void Dispose() { }
    }

    static void Load(string job, params string[] routes)
    {
        game = new Campaign(config, file, job);
        game.Sides = new SideStore(game.Service, "default", 15);
        keys = new InputRouter(new InputSettingsStore(file+".input"));
        world = new CampaignControls(game,keys).OpenWorld(Mask(false), Mask(true));
        world.LoadTown = spawn => { var nav = new TownWalkV02(Mask(false),Mask(true)); if (!spawn) nav.LandWest(); return nav; };
        world.LoadQuay = () => Quay(false);
        world.Animate = false;
        foreach (string id in routes) Need(world.Ferries.Register(id, t=> new Boat { trip=t }), "register "+id);
    }

    static void Seed(string job, string lane, string test)
    {
        var folder = Directory.CreateDirectory(test+"-"+job+"-"+lane);
        file = Path.Combine(folder.FullName,"save.json");
        File.Copy(job+"-"+lane+".json",file);
        Load(job,maps);
    }

    // HUNT_INPUT

    static void Key(InputKey down=InputKey.None, InputKey held=InputKey.None)
    {
        Down = down; Held = held;
        world.Frame(17,false);
        Down = Held = InputKey.None;
    }

    static void Street(string site)
    {
        bool bridge = world.Visual.BridgeOpen;
        var pt = site=="south_ring" ? (846,602) : TownWalkV02.Sites.Where(s=>s.id==site).Select(s=>(s.x,s.y)).Single();
        var nav = world.Nav;
        var route = new GuidePath();
        Need(route.Find(Mask(bridge), nav.X, nav.Y, pt.Item1,pt.Item2),"town path "+site);
        foreach (int p in route.Points.Skip(1)) nav.Move(p%1536-nav.X,p/1536-nav.Y,bridge,false);
        Need(world.Near==site,"arrival "+site+" vs "+world.Near);
    }

    static void South()
    {
        Street("south_ring");
        Key(InputKey.Z); Key(InputKey.Z); Key();
        Need(world.AtQuay && world.Destination<0,"south crossing");
    }

    static void Home()
    {
        var q = world.Quay;
        if (q.Guide!=QuayMap.Home) q.PointTo(QuayMap.Home);
        foreach (int p in q.Route().ToArray()) q.Move(p%640-q.X,p/640-q.Y);
        Need(world.Near=="home_ring","home ring");
        Key(InputKey.Z); Key(InputKey.Z); Key();
        Need(!world.AtQuay && !world.TravelOpen,"return town");
    }

    static void Sign(bool guided, int row=0)
    {
        var q = world.Quay;
        if (guided)
        {
            var points = q.Route().ToArray();
            Need(q.FerryGuide && q.Guide<0 && points.Last()==FerryBoard.Y*640+FerryBoard.X,"board flood");
            foreach (int p in points) q.Move(p%640-q.X,p/640-q.Y);
        }
        else { q.Move(0,FerryBoard.Y-q.Y); q.Move(FerryBoard.X-q.X,0); }
        Need(world.Near==FerryBoard.Site,"quay sign");
        Key(InputKey.Z,InputKey.Z); Key(InputKey.Z,InputKey.Z); Key();
        Need(world.FerryMenu && !world.FerryAway && world.FerryRow==row,"preselect "+row);
    }

    static void Navigate()
    {
        foreach (string job in new[]{ "swordsman", "summoner" })
        foreach (string lane in new[]{ "standard", "bridge", "clock" })
        {
            Seed(job,lane,"route");
            string before = Snapshot;
            Need(Optional.Length==4,"unread routes");
            for (int c=1;c<=4;c++)
            {
                Need(game.TrackJournal("hunt:"+c),"pin elite");
                Street(Lead.Site);
                Key(InputKey.Z);
                Need(game.HuntOffer?.Chapter==c,"actual site "+c);
                Key(InputKey.Escape);
            }
            South();
            Need(world.Quay.Guide==QuayMap.Home && !world.Quay.FerryGuide, "town lead at pier");
            Sign(false); Key(InputKey.Escape); Home();
            Need(game.OptionalLead?.Id=="hunt:4" && Optional.Length==7 && Snapshot==before,"discovery or crossing changed reward");
            var hud = new RecordedJournal(game,world,keys);
            hud.CheckOptional(Need);
            Need(!game.HasJournalPin && Snapshot==before,"UI cancel modified profile");
            Need(game.TrackJournal(Sail(maps[2])) && world.MarkDoor(4) && !game.HasJournalPin,"gate override");
            world.UnmarkDoor();
            Need(game.TrackJournal(Sail(maps[0])),"route pin");
            South(); world.CancelQuayLead();
            Need(!game.HasJournalPin && !world.Quay.Route().Any(),"quay cancel");
            Home();
            Need(!game.HasJournalPin && Snapshot==before,"cancel survived");
            foreach (int i in new[]{2,1,0})
            {
                string id = Sail(maps[i]);
                var activity=(SideActivity)(13+i);
                before = Snapshot;
                Need(game.TrackJournal(id) && Lead.Site=="south_ring", "pin "+id);
                South(); Sign(true,i);
                Key(InputKey.Escape); Key();
                Need(!world.FerryMenu && world.QuayLead?.Id==id,"menu cancel lost target");
                Sign(true,i);
                if (i==2)
                {
                    Key(InputKey.RightArrow); Key(InputKey.Z);
                    Need(world.FerryAway && ((Boat)world.Ferries.Visit).trip.Mode==FerryMode.Practice,"practice");
                    Need(game.Sides.FinishSolo(activity,Guid.NewGuid().ToString("N"),true,true)==SideResult.Rejected,"practice paid");
                    Key();
                    Need(world.QuayLead?.Id==id && world.Quay.FerryGuide,"practice lost lead");
                    Sign(true,i);
                }
                Key(InputKey.Z);
                Need(world.FerryAway && world.MapId==maps[i] && ((Boat)world.Ferries.Visit).trip.Mode==FerryMode.Full,"requested trip");
                Need(game.Sides.FinishSolo(activity,Guid.NewGuid().ToString("N"),false,false)==SideResult.Rejected && before==Snapshot,"withdrawal paid");
                string run=Guid.NewGuid().ToString("N");
                using(Block())
                {
                    Need(game.Sides.FinishSolo(activity,run,true,false)==SideResult.Retry && !Task(id).Done && game.HasJournalPin,"lock paid");
                    Need(!game.TrackJournal(id) && Snapshot==before,"lock changed save");
                }
                game.Confirm(); Key();
                Need(world.AtQuay && !game.HasJournalPin && !world.Quay.Route().Any() && world.QuayLead==null,"complete cleanup "+id);
                Need(Task(id).Done && Task(id).In(JournalGroup.Completed) && !game.TrackJournal(id),"archive "+id);
                string settled=Snapshot;
                Need(game.Sides.FinishSolo(activity,run,true,false)==SideResult.AlreadyApplied && Snapshot==settled,"repeat "+id);
                Home();
            }
            Load(job);
            Need(Optional.Count(t=>t.Done)==3 && !game.HasJournalPin && game.Rumors.Count==4,"archive without providers");
            Console.WriteLine($"PASS {job}/{lane}: four sites, south/home, held input, menu preselection, practice, lock recovery and three keepsakes");
        }
        Seed("swordsman","standard","cut");
        game.DiscoverSailings(false);
        Need(game.TrackJournal(Sail(maps[0])),"closed sign setup");
        world.LoadQuay = ()=>Quay(true);
        South();
        Need(!game.HasJournalPin && !world.FerrySign && !world.Quay.Route().Any(),"closed sign retained lead");
        for (int i=0; i<=5; i++) { world.Quay.PointTo(i); Need(world.Quay.Route().Any(),"original gate"); }
        Home();
        Console.WriteLine($"PASS disconnected sign + original gates; {assertions} navigation assertions");
    }

    static void OptionalCases()
    {
        file = Path.Combine(Directory.CreateDirectory("fresh").FullName,"save.json");
        Load("swordsman", maps);
        game.DiscoverSailings(false);
        Need(Optional.Length==0 && !game.TrackJournal("hunt:1") && !game.TrackJournal(Sail(maps[0])), "spoilers in new profile");
        foreach (var job in new[]{ "swordsman", "summoner" })
        {
            Seed(job,"standard","eligibility");
            string baseline = Snapshot;
            Need(Optional.Length==4 && Optional.All(t=>t.CanTrack && !t.Primary), "unseen ferry on eligible seat");
            Need(game.OpenSite("notice_board"), "open board");
            int index=Enumerable.Range(0,game.SiteCount).Single(i=>game.SiteRow(i).title.Contains("百工灯会"));
            Need(Optional.Length==4, "unread festival");
            game.PickSiteRow(index);
            Need(game.Festival.Open && Optional.Length==5 && Task(Sail(maps[1])).In(JournalGroup.Commission), "festival notice");
            game.CloseSite();
            Need(game.TrackJournal(Sail(maps[1])) && Lead.Site=="south_ring" && !game.TrackJournal(Sail(maps[0])), "other trip leaked");
            Need(Snapshot==baseline,"reading wrote a reward");
            Load(job,FerryBoard.Mirror);
            Need(Optional.Length==4 && !game.HasJournalPin, "unconfirmed discovery persisted");
            game.DiscoverSailings(false);
            Need(Optional.Length==5 && Task(Sail(maps[2])).CanTrack && !game.TrackJournal(Sail(maps[1])),"absent route");
            for (int c=1;c<=4;c++)
            {
                var id = "hunt:"+c;
                var row = Task(id);
                Need(row.In(JournalGroup.Rumor) && row.Reward==game.SealLabel(c),"seal label");
                Need(game.TrackJournal(id) && Lead.Site==game.Rumors.Chapter(c).Site && game.JournalPinned(row),"elite pin");
                Need(game.TrackRumor(c) && !game.HasJournalPin && game.TrackJournal(id) && game.TrackedSite==null,"old rumor replaced");
                game.StopTracking();
                Need(game.OptionalLead==null && !game.HasJournalPin && game.TrackJournal(id),"elite cancel");
                Need(game.OpenSite(row.Site) && row.Title.Contains(game.HuntOffer.Name),"hunt name mismatch");
                game.PickSiteRow(1);
                world.Sync();
                Need(game.Hunt!=null && game.JournalLead==null,"hunt at site");
                game.Leave(); world.Sync();
                Need(Lead.Id==id && !Task(id).Done,"retreat cleared pin");
                game.OpenSite(row.Site); game.PickSiteRow(1); world.Sync();
                var snapshot = Snapshot;
                using (Block())
                {
                    for (int i=0;i<18000 && game.Running;i++) game.Tick(Input(game.Hunt));
                    Need(game.HuntPending && Snapshot==snapshot && !Task(id).Done && game.HasJournalPin, "pending seal: "+id+" "+game.Message);
                }
                game.Confirm(); game.Confirm(); world.Sync();
                Need(game.Walking && game.OptionalLead==null && !game.HasJournalPin && game.HasSeal(c), "seal cleanup");
                Need(Task(id).In(JournalGroup.Completed) && !game.TrackJournal(id),"sealed challenge repinned");
            }
            Load(job,maps);
            Need(Optional.Length==4 && Optional.All(x=>x.Done) && game.Rumors.Count==4,"elite archive reload");
            Console.WriteLine("PASS "+job+" four elite inputs, retreats, locked seals, archive; festival-only and partial registration");
        }
    }
}
