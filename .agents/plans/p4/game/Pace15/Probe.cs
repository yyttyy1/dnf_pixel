using System;
using System.Linq;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedJournal
    {
        // Display, sound and lobby lifetimes are not needed by this recorder.
        bool openingExpedition => false;
        bool HasExpedition => false;
        bool clearAtlasFocus;
        void StopExpedition() => throw new Exception();
        void CloseLobby() => throw new Exception();
        void CancelRosterForm() { }
        void CloseWardrobe() { }
        void Fence() => world.Freeze();
        void Need(bool ok, string reason) => Check.Verify(ok,reason);
        void Key(InputKey input) { Check.KeyStep(input); SyncPanel(); }
        internal void Start(bool board = false)
        {
            if (board)
            {
                Need(game.OpenSite("notice_board"),"board");
                if (game.SiteMenu) game.PickSiteRow(0);
            }
            else world.Shortcut(4);
            SyncPanel();
            Need(tab == 4 && Draw(),"journal from site/shortcut");
        }
        internal void Choose(bool challenge, Func<JournalOuting,bool> match)
        {
            Need(Draw(challenge ? "挑战" : "轻松"),"open outing");
            int n=outings.Length;
            Need(outings.Count(match)==1,"unique target: "+string.Join(",",outings.Select(o=>o.Title)));
            for (int i=0;i<n;i++)
            {
                Need(Draw() && text.Contains("去处   "+outings[journalIndex].Place),"actual destination");
                if (match(outings[journalIndex])) return;
                Key(InputKey.DownArrow);
            }
            throw new Exception("selection unreachable");
        }
        internal void Act(bool mouse=false)
        {
            Need(Draw(),"draw selection");
            if (mouse) Need(Draw(text.Single(x=>x.EndsWith("直接打开") || x.EndsWith("追踪此项") || x.EndsWith("取消追踪"))),"mouse action");
            else Key(keys.Profile.GetKey(Interact));
            Need(world.Panel==0 && tab==0 && game.Walking,"return to street");
        }
        internal void NewJourney()
        {
            keys.Assign(Interact, InputKey.K, BindingConflictResolution.Swap);
            Start(); Key(InputKey.LeftArrow);
            Need(journalGroup==JournalGroup.Leisure && outings.Length==3,"left wraps without locked tasks");
            Key(InputKey.LeftArrow);
            Need(journalGroup==JournalGroup.Challenge && outings.Single().Task.Id=="C1-01" && Draw() && text.Contains("K  追踪此项"),"only offered encounter");
            Key(InputKey.Z);
            Need(tab==4 && !game.HasJournalPin,"old key stole new binding");
            Act(); Need(game.JournalLead.Id=="C1-01" && game.HasJournalPin,"track");
            foreach (var visit in new[]{ JournalVisit.Wardrobe,JournalVisit.Codex,JournalVisit.Story })
            {
                Start(visit==JournalVisit.Codex); Choose(false,o=>o.Visit==visit); Act(visit==JournalVisit.Wardrobe);
                Need(atlas.ToString()==visit.ToString() && game.HasJournalPin,"opening page lost existing focus");
                SetAtlas(AtlasPage.Closed);
            }
            Start(); Choose(true,x=>x.Task?.Id=="C1-01"); Key(InputKey.Escape);
            Need(tab==0 && game.HasJournalPin,"escape lost route");
            keys.Assign(BasicAttack,InputKey.K,BindingConflictResolution.Overwrite);
            Start(); Choose(true,x=>x.Task?.Id=="C1-01"); Act(true);
            Need(!game.HasJournalPin && game.JournalLead.Id=="C1-01","unbound cancel");
            keys.RestoreDefaults();
        }
        internal void Delivery()
        {
            Start(true);
            Need(Draw("挑战") && Draw() && text.Contains("当前没有可选挑战"),"no false challenge when reporting");
            Key(InputKey.Z); Need(journalGroup==JournalGroup.Main,"empty tab fallback");
            Choose(false,o=>o.Task?.Site=="notice_board"); Act();
            Need(game.JournalLead.Site=="notice_board" && game.HasJournalPin,"delivery pin");
            Start(); Choose(false,o=>o.Task?.Site=="atlas"); Act(true);
            Need(game.JournalLead.Site=="atlas" && Draw("打开冒险册 · 委托册领章",true) && atlas==AtlasPage.Bounty,"medal deep link");
            SetAtlas(AtlasPage.Closed);
        }
        internal void CheckPages()
        {
            Start();
            foreach (string label in new[]{"挑战","轻松"})
            {
                Need(Draw(label) && outings.Length>5,"expected multiple pages");
                Need(Draw("下一页") && journalIndex>=5 && Draw("上一页"),"mouse pages");
                int first=journalIndex;
                foreach (var item in outings)
                {
                    Need(Draw() && text.Contains(outings[journalIndex].Goal),"actual page goal");
                    Key(InputKey.DownArrow);
                }
                Need(journalIndex==first,"wrap");
            }
            Key(InputKey.Escape);
        }
    }
}

internal static partial class Check
{
    internal static void Verify(bool ok,string reason) => Need(ok,reason);
    internal static void KeyStep(InputKey key) => Key(key);
    static int samples;
    static void AuditPace(JournalBook book, string where)
    {
        var fights=game.Outings(book,JournalGroup.Challenge);
        var calm=game.Outings(book,JournalGroup.Leisure);
        var tasks=fights.Concat(calm).Where(o=>o.Task!=null).ToArray();
        Need(tasks.All(o=>o.Task.CanTrack || o.Revisit && o.Task.Id.StartsWith("rumor:")),"completed or locked: "+where);
        Need(tasks.Select(o=>o.Task.Id).Distinct().Count()==tasks.Length,"duplicate identity");
        Need(fights.Concat(calm).All(o=>o.Place.Length>0 && o.Goal.Length>0 && o.State.Length>0),"empty route");
        Need(!calm.Any(o=>o.Task!=null && !o.Revisit && (o.Task.Id=="rumor:1" || o.Task.Id.StartsWith("sail:") ||
            o.Task.Id.StartsWith("hunt:") || config.chapterRooms.Any(r=>r.nodeId==o.Task.Id))),"fight marked quiet");
        var due=book.Tasks.Where(t=>t.CanTrack && t.Site=="atlas").Select(t=>t.Chapter).Distinct().OrderBy(i=>i);
        Need(calm.Where(o=>o.Task?.Site=="atlas").Select(o=>o.Task.Chapter).OrderBy(i=>i).SequenceEqual(due),"medals not merged");
        Need(!tasks.Any(o=>o.Task.Id.StartsWith("medal:") && o.Task.Site!="atlas"),"bounty copied main route");
        Need(fights.Count(o=>o.Door>=0 && o.Door<QuayMap.Summit)==(game.CanEcho?4:0),"early echo");
        if (Lead!=null && Lead.Id!=ChapterGraph.Trial) Need(tasks.Count(o=>o.Task.Id==Lead.Id)==1,"main step missing: "+where);
        samples++;
    }

    static void PaceCases()
    {
        foreach (string job in new[]{"swordsman","summoner"})
        {
            file=Path.Combine(Directory.CreateDirectory("pace-new-"+job).FullName,"save.json");
            Load(job,maps);
            var ui=new RecordedJournal(game,world,keys);
            string before=Snapshot;
            ui.NewJourney();
            Need(Snapshot==before,"new journal wrote progress");
            Win("C1-01"); world.Sync(); before=Snapshot;
            ui.Delivery();
            Need(Snapshot==before,"opened book paid medal");
            Need(game.Marks.Save(0) && Lead.Site=="notice_board" && !game.HasJournalPin,"medal completion");
            Need(game.Outings(game.ReadJournal(),JournalGroup.Leisure).All(o=>o.Task?.Site!="atlas"),"claimed medal listed");
            Board(); world.Sync();
            Need(game.Outings(game.ReadJournal(),JournalGroup.Challenge).Single().Task.Id=="C1-02","next encounter");
            Console.WriteLine("PASS pace "+job+": new / swapped key / unbound click / three atlas pages / report / medal / next room");

            Seed(job,"standard","pace-ready");
            ui=new RecordedJournal(game,world,keys);
            before=Snapshot;
            var folder=Path.GetDirectoryName(file);
            string Tree()=>string.Join("|",Directory.GetFiles(folder,"*",SearchOption.AllDirectories).OrderBy(f=>f).Select(f=>f+":"+Bytes(f)));
            string tree=Tree();
            var book=game.ReadJournal(); AuditPace(book,"finished");
            var fights=game.Outings(book,JournalGroup.Challenge);
            Need(fights.Length==9 && fights.All(o=>o.Task==null || o.Task.Id.StartsWith("hunt:")),"undiscovered sail / duplicate summit");
            Need(fights.Single(o=>o.Door==0).Goal.Contains(game.Summoner?"追令":"追斩"),"wrong profession");
            ui.CheckPages();
            ui.Start(true); ui.Choose(true,o=>o.Door==QuayMap.Summit); ui.Act(true);
            Need(world.Destination==QuayMap.Summit,"replay from board");
            ui.Start(); ui.Choose(true,o=>o.Door==QuayMap.Summit); ui.Act();
            Need(world.Destination<0,"cancel door");
            ui.Start(); ui.Choose(true,o=>o.Task?.Id=="hunt:2"); ui.Act();
            Need(Lead.Id=="hunt:2","hunt pin");
            ui.Start(); ui.Choose(false,o=>o.Revisit && o.Task.Chapter==2); ui.Act();
            Need(!game.HasJournalPin && game.TrackedSite=="shift_board","replace hunt with visit");
            Street("shift_board"); Key(InputKey.Z);
            Need(game.SiteMenu && game.HuntOffer?.Chapter==2 && game.SiteIndex==0 && !game.InRoom,"quiet visit forced combat");
            Key(InputKey.Escape); Key();
            ui.Start(); ui.Choose(false,o=>o.Revisit && o.Task.Chapter==3); ui.Act(true);
            Need(game.TrackedSite=="ferry_pier","second visit");
            ui.Start(); ui.Choose(true,o=>o.Door==0); ui.Act();
            Need(world.Destination==0 && game.TrackedSite==null && !game.HasJournalPin,"door replaced visit");
            Street("south_ring"); Key(InputKey.Z); Key(InputKey.Z); Key();
            Need(world.AtQuay && world.Quay.Guide==0 && world.Destination==0,"echo path");
            foreach (int pt in world.Quay.Route().ToArray()) world.Quay.Move(pt%640-world.Quay.X,pt/640-world.Quay.Y);
            Need(world.Near==QuayMap.Ids[0],"wrong echo door");
            Key(InputKey.Z); Key(InputKey.Escape); Key();
            Need(!game.InRoom && world.Destination==0,"cancel at entry");
            Key(InputKey.Z); Key(InputKey.Z); Key();
            Need(game.InRoom && game.Echo?.Index==0 && world.Destination<0,"actual echo entry");
            game.Leave(); world.Sync(); Key();
            Need(!game.InRoom && world.AtQuay,"withdrawal");
            Sign(false); Key(InputKey.Escape); Home();
            book=game.ReadJournal(); AuditPace(book,"discovered");
            Need(game.Outings(book,JournalGroup.Challenge).Count(o=>o.Task?.Id.StartsWith("sail:")==true)==3,"missing ferry choice");
            ui.Start(); ui.Choose(true,o=>o.Task?.Id==Sail(maps[2])); ui.Act();
            Need(game.OptionalLead?.Id==Sail(maps[2]),"mirror pin");
            South(); Sign(true,2); Key(InputKey.Escape); Key(); world.CancelQuayLead(); Home();
            Need(Snapshot==before && Tree()==tree && !game.HasJournalPin,"pace changed save");
            Load(job,maps);
            Need(!game.HasJournalPin && game.TrackedSite==null && world.Destination<0 && Optional.Length==4,"reload leaked route");
            Console.WriteLine("PASS pace "+job+": pages / summit cancel / hunt -> visit / echo entry + withdraw / mirror preselect / exact save tree / reload");
        }
        Console.WriteLine($"PASS {samples} pace snapshots, both professions");
    }
}
