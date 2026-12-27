using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.LanternWalk;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly CampaignSounds sounds=new CampaignSounds(new GameObject());
        Font font;
        string seat;
        bool ModLocked => game.InRoom || game.Pending || game.Trail.Active || world.FerryMenu || world.FerryAway || world.Departing || world.Party!=null;
        const string Tour="sail:"+FerryBoard.Lantern;
        string root,other;
        byte[] sibling;
        string initial;

        void Open(string id)
        {
            canvas?.Dispose();
            var roster=new CharacterRoster(root);
            if(roster.Selected!=id) roster.Select(id);
            roster=new CharacterRoster(root);
            seat=roster.Selected; path=roster.SavePath(seat);
            release=false; tab=0; atlas=AtlasPage.Closed;
            Boot(root,roster,path);
            Must(seat==id && P.classId==roster.Get(id).ClassId && game.Sides.State.CharacterId==id,"reopen selected seat");
            Must(world.Ferries.Count==2 && world.Ferries[0].Id==FerryBoard.Mist && world.Ferries[1].Id==FerryBoard.Lantern,"two solo ferries");
        }
        void Qualify()
        {
            Walk(635,351); Press(InputKey.Z);
            Must(game.ActiveSite=="notice_board" && !Has("百工灯会") && !world.SouthRingOpen,"locked notice");
            Press(InputKey.Escape);
            // Synthetic chapter progress only. All subsequent writes are made by gameplay controls.
            Must(game.Service.TryCommitAtomic(p=>{
                game.Service.AddExperience(p,config.progression.Take(49).Sum(l=>l.expToNext));
                foreach(var row in CampaignTables.Ledger.Where(r=>r.Required==1)) {
                    p.claimedRewards.Add(row.RewardId);
                    if(row.Kind=="encounter") p.world.worldFlags.Add(row.Trigger);
                }
                p.encounterCounter=16;
                p.world.worldFlags.AddRange(new[]{"choice:C2-B","choice:C3-A","choice:C4-B"});
                p.market=MarketBook.Start(p);
                return null;
            },out var reason),reason);
        }
        string Story()
        {
            var copy=P.Clone();
            copy.unlockedFeatures.RemoveAll(f=>f.StartsWith(SideStore.Prefix));
            return ProfileCodec.Encode(copy);
        }
        int Awards=>P.unlockedFeatures.Count(f=>f==SideStore.Prefix+seat+".lantern_walk.first");
        void Trace(string name,LanternRun run=null)
        {
            Must(initial==Story() && sibling.SequenceEqual(File.ReadAllBytes(other)),"campaign or sibling changed: "+name);
            Must(!game.Sides.State.MistSail && !game.Sides.State.MirrorBadge,"unrelated award");
            var r=run?.Route;
            string row=$"{P.classId},{name},{world.MapId},{r?.Order},{r?.Attempt},{r?.Stage},{r?.Copper},{r?.Kite},{r?.Ending},{r?.Tick},{run?.Duel?.Hp},{game.Pending},{Awards},{world.StreetLamps},{(world.GuardInFestivalDress?"06A":"06B")}";
            File.AppendAllText("events.csv",row+"\n");
        }

        void Tick(InputKey key=InputKey.None,int x=0,int y=0)
        {
            UnityKeyboardAdapter.Down=UnityKeyboardAdapter.Held=key;
            UnityKeyboardAdapter.X=x; UnityKeyboardAdapter.Y=y;
            Time.unscaledTimeAsDouble+=1.0/120; Time.realtimeSinceStartupAsDouble=Time.unscaledTimeAsDouble;
            if(!TickHomecoming() && !TickAtlas() && !PreferencesFrame()) world.Frame(CombatFrameClock.TickMs,false);
            world.Sync(); sounds.Sync(Score.None,AudioPrefs.Default,false,true);
            UnityKeyboardAdapter.Down=UnityKeyboardAdapter.Held=InputKey.None;
            UnityKeyboardAdapter.X=UnityKeyboardAdapter.Y=0;
        }
        // A release frame closes the menu fence; the following idle frame reaches the travel driver.
        void Press(InputKey key) { Tick(key); Tick(); Tick(); }
        bool Has(string title)=>Enumerable.Range(0,game.SiteCount).Any(i=>game.SiteRow(i).title.Contains(title));
        void Pick(string title)
        {
            Must(Has(title),"missing row "+title);
            for(int i=0;i<game.SiteCount && !game.SiteRow(game.SiteIndex).title.Contains(title);++i) Press(InputKey.DownArrow);
            Must(game.SiteRow(game.SiteIndex).title.Contains(title),"select "+title);
            Press(InputKey.Z);
        }
        void Board()
        {
            Walk(635,351); Press(InputKey.Z);
            Must(game.ActiveSite=="notice_board","board");
            Pick("百工灯会");
            Must(game.Festival.Open && Has("布置暮铃镇")==game.Festival.Unlocked,"unlock gate");
        }
        void Commission(bool kite,bool first)
        {
            Board();
            if(first)
            {
                Pick("试穿");
                GUI.draws.Clear(); DrawLanternNotice();
                Must(GUI.draws.Any(d=>d.name=="P4/idle/06A") && !world.GuardInFestivalDress,"preview only");
                Press(InputKey.Escape);
                Must(!game.Festival.Open && !game.Festival.Accepted && game.Walking,"cancel preview");
                Board();
            }
            if(game.Festival.DraftKite!=kite) Pick("换顺序");
            Pick("接下巡灯委托");
            Must(game.Festival.Accepted && game.Festival.KiteFirst==kite && game.Walking,"commission order");
            if(first) Must(game.TrackJournal(Tour) && game.OptionalLead?.Site=="south_ring","journal route");
            Trace("commission");
            Walk(846,602); Must(world.Near=="south_ring","south gate");
            Press(InputKey.Z); Must(world.Prompt==QuayMap.South,"south prompt"); Press(InputKey.Z);
            for(int i=0;i<100 && world.Departing;i++) Tick();
            Must(world.AtQuay && world.FerrySign && world.MapId==FerryBoard.Quay,"quay");
            Trace("arrive-quay");
        }
        void Boat(bool kite)
        {
            Tick(); Tick();
            var q=world.Quay;
            q.Move(0,FerryBoard.Y-q.Y); q.Move(FerryBoard.X-q.X,0);
            Must(world.Near==FerryBoard.Site,"ferry in range");
            Press(InputKey.Z); Must(world.FerryMenu,"menu");
            if(world.FerryRow==0) Press(InputKey.DownArrow);
            captions.Clear(); DrawFerryMenu();
            Must(captions.Any(x=>x.Contains("百工灯会")) && world.FerryRow==1 && world.FerryOption==(kite?1:0),"commission option");
            Press(InputKey.Z);
        }
        LanternRun Embark(bool kite)
        {
            Boat(kite);
            Must(world.MapId==FerryBoard.Lantern && world.FerryAway && world.Ferries.Visit is LanternVisit,"real visit");
            var run=((LanternVisit)world.Ferries.Visit).Sim;
            Must(run.Route.FirstCopper!=kite && run.Summoner==game.Summoner,"selected route and class");
            Trace("board",run);
            return run;
        }
        void Light(LanternRun run)
        {
            var r=run.Route;
            foreach(var i in new[]{0,1})
            {
                for(int t=0;t<400 && !r.CanLight;t++) Tick(x:Math.Sign(r.TargetX-r.X));
                Must(r.CanLight && r.X==r.CartX && !r.InCombat,"cart");
                Tick(InputKey.Z);
                Must(r.Aid==(r.FirstCopper?LanternAid.SideLight:LanternAid.WindVane) && r.InCombat==(i==1),"stand");
                Trace(i==0?"light-first":"light-second",run);
            }
            Must(run.Duel.Tick==0 && run.Duel.Hp==run.Duel.MaxHp && r.Copper==LanternState.Burning && r.Kite==LanternState.Burning,"fresh encounter");
            captions.Clear(); GUI.draws.Clear(); world.DrawFerry();
            Must(captions.Any(s=>s.Contains(run.Summoner?"火狐":"追斩")) && GUI.draws.Any(d=>d.name=="Lantern/masks"),"class HUD");
        }
        void Lose(LanternRun run,byte[] before)
        {
            var r=run.Route; var old=run.Duel;
            for(int i=0;i<3000 && r.InCombat;i++) Tick();
            Must(r.Stage==LanternStage.Defeated && old.Hp==0 && r.Ending==LanternEnding.None,"defeat");
            Must(before.SequenceEqual(File.ReadAllBytes(path)) && !game.Pending && !File.Exists(path+".side.pending"),"award on defeat");
            Trace("defeat",run);
            Press(InputKey.R);
            Must(run.Duel==null && r.Attempt==2 && r.Aid==LanternAid.None && r.CartX==320 && r.X==320 &&
                r.Kite==LanternState.Unlit && r.Copper==LanternState.Unlit && !r.Sealed,"retry reset");
            Trace("retry",run); Light(run);
            Must(!ReferenceEquals(old,run.Duel),"stale duel");
        }
        void Fight(LanternRun run,LanternEnding ending)
        {
            // P46 attack windows, through the physical key adapter and WorldDriver on every tick.
            var r=run.Route; var d=run.Duel;
            int next=0, first=ending==LanternEnding.Guarded?158:ending==LanternEnding.Reclaimed?237:429;
            bool stolen=false,sealedOnce=false,recovered=false;
            for(int i=0;i<4000 && r.InCombat;i++)
            {
                int t=d.Tick+1, dx=0, dy=0; var k=InputKey.None;
                if(t>=first && (!d.Puppet || d.SafeSide))
                {
                    int dst=d.Puppet?d.SafeX:d.EnemyX+(d.Carrying?0:d.X<d.EnemyX?-24:24);
                    if(Math.Abs(dst-d.X)>8) dx=Math.Sign(dst-d.X);
                    dy=Math.Sign(d.EnemyY-d.Y);
                    if(t>=next && Math.Abs(d.X-d.EnemyX)<=(d.Carrying?14:52) && Math.Abs(d.Y-d.EnemyY)<=(d.Carrying?6:20) &&
                        (!d.Puppet || d.Phase==MaskPhase.Open && (d.X-d.EnemyX)*d.EnemyFacing < -10))
                    { dx=Math.Sign(d.EnemyX-d.X); k=InputKey.X; next=t+76; }
                }
                Tick(k,dx,dy);
                Must(d.Tick==t && world.FerryAway,"lost combat tick");
                if(!stolen && r.Flame==LanternState.Stolen) { stolen=true; Trace("theft",run); }
                if(!sealedOnce && r.Sealed) { sealedOnce=true; Trace("sealed",run); }
                if(!recovered && r.Flame==LanternState.Recovered) { recovered=true; Trace("recovered",run); }
            }
            Must(stolen==recovered && recovered==(ending!=LanternEnding.Guarded) && sealedOnce==(ending==LanternEnding.Uncovered),"flame history");
            Must(r.Stage==LanternStage.Raising && r.Ending==ending && d.Ending==ending && !game.Pending,"clear "+ending);
            captions.Clear(); world.DrawFerry(); Must(captions.Any(s=>s.Contains("举灯返镇")),"raise hint");
            Tick(); // let Raising observe a released interaction key before the next confirmation
            Trace("victory-before-raising",run);
        }
        void Voyage(bool kite,LanternEnding ending,bool first)
        {
            var before=File.ReadAllBytes(path);
            Commission(kite,first);
            if(first)
            {
                Resources.Missing="TownV02/Lantern/masks"; Boat(kite); Resources.Missing=null;
                Must(world.AtQuay && !world.FerryAway && !game.Festival.Unlocked,"missing mask safety");
                Trace("missing-art-stay");
                var cancelled=Embark(kite); Press(InputKey.Escape);
                Must(world.AtQuay && cancelled.Route.Stage==LanternStage.Aborted && world.Quay.X==320 && world.Quay.Y==224,"leave to pier");
                Trace("abort",cancelled);
            }
            var run=Embark(kite);
            Light(run);
            if(first) Lose(run,before);
            Fight(run,ending);
            Must(Awards==(first?0:1) && before.SequenceEqual(File.ReadAllBytes(path)),"early grant");
            if(first)
            {
                using(Lock()) Press(InputKey.Z);
                Must(world.FerryAway && game.Pending && run.Pending && !game.Festival.Unlocked && File.Exists(path+".side.pending"),"receipt retained");
                Press(InputKey.Escape);
                Must(world.FerryAway && before.SequenceEqual(File.ReadAllBytes(path)),"locked escape");
                Trace("write-failed",run);
            }
            Press(InputKey.Z);
            Must(run.Route.Stage==LanternStage.Returned && world.MapId==FerryBoard.Town && world.Nav.X==782 && world.Nav.Y==602,"raise and return");
            Must(!game.Pending && !run.Pending && !File.Exists(path+".side.pending") && game.Festival.Unlocked && Awards==1,"grant once");
            Must(!game.Festival.Accepted && !game.HasJournalPin && game.ReadJournal().Tasks.Single(t=>t.Id==Tour).Done,"clear commission");
            if(!first) Must(before.SequenceEqual(File.ReadAllBytes(path)),"repeated voyage rewrote profile");
            Trace(first?"first-clear":"repeat-clear",run);
        }
        void Look(string label,LanternScene scene,bool dress)
        {
            Open(seat);
            Must(world.StreetLamps==scene && world.GuardInFestivalDress==dress,"reloaded choices");
            Must(Awards==1 && game.Festival.Unlocked && game.ReadJournal().Tasks.Single(t=>t.Id==Tour).Done && !game.TrackJournal(Tour),"reloaded first clear");
            Walk(756,676);
            string expected=scene==LanternScene.Off?null:scene==LanternScene.CopperLeaf?"Festival/copper_leaf":"Festival/paper_kite";
            string guard=dress?"P4/idle/06A":"P4/idle/06B";
            GUI.draws.Clear(); canvas.Overview(world);
            Must(GUI.draws.SingleOrDefault(d=>d.name.StartsWith("Festival/")).name==expected,"overview layer");
            for(int i=0;i<24;i++)
            {
                Time.unscaledTimeAsDouble=i*.120+.001; GUI.draws.Clear(); canvas.Draw(world);
                var frame=GUI.draws.Single(d=>d.name=="P4/idle/06A" || d.name=="P4/idle/06B");
                Must(frame.name==guard && Math.Round(frame.uv.x*24)==(i+15)%24 && frame.rect.Equals(ResidentStreet.Footprint(world.Nav.Lens,5)),"guard frame");
                Must(GUI.draws.SingleOrDefault(d=>d.name.StartsWith("Festival/")).name==expected &&
                    (expected==null || GUI.draws.FindIndex(d=>d.name==expected)<GUI.draws.FindIndex(d=>d.name==guard)),"street layer order");
            }
            Trace(label);
        }
        void Decorate()
        {
            Look("reopen-unlocked",LanternScene.Off,false);
            void Draft()
            {
                Board(); Pick("布置暮铃镇"); Pick("换花灯"); Pick("青棠");
                Must(game.Festival.Scene==LanternScene.CopperLeaf && game.Festival.Suit,"draft");
            }
            var before=File.ReadAllBytes(path);
            Draft(); Pick("返回街上");
            Must(before.SequenceEqual(File.ReadAllBytes(path)) && !world.GuardInFestivalDress && world.StreetLamps==LanternScene.Off,"dismiss");
            Trace("cancel-draft");
            Draft(); using(Lock()) Pick("保存");
            Must(before.SequenceEqual(File.ReadAllBytes(path)) && game.Festival.Failed && !game.Festival.Suit &&
                game.Festival.Scene==LanternScene.Off && !world.GuardInFestivalDress && world.StreetLamps==LanternScene.Off,"failed draft rolled back");
            Trace("decor-write-failed");
            Pick("重试"); Look("reopen-after-retry",LanternScene.CopperLeaf,true);
            void Edit(string row,LanternScene scene,bool dress)
            {
                Board(); Pick("布置暮铃镇"); Pick(row); Pick("保存"); Look("reopen-edit",scene,dress);
            }
            Edit("换花灯",LanternScene.PaperKite,true);
            Edit("换花灯",LanternScene.Off,true);
            Edit("青棠",LanternScene.Off,false);
            Edit("换花灯",LanternScene.CopperLeaf,false);
            Edit("换花灯",LanternScene.PaperKite,false);
            if(!game.Summoner) {
                Edit("换花灯",LanternScene.Off,false);
                Edit("换花灯",LanternScene.CopperLeaf,false);
                Edit("青棠",LanternScene.CopperLeaf,true);
            }
        }
        void LanternSuite()
        {
            File.WriteAllText("events.csv","class,step,map,order,attempt,stage,copper,kite,ending,tick,hp,pending,firstFlags,scene,guard\n");
            root=CampaignDataFolder.Open(Directory.CreateDirectory("install/Campaign_Data").FullName,
                Directory.CreateDirectory("mock/DuskBell/TwinJourney15").FullName,false);
            string sword=CharacterRoster.Original;
            Open(sword); Qualify();
            var list=new CharacterRoster(root); list.CreateCampaign("桐灯","summoner",config);
            string mage=list.Selected; Open(mage); Qualify();
            foreach(var id in new[]{sword,mage})
            {
                Open(id); initial=Story(); other=list.SavePath(id==sword?mage:sword); sibling=File.ReadAllBytes(other);
                Must(Awards==0 && !game.Festival.Unlocked && world.SouthRingOpen,"prerequisites");
                Trace("qualified");
                Voyage(game.Summoner,LanternEnding.Reclaimed,true);
                Decorate();
                foreach(bool kite in new[]{false,true})
                foreach(var ending in new[]{LanternEnding.Reclaimed,LanternEnding.Uncovered,LanternEnding.Guarded})
                    if(kite!=game.Summoner || ending!=LanternEnding.Reclaimed) Voyage(kite,ending,false);
                Console.WriteLine($"PASS {P.classId}: 2 orders x 3 endings, death/R, missing mask, abort, receipt retry, 6 reopened appearances, one award");
            }
            foreach(var id in new[]{sword,mage})
            {
                Open(id); initial=Story(); other=list.SavePath(id==sword?mage:sword); sibling=File.ReadAllBytes(other);
                Look("switch-back",id==sword?LanternScene.CopperLeaf:LanternScene.PaperKite,id==sword);
            }
            sounds.Dispose(); canvas.Dispose();
        }
    }
}
