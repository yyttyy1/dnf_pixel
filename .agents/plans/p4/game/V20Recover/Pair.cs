#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
using System;
using System.IO;
using System.Linq;
using System.Threading;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.P101;
using DnfPixel.P102;
using DnfPixel.V20Recover;
using static DnfPixel.Expedition.QuayCommand;

static partial class Cold
{
    static void Pair(int h)
    {
        int g=1-h, old=5+h;
        var players=new[]{Load(0),Load(1)};
        string root=Root(h)+"/host", name="cold-"+phase;
        var book=SampleJournal.Open(root+"/Budget",true);
        var ledger=new ExpeditionLedger(root);
        var table=File.ReadAllBytes("Assets/Data/Campaign.json");
        ulong seed=(ulong)(301+h);
        bool fight=phase.StartsWith("win");
        ExpeditionSeat Create(int i) => new ExpeditionSeat(i==h,h,name,ExpeditionHall.Version,table,config,
            new InputRouter(new InputSettingsStore(Root(i)+"/input.json")),players[i].Game.Service,
            players[i].Owner,players[1-i].Owner,i==h ? ledger : null,fight ? seed : 999UL);
        using var host=Create(h);
        using var guest=Create(g);
        using var loop=new ExpeditionLoop(host.Link,guest.Link);
        var room=host.Authority;
        room.Samples=book;
        void Wait(Func<bool> ok)
        {
            for(int i=0;i<800 && !ok();i++) { loop.Tick(); if(i%16==0) Thread.Sleep(1); }
            Need(ok(),$"lobby {room.Party.Phase} {room.Accepted}/{room.Rejected}");
        }
        Need(loop.Open(name),"loopback");
        if (fight)
        {
            foreach(var action in new[]{Ready,NearRing,ConfirmRing,Loaded,Arrived,NearGate,Open})
            {
                int next=room.Accepted+2;
                Need(host.Send(action) && guest.Send(action),"travel");
                Wait(()=>room.Accepted==next);
                long rev=host.View.Quay.Revision;
                Wait(()=>guest.View?.Quay.Revision>=rev && !guest.Link.WaitingRelease && !host.Link.WaitingRelease);
            }
            var edges=new int[2];
            int Key(ExpeditionSeat side,int i)
            {
                var v=side.View;
                int bits=ExpeditionIntent.Encode(RaidPilot.Next(v.Battle,i),v.Slots);
                int next=bits & ~(edges[i] & ExpeditionIntent.Taps);
                edges[i]=bits;
                return next;
            }
            string id=host.Link.RunId;
            using (SampleJournal.Lock(book.PathFor(id)))
            {
                for(int t=0;t<8000 && !room.JournalBlocked && room.Party.Phase==QuayPhase.Battle;t++)
                {
                    loop.Tick(Key(host,h),Key(guest,g));
                    if (t%64==0) Thread.Sleep(1);
                }
                Need(room.JournalBlocked && book.All().Length==0 && room.ReadBudgetPair(true)==null,"host sample lock");
            }
            using (Projection.Block(Path.Combine(root,StoneCodec.Hash(id).ToUpperInvariant()+".win")))
            {
                Wait(()=>book.All().Length==1);
                Need(room.JournalBlocked && players.All(p=>!ledger.Undelivered(p.Owner).Any()),"no native tickets");
            }
            Wait(()=>guest.View.Receipt!=null && host.View.Receipt!=null);
            var pair=room.ReadBudgetPair(true);
            Need(pair?.Length==2 && pair.All(w=>w.BattleSeed==(long)seed && w.Share.Id==id),"host original stamps");
            File.WriteAllLines(root+"/original.txt",pair.Select(w=>$"{w.BattleSeed}|{w.Share.Seed}|{w.Ticket}"));
            loop.Drop();
            Inspect(h,"disconnect-host",old); Inspect(g,"disconnect-guest",old);
            return;
        }
        var w=book.All().Single();
        Need(w.Seed==(long)seed && !book.Put(w with {Seed=999}),"retain first seed");
        var original=File.ReadAllLines(root+"/original.txt");
        string Ticket(int i) => original[i].Split('|').Last();
        string guestTicket=Ticket(g);
        Need(!ledger.Acknowledge(players[h].Owner,guestTicket),"wrong ACK");
        void Verify(int i)
        {
            var p=players[i];
            var stamp=new WinStamp(p.Owner,w.Run,w.Seed,Ticket(i));
            Need(original[i]==$"{stamp.BattleSeed}|{stamp.Share.Seed}|{stamp.Ticket}","cold exact stamp");
            using var store=p.Open();
            var s=store.Read();
            string[] row=s.Receipts[SampleBudget.Key(w.Run)].Split('|');
            Need(row[2]==w.Seed.ToString() && row[3]==stamp.Share.Seed.ToString() &&
                row[4]==StoneCodec.Hash(Ticket(i)),"ticket and roll seed");
        }
        if (phase.StartsWith("retry"))
        {
            Wait(()=>guest.View.Undelivered==guestTicket && host.View.Undelivered==Ticket(h));
            var player=players[h];
            if (h==0)
                using(Projection.Block(player.Game.Service.StorageDescription))
                    Need(player.Carry(host,ledger,book)=="unconfirmed","local profile lock");
            var roster=new DnfPixel.Adventure.CharacterRoster(Root(h));
            roster.Select(roster.Slots[g].Id);
            Need(player.Carry(host,ledger,book)=="inactive","switch while offline");
            roster.Select(player.Owner.CharacterId);
            using var store=player.Open();
            using(Hold(store.LockPath)) Need(player.Carry(host,ledger,book)=="write_failed","local sample lock");
            Inspect(h,"share-locked",old);
            Need(player.Carry(host,ledger,book,false)=="ok" && ledger.Pending(w.Run,player.Owner)==Ticket(h),"lost host ack");
            Verify(h); Inspect(h,"saved-no-ack",old+1);
            loop.Drop();
            return;
        }
        if (phase.StartsWith("ack"))
        {
            Wait(()=>guest.View.Undelivered==guestTicket && host.View.Undelivered==Ticket(h));
            Need(players[h].Carry(host,ledger,book)=="replay","retry host");
            Wait(()=>host.View.Undelivered==null);
            Inspect(h,"host-retired",old+1);
            Need(players[g].Carry(guest,ledger,book,false)=="ok","guest saved");
            Verify(g); Inspect(g,"guest-no-ack",old+1);
            loop.Drop();
            return;
        }
        Wait(()=>guest.View.Undelivered==guestTicket && host.View.Undelivered==null);
        Need(players[g].Carry(guest,ledger,book)=="replay","retry guest");
        Wait(()=>guest.View.Undelivered==null);
        foreach(int i in new[]{0,1})
        {
            var p=players[i];
            Need(!ledger.Undelivered(p.Owner).Any() && ledger.Acknowledge(p.Owner,Ticket(i)) &&
                ledger.Acknowledge(p.Owner,Ticket(i)),"ACK idempotent");
            Verify(i); Inspect(i,"duplicate-ack",old+1);
        }
    }
}
#endif
