using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.LanternWalk;
using DnfPixel.MirrorHall;
using DnfPixel.MistCrossing;
using DnfPixel.P101;
using DnfPixel.SideAdventures;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.MistCrossing.PilotEncounter;

static partial class Check
{
    // Exercise the original side stores. Also send the resulting source through the
    // P54 allow-list, so a policy change that accidentally admits it fails here.
    static void Excluded(LiveSeat s, string source, string id)
    {
        var stamp=new WinStamp(s.Owner,id,s.Game.P.seed);
        var request=stamp.Share;
        request.Source=source;
        Need(s.Book.Budget.Apply(request,null,_=>throw new Exception("non-expedition write"))=="ineligible",source);
        Need(!s.Game.Pending && s.Game.P.echo.Wins==3 && !s.Game.InTrial && s.Game.Echo==null,"source isolation");
        s.Row(source,5);
    }

    static void Sides(LiveSeat s)
    {
        var g=s.Game;
        var before=s.Book.State;
        var store=g.Sides;
        var record=Night(g,s.Index==0);
        Need(store.State.MistSail,"mist sail");
        Excluded(s,nameof(SideActivity.MistCrossing),record.RunId);

        var lamp=LinkedProbe.Clear(config,g.Summoner,s.Index==0 ? LanternOrder.CopperFirst : LanternOrder.KiteFirst);
        lamp.Commit=ending => store.FinishSolo(SideActivity.LanternWalk,lamp.RunId,
            ending==LanternEnding.Guarded,false)==SideResult.Applied ? LanternSave.Saved : LanternSave.Retry;
        lamp.Frame(CombatFrameClock.TickMs,0,0,key=>key==Interact,false);
        Need(lamp.Route.Left && store.State.LanternUnlocked,"lantern");
        Excluded(s,nameof(SideActivity.LanternWalk),lamp.RunId);

        var frame=Mirror(1);
        string mirror=Guid.NewGuid().ToString("N");
        Need(store.FinishSolo(SideActivity.MirrorHall,mirror,frame.Eligible,false)==SideResult.Applied &&
            store.State.MirrorBadge,"mirror badge");
        Excluded(s,nameof(SideActivity.MirrorHall),mirror);

        // Unlock only the entry prerequisites in this disposable fixture.
        Need(s.Local.TryCommitAtomic(p=>{
            foreach (var row in CampaignTables.Ledger.Where(r=>r.Kind=="hidden"))
                if (!p.claimedRewards.Contains(row.RewardId)) p.claimedRewards.Add(row.RewardId);
            return null;
        },out var reason),reason);
        g.Refresh();
        for (int i=1;i<=4;i++)
        {
            Need(g.OpenSite(g.Rumors.Chapter(i).Site) && g.HuntOffer?.Chapter==i,"hunt "+i);
            g.PickSiteRow(1);
            Need(g.Hunt!=null,"hunt admitted");
            for(int t=0;t<18000 && g.Running;t++) g.Tick(Input(g.Hunt));
            Need(g.Cleared && g.HasSeal(i),$"hunt {i} {s.Job}: {g.Message}");
            g.Confirm();
            Excluded(s,"elite"+i,Guid.NewGuid().ToString("N"));
        }
        s.Reload();
        var saved=s.Game.Sides.State;
        Need(saved.MistSail && saved.LanternUnlocked && saved.MirrorBadge &&
             Enumerable.Range(1,4).All(s.Game.HasSeal) && s.Book.State==before,"side replay");
    }

    static MirrorFrame Mirror(int count)
    {
        var mirror=new MirrorRun(count);
        for(int t=0;t<1300 && !mirror.Frame.Ended;t++)
        {
            var f=mirror.Frame;
            MirrorInput Read(int i)=>f.RoundTick==480 ? new MirrorInput(0,-1) : Input(f,i);
            mirror.Step(Read(0),Read(1));
        }
        Need(mirror.Frame.Eligible && mirror.Frame.Won,"mirror victory");
        return mirror.Frame;
    }

    // Route inputs adapted from P43/P44, driven through the V15 MistRooms clock.
    static MistRecord Night(Campaign g, bool cable)
    {
        using var trip=new MistVoyage(File.ReadAllBytes("mist-west.bytes"),File.ReadAllBytes("mist-east.bytes"),true);
        var rooms=new MistRooms(g);
        void Press() { trip.Input(false,false); trip.Input(true,true); }
        void Step(int dx, int dy, bool hit) => rooms.Step(trip,CombatFrameClock.TickMs,
            key=>key==BasicAttack && hit,
            key=>key==MoveRight && dx>0 || key==MoveLeft && dx<0 || key==MoveUp && dy<0 || key==MoveDown && dy>0);
        int x=cable ? -176 : 176;
        trip.Move(x,0); trip.Move(0,-56); Press(); Press();
        rooms.Start(trip);
        for (int t=1;t<7500 && trip.Fighting;++t)
        {
            int beat=(t-1)%360+1;
            Step(cable && t<18 ? 1 : 0, beat>=199 && beat<=227 ? 1 : beat>=241 && beat<=269 ? -1 : 0,
                beat==278 || beat==354);
        }
        Need(rooms.Crew.Won,"mist crew "+g.P.classId);
        rooms.Clear();
        trip.Move(0,-48); trip.Move(-x,0); Press(); trip.Move(0,-64); Press(); Press();
        rooms.Start(trip);
        var p=rooms.Pilot.Pilot;
        var b=rooms.Room;
        for(int t=0;t<18000 && trip.Fighting;t++)
        {
            int age=p.Age-p.OpenAt;
            bool move=p.Age>=LockAt+18 && age<0;
            int target=move || p.Stage==PilotStage.Open ? BossX-68*p.Facing : BossX+68*p.Facing;
            int lane=move && p.GapVisible ? p.GapY : move && p.ShowLane ? (p.LaneY<BossY ? 557 : 449) : BossY;
            int dx=Math.Abs(b.X-target)>4 ? Math.Sign(target-b.X) : 0;
            if(age>=0 && age<Opening && b.Facing!=p.Facing) dx=p.Facing;
            Step(dx, Math.Abs(b.Y-lane)>2 ? Math.Sign(lane-b.Y) : 0, age==66 || age==150 || g.Summoner && age==196);
        }
        Need(rooms.Pilot.Result==PilotResult.Victory && trip.Phase==MistPhase.Record,"mist pilot "+g.P.classId);
        var record=new MistRecord(g.Sides);
        record.Save(trip);
        rooms.Clear();
        Need(trip.Phase==MistPhase.Complete,"night handoff");
        return record;
    }

    static void MirrorPairCheck(LiveSeat[] pair)
    {
        var final=Mirror(2);
        string run=Guid.NewGuid().ToString("N"), root=pair[0].Root+"/host";
        var mirror=new ExpeditionLedger(root,true);
        Need(mirror.RecordVictory(run,false,final.Eligible,pair.Select(x=>x.Owner).ToArray()),"mirror pair ticket");
        foreach(var s in pair)
        {
            var claim=MirrorClaim.Recover(root,s.Owner).Single();
            Need(claim.RunId==run && ExpeditionReceipt.Read(claim.Ticket)==null &&
                ExpeditionSettlement.Resume(s.Local,s.Owner,claim.Ticket,mirror.Confirms)==ExpeditionClaim.Rejected,
                "mirror receipt cannot claim expedition");
            Need(claim.CompleteRecovery(s.Local,s.Game.Sides),"mirror recovery");
            Excluded(s,"mirror:pair",run);
        }
    }
}
