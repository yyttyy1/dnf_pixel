using System;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            static string mode;
            static StreamWriter rows,trace,tape;
            string folder => team+"-"+mode+"-";
            string id => folder+host;
            string book => Path.Combine(Archive,folder+host,"Expedition");
            ExpeditionLedger Ledger => new ExpeditionLedger(book);
            ExpeditionLink H => Seat(host).Link;
            ExpeditionLink G => Seat(guest).Link;
            int Cord(int i) => pair[i].game.Service.MaterialCount("bell_cord");
            int Side(int i) => Seat(i).Link.LocalSeat;
            static string Hash(string s) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s)));
            static string Disk(M4Game p) => File.ReadAllText(p.path);
            static string Key(M4Game p) => p.P.world.claimedWorldRewards.SingleOrDefault(k=>k.StartsWith("expedition.v1."));
            Delay relay;
            int server,port,starts,wins,resumes,round;
            readonly int[] last=new int[2], sent=new int[2], seen=new int[2];
            readonly string[] paid=new string[2];
            int Route(int value)
            {
                server=value;
                if(mode=="rtt120" || mode=="jitter") relay=new Delay(value,mode=="jitter");
                return port=relay?.Port??value;
            }
            void Tick()
            {
                relay?.Begin();
                foreach(int i in new[]{guest,host})
                {
                    pair[i].PumpExpedition(1f/120);
                    pair[i].Frame();
                }
                relay?.End();
            }
            // Freeze authority at a published revision. Drain just the guest; the next input
            // sample belongs to the next tick, not the frame being compared.
            void Barrier()
            {
                Check(H.Publish(),"publish");
                for(int i=0;i<140 && G.Revision!=H.Revision;i++)
                {
                    relay?.Begin(); G.Advance(0); relay?.End();
                    if(i%32==31) Thread.Sleep(1);
                }
                Check(H.Revision==G.Revision && H.Tick==G.Tick && H.HostSequence==G.HostSequence &&
                    H.GuestSequence==G.GuestSequence && H.Snapshot==G.Snapshot && H.RunId==G.RunId &&
                    H.RoomId==G.RoomId && H.GuestSequence>0 && H.HostSequence>0,"snapshot fence");
            }
            void Trace(string action)
            {
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var v=Seat(i).View; var l=Seat(i).Link;
                    var q=v.Quay; var f=v.Battle; var s=f?.Seats[l.LocalSeat];
                    trace.WriteLine(string.Join(",",id,round,action,i,l.LocalSeat,l.HostSeat,l.PlayerId,p.expeditionOwner.CharacterId,
                        p.P.classId,p.P.activePresetId,l.RoomId,l.RunId,q.Phase,p.world.MapId,q.Ticket.Epoch,q.Ticket.Transfer,
                        l.Tick,l.Revision,l.HostSequence,l.GuestSequence,l.RttMs,f?.State,f?.Step,f?.Elapsed,f?.Failure,s?.Hp,s?.Mp,
                        s?.Swaps,s?.CoreDamage,p.game.Service.ActiveAdventures,Cord(i),p.P.world.landmarkChoice,v.Deliveries,
                        p.P.gold,p.P.experience,p.P.echo.Pieces,p.P.inventory.Count,Count(p),Key(p),v.Receipt,paid[i],Hash(Disk(p)),
                        f==null?"":Hash(ExpeditionJson<RaidFrame>.Write(f))));
                }
            }
            void Save(string phase)
            {
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var loaded=new ProfileStorage(p.path).Load();
                    Check(loaded.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(loaded.Profile)==ProfileCodec.Encode(p.P),"disk differs");
                    File.Copy(p.path,$"saves/{id}-{round}-{phase}-{i}.json");
                }
                Trace(phase);
            }
            void Delivery()
            {
                Save("before");
                var other=Disk(pair[guest]); int old=Cord(guest);
                Check(Cord(host)==1 && pair[host].P.world.landmarkChoice=="unselected" && old==(host==0?1:0),"bridge setup");
                // Both seats request on the same frame, then re-submit on the same world.
                for(int j=1;j<=2;j++)
                {
                    Check(Seat(guest).View.RepairBridge(G) && Seat(host).View.RepairBridge(H),"repair send");
                    Wait(()=>Hub.SharedRequests==j*2 && Seat(guest).View.Deliveries==1,"repair ack");
                    Check(Hub.Local.Deliveries==1 && Cord(host)==0 && Cord(guest)==old && other==Disk(pair[guest]) &&
                        pair[host].P.world.landmarkChoice=="bridge","double payment");
                    Save(j==1?"bridge":"replayed");
                }
            }

            // Observe the inputs that reached the authoritative Step callback in stable seat order.
            // Also keep what each local client sent and the step on which it made its decision.
            void RecordInputs()
            {
                var step=H.Step;
                H.Step=(a,b)=>{
                    if(Phase==QuayPhase.Battle)
                    {
                        var f=Hub.Frame; var g=Seat(guest).View?.Battle;
                        tape.WriteLine(string.Join(",",id,Hub.Starts,H.Tick,f.Elapsed,f.Step,
                            g?.Elapsed,g?.Step,sent[0],sent[1],a,b,H.HostSequence,H.GuestSequence));
                        if(!H.Joined || !Hub.Party.Snapshot(H.PeerSeat).Arrived)
                            Check((H.PeerSeat==0?a:b)==0,"input while disconnected");
                    }
                    step(a,b);
                };
            }
            void Drop(string label)
            {
                var phase=Phase.Value; string run=H.RunId; int before=Hub.Frame.Elapsed;
                long epoch=View(guest).Ticket.Epoch; var receipts=pair.Select(p=>p.expedition.Seat.View.Receipt).ToArray();
                Trace("cut-"+label);
                Array.Clear(sent); Array.Clear(last);
                G.Interrupt();
                Check(G.Reconnecting && G.WaitingRelease && Seat(guest).View==null,"guest not blocked");
                Wait(()=>H.Reconnecting,"host EOF",18);
                Check(!Hub.Party.Snapshot(H.PeerSeat).Connected,"still online");
                ++resumes;
                Wait(()=>Hub.Resumes==resumes && G.Joined && H.Joined && View(guest).Arrived &&
                    View(guest).Ticket.Epoch>epoch,"auto resume");
                Stable(phase);
                Barrier();
                Check(H.RunId==run && Hub.Starts==starts && Hub.Frame.Elapsed>=before &&
                    receipts.SequenceEqual(pair.Select(p=>p.expedition.Seat.View.Receipt)) &&
                    View(guest).Ticket.Epoch==Hub.Party.Ticket(H.PeerSeat).Epoch,"changed run or prize");
                Trace("resume-"+label);
            }
            void Battle(bool win)
            {
                starts++;
                Check(Hub.Starts==starts && pair.All(p=>p.game.Service.ActiveAdventures==1) && G.RunId==H.RunId,"start");
                Array.Clear(seen); Array.Clear(last); Array.Clear(sent);
                var before=pair.Select(Disk).ToArray();
                for(int n=0;Phase==QuayPhase.Battle && n<7000;n++)
                {
                    if(win && mode=="drop" && resumes==0 && Hub.Frame.Step==1) Drop("combat");
                    relay?.Begin();
                    foreach(int i in new[]{guest,host})
                    {
                        var v=Seat(i).View; var f=v.Battle;
                        int bit=1<<f.Step;
                        if((seen[i]&bit)==0)
                        {
                            Check(seen[i]==bit-1,"step order"); seen[i]|=bit;
                            Trace("step-"+i+"-"+f.Step);
                        }
                        int bits=win?ExpeditionIntent.Encode(RaidPilot.Next(f,Side(i)),v.Slots):0;
                        sent[i]=bits & ~(last[i] & ExpeditionIntent.Taps); last[i]=bits;
                        Seat(i).Link.Advance(1d/120,sent[i]);
                    }
                    relay?.End();
                }
                Array.Clear(sent);
                Check(Hub.Frame.State==(win?TrialState.Cleared:TrialState.Failed),$"{id} outcome {Hub.Frame.Elapsed} {Hub.Frame.Failure} masks {seen[0]}/{seen[1]}");
                Stable(win?QuayPhase.Settlement:QuayPhase.Results); Barrier();
                Check(ExpeditionJson<RaidFrame>.Write(Hub.Frame)==ExpeditionJson<RaidFrame>.Write(Seat(guest).View.Battle) &&
                      pair.All(p=>p.game.Service.ActiveAdventures==0) && before.SequenceEqual(pair.Select(Disk)),"terminal mismatch or early write");
                foreach(var p in pair)
                {
                    var v=p.expedition.Seat.View;
                    Check((v.Receipt!=null)==win && v.Receipt==Ledger.Pending(H.RunId,p.expeditionOwner),"premature or missing receipt");
                }
                if(win) Check(seen.All(v=>v==63) && Hub.Frame.Seats.All(s=>s.Swaps==2 && s.CoreDamage>0),"contribution");
                Save(win?"win":"loss");
            }
            ExpeditionClaim Claim(int i) => Seat(i).View.Claim(Seat(i).Link,pair[i].game.Service,pair[i].expeditionOwner,Seat(i).Authority);
            void Settle()
            {
                bool first=host==0 && wins==0;
                if(mode=="drop") Drop("before-save");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var v=Seat(i).View;
                    var receipt=ExpeditionReceipt.Read(v.Receipt);
                    Check(receipt.RunId==H.RunId && receipt.Owner.Key==p.expeditionOwner.Key &&
                        !Ledger.Confirms(pair[1-i].expeditionOwner,v.Receipt),"wrong recipient");
                    var orig=Disk(p);
                    if(first)
                    {
                        using(p.Lock()) Check(Claim(i)==ExpeditionClaim.Retry && orig==Disk(p),"locked write");
                    }
                    var initial=Claim(i); paid[i]=initial.ToString();
                    Check(initial==(first?ExpeditionClaim.FirstWin:ExpeditionClaim.AlreadyCompleted) &&
                        Count(p)==1 && (Key(p)==receipt.ClaimKey)==first && (first || orig==Disk(p)),"claim");
                }
                Save("written");
                if(mode=="drop") Drop("before-ack");
                var saved=pair.Select(Disk).ToArray();
                for(int i=0;i<2;i++) Check(Claim(i)==ExpeditionClaim.AlreadyCompleted,"claim replay");
                // Feed the original two local Interact bindings through the game's confirmation path.
                KeyBoth(InputKey.Z);
                if(!first) { Stable(QuayPhase.Results); KeyBoth(InputKey.Enter); }
                Stable(QuayPhase.Lobby); Barrier();
                Check(saved.SequenceEqual(pair.Select(Disk)),"duplicate write");
                foreach(var p in pair)
                {
                    Check(!p.world.AtQuay && p.world.Nav.X==(first?720:782) && p.world.Nav.Y==(first?728:602) &&
                          p.expedition.Seat.View.Receipt==null && !Ledger.Undelivered(p.expeditionOwner).Any(),"home or ACK");
                    if(first) { Check(p.visitPage==VisitPage.SouthGate,"handoff"); p.CloseVisit(); }
                    var loaded=new Campaign(Common,p.path);
                    Check(loaded.Ended && Count(p)==1 && ProfileCodec.Encode(loaded.P)==ProfileCodec.Encode(p.P),"reopen");
                }
                wins++; Save("home"); Array.Clear(paid);
            }
            string[] Play(string[] same)
            {
                var ids=Connect();
                Check(same==null || ids.SequenceEqual(same),"changed roster");
                RecordInputs(); Delivery(); Travel(); Battle(false);
                string failed=H.RunId;
                KeyBoth(pair[host].keys.Profile.GetKey(InputActionId.Retry)); Stable(QuayPhase.Battle);
                Check(H.RunId!=failed,"retry must allocate another run"); Trace("retry");
                do {
                    round++;
                    if(wins!=0) Travel();
                    Battle(true); Settle();
                } while(mode=="returns" && wins<3);
                Check(Directory.GetFiles(book,"*.win").Length==wins && Directory.GetFiles(book,"*.ack").Length==2*wins,"ledger");
                Check(Hub.Starts==wins+1 && Hub.Resumes==resumes && resumes==(mode=="drop"?3:0),"run totals");
                rows.WriteLine(string.Join(",",id,team,mode,host,H.HostSeat,H.RoomId,server,port,relay==null?0:120,
                    mode=="jitter"?35:0,relay?.Batches??0,relay?.Min??0,relay?.Max??0,relay?.Sum??0,
                    H.RttMs,G.RttMs,starts,1,1,wins,wins,resumes,Hub.SharedRequests,Hub.Local.Deliveries,
                    host==0?2:0,H.HostSequence,H.GuestSequence,G.HostSequence,G.GuestSequence,"PASS"));
                Exit(); relay?.Dispose();
                Console.WriteLine($"PASS {id} starts={starts} wins={wins} resumes={resumes}");
                return ids;
            }
            internal static void Matrix()
            {
                CultureInfo.DefaultThreadCurrentCulture=CultureInfo.InvariantCulture;
                Time.unscaledDeltaTime=1f/120;
                var args=Environment.GetCommandLineArgs().Skip(1).ToArray();
                Directory.CreateDirectory("saves");
                using var summary=rows=new StreamWriter("matrix.csv"){AutoFlush=true};
                using var events=trace=new StreamWriter("events-j31.csv"){AutoFlush=true};
                using var frames=tape=new StreamWriter(new GZipStream(File.Create("input.csv.gz"),CompressionLevel.SmallestSize));
                rows.WriteLine("case,team,mode,host,hostSeat,room,server,port,delayMs,jitterMs,batches,minTicks,maxTicks,sumTicks,hostRtt,guestRtt,starts,losses,retries,wins,returns,resumes,requests,deliveries,firsts,hSeq,gSeq,seenH,seenG,result");
                trace.WriteLine("case,round,event,client,seat,hostSeat,player,character,job,preset,room,run,phase,map,epoch,transfer,tick,revision,hSeq,gSeq,rtt,state,step,elapsed,failure,hp,mp,swaps,damage,locks,cord,bridge,deliveries,gold,xp,echo,items,claims,key,receipt,payout,disk,frame");
                tape.WriteLine("case,start,tick,elapsed,step,guestElapsed,guestStep,send0,send1,appliedSeat0,appliedSeat1,hSeq,gSeq");
                foreach(var team in new[]{"SS","SM","MM"})
                foreach(var condition in new[]{"normal","rtt120","jitter","drop","returns"})
                {
                    if(args.Length>0 && args[0]!=team || args.Length>1 && args[1]!=condition) continue;
                    mode=condition;
                    var ids=new Loopback(team,0).Play(null);
                    new Loopback(team,1).Play(ids);
                }
            }
        }
    }
}
