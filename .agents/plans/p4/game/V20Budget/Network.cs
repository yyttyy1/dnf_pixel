using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using DnfPixel.Expedition;
using DnfPixel.Input;
using M4.SoloTrial;
using static DnfPixel.Expedition.QuayCommand;

static partial class Check
{
    static void Network(LiveSeat[] seats, int h)
    {
        int g=1-h;
        foreach (var s in seats) s.Reload();
        string journal=seats[h].Root+"/host";
        string name=seats[h].Team+"-h"+h;
        var ledger=new ExpeditionLedger(journal);
        var table=File.ReadAllBytes("Assets/Data/Campaign.json");
        ExpeditionSeat Create(int i) => new ExpeditionSeat(i==h, h, name, ExpeditionHall.Version, table, config,
            new InputRouter(new InputSettingsStore(seats[i].Root+"/input.json")), seats[i].Local,
            seats[i].Owner, seats[1-i].Owner, i==h ? ledger : null, 103);
        using var host=Create(h);
        using var guest=Create(g);
        var H=host.Link; var G=guest.Link;
        using var loop=new ExpeditionLoop(H,G);
        var room=host.Authority;
        void Wait(Func<bool> done, string reason)
        {
            for (int t=0; t<600 && !done(); ++t)
            {
                loop.Tick();
                if (t%16==0) Thread.Sleep(1);
            }
            Need(done(),$"{name} {reason} {room.Party.Phase} {room.Accepted}/{room.Rejected} {H.Error} {G.Error}");
        }
        void Sync(int count)
        {
            Wait(()=>room.Accepted==count,"commands");
            long revision=host.View.Quay.Revision;
            Wait(()=>guest.View?.Quay.Revision>=revision && !G.WaitingRelease && !H.WaitingRelease,"snapshot");
        }
        void Both(QuayCommand action)
        {
            int next=room.Accepted+2;
            Need(host.Send(action) && guest.Send(action),"travel "+action);
            Sync(next);
        }
        Need(loop.Open(name),"local TCP");
        foreach (var action in new[]{Ready,NearRing,ConfirmRing,Loaded,Arrived,NearGate,Open}) Both(action);
        var failed=H.RunId;
        for (int i=0;i<7000 && room.Party.Phase==QuayPhase.Battle;i++) loop.Tick();
        Wait(()=>guest.View?.Quay.Phase==QuayPhase.Results,"idle loss");
        Need(room.Frame.State==TrialState.Failed && room.ReadBudgetPair(true)==null &&
            seats.All(s=>!ledger.Undelivered(s.Owner).Any()),"no payout on failure");
        foreach (var s in seats) s.Row("h"+h+":loss",h);
        Both(Retry);
        string run=H.RunId;
        Need(run!=failed && room.ReadBudgetPair(true)==null,"fresh attempt");
        void Rejoin()
        {
            loop.Drop();
            Need(guest.View==null && G.Reconnect(),"guest reconnect");
            Wait(()=>G.Joined && H.Joined && !G.WaitingRelease && !H.WaitingRelease,"release");
            int next=room.Accepted+1;
            Need(G.RunId==run && H.RunId==run && guest.Send(Arrived),"rejoin same run");
            Sync(next);
        }
        var edges=new int[2];
        int Key(ExpeditionSeat side, int i)
        {
            var view=side.View;
            int bits=ExpeditionIntent.Encode(RaidPilot.Next(view.Battle,i),view.Slots);
            int mask=bits & ~(edges[i] & ExpeditionIntent.Taps);
            edges[i]=bits;
            return mask;
        }
        Directory.CreateDirectory(journal);
        string file=Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(run)))+".win";
        using (Projection.Block(Path.Combine(journal,file)))
        {
            int seen=0;
            for(int t=0;t<8000 && room.Party.Phase==QuayPhase.Battle && !room.JournalBlocked;t++)
            {
                seen |= 1 << room.Frame.Step;
                loop.Tick(Key(host,h),Key(guest,g));
                if (t%64==0) Thread.Sleep(1);
            }
            Need(seen==63 && room.Frame.State==TrialState.Cleared && room.JournalBlocked,
                $"{name} blocked win {room.Frame.State} {room.Frame.Failure}");
            Rejoin();
            Need(room.ReadBudgetPair(true)==null && host.View.Receipt==null && guest.View.Receipt==null,"uncommitted");
            foreach(var s in seats) s.Row("h"+h+":host_locked",h);
        }
        Wait(()=>guest.View.Receipt!=null && host.View.Receipt!=null,"durable pair");
        using (new FileStream(Path.Combine(journal,file),FileMode.Open,FileAccess.Read,FileShare.None))
            Need(room.ReadBudgetPair(true)==null,"do not project an unreadable journal");
        var stamps=room.ReadBudgetPair(true);
        Need(room.ReadBudgetPair()==null && stamps?.Length==2 && stamps.All(x=>x.Share.Id==run && x.BattleSeed==103),"default off");
        foreach (var s in seats)
            Need(s.Book.Retain(stamps[s.Index]) && !s.Book.Retain(stamps[1-s.Index]),"fixed seat");
        Rejoin();
        Need(room.ReadBudgetPair(true).SequenceEqual(stamps),"same stamp after reconnect");
        foreach(int i in new[]{h,g})
        {
            var s=seats[i];
            var side=i==h ? host : guest;
            var stamp=s.Book.Restore(run);
            Need(stamp.Equals(stamps[i]) && stamp.Ticket==side.View.Receipt,"restored owner");
            var result=side.View.Claim(side.Link,s.Local,s.Owner,side.Authority);
            Need(result==(h==0 ? ExpeditionClaim.FirstWin : ExpeditionClaim.AlreadyCompleted),"original claim "+result);
            var before=File.ReadAllBytes(s.Path);
            using (s.Book.Hold()) Need(s.Book.Apply(stamp,ledger,s.Local)=="write_locked","share busy");
            s.Row("h"+h+":shadow_locked",h);
            Need(ledger.Pending(run,s.Owner)==stamp.Ticket,"ACK delayed");
            s.Book=s.Book.Restart();
            Need(s.Book.Apply(s.Book.Restore(run),ledger,s.Local)=="ok","share applied");
            s.Row("h"+h+":"+result,h+1);
            if (i==g)
            {
                Rejoin();
                s.Reload();
                result=side.View.Claim(G,s.Local,s.Owner);
                Need(result==ExpeditionClaim.AlreadyCompleted && side.View.Receipt==stamp.Ticket,"lost ACK");
            }
            Need(s.Book.Apply(stamp)=="replay" && before.SequenceEqual(File.ReadAllBytes(s.Path)),"no extra profile change");
            s.Row("h"+h+":replay",h+1);
            int next=room.Accepted+1;
            Need(side.View.Confirm(side.Link,s.Local,result),"queue ACK");
            Sync(next);
            Need(room.ReadBudgetPair(true)==null && !ledger.Undelivered(s.Owner).Any(),"retired");
        }
        if (h==1) Both(Home);
        Both(Loaded); Both(Arrived);
        Need(room.Party.Phase==QuayPhase.Lobby && room.Resumes==3 && room.Starts==2 &&
            seats.All(s=>s.Local.Profile.world.claimedWorldRewards.Count(k=>k.StartsWith("expedition.v1."))==1),"one ending");
    }
}
