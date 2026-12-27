using System;
using System.IO;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class ViewGame
    {
        void Solo(bool muted)
        {
            Need(keys.Assign(Interact,InputKey.F2).Changed,"interact rebound");
            Badge(false); Reach();
            Board(0,true);
            Board(0);
            Need(keys.Assign(BasicAttack,InputKey.F2,BindingConflictResolution.Overwrite).Changed,"overwritten interaction");
            click="返埠"; Draw("交互键未绑定");
            Need(world.FerryAway && click==null,"return is deferred to update");
            world.Freeze(); Frame(); Need(world.FerryAway,"focus loss cancels stale return");
            click="返埠"; Draw(); Frame();
            Need(world.AtQuay && !world.TravelOpen && keys.RestoreDefaults() && keys.Assign(Interact,InputKey.F2).Changed,"mouse rescue and rebind");
            var before=Snapshot();
            string profile=ProfileCodec.Encode(game.P);
            for(int i=1;i<=3;i++)
            {
                Board(i); Drill(i); CheckExit(false);
                Need(before==Snapshot(),"drill "+i+" save files unchanged");
            }
            Board(0);
            Frame(Interact); Step(1200);
            Need(Visit.Review.Ready && !CurrentKeepsakes().MirrorBadge && Snapshot()==before,"idle loses with no payout");
            Tap(Retry); Need(!Visit.Review.Ready,"retry discards lost attempt");
            Draw("开始");
            if (muted) Tap(Mute);
            emitted.Clear(); cues.Clear();
            using (new FileStream(path+".side.pending.writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            {
                Full();
                Draw("待保存");
                Need(game.Pending && !CurrentKeepsakes().MirrorBadge && ProfileCodec.Encode(game.P)==profile,"locked receipt, no in-memory reward");
                Tap(Pause); Tap(Retry); Tap(Interact);
                Need(game.Pending && Visit.Review.LastTick==889,"pending keeps terminal frame");
            }
            if (muted) { click="重试保存纪念"; Draw(); Need(game.Pending,"no write during draw"); Frame(); }
            else Tap(Interact);
            Draw("双影");
            Need(!game.Pending && CurrentKeepsakes().MirrorBadge,"retry writes once");
            var physical=game.P.Clone();
            Need(physical.unlockedFeatures.Remove("cosmetic.adventure.default.mirror_hall.first") &&
                ProfileCodec.Encode(physical)==profile,"no echo, expedition, resources or story reward");
            Need(cues.Count(id=>id=="MirrorTurn")==2 && cues.Count(id=>id=="MirrorRebound")==2 &&
                (muted?emitted.Count==0:emitted.Contains("MirrorRebound")),"two turn cues, two rebounds; mute="+muted);
            Badge(true); Playback();
            string earned=Snapshot();
            Tap(Retry); Full(); Draw("已收录");
            Need(earned==Snapshot(),"repeat full clear is read-only");
            CheckExit(true);
            var disk=new Campaign(config,path,job);
            Need(new SideStore(disk.Service,RosterId,15).State.MirrorBadge && ProfileCodec.Encode(game.P)==ProfileCodec.Encode(disk.P),"reload verifies role badge");
        }

        void Dojo()
        {
            var nav=world.Nav;
            // Walk a shortest path through the original town mask, no teleport or level override.
            const int w=TownWalkV02.Width;
            var mask=Floor("broken");
            int a=(int)nav.Y*w+(int)nav.X, b=207*w+408;
            var parent=new int[mask.Length]; var queue=new System.Collections.Generic.Queue<int>();
            queue.Enqueue(a); parent[a]=-1;
            var dirs=new[]{1,-1,w,-w};
            while (queue.Count>0 && parent[b]==0)
            {
                int p=queue.Dequeue();
                foreach(var dir in dirs)
                {
                    int n=p+dir;
                    if ((uint)n>=mask.Length || mask[n]!=255 || parent[n]!=0 || Math.Abs(n%w-p%w)>1) continue;
                    parent[n]=p;queue.Enqueue(n);
                }
            }
            Need(parent[b]>0,"dojo reachable");
            var steps=new System.Collections.Generic.Stack<int>();
            for(int at=b;at!=a;at=parent[at]) steps.Push(at);
            foreach(int at in steps) nav.Move(at%w-nav.X,at/w-nav.Y,false,false);
            Need(world.Near=="dojo" && !world.SouthRingOpen,"dojo before Lv50");
            string before=Snapshot();
            Tap(Interact);
            for (int part=1;part<=3;part++)
            {
                for(int i=0;i<game.SiteCount && !game.SiteRow(game.SiteIndex).title.Contains("双影馆");i++) Tap(MoveDown);
                Tap(Interact);
                Need(game.SiteCount==4 && game.SiteRow(3).title=="返回道场","three practice choices only");
                for(int i=1;i<part;i++) Tap(MoveDown);
                Tap(Interact); Need(world.FerryAway && world.Quay==null,"practice has no south gate ticket");
                Drill(part); Draw("返回道场");
                Tap(part==2?Pause:Interact);
                Need(!world.FerryAway && game.ActiveSite=="dojo" && world.Quay==null && Snapshot()==before,"return to dojo without settlement");
            }
            Tap(Pause); Need(world.Near=="dojo" && !world.TravelOpen,"walk after dojo");
        }

        public static void Main()
        {
            foreach (var job in new[]{"swordsman","summoner"})
            {
                new ViewGame("dojo-"+job,job,false).Dojo();
                new ViewGame("full-"+job,job,true).Solo(job=="summoner");
            }
            File.WriteAllLines("play.tsv",evidence);
            Console.WriteLine($"PASS {(evidence.Count-1)} assertions: two jobs, dojo, quay, three drills, retry, full, lock, review, UI, return, reload.");
        }
    }
}
