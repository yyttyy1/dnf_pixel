using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;
using static DnfPixel.Adventure.CampaignTables;

static class Probe
{
    static readonly CombatConfig config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions { IncludeFields = true });

    static void Check(bool ok, string text) { if (!ok) throw new Exception(text); }
    static Campaign New(string file, string through, bool ended = false)
    {
        var game = new Campaign(config, file);
        bool ok = game.Service.TryCommitAtomic(p => {
            foreach (var r in Ledger.Where(r => r.Required == 1))
            {
                p.claimedRewards.Add(r.RewardId);
                if (r.Trigger.StartsWith("clear:")) p.world.worldFlags.Add(r.Trigger);
                if (r.RewardId.Contains("_q03_") && !r.RewardId.StartsWith("c1"))
                    p.world.worldFlags.Add("choice:C" + r.RewardId[1] + "-A");
                game.Service.AddExperience(p, r.XP);
                if (r.RewardId == through) break;
            }
            if (ended) p.world.worldFlags.Add(TrialGate.CompletionFlag);
            return null;
        }, out var reason);
        Check(ok, reason);
        return new Campaign(config, file);
    }

    static void Tower(Campaign game)
    {
        Check(game.TrackRumor(1) && game.OpenSite("cracked_wall") && game.SiteCount == 2,"tower visit");
        game.PickSiteRow(1);
        Check(game.InRoom && game.First.ChapterNode == "C1-04" && !game.Rumors.Chapter(1).Done, "tower real room");
        var claims = new ChapterClaims(game.Service, Ledger.Where(r => r.RewardId.StartsWith("c1_")).ToArray(), Routes, Array.Empty<string>());
        var wrong = new CombatEvent(CombatEventType.WallStunned, detail:"bell");
        Check(!claims.OnCombat("standard", "C1-04", wrong, "wrong").Ok,"bell is not rescue");
        // Supply the actual event shape to ChapterClaims; no gameplay, animation or AI simulation here.
        var hit = new CombatEvent(CombatEventType.WallStunned, detail:"gate_wall_charge");
        var paid = claims.OnCombat("standard", "C1-04", hit, "rescue");
        Check(paid.Ok,paid.Message);
        Check(!claims.OnCombat("standard", "C1-04", hit, "duplicate").Ok, "duplicate rescue");
        game.Leave();
        Check(game.TownVisualState.AllLit && !game.OpenSite("cracked_wall") && game.Rumors.Chapter(1).Done, "all lamps");
    }

    static void Investigate(Campaign game, int chapter, bool failWrite = false)
    {
        var item = game.Rumors.Chapter(chapter);
        int count = game.Rumors.Count;
        var profile = game.P;
        string id = "C" + chapter + "-H1";
        int index = game.Options.FindIndex(o => o.name.StartsWith(id));
        Check(item.Available && index >= 0 && game.GuideDestination(index) == item.Site,"guide " + id);
        Check(game.OpenSite("gate"), "open gate");
        game.PickSiteRow(index);
        Check(game.TrackedChapter == chapter && game.OpenSite(item.Site),"gate directs to " + item.Site);
        game.PickSiteRow(1);
        game.PickSiteRow(chapter == 2 ? 1 : 2);
        Check(game.RumorPuzzle && profile == game.P && game.Rumors.Count == count, "wrong clue");
        game.CloseSite();
        Check(profile == game.P && game.OpenSite(item.Site),"cancel did not pay");
        game.PickSiteRow(1);
        int correct = chapter == 2 ? 2 : chapter == 3 ? 1 : 3;
        if (failWrite)
        {
            using (File.Open(game.Service.StorageDescription,FileMode.Open,FileAccess.Read,FileShare.None))
                game.PickSiteRow(correct);
            Check(game.Pending && profile == game.P && game.Rumors.Count == count && !game.OpenSite(item.Site), "blocked write");
            game.Confirm();
        }
        else game.PickSiteRow(correct);
        Check(!game.Pending && game.P != profile && game.Rumors.Chapter(chapter).Done && game.Rumors.Count == count+1, "commit " + game.Message);
        Check(game.P.world.discoveredEvents.Count(e => e == id)==1,"one event");
        var saved = game.P;
        Check(game.OpenSite(item.Site) && game.SiteCount == 1,"revisit");
        game.PickSiteRow(0);
        Check(game.Walking && saved == game.P && !game.Options.Any(o => o.name.StartsWith(id)),"no repeats");
    }

    static void Ending(Campaign game, int count, string expected)
    {
        var p = game.P;
        var book = new StoryBook(p.claimedRewards,p.world.worldFlags,p.world.landmarkChoice,game.TownVisualState.LamplighterRescued,game.Ended);
        Check(game.Ended && book.Lamps == count && game.Rumors.Count == count && game.Rumors.EndingTitle == expected &&
            book.Pages.Last().title == "尾声 · " + expected, "ending " + expected);
    }

    static void Paths()
    {
        byte[] Mask(string id) => File.ReadAllBytes("Assets/Resources/TownV02/"+id+".bytes");
        var a = Mask("broken"); var b = Mask("repaired");
        var guide = new GuidePath();
        foreach (var site in TownWalkV02.Sites.Skip(8))
        foreach (var mask in new[] { a, b })
        {
            var nav = new TownWalkV02(a,b);
            Check(guide.Find(mask,nav.X,nav.Y,site.x,site.y), "reachable " + site.id);
            foreach (int pos in guide.Points.Skip(1))
                Check(nav.Move(pos%1536-nav.X,pos/1536-nav.Y,mask==b,false),"mask step");
            Check(nav.Nearby(false) == site.id, "near " + site.id);
        }
        Console.WriteLine("PASS 4 sites reachable from spawn via GuidePath + TownWalkV02 on both masks");
    }

    static void Main()
    {
        Paths();
        Check(!New("early.json","c2_c03_clear").OpenSite("shift_board"),"before mine delivery");
        Check(!New("early4.json","c4_c03_clear").OpenSite("star_well"),"before court delivery");
        foreach (var until in new[] {"c3_q04_record", "c3_c04_boss"})
        {
            var game = New(until+".json",until);
            Check(!game.Rumors.RiverOpen && !game.Rumors.Chapter(3).Available && !game.TrackRumor(3) &&
                game.OpenSite("ferry_pier") && game.SiteCount==1 && !game.Options.Any(o=>o.name.Contains("C3-H1")), "closed ferry");
        }
        Console.WriteLine("PASS uncommitted sites hidden; C3-03 delivery and C3-04 kill allow clue only");
        Tower(New("tower.json","c1_q04_tower_briefing"));
        Investigate(New("mine.json","c2_q04_bell"),2);
        Investigate(New("rift.json","c3_q05_close"),3);
        Investigate(New("court.json","c4_q04_map"),4);
        Console.WriteLine("PASS 4 first opportunities, wrong answer, cancel, settlement, no duplicate");
        var test = New("after.json", "c4_q05_close", true);
        Check(test.Rumors.MountainGate && test.Rumors.FirstCopper, "all closes");
        Ending(test,0,"留门");
        Investigate(test,3,true);
        Ending(new Campaign(config,"after.json"),1,"留门");
        Tower(test);
        Ending(test,2,"灯下交班");
        Investigate(test,4);
        Investigate(test,2);
        Ending(test,4,"满座");
        var second = new Campaign(config,"other.json");
        Check(second.Rumors.Count == 0 && !second.Rumors.MountainGate && !second.TownVisualState.AllLit && !second.OpenSite("shift_board"),"other slot");
        Ending(new Campaign(config,"after.json"),4,"满座");
        Console.WriteLine("PASS 4 skipped + 4 postgame visits; failed save and retry; 3 story endings; second profile and reload");
    }
}
