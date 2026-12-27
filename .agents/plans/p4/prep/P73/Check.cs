using System;
using System.Linq;
using System.IO;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;
using static DnfPixel.Adventure.CampaignTables;

internal static class Check
{
    static CombatConfig config;
    static int assertions;
    static Campaign game;
    static string file;
    static JournalTask Task(string id) => game.ReadJournal().Tasks.Single(x => x.Id == id);
    static JournalTask Lead => game.JournalLead;
    static string Bytes(string path) => File.Exists(path) ? Convert.ToBase64String(File.ReadAllBytes(path)) : "-";
    static string Snapshot => ProfileCodec.Encode(game.P) + Bytes(file) + Bytes(file+".bak") + Bytes(file+".bounties") + Bytes(file+".bounties.bak");
    static CombatEvent Victory(string id) => new CombatEvent(CombatEventType.RoomCleared,detail:id);
    static void Need(bool ok, string note)
    {
        assertions++;
        if (!ok) throw new Exception(Path.GetFileName(file)+": " + note);
    }
    static void Ok(ProgressionResult r) { Need(r.Ok,r.Code+" "+r.Message); game.Refresh(); }
    static ChapterClaims First => new ChapterClaims(game.Service,Ledger.Take(10).ToArray(),Routes,null);
    static void Win(string id,string lane="standard") => Ok(First.OnCombat(lane,id,Victory(id),"win:"+id));
    static void Board()
    {
        Need(game.OpenSite("notice_board") && game.SiteCount >= 2,"board not offered");
        game.PickSiteRow(1);
    }
    static void Audit(string where)
    {
        string before = Snapshot;
        var book = game.ReadJournal();
        Need(book.Tasks.Select(t => t.Id).Distinct().Count() == book.Tasks.Count, "duplicate "+where);
        Need(book.Tasks.All(t => t.Chapter <= book.Current+1 && !string.IsNullOrWhiteSpace(t.Reward) &&
            !string.IsNullOrWhiteSpace(t.Goal) && !string.IsNullOrWhiteSpace(t.Place) && !string.IsNullOrWhiteSpace(t.Contact)
            && !(t.Done && t.CanTrack) && t.In(JournalGroup.Completed)==t.Done), "bad details "+where);
        Need(book.Tasks.All(t => !t.CanTrack || t.Site == "atlas" || TownWalkV02.Sites.Any(s => s.id==t.Site)), "bad site");
        Need(book.Tasks.All(t => !t.Id.StartsWith("rumor:") || game.Rumors.Chapter(t.Chapter).Known),"rumor leak");
        Need(Lead != null && Lead.CanTrack && Lead.Primary, "missing lead "+where);
        Need(before == Snapshot, "journal changed save");
    }

    static void Main()
    {
        Console.OutputEncoding = System.Text.Encoding.UTF8;
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        foreach (var job in new[] { "swordsman", "summoner" })
            foreach (var lane in new[] { "standard", "bridge", "clock" }) Run(job,lane);
        PartialSurvey();
        Swap();
        Paths();
        Console.WriteLine($"PASS {assertions} assertions");
    }

    static void PartialSurvey()
    {
        file=Path.GetFullPath("途中改道.json");
        game=new Campaign(config,file,"swordsman");
        Win("C1-01"); Board(); Win("C1-02");
        Need(game.TrackJournal(Lead.Id) && game.OpenSite("bridge"), "switch after first room");
        game.PickSiteRow(1);
        Need(Lead.Id=="claim:route_survey" && Lead.Reward.Contains("570") && !game.HasJournalPin,
            "partial survey must subtract already paid clear");
        Board();
        Need(Task("C1-02").Done && !Task("C1-02").CanTrack && Task("C1-03").CanTrack &&
            game.ReadJournal().Chapters[0].Summary.Contains("2/4"), "gap after partial clear");
        Need(game.TrackJournal("C1-03") && game.OpenSite("gate"), "partial backtrack");
        game.PickSiteRow(game.PatrolOffer);
        Need(game.InRoom && !game.TrackJournal("c1_q04_tower_briefing"),"room should not switch leads");
        game.Leave();
        Need(Lead.Id=="C1-03" && game.HasJournalPin && !Task("C1-03").Done, "withdrawn fight counted");
        Console.WriteLine("PASS partial survey 570 XP, 2/4 clears, backtrack withdrawal retained");
    }

    static void Run(string job, string lane)
    {
        file = Path.GetFullPath(job + "-" + lane + ".json");
        game = new Campaign(config,file,job);
        Audit("spawn");
        string fresh = Snapshot;
        Need(Lead.Id=="C1-01" && game.ReadJournal().Tasks.Count==2 && Task("medal:watcher_guard").Progress.Contains("0/1"), "new character spoilers");
        Need(!game.TrackJournal("rumor:1") && !game.TrackJournal("C4-04") && !game.TrackJournal("medal:gatekeeper"),"bad pin");
        Need(game.TrackJournal("C1-01") && game.TrackJournal("medal:watcher_guard") && Lead.Id=="medal:watcher_guard", "replacement");
        game.StopTracking();
        Need(!game.HasJournalPin && Lead.Id=="C1-01" && Snapshot==fresh, "cancel");
        Need(game.TrackJournal("medal:watcher_guard"), "pin bounty");
        Win("C1-01");
        Need(Lead.Site=="atlas" && !game.TrackJournal("C1-01") && Task("medal:watcher_guard").Progress.Contains("待领章"), "award pending");
        if (job=="swordsman" && lane=="standard")
        {
            game.StopTracking(); string snap = Snapshot;
            new RecordedJournal(game).Cases(Need);
            Need(snap==Snapshot && game.TrackJournal("medal:watcher_guard"),"HUD modified saves");
        }
        using (var guard = new FileStream(file+".bounties.lock", FileMode.CreateNew, FileAccess.Write, FileShare.None,1,FileOptions.DeleteOnClose))
            Need(!game.Marks.Save(0) && Lead.Site=="atlas", "failed medal write keeps pin");
        Need(game.Marks.Save(0) && Lead.Site=="notice_board" && !game.HasJournalPin && Task("medal:watcher_guard").Done, "mark returned");
        Audit("first board");
        Need(game.TrackJournal(Lead.Id),"pin report");
        string before = Snapshot;
        using (var guard = new FileStream(file+".tmp",FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose)) Board();
        Need(Snapshot==before && Lead.Site=="notice_board" && game.HasJournalPin, "locked board");
        Board();
        Need(Lead.Id=="C1-02" && !game.HasJournalPin && !Task("rumor:1").CanTrack, "next step");
        Need(!Task("rumor:1").Goal.Contains("冲锋") && !Task("rumor:1").Title.Contains("点灯人"),"premature solution");
        if (lane=="standard")
        {
            Win("C1-02"); Board(); Win("C1-03"); Board();
        }
        else
        {
            Need(game.TrackJournal("repair:"+lane) && Lead.Site==lane,"repair lead");
            Need(game.OpenSite(lane) && game.SiteIndex==0,"repair preview");
            game.PickSiteRow(0);
            Need(Lead.Site==lane && game.P.world.landmarkChoice=="unselected", "preview cancel");
            game.OpenSite(lane); game.PickSiteRow(1);
            Need(Lead.Id=="claim:route_survey" && Lead.Reward.Contains("690") && Lead.Site=="notice_board", "survey");
            Board();
            Need(Task("C1-02").CanTrack && !Task("C1-03").CanTrack && Task("C1-02").Progress.Contains("0/1") &&
                Task("C1-02").Reward.Contains("×") && !Task("C1-02").Reward.Contains("经验") &&
                Task("medal:stone_thrower").Progress.Contains("0/2") && game.ReadJournal().Chapters[0].Summary.Contains("1/4"), "survey mistaken for clear");
            Need(!game.TrackJournal("C1-03") && game.TrackJournal("C1-02"),"gap order");
            game = new Campaign(config,file,job);
            Need(!game.HasJournalPin && Lead.Site=="notice_board" && Task("C1-02").CanTrack, "reload pin leaked");
            Need(game.TrackJournal("C1-02"), "backtrack");
            var xp = (game.P.level,game.P.experience);
            Win("C1-02");
            Need(Lead.Site=="notice_board" && !game.HasJournalPin && Task("C1-03").CanTrack && Task("C1-02").Done, "gap return");
            Win("C1-03");
            Need((game.P.level,game.P.experience)==xp && Task("medal:stone_thrower").Site=="atlas", "repaid XP");
        }
        Board();
        Need(Lead.Id=="C1-04" && Task("rumor:1").CanTrack, "briefing");
        Win("C1-04",lane);
        Board();
        Need(game.TrackJournal("rumor:1") && Lead.Site=="cracked_wall" && game.CanRevisitTower, "tower revisit");
        Ok(First.OnCombat(lane,"C1-04",new CombatEvent(CombatEventType.WallStunned,detail:"gate_wall_charge"),"lamp"));
        Need(Task("rumor:1").Done && Lead.Id=="C2-01" && !game.HasJournalPin, "lamp complete");
        Regional(lane);
        Console.WriteLine($"PASS {job}/{lane}: four chapters, 16 clears, four rumors, trial, 12 bounty goals");
    }

    static void Regional(string lane)
    {
        var graph = new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink {RewardId=r.RewardId,Trigger=r.Trigger}).ToArray());
        var claims = new RegionalClaims(game.Service,Regions,Nodes,Ledger);
        for (int i=0;i<27;i++)
        {
            var next = graph.Read(game.P).Main;
            var step = lane=="clock" ? next.Last() : next.First();
            Audit(step.NodeId);
            Need(Lead.Site==(step.Action==ChapterAction.Deliver ? "notice_board" : "gate"), "wrong regional site");
            if (step.Action==ChapterAction.Fight)
            {
                Need(Lead.Id==step.NodeId && game.TrackJournal(step.NodeId), "fight current");
                Ok(claims.Submit(new ChapterIntent(step,Victory(step.NodeId))));
                Need(Lead.Site=="notice_board" && !game.HasJournalPin && Task(step.NodeId).Done,"return after victory");
            }
            else if (step.Action==ChapterAction.Choose)
            {
                Need(next.Count==2 && game.TrackJournal(step.NodeId) && Lead.Id==step.NodeId, "choose");
                Need(game.OpenSite("gate"),"open choice");
                game.PickSiteRow(next.IndexOf(step));
                Need(Task(step.NodeId).Done && game.ReadJournal().Tasks.All(t=>t.Id!=next.First(s=>s!=step).NodeId),"choice not exclusive");
            }
            else
            {
                int c = step.NodeId[1]-'0';
                Need(!Lead.Goal.Contains("第七") && !Lead.Goal.Contains("倒影"), "uncommitted hint");
                if (step.NodeId.EndsWith("03")) Need(!game.TrackJournal("rumor:"+c),"early clue");
                Need(game.TrackJournal(Lead.Id),"pin board");
                Board();
                if (step.NodeId=="C3-03") Need(!Task("rumor:3").CanTrack && !game.TrackJournal("rumor:3"),"blocked ferry");
                if (step.NodeId=="C2-03" || step.NodeId=="C3-04" || step.NodeId=="C4-03") Resolve(c);
            }
        }
        Need(game.P.level==50 && Lead.Id==ChapterGraph.Trial && game.P.encounterCounter==16 && game.Rumors.Count==4, "summit");
        Need(Enumerable.Range(0,12).All(game.Marks.Ready),"medal count");
        Need(game.TrackJournal(ChapterGraph.Trial),"mark summit");
        // Fixture: the actual trial combat and victory UI are outside this projection test.
        Need(game.Service.TryCommitAtomic(p => { p.world.worldFlags.Add(TrialGate.CompletionFlag); return null; },out var why),why);
        game.Refresh();
        Need(Lead==null && !game.HasJournalPin && Task(ChapterGraph.Trial).Done,"trial completion");
        string before = Snapshot;
        game = new Campaign(config,file,game.P.classId);
        Need(Task("medal:watcher_guard").Done && Lead==null && Snapshot==before,"completed reload");
        if (lane=="clock" && game.Summoner) new RecordedJournal(game).Pages(Need);
    }

    static void Resolve(int c)
    {
        string id = "rumor:"+c, site = game.Rumors.Chapter(c).Site;
        int right = c==2 ? 2 : c==3 ? 1 : 3;
        Need(game.TrackJournal(id) && Lead.Site==site && game.TrackRumor(c) && !game.HasJournalPin && game.TrackedSite==site, "legacy lead");
        Need(game.TrackJournal(id) && game.TrackedSite==null, "legacy override");
        string before = Snapshot;
        Need(game.OpenSite(site),"on site");
        game.PickSiteRow(1); game.PickSiteRow(right%3+1); game.CloseSite();
        Need(before==Snapshot && Lead.Id==id,"wrong puzzle lost pin");
        game.OpenSite(site); game.PickSiteRow(1);
        using (var guard = new FileStream(file+".tmp",FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose)) game.PickSiteRow(right);
        Need(game.Pending && before==Snapshot && !game.TrackJournal(id) && !Task(id).Done, "pending paid");
        game.Confirm();
        Need(!game.Pending && Lead.Primary && !game.HasJournalPin && Task(id).Done && !game.TrackJournal(id),"retry");
        string after = Snapshot;
        game.OpenSite(site); game.PickSiteRow(0);
        Need(after==Snapshot,"replay paid twice");
    }

    static void Swap()
    {
        var roster = new CharacterRoster(Path.GetFullPath("换角"));
        Campaign Open() => new Campaign(config,roster.SavePath(roster.Selected),roster.Get(roster.Selected).ClassId);
        game=Open(); Win("C1-01");
        Need(game.Marks.Save(0) && game.TrackJournal(Lead.Id),"sword mark");
        roster.CreateCampaign("青灯","summoner",config);
        game=Open();
        Need(!game.HasJournalPin && Lead.Id=="C1-01" && !game.Marks.Claimed(0), "switch leaked");
        roster.Select(CharacterRoster.Original); game=Open();
        Need(!game.HasJournalPin && Lead.Site=="notice_board" && game.Marks.Claimed(0),"return leaked");
        Console.WriteLine("PASS roster, independent sidecars, no persisted pin");
    }

    static void Paths()
    {
        foreach (string state in new[] { "broken", "repaired" })
        {
            var map = File.ReadAllBytes("Assets/Resources/TownV02/"+state+".bytes");
            var guide = new GuidePath();
            foreach (var site in TownWalkV02.Sites.Where(s => new[] { "gate","bridge","clock","notice_board","cracked_wall","shift_board","star_well","ferry_pier" }.Contains(s.id)))
                Need(guide.Find(map,720,728,site.x,site.y), state+" "+site.id);
        }
        Console.WriteLine("PASS 16 paths, both J26 town masks");
    }
}
