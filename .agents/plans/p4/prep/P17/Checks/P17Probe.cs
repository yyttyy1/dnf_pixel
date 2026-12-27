using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using UnityEngine;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Expedition;

namespace DnfPixel.Adventure
{
    static class P17Probe
    {
        internal static int count;
        internal static void Check(bool condition, string label)
        {
            if (!condition) throw new Exception(label);
            count++;
        }
        public static void Main()
        {
            File.WriteAllText("trace.csv","room,step,seat,player,phase,transfer,epoch,landing,map,x,y,run,locks,claimDelta\n");
            foreach (bool swap in new[]{false,true})
            {
                P17Faults.Verify(swap);
                M4Game.Pair(swap);
            }
            Console.WriteLine($"PASS {count} checks, {File.ReadLines("trace.csv").Count()-1} seat observations");
        }
    }

    public sealed partial class M4Game
    {
        bool PracticeActive;
        static void Expect(bool ok, string text) => P17Probe.Check(ok,text);

        static M4Game Player(string id)
        {
            var actor = new M4Game { path=Path.GetFullPath(id+".json"),config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Root+"Data/Campaign.json"),json) };
            actor.Host(); actor.Qualify(false); actor.Host();
            Expect(actor.P.level==50 && actor.world.PartyEligible,"synthetic Lv50 player");
            return actor;
        }
        static internal void Pair(bool swap)
        {
            string room=swap?"west":"east", id0=swap?"B":"A", id1=swap?"A":"B";
            var p=new[]{Player(room+id0),Player(room+id1)};
            var original=p.Select(a=>File.ReadAllBytes(a.path)).ToArray();
            var claims=p.Select(a=>a.P.claimedRewards.Count).ToArray();
            int locks=0;
            var hub=new QuayParty(room,id0,id1,i=>p[i].world.PartyEligible,_=>++locks>0);
            var queue=new Queue<(int sender,QuayTicket t,QuayCommand command)>();
            var clients=new QuayEndpoint[2];
            void SendAll()
            {
                while(queue.Count>0)
                {
                    var (i,t,c)=queue.Dequeue();
                    Expect(hub.Dispatch(i,t,c),"rejected "+c+" "+hub.Phase);
                }
            }
            void SyncBoth()
            {
                for (int i=0;i<2;++i) Expect(clients[i].Apply(hub.Snapshot(i)),"sync "+hub.Phase);
            }
            void Trace(string step)
            {
                for(int i=0;i<2;++i)
                {
                    var s=hub.Snapshot(i); var w=p[i].world;
                    GUI.draws.Clear(); p[i].canvas.Draw(w);
                    Expect(GUI.draws.Any(d=>d.name==(w.AtQuay?"Quay/bell_quay_base":"town_base")),"draw "+step);
                    File.AppendAllText("trace.csv",$"{room},{step},{i},{s.Ticket.PlayerId},{s.Phase},{s.Ticket.Transfer},{s.Ticket.Epoch},{s.Landing},{w.MapId},{w.Quay?.X??w.Nav.X},{w.Quay?.Y??w.Nav.Y},{s.RunId},{locks},{p[i].P.claimedRewards.Count-claims[i]}\n");
                }
            }
            for (int i=0;i<2;++i)
            {
                int sender=i;
                if (i==0) p[i].Street();
                p[i].Frame(InputKey.F3);
                Expect(p[i].atlas==AtlasPage.Lobby,"J22 lobby shortcut");
                p[i].PracticeActive=true;
                Expect(p[i].JoinExpedition(hub.Ticket(i),(_,__)=>{})==null,"practice isolated");
                p[i].PracticeActive=false;
                clients[i]=p[i].JoinExpedition(hub.Ticket(i),(t,c)=>queue.Enqueue((sender,t,c)));
                Expect(clients[i]!=null && p[i].atlas==AtlasPage.Closed,"join");
            }
            SyncBoth(); Trace("lobby");
            p[1].Street();
            void Depart()
            {
                foreach (var c in clients) c.Choose(QuayCommand.Ready);
                SendAll(); SyncBoth();
                foreach (var a in p) { a.Key(); a.Key(InputKey.Z); a.Key(InputKey.Z); }
                SendAll();
                Expect(hub.Phase==QuayPhase.Loading,"both on ring");
            }
            void Fail(string asset)
            {
                Expect(clients[0].Apply(hub.Snapshot(0)),"preloaded");
                Resources.Missing=asset;
                Expect(!clients[1].Apply(hub.Snapshot(1)),"one side has no asset");
                Resources.Missing=null;
                Trace("one-missing"); SendAll(); SyncBoth(); Trace("aborted");
            }
            Depart(); Fail("TownV02/Quay/bell_quay_foreground");
            Expect(hub.Phase==QuayPhase.Lobby && p.All(a=>!a.world.AtQuay && a.world.Nav.X==846),"failed stay in street");
            Depart(); SyncBoth(); SendAll();
            var stale=hub.Snapshot(1);
            Trace("commit-before-swap"); SyncBoth(); Trace("land");
            queue.Dequeue(); SendAll();
            Expect(hub.Phase==QuayPhase.Committed && !hub.Open(hub.Ticket(1)),"missing one acknowledgement");
            SyncBoth(); SendAll(); SyncBoth();
            Expect(hub.Phase==QuayPhase.Quay && !clients[1].Apply(stale),"resend without second placement");
            for(int i=0;i<2;++i)
            {
                var q=p[i].world.Quay;
                Expect(q.X==296+48*i && q.Y==224 && q.Heading=="north" && p[i].world.Near==null,"duo landing");
            }
            if (swap)
            {
                var guest=p[1];
                guest.world.Quay.Move(0,-20);
                var ticket=hub.Ticket(1);
                Expect(hub.Disconnect(1) && !clients[1].Apply(hub.Snapshot(1)) && hub.Reconnect(1,id1),"client link restored");
                SyncBoth(); SendAll(); SyncBoth();
                Expect(!hub.Open(ticket) && guest.world.Quay.Y==204 && guest.release,"rejoin preserves feet and flushes keys");
                guest.Frame(InputKey.Z,InputKey.Z);
                Expect(guest.release && guest.world.Prompt<0,"held interact ignored");
                guest.Frame(); Trace("reconnected");
            }
            for(int i=0;i<2;++i)
            {
                var a=p[i]; var q=a.world.Quay;
                for(int gate=0;gate<4;++gate)
                {
                    q.PointTo(gate);
                    foreach(var pt in q.Route().ToArray()) q.Move(pt%640-q.X,pt/640-q.Y);
                    a.Key(InputKey.Z);
                    Expect(a.world.Prompt==-1 && a.game.Walking && a.game.Message.Contains("单人回响"),"no side rooms");
                }
                a.Enter(QuayMap.Summit);
                Expect(a.game.Walking && !a.game.InTrial,"no solo battle");
            }
            Trace("two-gates"); SendAll(); SyncBoth();
            Expect(hub.Phase==QuayPhase.Battle && locks==1,"one battle");
            Trace("opened");
            string started=hub.RunId;
            Expect(hub.Disconnect(1) && hub.Reconnect(1,id1),"drop in battle");
            SyncBoth(); SendAll(); SyncBoth();
            Expect(hub.RunId==started && locks==1 && p.All(a=>a.world.Quay.Y==92),"no second start");
            Trace("battle-rejoin");
            Expect(hub.Finish(hub.RunId,true),"host completed"); SyncBoth();
            Expect(hub.Settled(hub.Ticket(0),false) && hub.Settled(hub.Ticket(1),false),"external settlement fixture");
            SyncBoth(); Trace("results");
            void Home()
            {
                foreach (var c in clients) c.Choose(QuayCommand.Home);
                SendAll();
                Expect(hub.Phase==QuayPhase.Loading,"both going home");
            }
            Home(); Fail("TownV02/town_lamps_all_on");
            Expect(hub.Phase==QuayPhase.Results && p.All(a=>a.world.AtQuay && a.world.Quay.Y==140),"return failure stays at gate");
            Home(); SyncBoth(); SendAll(); SyncBoth(); SendAll(); SyncBoth(); Trace("home");
            Expect(hub.Phase==QuayPhase.Lobby,"round trip");
            hub.Close(); SyncBoth();
            for(int i=0;i<2;++i)
            {
                var a=p[i];
                Expect(a.world.Nav.X==782 && a.world.Nav.Y==602 && a.world.Motion.Frame.Face==-1,"west of street ring");
                Expect(a.world.Party==null && original[i].SequenceEqual(File.ReadAllBytes(a.path)),"no campaign change");
                a.canvas.Dispose();
            }
            Console.WriteLine($"PASS {room} {id0}/{id1}: lobby, same-map barrier, both missing assets, 4 side doors per seat, north and west landings, unchanged saves");
        }
    }
}
