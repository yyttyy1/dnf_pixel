using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    static class J44Probe
    {
        internal static int Checks;
        static void Clock(int seat)
        {
            int starts=0;
            var p=new QuayParty("clock"+seat,"player0","player1",_=>true,_=>++starts>0);
            QuayTicket A()=>p.Ticket(seat);
            QuayTicket B()=>p.Ticket(1-seat);
            void Check(bool ok,string name) { if(!ok) throw new Exception(name); ++Checks; }
            void Begin() => Check(p.Ready(A()) && p.Ready(B()) && p.AtRing(A(),true) && p.AtRing(B(),true) &&
                p.ConfirmRing(A()) && p.ConfirmRing(B()),"ring");
            Begin(); var first=A();
            p.Advance(14999); Check(p.Loaded(A(),true) && !p.Loaded(A(),true),"load in time");
            p.Advance(1); Check(!p.Current(first) && p.Phase==QuayPhase.Lobby,"load expired");
            Begin(); Check(p.Loaded(A(),true) && p.Loaded(B(),true) && p.Arrived(A()) && p.Arrived(B()),"pair");
            void Gate() => Check(p.AtGate(A(),true) && p.AtGate(B(),true) && p.Open(A()),"gate");
            Gate(); first=A();
            p.Advance(14999); Check(p.Open(A()) && p.Snapshot(seat).Confirmed,"repeated open");
            p.Advance(1); Check(!p.Current(first) && !p.Snapshot(seat).Confirmed && !p.Open(first) && starts==0,"open expired");
            Gate(); Check(p.AtGate(B(),false) && !p.Snapshot(seat).Confirmed,"peer left clears hold");
            Gate(); Check(p.Open(B()) && p.Finish(p.RunId,false) && starts==1,"opened once");
            first=A(); Check(p.Vote(A(),QuayExit.Retry),"one retry");
            p.Advance(14999); Check(p.Snapshot(seat).Vote==QuayExit.Retry && !p.Vote(A(),QuayExit.Retry),"repeat vote");
            p.Advance(1); Check(!p.Current(first) && !p.Vote(first,QuayExit.Retry) && p.Snapshot(seat).Vote==QuayExit.None && starts==1,"retry expired");
            Check(p.Vote(B(),QuayExit.Retry) && p.Vote(A(),QuayExit.Retry) && starts==2,"both retry");
            Check(p.Finish(p.RunId,true) && p.Settled(A(),true) && p.Settled(B(),false) && p.Loaded(B(),false),"mixed claim");
            Check(p.Snapshot(1-seat).MustReturn && !p.Snapshot(1-seat).FirstWin && !p.Vote(B(),QuayExit.Retry),"first blocks both retries");
            Console.WriteLine($"PASS seat {seat} load/open/retry at 14999/15000 ms; peer leave, duplicate, first+repeat");
        }
        public static void Main()
        {
            Clock(0); Clock(1);
            File.WriteAllText("trace.csv","room,step,host,seat,player,class,preset,tick,phase,transfer,epoch,landing,map,x,y,run,locks,claims,arrived,confirmed,vote\n");
            File.WriteAllText("matrix.csv","room,host,guest,seat0,seat1,starts,reconnects,first,hostSequence,guestSequence,checks,result\n");
            string scratch=Path.GetFullPath("archives-"+Guid.NewGuid().ToString("N"));
            foreach (string team in new[]{"SS","SM","MM"})
            foreach (int host in new[]{0,1}) new M4Game.PairRun(scratch,team,host).Run();
            Console.WriteLine($"PASS {Checks} checks, {File.ReadLines("trace.csv").Count()-1} observations; local E2 loopback, two map clients");
        }
    }

    public sealed partial class M4Game
    {
        // J43 recorder omits J22's IMGUI fields; practice is a connection-occupied flag only.
        bool PracticeActive, background;
        string lobbyAddress="127.0.0.1", lobbyPort="0";
        void LobbyConnect(bool host) => throw new Exception("unexpected practice connect");
        void LobbyBackground(bool active) => background=active;

        sealed class Filter : IQuayRoom
        {
            internal QuaySeat Room;
            internal QuayCommand? Suppress;
            internal int Dropped;
            internal string Missing;
            public ExpeditionSeat Seat => Room.Seat;
            public bool Active => Room.Active;
            public string Status => Room.Status;
            public void Open(bool host,string address,string port) => Room.Open(host,address,port);
            public void Poll(float seconds,bool focused,bool menu) => Room.Poll(seconds,focused,menu);
            public bool Read(out QuaySnapshot s) => Room.Read(out s);
            public void Send(QuayTicket ticket,QuayCommand command)
            {
                if (command==Suppress) { Dropped++; return; }
                Room.Send(ticket,command);
            }
            public void Close() => Room.Close();
        }

        internal sealed class PairRun
        {
            readonly M4Game[] players=new M4Game[2];
            readonly Filter[] ends=new Filter[2];
            readonly ExpeditionOwner[] owners=new ExpeditionOwner[2];
            readonly byte[][] before=new byte[2][];
            readonly int host,guest;
            readonly string id,team;
            readonly ExpeditionLedger ledger;
            readonly int initial=J44Probe.Checks;
            int tick;
            ExpeditionSession Hub => ends[host]?.Seat?.Authority;
            QuayParty Party => Hub?.Party;
            QuaySnapshot View(int i) => players[i].world.Party.View;
            int Lock(int i) => players[i].game.Service.ActiveAdventures;
            int Claims(int i) => players[i].P.world.claimedWorldRewards.Count(k=>k.StartsWith("expedition.v1."));
            void Verify(bool ok,string why)
            {
                if (!ok) throw new Exception($"{id} {why} t={tick} {Party?.Phase} {ends[host]?.Status}/{ends[guest]?.Status} {players[guest]?.game.Message}");
                J44Probe.Checks++;
            }

            internal PairRun(string scratch,string team,int host)
            {
                this.team=team; this.host=host; guest=1-host; id=team+"-"+host;
                ledger=new ExpeditionLedger(Path.Combine(scratch,id,"ledger"));
                var bytes=File.ReadAllBytes(Root+"Data/Campaign.json");
                var common=JsonSerializer.Deserialize<CombatConfig>(bytes,json);
                for(int i=0;i<2;i++)
                {
                    int seat=i;
                    string job=team[i]=='M'?"summoner":"swordsman";
                    string dir=Path.Combine(scratch,team,"player"+i);
                    var owner=owners[i]=new ExpeditionOwner("player"+i,new string((char)('1'+i),32));
                    var store=host==0 ? ExpeditionFixture.Open(common,dir,owner,job,
                        RaidProfiles.Create(new ProgressionCatalog(common),job,i==0?"A":"B")) : ExpeditionFixture.Reload(common,dir,owner,job);
                    var p=players[i]=new M4Game{path=store.StorageDescription,config=common};
                    before[i]=File.ReadAllBytes(p.path);
                    p.Host();
                    Verify(p.P.classId==job && p.world.PartyEligible && p.P.level==50 && Claims(i)==host,"same roster and save");
                    var adapter=new QuaySeat(isHost=>new ExpeditionSeat(isHost,host,id,"0.9-j44",bytes,common,p.keys,
                        p.game.Service,owner,owners[1-seat],isHost?ledger:null,1));
                    p.BindExpedition(ends[i]=new Filter{Room=adapter},owner);
                }
            }

            void Tick()
            {
                ++tick;
                foreach(int i in new[]{guest,host})
                {
                    var p=players[i];
                    Resources.Missing=ends[i].Missing;
                    try { p.PumpExpedition(1f/120); }
                    finally { Resources.Missing=null; }
                    p.world.Sync();
                }
            }
            void Wait(Func<bool> done,string why,int budget=480)
            {
                for(int n=0;!done() && n<budget;n++) { Tick(); if(n%32==0) Thread.Sleep(1); }
                Verify(done(),why);
            }
            void Stable(QuayPhase phase,string why,int budget=480) => Wait(()=> Party?.Phase==phase && players.All(p=>p.world.Party!=null) &&
                ends.All(f=>f.Seat.Link.Joined && !f.Seat.Link.WaitingRelease) &&
                Enumerable.Range(0,2).All(i=>View(i).Phase==phase && View(i).Revision==Party.Snapshot(i).Revision),why,budget);
            void Trace(string step)
            {
                for(int i=0;i<2;i++)
                {
                    var p=players[i]; var w=p.world; var s=View(i); var t=s.Ticket;
                    Verify(t.Seat==i && t.PlayerId==owners[i].PlayerId && t.RoomId==id,"fixed ticket "+step);
                    GUI.draws.Clear(); p.canvas.Draw(w);
                    Verify(GUI.draws.Any(d=>d.name==(w.AtQuay?"Quay/bell_quay_base":"town_base")),"base texture "+step);
                    p.captions.Clear(); p.ExpeditionPanel();
                    File.AppendAllText("trace.csv",$"{id},{step},{host},{i},{t.PlayerId},{p.P.classId},{p.P.activePresetId},{tick},{s.Phase},{t.Transfer},{t.Epoch},{s.Landing},{w.MapId},{w.Quay?.X??w.Nav.X},{w.Quay?.Y??w.Nav.Y},{s.RunId},{Lock(i)},{Claims(i)},{s.Arrived},{s.Confirmed},{s.Vote}\n");
                }
            }

            void Connect()
            {
                foreach(int i in new[]{host,guest})
                {
                    var p=players[i];
                    p.PracticeActive=true;
                    Verify(!p.HasExpedition && p.JoinExpedition(default,(_,__)=>{})==null,"practice excluded");
                    p.PracticeActive=false;
                    if(i==guest)
                    {
                        p.Street(); p.Key(InputKey.Z); p.RingLobby();
                        p.lobbyPort=ends[host].Seat.Link.Port.ToString();
                    }
                    else p.Frame(InputKey.F3);
                    p.Frame();
                    Verify(p.atlas==AtlasPage.Lobby && p.BeginExpedition(i==host) && p.background,"open lobby");
                }
                Stable(QuayPhase.Lobby,"handshake");
                Verify(players.All(p=>p.atlas==AtlasPage.Closed && p.world.Party!=null),"join map");
                Verify(!ends[guest].Seat.Send(View(host).Ticket,QuayCommand.Ready),"wrong seat refused");
                Trace("joined");
                players[host].Street();
            }

            void Ready()
            {
                foreach(var p in players)
                {
                    p.Frame();
                    UnityKeyboardAdapter.Down=InputKey.Enter;
                    Verify(p.ExpeditionKeys(),"ready key");
                    UnityKeyboardAdapter.Down=InputKey.None;
                }
                Wait(()=>View(0).Ready && View(1).Ready && View(0).PartnerReady && View(1).PartnerReady,"both ready");
                foreach(var p in players) { p.Key(); p.Key(InputKey.Z); p.Key(InputKey.Z); }
                Wait(()=>Party.Phase==QuayPhase.Loading,"ring confirmations");
            }

            void Travel()
            {
                var f=ends[guest];
                f.Suppress=QuayCommand.Loaded;
                Ready();
                Wait(()=>f.Dropped>0 && View(host).Loaded,"single preload");
                var stale=View(guest);
                Trace("one-loaded");
                players[host].world.Party.Choose(QuayCommand.Cancel);
                Stable(QuayPhase.Lobby,"cancelled");
                Verify(!players[guest].world.Party.Apply(stale) && !f.Seat.Send(stale.Ticket,QuayCommand.Loaded),"stale load");
                Trace("cancelled");
                f.Suppress=null; f.Missing="TownV02/Quay/bell_quay_foreground";
                Ready(); Stable(QuayPhase.Lobby,"missing quay");
                Verify(players.All(p=>!p.world.AtQuay && p.world.Nav.X==846),"no partial load");
                Trace("missing-pier"); f.Missing=null;
                f.Suppress=QuayCommand.Arrived; f.Dropped=0;
                Ready();
                Wait(()=>f.Dropped>0 && Party.Phase==QuayPhase.Committed,"dropped arrival");
                Verify(!Party.Cancel(Party.Ticket(host)) && !Party.AtGate(Party.Ticket(host),true),"post-commit barrier");
                Trace("committed");
                var placed=players[guest].world.Quay;
                var ticket=View(guest).Ticket;
                f.Seat.Link.Interrupt();
                f.Suppress=null;
                Stable(QuayPhase.Quay,"post-commit reconnect",1400);
                Verify(!f.Seat.Send(ticket,QuayCommand.Arrived) && placed==players[guest].world.Quay && Hub.Resumes==1,"no duplicate map");
                for(int i=0;i<2;i++)
                {
                    var p=players[i]; var q=p.world.Quay;
                    Verify(q.X==296+48*i && q.Y==224 && q.Heading=="north" && p.world.Near==null,"pair landing");
                    p.Frame(InputKey.Z,InputKey.Z);
                    Verify(p.release && p.world.Prompt<0,"held interaction filtered"); p.Frame();
                }
                Trace("landed");
                foreach(var p in players)
                {
                    var q=p.world.Quay;
                    for(int gate=0;gate<4;gate++)
                    {
                        q.PointTo(gate);
                        foreach(var pt in q.Route().ToArray()) q.Move(pt%640-q.X,pt/640-q.Y);
                        p.Key(InputKey.Z);
                        Verify(p.world.Prompt<0 && p.game.Message.Contains("单人回响") && !p.game.InRoom,"single-only door");
                    }
                }
                Trace("side-doors");
            }

            void Gates()
            {
                var g=players[guest]; var h=players[host];
                void First(string step)
                {
                    g.Enter(QuayMap.Summit);
                    Wait(()=>View(guest).Confirmed && View(host).PartnerConfirmed,"guest open");
                    Verify(Lock(guest)==1 && Lock(host)==0 && Hub.Starts==0,"guest reserved");
                    Trace(step);
                }
                First("open-hold");
                var old=View(guest).Ticket;
                g.world.Party.Choose(QuayCommand.Cancel);
                Wait(()=>View(guest).Ticket.Epoch>old.Epoch && Lock(guest)==0,"cancel releases hold");
                Verify(!ends[guest].Seat.Send(old,QuayCommand.Open),"old opening");
                Trace("open-cancel");
                First("open-again");
                g.world.Quay.Move(0,48); g.Key();
                Wait(()=>Lock(guest)==0 && !View(guest).Confirmed && !View(host).PartnerConfirmed,"left gate releases hold");
                Trace("left-gate");
                First("open-clock");
                Wait(()=>Lock(guest)==0 && !View(guest).Confirmed,"gate timeout",1900);
                Verify(Hub.Starts==0,"no start on timeout"); Trace("open-expired");
                First("before-battle");
                h.Enter(QuayMap.Summit);
                Stable(QuayPhase.Battle,"start");
                Verify(Lock(host)==1 && Lock(guest)==1 && Hub.Starts==1 && players.All(p=>!p.game.InRoom),"exactly one raid");
                Trace("battle");
                var run=Party.RunId;
                ends[guest].Seat.Link.Interrupt(); Tick();
                Verify(Lock(host)==1 && Lock(guest)==1,"short break holds");
                Wait(()=>Hub.Resumes==2 && View(guest).Arrived && View(guest).Ticket.Epoch==Party.Ticket(guest).Epoch,"battle resumed");
                Verify(Party.RunId==run && Hub.Starts==1 && Lock(host)==1 && Lock(guest)==1,"resume without restart");
                Trace("battle-rejoin");
            }

            void Battle()
            {
                var lost=Party.RunId;
                Stable(QuayPhase.Results,"idle loss",6000);
                for(int i=0;i<2;i++)
                {
                    var p=players[i];
                    Verify(Lock(i)==0 && p.world.Quay.X==296+48*i && p.world.Quay.Y==140 &&
                        File.ReadAllBytes(p.path).SequenceEqual(before[i]) && ends[i].Seat.View.Receipt==null,"loss landing and no reward");
                }
                Trace("lost");
                void Request()
                {
                    players[guest].world.Party.Choose(QuayCommand.Retry);
                    Wait(()=>View(guest).Vote==QuayExit.Retry,"retry accepted");
                    Verify(Lock(guest)==1 && Lock(host)==0 && Hub.Starts==1,"retry reserves one");
                }
                Request(); Trace("retry-hold");
                var old=View(guest).Ticket;
                players[host].world.Party.Choose(QuayCommand.Cancel);
                Wait(()=>Lock(guest)==0 && View(guest).Ticket.Epoch>old.Epoch,"cancel retry");
                Trace("retry-cancel");
                Request();
                Wait(()=>Lock(guest)==0 && View(guest).Vote==QuayExit.None,"retry expires",1900);
                Verify(!ends[guest].Seat.Send(old,QuayCommand.Retry) && Hub.Starts==1,"stale retry");
                Trace("retry-expired"); Request();
                players[host].world.Party.Choose(QuayCommand.Retry);
                Stable(QuayPhase.Battle,"agreed retry");
                Verify(Hub.Starts==2 && Party.RunId!=lost && Lock(host)==1 && Lock(guest)==1,"new battle");
                Trace("retry-battle");
                // Only combat input is automated. Each pilot consumes its own accepted E2 sample.
                var previous=new int[2];
                for(int n=0;n<6000 && Party.Phase==QuayPhase.Battle;n++)
                {
                    foreach(int i in new[]{guest,host})
                    {
                        var seat=ends[i].Seat; var v=seat.View;
                        int bits=ExpeditionIntent.Encode(RaidPilot.Next(v.Battle,i),v.Slots);
                        int sample=bits & ~(previous[i] & ExpeditionIntent.Taps);
                        previous[i]=bits;
                        seat.Link.Advance(1.0/120,sample);
                    }
                    ++tick;
                }
                Stable(QuayPhase.Settlement,"win settlement");
                Verify(Hub.Frame.State==TrialState.Cleared && Lock(host)==0 && Lock(guest)==0,"release before settlement");
                Trace("won");
            }

            void Return()
            {
                void Home()
                {
                    foreach(var p in players) p.world.Party.Choose(QuayCommand.Home);
                    Wait(()=>Party.Phase==QuayPhase.Loading,"both home");
                }
                ends[guest].Missing="TownV02/town_lamps_all_on";
                foreach(int i in new[]{host,guest})
                {
                    var p=players[i];
                    p.Frame(); UnityKeyboardAdapter.Down=InputKey.Z;
                    Verify(p.ExpeditionKeys() && Claims(i)==1,"confirm receipt");
                    UnityKeyboardAdapter.Down=InputKey.None;
                    if(i==host) Verify(Party.Phase==QuayPhase.Settlement,"second acknowledgement needed");
                }
                if(host==1) { Stable(QuayPhase.Results,"replay vote"); Home(); }
                else Wait(()=>Party.Phase==QuayPhase.Loading,"first win auto-home");
                Stable(QuayPhase.Results,"missing town");
                for(int i=0;i<2;i++) Verify(players[i].world.Quay.Y==140 && players[i].world.Quay.X==296+48*i &&
                    View(i).MustReturn==(host==0) && Claims(i)==1,"return failure retains landing");
                Trace("missing-town");
                ends[guest].Missing=null; Home(); Stable(QuayPhase.Lobby,"returned");
                Trace("home");
                for(int i=0;i<2;i++)
                {
                    var p=players[i];
                    Verify(!p.world.AtQuay && p.world.Nav.X==(host==0?720:782) && p.world.Nav.Y==(host==0?728:602) &&
                        p.world.Motion.Frame.Face==(host==0?1:-1) && p.visitPage==(host==0?VisitPage.SouthGate:VisitPage.Closed),"handoff");
                    Verify(!ledger.Undelivered(owners[i]).Any() && Lock(i)==0 && Claims(i)==1,"awards and locks");
                    if(host==1) Verify(before[i].SequenceEqual(File.ReadAllBytes(p.path)),"repeat unchanged");
                }
                var link=ends[host].Seat.Link;
                Verify(Hub.Starts==2 && Hub.Resumes==2,"unique starts and reconnects");
                string row=$"{id},{host},{guest},{players[0].P.classId},{players[1].P.classId},{Hub.Starts},{Hub.Resumes},{host==0},{link.HostSequence},{link.GuestSequence}";
                foreach(var p in players) { p.CloseVisit(); p.Street(); }
                Ready(); Stable(QuayPhase.Quay,"second visit");
                players[guest].Enter(QuayMap.Summit);
                Wait(()=>View(guest).Confirmed && Lock(guest)==1,"reserved at shutdown");
                Trace(host==0?"host-exit":"permanent-outage");
                if(host==0)
                {
                    players[host].StopExpedition();
                    Wait(()=>players[guest].world.Party==null,"room closed",2200);
                }
                else
                {
                    foreach(var f in ends) f.Seat.Link.Interrupt();
                    foreach(var p in players) p.PumpExpedition(15.01f);
                }
                foreach(var p in players)
                {
                    Verify(p.world.Party==null && !p.background && p.game.Service.ActiveAdventures==0,"disposed");
                    var unchanged=File.ReadAllBytes(p.path);
                    p.Enter(QuayMap.Home);
                    Verify(!p.world.AtQuay && p.world.Nav.X==782 && unchanged.SequenceEqual(File.ReadAllBytes(p.path)),"leave via south pier");
                    p.Host(); Verify(p.game.Ended && p.P.world.claimedWorldRewards.Count(x=>x.StartsWith("expedition.v1."))==1,"disk once");
                    p.canvas.Dispose();
                }
                File.AppendAllText("matrix.csv",row+$",{J44Probe.Checks-initial},PASS\n");
                Console.WriteLine("PASS "+row);
            }

            internal void Run()
            {
                Connect();
                Travel();
                Gates();
                Battle();
                Return();
            }
        }
    }
}
