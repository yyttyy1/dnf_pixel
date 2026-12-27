using System;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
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
            static StreamWriter events,practice,tape;
            static string mode;
            string folder=>team+"-"+mode+"-";
            string id=>folder+stage;
            string stage="initial";
            string book=>Path.Combine(Archive,folder+host,"Expedition");
            ExpeditionLedger Ledger=>new ExpeditionLedger(book);
            ExpeditionLink H=>Seat(host).Link;
            ExpeditionLink G=>Seat(guest).Link;
            int Side(int i)=>Seat(i).Link.LocalSeat;
            ExpeditionOwner Owner(int i)=>pair[i].expeditionOwner;
            static string Disk(M4Game p)=>File.ReadAllText(p.path);
            static string Hash(string s)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s)));
            static void Prepare(GameProfile p,string name)
            {
                bool veteran=name.EndsWith("0");
                p.gold=veteran?3971:53;
                p.echo.Wins=p.echo.Rewarded=veteran?7:0;
                p.materials.Add(new MaterialStack { itemId="bell_cord", quantity=veteran?3:1 });
                // A pre-existing solo ending has no expedition claim key.
                if(mode=="mixed" && veteran) p.world.worldFlags.Add(TrialGate.CompletionFlag);
                ProfileCodec.Validate(p);
            }
            string[] results=new string[2];
            void Trace(string label) { if(label=="lobby" || label=="battle") Save(label); }
            void Save(string label,bool connected=true)
            {
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var profile=new ProfileStorage(p.path).Load();
                    Check(profile.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(profile.Profile)==ProfileCodec.Encode(p.P),label+" disk");
                    File.Copy(p.path,$"saves/{id}-{label}-{i}.json");
                    var v=connected?Seat(i).View:null; var l=connected?Seat(i).Link:null;
                    var f=v?.Battle; var s=f?.Seats[l.LocalSeat]; var o=connected?Owner(i):null;
                    string ticket=v?.Receipt??v?.Undelivered;
                    events.WriteLine(string.Join(",",id,label,i,host,l?.LocalSeat,o?.PlayerId,o?.CharacterId,p.P.classId,p.P.activePresetId,
                        p.P.gold,p.P.echo.Pieces,p.game.Service.MaterialCount("bell_cord"),p.game.Ended?1:0,Count(p),Hash(Disk(p)),
                        Hash(RaidBuildLock.Pack(p.P)),l?.RoomId,l?.RunId,l?.Tick,v?.Quay.Phase,v?.Quay.Ticket.Epoch,
                        f?.Elapsed,f?.Step,s?.Hp,s?.Mp,s?.InterruptCooldown,s?.Bond,s?.FoxLife,s?.OwlLife,s?.StoneLife,s?.Swaps,s?.CoreDamage,
                        f==null?null:Hash(FrameText(f)),p.game.Service.ActiveAdventures,ticket==null?null:Hash(ticket),
                        connected?Ledger.Undelivered(o).Count():null,results[i],p.world.Nav.X,p.world.Nav.Y));
                }
                Array.Clear(results);
            }
            ExpeditionClaim Claim(int i)=>Seat(i).View.Claim(Seat(i).Link,pair[i].game.Service,Owner(i),Seat(i).Authority);
            void VerifyPair()
            {
                var roster=pair.Select(p=>p.expeditionOwner).OrderByDescending(o=>o.PlayerId,StringComparer.Ordinal).ToArray();
                Check(!ExpeditionSettlement.CommitPair(Ledger,"practice-"+H.RunId,true,true,roster,out _) &&
                    !ExpeditionSettlement.CommitPair(Ledger,"failed-"+H.RunId,false,false,roster,out _),"non-win issued");
                Check(ExpeditionSettlement.CommitPair(Ledger,H.RunId,false,true,roster,out var duplicate),"resend");
                for(int i=0;i<2;i++)
                {
                    var ticket=Seat(i).View.Receipt; var p=pair[i]; var r=ExpeditionReceipt.Read(ticket);
                    Check(r.RunId==H.RunId && r.Owner.Key==Owner(i).Key && duplicate[1-Side(i)]==ticket &&
                        ticket==Ledger.Pending(H.RunId,Owner(i)),"wrong owner or ticket regenerated");
                    Check(ExpeditionSettlement.Resume(p.game.Service,Owner(i),Seat(1-i).View.Receipt,Ledger.Confirms)==ExpeditionClaim.Rejected &&
                        !Ledger.Acknowledge(Owner(1-i),ticket),"wrong seat accepted");
                    results[i]="Rejected";
                }
                Save("wrong-seat");
            }
            void ClaimAndCheck(int i,ExpeditionClaim expected)
            {
                string old=Disk(pair[i]); var value=Claim(i);
                Check(value==expected && (value==ExpeditionClaim.FirstWin)==(old!=Disk(pair[i])),id+" claim "+i+" "+value);
                results[i]=value.ToString();
            }
            void ChangeBuild()
            {
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; string before=RaidBuildLock.Pack(p.P); string target=i==0?"build_c":"build_a";
                    Check(p.game.Service.SwitchPreset(target).Ok && p.P.activePresetId==target && before!=RaidBuildLock.Pack(p.P),"change build");
                }
                Save("changed",false);
            }
            void Finish(bool mixed)
            {
                var saved=pair.Select(Disk).ToArray(); KeyBoth(InputKey.Z);
                if(!mixed) { Stable(QuayPhase.Results); KeyBoth(InputKey.Enter); }
                Stable(QuayPhase.Lobby);
                Wait(()=>pair.All(p=>p.expedition.Seat.View.Receipt==null),"clear receipts");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; bool first=mixed && i==1;
                    Check(!p.world.AtQuay && p.world.Nav.X==(first?720:782) && p.world.Nav.Y==(first?728:602) &&
                        !Ledger.Undelivered(Owner(i)).Any() && saved[i]==Disk(p),"landing "+i);
                    if(first) { Check(p.visitPage==VisitPage.SouthGate,"personal handoff"); p.CloseVisit(); }
                }
                Save("home"); Exit();
            }
            void Restore(string[] ids,ExpeditionView[] old)
            {
                stage="recover";
                Check(ids.SequenceEqual(Connect()) && old.All(v=>v.Quay.Ticket.RoomId!=H.RoomId),"restore room");
                for(int i=0;i<2;i++) Check(pair[i].HasCarry && Seat(i).View.Undelivered==old[i].Receipt,"lost pending");
                using(pair[host].Lock()) pair[host].RecoverExpedition();
                Check(!pair[host].game.Ended && pair[host].HasCarry,"locked recovery");
                int blocked=Hub.Rejected;
                using(new FileStream(Path.Combine(book,Hash(old[guest].Receipt)+".ack.writer"),FileMode.CreateNew,FileAccess.ReadWrite,
                    FileShare.None,1,FileOptions.DeleteOnClose))
                {
                    pair[guest].RecoverExpedition(); Wait(()=>Hub.Rejected>blocked,"ack lock");
                    Check(pair[guest].HasCarry && Ledger.Pending(old[guest].Quay.RunId,Owner(guest))==old[guest].Receipt,"lost ACK");
                }
                results[host]="SaveLocked"; results[guest]="AckLocked";
                Save("locked");
                pair[guest].RecoverExpedition();
                Wait(()=>!pair[guest].HasCarry,"already written ACK");
                Check(pair[host].HasCarry && !pair[host].game.Ended && pair[guest].game.Ended,"partial ack");
                Save("partial");
                pair[host].RecoverExpedition(); Wait(()=>!pair[host].HasCarry,"unwritten recovery");
                Check(pair.All(p=>p.game.Ended && Count(p)==1),"recovered");
                Save("recovered"); Exit();
            }
            void Swap(string[] ids,ExpeditionView[] old,ExpeditionLedger previous)
            {
                stage="swap"; Check(ids.SequenceEqual(Connect()) && pair.All(p=>!p.HasCarry),"same profiles");
                Fight(); VerifyPair();
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var v=old[i]; var link=Seat(i).Link;
                    Check(v.Quay.RunId!=H.RunId && v.Quay.Ticket.RoomId!=H.RoomId && v.Receipt!=Seat(i).View.Receipt &&
                        v.Claim(link,p.game.Service,Owner(i),Seat(i).Authority)==ExpeditionClaim.Rejected &&
                        !v.Confirm(link,p.game.Service,ExpeditionClaim.AlreadyCompleted) &&
                        !ExpeditionSettlement.TryConfirm(p.game.Service,link.PlayerId,link.RunId,v.Receipt,ExpeditionClaim.AlreadyCompleted,out _),"old view");
                    Check(ExpeditionSettlement.Resume(p.game.Service,Owner(i),v.Receipt,Ledger.Confirms)==ExpeditionClaim.Rejected &&
                        ExpeditionSettlement.Resume(p.game.Service,Owner(i),v.Receipt,previous.Confirms)==ExpeditionClaim.AlreadyCompleted &&
                        previous.Acknowledge(Owner(i),v.Receipt) && !previous.Undelivered(Owner(i)).Any(),"stale ledger");
                    results[i]="Rejected+AlreadyCompleted";
                }
                Save("old-ticket");
                for(int i=0;i<2;i++) ClaimAndCheck(i,ExpeditionClaim.AlreadyCompleted);
                Save("repeat"); Finish(false);
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var loaded=new Campaign(Common,p.path);
                    Check(loaded.Ended && ProfileCodec.Encode(loaded.P)==ProfileCodec.Encode(p.P),"v6 reopen");
                }
                Save("reload",false);
            }
            void Initial()
            {
                Practice(); var ids=Connect(); Fight(); VerifyPair();
                var old=pair.Select(p=>p.expedition.Seat.View).ToArray(); var original=Ledger;
                if(mode=="carry")
                {
                    using(pair[host].Lock()) ClaimAndCheck(host,ExpeditionClaim.Retry);
                    Check(!Seat(host).View.Confirm(H,pair[host].game.Service,ExpeditionClaim.FirstWin),"unwritten ACK");
                    ClaimAndCheck(guest,ExpeditionClaim.FirstWin); Save("split");
                    Cut("pending"); ClaimAndCheck(guest,ExpeditionClaim.AlreadyCompleted); Save("replay");
                    Exit(); ChangeBuild();
                    new Loopback(team,host).Restore(ids,old);
                }
                else
                {
                    Cut("unwritten");
                    ClaimAndCheck(0,ExpeditionClaim.AlreadyCompleted); ClaimAndCheck(1,ExpeditionClaim.FirstWin); Save("split");
                    Cut("pending");
                    for(int i=0;i<2;i++) ClaimAndCheck(i,ExpeditionClaim.AlreadyCompleted);
                    Save("replay"); Finish(true); ChangeBuild();
                }
                new Loopback(team,guest).Swap(ids,old,original);
                Console.WriteLine("PASS "+folder+"host="+host+"->"+guest);
            }
            internal static void Matrix()
            {
                CultureInfo.DefaultThreadCurrentCulture=CultureInfo.InvariantCulture;
                Time.unscaledDeltaTime=1f/120; Directory.CreateDirectory("saves");
                using var steps=tape=new StreamWriter(new GZipStream(File.Create("frames.csv.gz"),CompressionLevel.SmallestSize));
                using var log=events=new StreamWriter("faults.csv"){AutoFlush=true};
                using var bells=practice=new StreamWriter("practice.csv"){AutoFlush=true};
                tape.WriteLine("case,run,elapsed,step,away,seat0,seat1,actual,control");
                events.WriteLine("case,event,client,host,seat,player,character,job,preset,gold,echo,cord,ended,claims,disk,build,room,run,tick,phase,epoch,elapsed,step,hp,mp,cooldown,bond,fox,owl,stone,swaps,damage,frame,locks,ticket,pending,result,x,y");
                practice.WriteLine("case,ticks,pairs,hostDamage,guestDamage,hostCore,guestCore");
                foreach(string t in new[]{"SS","SM","MM"}) foreach(string lane in new[]{"carry","mixed"})
                {
                    mode=lane;
                    new Loopback(t,lane=="mixed"?0:t=="SM"?1:0).Initial();
                }
                Console.WriteLine("PASS 6 pairs / 12 victories / 33 reconnects / 6 practice clears");
            }
        }
    }
}
