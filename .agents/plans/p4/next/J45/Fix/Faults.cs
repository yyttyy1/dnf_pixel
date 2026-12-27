using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            static StreamWriter events, commands, rooms;
            string id => team+host+(early?"-town":"-raid");
            bool early;
            ExpeditionLink H => Seat(host).Link;
            ExpeditionLink G => Seat(guest).Link;
            int Side(int i) => Seat(i).Link.LocalSeat;
            int Locks(int i) => pair[i].game.Service.ActiveAdventures;
            string book => Path.Combine(Archive,team+host,"Expedition");
            static string Disk(M4Game p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p.path)));
            QuayCommand? omit;
            string missing, dropped, opening, confirmation, replay;
            int drops, replays, restores;
            string[] initial;
            void Tick()
            {
                foreach(int i in new[]{guest,host})
                {
                    var p=pair[i]; Resources.Missing=i==guest?missing:null;
                    try { p.PumpExpedition(1f/120); p.Frame(); }
                    finally { Resources.Missing=null; }
                }
            }
            void Trace(string label)
            {
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var w=p.world; var l=Seat(i).Link;
                    var q=View(i); var t=q.Ticket; var a=Hub.Party.Snapshot(Side(i));
                    Check(t.PlayerId==l.PlayerId && t.RoomId==H.RoomId && t.Seat==l.LocalSeat && w.MapId==q.MapId,"identity or map "+label);
                    GUI.draws.Clear(); p.canvas.Draw(w);
                    Check(GUI.draws.Any(d=>d.name==(w.AtQuay?"Quay/bell_quay_base":"town_base")),"texture "+label);
                    events.WriteLine(string.Join(",",id,label,i,t.Seat,t.PlayerId,p.expeditionOwner.CharacterId,p.P.classId,p.P.activePresetId,
                        t.RoomId,t.Transfer,t.Epoch,q.Revision,q.Landing,q.Phase,w.MapId,q.TargetMap,w.Quay?.X??w.Nav.X,w.Quay?.Y??w.Nav.Y,
                        w.Quay?.Heading??(w.Motion.Frame.Face<0?"west":"east"),q.Arrived,q.PartnerArrived,q.Confirmed,q.Vote,q.RunId,
                        l.Tick,l.Revision,l.HostSequence,l.GuestSequence,l.Joined,l.WaitingRelease,l.RunId,Locks(i),Count(p),Disk(p),
                        Seat(i).HudView?.Receipt,a.Phase,a.MapId,a.Ticket.Transfer,a.Ticket.Epoch,a.Arrived,a.PartnerArrived,a.RunId,
                        Hub.Starts,Hub.Resumes,drops,replays));
                }
            }
            // Drop only an original guest request after TCP delivery and before the map handler.
            // Retain its exact body to resend later on the normal E2 request path.
            void Observe()
            {
                initial=pair.Select(Disk).ToArray();
                var dispatch=H.Command;
                H.Command=(seat,body)=>{
                    Check(ExpeditionJson<ExpeditionRequest>.Read(body,out var r),"request format");
                    var t=r.Ticket; var a=Hub.Party.Snapshot(seat); int prior=Hub.Starts, accepted=Hub.Accepted;
                    bool client=seat==G.LocalSeat, repeated=client && body==replay;
                    bool travel=r.Action==DnfPixel.Expedition.ExpeditionAction.Travel;
                    bool lost=!repeated && client && travel && omit==r.Command;
                    if(!repeated && r.Receipt!=null)
                    {
                        int i=client?guest:host;
                        var p=pair[i]; var backup=p.path+".bak";
                        Check(new ExpeditionLedger(book).Pending(H.RunId,p.expeditionOwner)==r.Receipt &&
                              Count(p)==1 && File.ReadAllBytes(p.path).SequenceEqual(File.ReadAllBytes(backup)),"backup before ACK");
                        File.Copy(backup,$"saves/{id}-backup-{i}.json");
                    }
                    if(lost) { dropped=body; ++drops; }
                    else dispatch(seat,body);
                    if(repeated) { Check(accepted==Hub.Accepted && prior==Hub.Starts,"accepted old response"); ++replays; replay=null; }
                    if(!repeated && client && r.Command==QuayCommand.Open) opening=body;
                    if(!repeated && client && r.Receipt!=null) confirmation=body;
                    if(Hub.Starts!=prior) Check(a.Arrived && a.PartnerArrived && a.Connected && a.PartnerConnected &&
                        pair.All(p=>p.world.AtQuay) && Hub.Starts==prior+1,"split or double start");
                    commands.WriteLine(string.Join(",",id,H.Tick,seat,a.Phase,a.Ticket.Transfer,a.Ticket.Epoch,t.RoomId,t.Transfer,t.Epoch,
                        travel?r.Command.ToString():r.Action.ToString(),lost,repeated,Hub.Accepted>accepted,
                        Hub.Starts,Hub.Party.RunId,Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(body)))));
                };
                Check(!Seat(guest).Send(View(host).Ticket,QuayCommand.Ready),"wrong seat");
            }
            void Replay(string body,string label)
            {
                int count=replays; replay=body;
                Check(body!=null && G.Request(body),"queue "+label);
                Wait(()=>replays==count+1,"replay "+label);
                Trace(label);
            }
            void Ring()
            {
                foreach(var p in pair) p.Street();
                KeyBoth(InputKey.Enter);
                Wait(()=>pair.All(p=>p.world.Party.View.Ready && p.world.Party.View.PartnerReady),"ready");
                foreach(var p in pair) { p.Key(); p.Key(InputKey.Z); p.Key(InputKey.Z); }
                Wait(()=>Phase==QuayPhase.Loading,"transfer issued");
            }
            void HoldLoad()
            {
                omit=QuayCommand.Loaded; dropped=null; Ring();
                Wait(()=>dropped!=null && View(host).Loaded,"one preload");
            }
            void Town(string label)
            {
                Stable(QuayPhase.Lobby);
                Check(Hub.Starts==0 && pair.All(p=>!p.world.AtQuay && p.world.Nav.X==846 && p.world.Nav.Y==602 &&
                    !p.world.Party.View.Ready && p.game.Service.ActiveAdventures==0) && initial.SequenceEqual(pair.Select(Disk)),label);
                Trace(label);
            }
            void Cut(string label,QuayPhase phase)
            {
                var ticket=View(guest).Ticket; string run=H.RunId; int n=Hub.Starts;
                Trace("cut-"+label); G.Interrupt();
                Check(G.WaitingRelease && Seat(guest).View==null,"client release");
                Wait(()=>H.Reconnecting,"EOF",30);
                Check(!Hub.Party.Snapshot(Side(guest)).Connected,"disconnected");
                omit=null; ++restores;
                Wait(()=>Hub.Resumes==restores && G.Joined && H.Joined && View(guest).Ticket.Epoch>ticket.Epoch &&
                    View(guest).Arrived && View(host).PartnerArrived,"resume "+label);
                Stable(phase);
                Check(H.RunId==run && G.RunId==run && Hub.Starts==n && View(guest).Ticket.Transfer==ticket.Transfer &&
                    !Seat(guest).Send(ticket,QuayCommand.Arrived),"resume identity "+label);
                Trace("resume-"+label);
            }
            string Cancel()
            {
                HoldLoad(); Trace("one-loaded");
                var old=View(guest); var body=dropped;
                pair[host].world.Party.Choose(QuayCommand.Cancel);
                Town("cancelled");
                Check(!pair[guest].world.Party.Apply(old) && !Seat(guest).Send(old.Ticket,QuayCommand.Loaded),"cancelled snapshot");
                omit=null; return body;
            }
            void Travel(string previous)
            {
                string old=Cancel();
                missing="TownV02/Quay/bell_quay_foreground";
                Ring(); Town("missing-pier"); missing=null;
                HoldLoad(); Replay(previous,"old-room"); Replay(old,"old-transfer");
                Check(Phase==QuayPhase.Loading && !Hub.Party.Snapshot(Side(guest)).Loaded,"stale load advanced");
                Cut("precommit",QuayPhase.Lobby); Town("precommit-aborted");
                HoldLoad(); long then=H.Tick;
                Wait(()=>Phase==QuayPhase.Lobby,"load deadline",1850);
                Check(H.Tick-then>=1750 && H.Tick-then<=1801,"deadline"); Town("load-expired");
                // Keep the guest in its previous frame after its app has sent Loaded.
                // The host alone consumes the next tick and commits its own map.
                HoldLoad(); omit=QuayCommand.Arrived; string loaded=dropped; dropped=null;
                Check(G.Request(loaded),"deliver delayed preload");
                for(int n=0;n<24 && !pair[host].world.AtQuay;n++)
                {
                    pair[host].PumpExpedition(1f/120); pair[host].Frame();
                    if(n%8==0) System.Threading.Thread.Sleep(1);
                }
                Check(Phase==QuayPhase.Committed && pair[host].world.AtQuay && !pair[guest].world.AtQuay,"split window");
                int rejects=Hub.Rejected;
                foreach(var action in new[]{QuayCommand.NearGate,QuayCommand.Open,QuayCommand.Cancel})
                    Check(Seat(host).Send(action),"early command sent");
                Check(Hub.Rejected==rejects+3 && Hub.Starts==0,"early gate"); Trace("split-no-open");
                Wait(()=>dropped!=null && View(guest).Phase==QuayPhase.Committed,"lost arrival");
                var arrival=dropped; var instance=pair[guest].world.Quay;
                Cut("pier",QuayPhase.Quay); Replay(arrival,"old-arrival");
                Check(instance==pair[guest].world.Quay && Hub.Starts==0,"duplicate landing");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var q=p.world.Quay;
                    Check(q.X==296+48*Side(i) && q.Y==224 && q.Heading=="north" && p.world.Near==null,"pier");
                    for(int gate=0;gate<4;gate++)
                    {
                        q.PointTo(gate);
                        foreach(var point in q.Route().ToArray()) q.Move(point%640-q.X,point/640-q.Y);
                        p.Key(InputKey.Z);
                        Check(p.world.Prompt<0 && p.game.Message.Contains("单人回响") && !p.game.InRoom,"echo isolation");
                    }
                }
                Trace("side-gates");
            }
            void Reserve()
            {
                pair[guest].Enter(QuayMap.Summit);
                Wait(()=>View(guest).Confirmed && View(host).PartnerConfirmed,"guest hold");
                Check(Locks(guest)==1 && Locks(host)==0,"single build hold");
            }
            void Gates()
            {
                var g=pair[guest]; var h=pair[host];
                Reserve(); Trace("guest-open"); string old=opening;
                h.world.Party.Choose(QuayCommand.Cancel);
                Wait(()=>Locks(guest)==0 && !View(guest).Confirmed,"cancel hold");
                Replay(old,"old-open");
                Reserve(); g.world.Quay.Move(0,48); g.Key();
                Wait(()=>Locks(guest)==0 && !View(host).PartnerConfirmed && !View(guest).Confirmed,"left circle");
                Trace("left-circle");
                Reserve(); Cut("holding",QuayPhase.Quay);
                Check(Locks(guest)==0 && Hub.Starts==0 && !View(guest).Confirmed,"hold after disconnect");
                // Both parties confirm on the same frame, with no network pump in between.
                h.Enter(QuayMap.Summit); g.Enter(QuayMap.Summit);
                Trace("simultaneous");
                Wait(()=>Phase==QuayPhase.Battle,"race");
                Check(Hub.Starts==1 && Locks(host)==1 && Locks(guest)==1 && G.RunId!=H.RunId,"first frame boundary");
                Cut("first-frame",QuayPhase.Battle);
                Check(Locks(guest)==1 && Locks(host)==1 && View(guest).RunId==H.RunId,"battle adoption");
                Replay(opening,"duplicate-open");
                Stable(QuayPhase.Results);
                Check(Hub.Starts==1 && initial.SequenceEqual(pair.Select(Disk)) && pair.All(p=>p.expedition.Seat.View.Receipt==null),"loss");
                Trace("lost");
                string failed=H.RunId;
                KeyBoth(h.keys.Profile.GetKey(InputActionId.Retry)); Stable(QuayPhase.Battle);
                Check(Hub.Starts==2 && G.RunId==H.RunId && H.RunId!=failed,"new retry"); Trace("retry");
                Win();
            }
            ExpeditionClaim Claim(int i) => Seat(i).View.Claim(Seat(i).Link,pair[i].game.Service,pair[i].expeditionOwner,Seat(i).Authority);
            void Return()
            {
                var ledger=new ExpeditionLedger(book);
                var tickets=pair.Select(p=>p.expedition.Seat.View.Receipt).ToArray();
                for(int i=0;i<2;i++)
                {
                    Check(ledger.Pending(H.RunId,pair[i].expeditionOwner)==tickets[i] &&
                        !ledger.Confirms(pair[1-i].expeditionOwner,tickets[i]),"recipient");
                    Check(Claim(i)==(host==0?ExpeditionClaim.FirstWin:ExpeditionClaim.AlreadyCompleted),"award");
                }
                var written=pair.Select(Disk).ToArray();
                Cut("before-ack",QuayPhase.Settlement);
                for(int i=0;i<2;i++) Check(Seat(i).View.Receipt==tickets[i] && Claim(i)==ExpeditionClaim.AlreadyCompleted,"replayed award");
                if(host==0)
                {
                    // A single writer lock blocks backup rotation on this character only.
                    for(int i=0;i<2;i++)
                    {
                        var p=pair[i]; var old=File.ReadAllBytes(p.path+".bak");
                        using(p.Lock()) Check(!p.ConfirmExpedition(),"locked backup accepted");
                        Tick();
                        Check(!old.SequenceEqual(File.ReadAllBytes(p.path)) && old.SequenceEqual(File.ReadAllBytes(p.path+".bak")) &&
                            written[i]==Disk(p) && ledger.Pending(H.RunId,p.expeditionOwner)==tickets[i] &&
                            Directory.GetFiles(book,"*.ack").Length==0,"locked receipt lost");
                        File.WriteAllBytes($"saves/{id}-blocked-{i}.json",old);
                    }
                    Console.WriteLine($"PASS {id} both writer locks blocked ACK; saved original receipt");
                }
                missing="TownV02/town_lamps_all_on";
                KeyBoth(InputKey.Z);
                if(host==1) { Stable(QuayPhase.Results); KeyBoth(InputKey.Enter); }
                Wait(()=>Phase==QuayPhase.Loading,"first return request"); Stable(QuayPhase.Results);
                for(int i=0;i<2;i++) Check(pair[i].world.Quay.Y==140 && pair[i].world.Quay.X==296+48*Side(i) &&
                    Count(pair[i])==1 && !ledger.Undelivered(pair[i].expeditionOwner).Any(),"north after missing town");
                Trace("missing-town"); missing=null;
                Replay(confirmation,"duplicate-claim");
                omit=QuayCommand.Arrived; dropped=null; KeyBoth(InputKey.Enter);
                Wait(()=>dropped!=null && View(guest).Phase==QuayPhase.Committed,"town arrival lost");
                string ack=dropped;
                Cut("town",QuayPhase.Lobby); Replay(ack,"old-town-arrival");
                foreach(var p in pair)
                {
                    Check(!p.world.AtQuay && p.world.Nav.X==(host==0?720:782) && p.world.Nav.Y==(host==0?728:602) &&
                        p.visitPage==(host==0?VisitPage.SouthGate:VisitPage.Closed),"town position");
                    p.CloseVisit();
                }
                Check(written.SequenceEqual(pair.Select(Disk)) && (host==0 || written.SequenceEqual(initial)) &&
                    Directory.GetFiles(book,"*.win").Length==1 && Directory.GetFiles(book,"*.ack").Length==2,"ledger or write");
                Trace("home");
                Ring(); Stable(QuayPhase.Quay); Reserve();
            }
            void Exit()
            {
                Trace("host-exit");
                var hub=Hub; var room=H.RoomId; var port=H.Port; var hs=H.HostSeat;
                Check(hub.Starts==(early?0:2) && hub.Resumes==(early?0:6) && replays==(early?0:7),"totals "+replays);
                var save=pair.Select(Disk).ToArray();
                pair[host].ReturnExpedition(ExpeditionDestination.Town);
                Wait(()=>pair[guest].world.Party==null,"disband",2200);
                Check(pair[host].atlas==AtlasPage.Closed && pair[guest].atlas==AtlasPage.Lobby,"exit destinations");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var loaded=new Campaign(Common,p.path);
                    Check(!p.world.AtQuay && p.world.Party==null && Locks(i)==0 && Disk(p)==save[i] &&
                        ProfileCodec.Encode(loaded.P)==ProfileCodec.Encode(p.P) && Count(p)==(early?host:1),"exit reload");
                    File.Copy(p.path,$"saves/{id}-exit-{i}.json");
                    p.CloseLobby(); p.canvas.Dispose();
                }
                rooms.WriteLine(string.Join(",",id,team,host,hs,room,port,hub.Starts,restores,drops,replays,
                    pair[0].world.Nav.X,pair[0].world.Nav.Y,pair[1].world.Nav.X,pair[1].world.Nav.Y,"PASS"));
                Console.WriteLine($"PASS {id} room={room} starts={hub.Starts} resumes={restores} replay={replays}");
            }
            internal static void Run()
            {
                CultureInfo.DefaultThreadCurrentCulture=CultureInfo.InvariantCulture;
                Time.unscaledDeltaTime=1f/120;
                Directory.CreateDirectory("saves");
                using var e=events=new StreamWriter("trace.csv"){AutoFlush=true};
                using var c=commands=new StreamWriter("commands.csv"){AutoFlush=true};
                using var m=rooms=new StreamWriter("matrix.csv"){AutoFlush=true};
                e.WriteLine("case,event,client,seat,player,character,job,preset,room,transfer,epoch,revision,landing,phase,map,target,x,y,face,arrived,partner,confirmed,vote,run,tick,netRev,hSeq,gSeq,joined,blocked,netRun,locks,claims,disk,receipt,authority,mapA,transferA,epochA,arrivedA,partnerA,runA,starts,resumes,drops,replays");
                c.WriteLine("case,tick,seat,phase,transferA,epochA,room,transfer,epoch,action,dropped,repeated,accepted,starts,run,body");
                m.WriteLine("case,team,host,hostSeat,room,port,starts,resumes,drops,replays,x0,y0,x1,y1,result");
                Solo("swordsman"); Solo("summoner");
                foreach(var team in new[]{"SS","SM","MM"})
                {
                    string[] ids=null;
                    foreach(int host in new[]{0,1})
                    {
                        var a=new Loopback(team,host){early=true}; var now=a.Connect(); a.Observe();
                        Check(ids==null || ids.SequenceEqual(now),"host swap"); ids=now;
                        string previous=a.Cancel(); a.Exit();
                        var b=new Loopback(team,host);
                        Check(ids.SequenceEqual(b.Connect()),"same pair"); b.Observe();
                        for(int i=0;i<2;i++) File.Copy(b.pair[i].path,$"saves/{b.id}-before-{i}.json");
                        b.Travel(previous); b.Gates(); b.Return(); b.Exit();
                    }
                }
                Console.WriteLine($"PASS J45/Fix {checks} checks; 12 rooms; E2 TCP 127.0.0.1; v6");
            }
        }
    }
}
