using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputKey;

internal sealed partial class Replay
{
    void Step(string activity,string label,int walk=0,int actions=0,int chars=0,int choices=0) =>
        log.WriteLine($"{job},{lane},{activity},{label},{walk},{actions},{chars},{choices},{P.claimedRewards.Count},{P.echo.Wins}");

    void Challenge()
    {
        int count=0,total=0;
        var pending=Receipt;
        Check(game.EnterEcho(1),"withdraw entry");
        for(int t=0;t<240;t++) Input(1,0,t==0?A:None);
        Check(game.Running && Receipt==pending,"withdraw progress");
        game.Leave(); Open(); Check(Receipt==pending,"withdraw wrote slot");
        Step("probe","withdraw",actions:2);
        while(total<216000)
        {
            int index=count%4;
            Check(game.EnterEcho(index),"echo admission");
            string action=count%8<4?"counter":"attack";
            bool won=Fight("echo",action); total+=tick;
            if(!won)
            {
                Input(0,0,R); Check(game.Running,"echo retry"); Step("challenge","retry",actions:1);
                won=Fight("retry","attack"); total+=tick;
            }
            Check(won,"echo recovery");
            ++count;
            game.Confirm();
            Check(game.Walking && P.echo.Wins==count && P.echo.Pieces==count,"echo settlement");
            Step("challenge",node,actions:2);
        }
        Open();
        Check(P.echo.Wins==count && P.encounterCounter==16,"echo persistence");
    }
    readonly GuidePath guide=new();
    void Walk(string site,string activity="relax")
    {
        Check(game.Walking && world.Panel==0,"must leave last page");
        var stop=TownWalkV02.Sites.Single(s=>s.id==site);
        var nav=world.Nav;
        int frames=0;
        world.Sync();
        while(world.Near!=site)
        {
            Check(guide.Find(Broken,nav.X,nav.Y,stop.x,stop.y),"path to "+site);
            int count=guide.Points.Count;
            Check(count>1,"hidden "+site);
            for(int j=1;j<count && world.Near!=site;j++)
            {
                int pt=guide.Points[j], x=pt%1536,y=pt/1536;
                double dx=x+.5-nav.X,dy=y+.5-nav.Y;
                int before=frames;
                while((Math.Abs(dx)>1.15 || Math.Abs(dy)>1.15) && frames-before<150 && world.Near!=site)
                {
                    Input(Math.Abs(dx)>1.15?Math.Sign(dx):0,Math.Abs(dy)>1.15?Math.Sign(dy):0,None,true);
                    dx=x+.5-nav.X;dy=y+.5-nav.Y;
                    ++frames;
                }
                Check(frames<24000,$"walk {site} stopped at {nav.X}:{nav.Y}");
                if(frames-before==150) break;
            }
        }
        Step(activity,site,frames);
    }
    void Tap(InputKey key)
    {
        Input(0,0,None,true); Input(0,0,key,true);
    }
    void Site(string site)
    {
        Walk(site); Tap(Z); Check(game.ActiveSite==site,"interaction "+site);
    }
    void Read(string label,string value,int actions=1,int choices=0)
    {
        Check(value.Length>0,"empty page"); Step("relax",label,actions:actions,chars:value.Count(c=>!char.IsWhiteSpace(c)),choices:choices);
    }
    void Mirror()
    {
        string before=Receipt;
        var file=new WardrobeStore(path);
        var old=file.Load(out _);
        var atlas=JsonSerializer.Deserialize<WardrobeMirror.Atlas>(File.ReadAllText($"Project/Assets/Resources/P4/j56/{job}/index.json"),Json);
        var mirror=new WardrobeMirror(atlas);
        int t=0;
        foreach(string tone in WardrobeLook.Ids)
        {
            var draft=old.WithTone(Array.IndexOf(WardrobeLook.Ids,tone));
            for(int i=0;i<5;i++)
            {
                mirror.Advance(++t,100); Check(mirror.View==i && mirror.ViewId!=null,"view"); mirror.Rotate(1);
            }
            Check(file.Load(out _).Bits==old.Bits && file.Load(out _).Tone==old.Tone,"preview changed appearance");
            Read("look-"+draft.SkinId,WardrobeLook.Names[draft.Tone],6,5);
        }
        var selected=old.WithTone(mage?2:3).WithSleeve(mage?0:1);
        file.Save(selected);
        var current=new WardrobeStore(path).Load(out _);
        Check(current.Tone==selected.Tone && current.Bits==selected.Bits && Receipt==before,"outfit persisted into gear");
        Step("relax","wear",actions:1,choices:1);
    }
    void Relax()
    {
        var old=Receipt; var expected=P.echo.Wins;
        var book=new CodexBook(Config); var tips=new JourneyTips(job,keys.Profile);
        Site("notice_board");
        foreach(var ch in game.ReadJournal().Chapters)
        {
            Check(ch.Known,"journal"); Read("journal",ch.Summary+ch.Note+ch.Side+string.Concat(ch.Rows.Select(r=>r.title+r.state)));
        }
        world.Close();
        Site("dojo");
        foreach(var slot in game.SkillChoices)
            Read("lesson-"+slot.skill.id,tips.Lesson(slot.skill,slot.level,P.skillLoadout,game.Service.CreateBuild()),1,1);
        world.Close();
        foreach(var entry in book.Entries)
        {
            var places=entry.Places;
            Check(places.All(p=>p.Cleared(P)),"undefeated monster");
            foreach(var phase in entry.Phases)
                Read("codex-"+entry.Enemy.id,entry.Enemy.name+entry.Role+string.Concat(phase.Select(m=>m.Name+m.Tell+m.Advice(tips))),1,phase.Length);
        }
        Site("workshop");
        foreach(var room in book.Chapters.SelectMany(x=>x))
            Read("grants-"+room.ClearFlag,room.Name+room.Status(P)+room.Grants+room.Extras,1,1);
        world.Close();
        Site("storage");
        foreach(var item in P.inventory.GroupBy(i=>i.itemId)) Read("bag-"+item.Key,game.Service.Catalog.Item(item.Key).name,1,1);
        world.Close();
        Site("inn"); Tap(Escape); Mirror();
        Check(old==Receipt && game.Walking,"reading paid");
        // Stopping after a harmless page must leave the existing quest / echo state intact.
        Open();
        for(int c=2;c<=4;c++)
        {
            Check(game.TrackRumor(c),"hidden unavailable");
            string destination=game.TrackedSite;
            Site(destination); Check(game.RumorPanel==c,"rumor landmark");
            string text=string.Concat(Enumerable.Range(0,game.SiteCount).Select(i=>game.SiteRow(i).title+game.SiteRow(i).hint));
            Tap(DownArrow); Tap(Z); Check(game.RumorPuzzle,"puzzle");
            text+=string.Concat(Enumerable.Range(0,game.SiteCount).Select(i=>game.SiteRow(i).title+game.SiteRow(i).hint));
            string pending=Receipt;
            if(c==2)
            {
                Tap(Escape); Check(game.Walking && pending==Receipt,"withdraw paid");
                Tap(Z); Tap(DownArrow); Tap(Z); Check(game.RumorPuzzle,"puzzle reentry");
            }
            int answer=c==2?2:c==3?1:3;
            for(int i=0;i<answer;i++) Tap(DownArrow);
            if(c==3)
            {
                using(new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
                {
                    Tap(Z); Check(game.Pending && pending==Receipt,"lock paid");
                    Tap(Z); Check(game.Pending && pending==Receipt,"lock duplicated");
                }
            }
            Tap(Z); Check(game.Walking && game.Rumors.Count==c-1 && !game.Pending,"missing rumor");
            Read("rumor-"+c,text,4+answer+(c==2?4:c==3?2:0),2);
        }
        Site("notice_board");
        foreach(var ch in game.ReadJournal().Chapters.Skip(1)) Read("updated",ch.Side);
        world.Close();
        Walk("gate"); Open();
        Check(P.echo.Wins==expected && P.encounterCounter==16 && game.Rumors.Count==3 && P.claimedRewards.Count==39,"relax settlement");
    }
}
