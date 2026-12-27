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
    internal static class J30Probe { public static void Main() => M4Game.Loopback.Run(); }
    public sealed partial class M4Game
    {
        Font font;
        internal sealed class Loopback
        {
            static readonly string Archive=Path.GetFullPath("synthetic-"+Guid.NewGuid().ToString("N"));
            static readonly byte[] Raw=File.ReadAllBytes(Root+"Data/Campaign.json");
            static readonly CombatConfig Common=JsonSerializer.Deserialize<CombatConfig>(Raw,json);
            static int checks;
            static void Check(bool ok,string what) { if(!ok) throw new Exception(what); checks++; }
            static M4Game Open(string name,string job,string preset)
            {
                var dir=Path.Combine(Archive,name);
                var roster=new CharacterRoster(dir);
                var profile=RaidProfiles.Create(new ProgressionCatalog(Common),job,preset);
                if(job=="summoner" && roster.Selected=="default")
                    roster.Create("同名",job,file=>new ProfileStorage(file).Save(profile));
                if(job=="swordsman" && !File.Exists(roster.SavePath(roster.Selected)))
                {
                    new ProfileStorage(roster.SavePath(roster.Selected)).Save(profile);
                    roster.Rename(roster.Selected,"同名");
                }
                var p=new M4Game { config=Common,path=roster.SavePath(roster.Selected) };
                p.Host();
                p.ConfigureExpedition(dir,Raw,"127.0.0.1");
                Check(p.game.P.classId==job && p.world.PartyEligible && p.P.level==50,"roster did not load");
                p.Frame(InputKey.F3); p.Frame();
                Check(p.atlas==AtlasPage.Lobby,"F3");
                p.lobbySession=new LobbySession(p.LobbyFight,msg=>p.lobbyDuel?.Receive(msg));
                p.lobbyNick=roster.Get(roster.Selected).Name;
                p.lobbyAddress="127.0.0.1";
                p.lobbyPort="0";
                return p;
            }
            static void Solo(string job)
            {
                string name="solo-"+job;
                var p=Open(name,job,"C");
                p.SetAtlas(AtlasPage.Closed); p.Frame();
                p.Crossing(); p.Enter(QuayMap.Summit);
                Check(p.game.InTrial && p.game.Service.ActiveAdventures==1,"solo admission "+job+" "+p.game.Message);
                for(int i=0;p.game.Running && i<6000;i++) p.game.Tick(default);
                Check(p.game.Defeated && !p.game.Ended,"solo failed"); p.game.Retry();
                int seen=0;
                for(int i=0;p.game.Running && i<8000;i++)
                {
                    var f=p.game.Trial.Sample; seen |= 1<<f.Step;
                    p.game.Tick(RaidPilot.Next(f,0).Combat);
                }
                Check(seen==63 && p.game.Cleared && p.game.Trial.PendingEndingId!=null,"solo end "+job+" "+seen);
                using(p.Lock()) p.game.Confirm();
                Check(!p.game.Ended && p.game.Pending,"ending blocked"); p.game.Confirm();
                Check(p.game.Ended && !p.world.AtQuay && p.game.Service.ActiveAdventures==0,"solo saved");
                p.Host(); Check(p.game.Ended && p.game.Trial.State==TrialState.Town,"solo reload");
                Console.WriteLine($"PASS solo {job} C seed={p.P.seed} failed→retry→63→write lock→ending→reload");
                p.canvas.Dispose();
            }
            readonly M4Game[] pair;
            readonly int host,guest;
            readonly string team;
            ExpeditionSeat Seat(int i) => pair[i].expedition.Seat;
            ExpeditionSession Hub => Seat(host)?.Authority;
            QuaySnapshot View(int i) => pair[i].world.Party.View;
            QuayPhase? Phase => Hub?.Party.Phase;
            static int Count(M4Game p) => p.P.world.claimedWorldRewards.Count(s=>s.StartsWith("expedition.v1."));
            Loopback(string team,int host)
            {
                this.team=team; this.host=host; guest=1-host;
                pair=Enumerable.Range(0,2).Select(i=>Open(team+i,team[i]=='M'?"summoner":"swordsman",i==0?"A":"B")).ToArray();
            }
            void Tick()
            {
                foreach(var p in pair)
                {
                    p.PumpExpedition(1f/120);
                    p.Frame();
                }
            }
            void Wait(Func<bool> done,string label,int count=1400)
            {
                for(int i=0;!done() && i<count;i++) { Tick(); if(i%32==0) Thread.Sleep(1); }
                Check(done(),label+" "+Phase+" "+string.Join(" / ",pair.Select(p=>p.expedition.Status+":"+p.game.Message)));
            }
            void Stable(QuayPhase phase) => Wait(()=>Phase==phase && pair.All(p=>p.world.Party!=null && p.expedition.Seat.Link.Joined &&
                !p.expedition.Seat.Link.WaitingRelease && p.world.Party.View.Phase==phase && p.world.Party.View.Arrived),phase.ToString());
            void Trace(string label)
            {
                foreach(var p in pair)
                {
                    var l=p.expedition.Seat.Link; var w=p.world;
                    File.AppendAllText("trace.csv",$"{team},{label},{l.RoomId},{l.HostSeat},{l.LocalSeat},{l.PlayerId},{p.P.classId},{p.P.activePresetId},{l.Tick},{l.HostSequence},{l.GuestSequence},{w.Party.View.Phase},{w.MapId},{w.Quay?.X??w.Nav.X},{w.Quay?.Y??w.Nav.Y},{l.RunId},{p.game.Service.ActiveAdventures},{Count(p)}\n");
                }
            }
            void Practice()
            {
                var listener=new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback,0); listener.Start();
                string port=((System.Net.IPEndPoint)listener.LocalEndpoint).Port.ToString(); listener.Stop();
                var before=pair.Select(p=>File.ReadAllBytes(p.path)).ToArray();
                foreach(int i in new[]{host,guest}) { pair[i].lobbyPort=port; pair[i].LobbyConnect(i==host); }
                Wait(()=>pair.All(p=>p.lobbySession.Joined),"practice");
                foreach(var p in pair) { Check(!p.HasExpedition && !p.BeginExpedition(true),"practice isolation"); p.lobbySession.Toggle(); }
                Wait(()=>pair[host].lobbySession.CanStart,"ready practice"); pair[host].lobbySession.Start();
                Wait(()=>pair.All(p=>p.lobbyDuel!=null),"start practice");
                pair[guest].lobbySession.Return(); Wait(()=>pair.All(p=>p.lobbyDuel==null),"return practice");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; p.LeaveLobbyRoom(); p.Frame();
                    Check(!File.Exists(Path.Combine(Archive,team+i,"expedition.id")) && before[i].SequenceEqual(File.ReadAllBytes(p.path)),"practice wrote");
                    p.lobbyPort="0";
                }
                Console.WriteLine("PASS J22 lobby → both ready → practice → return; no ID or save change");
            }
            string[] Connect()
            {
                foreach(int i in new[]{host,guest})
                {
                    var p=pair[i];
                    if(i==guest) p.lobbyPort=((ExpeditionHall)pair[host].expedition).Port.ToString();
                    p.Frame(InputKey.Enter,i==guest?InputKey.LeftShift:InputKey.None);
                    Check(p.openingExpedition,"lobby connect "+p.expedition.Status);
                }
                Stable(QuayPhase.Lobby);
                var ids=pair.Select(p=>p.expeditionOwner.PlayerId).ToArray();
                Check(ids[0]!=ids[1] && pair.All(p=>p.atlas==AtlasPage.Closed && !p.PracticeActive),"distinct IDs");
                for(int i=0;i<2;i++) Check(View(i).Ticket.Seat==(string.CompareOrdinal(ids[i],ids[1-i])<0 ? 0:1),"stable role");
                Trace("lobby"); return ids;
            }
            void KeyBoth(InputKey k)
            {
                foreach(var p in pair)
                {
                    p.Frame(); UnityKeyboardAdapter.Down=k;
                    Check(p.ExpeditionKeys(),"expedition key "+k); UnityKeyboardAdapter.Down=InputKey.None;
                }
            }
            void Travel()
            {
                foreach(var p in pair) p.Street();
                KeyBoth(InputKey.Enter); Wait(()=>pair.All(p=>p.world.Party.View.Ready && p.world.Party.View.PartnerReady),"ready");
                foreach(var p in pair) { p.Key(); p.Key(InputKey.Z); p.Key(InputKey.Z); }
                Stable(QuayPhase.Quay); Trace("pier");
                foreach(var p in pair)
                {
                    Check(p.world.Quay.X==296+48*p.expedition.Seat.Link.LocalSeat && p.world.Quay.Y==224,"pier position");
                    p.Enter(QuayMap.Summit);
                }
                Stable(QuayPhase.Battle); Trace("battle");
                Check(Hub.Starts==1 && pair.All(p=>p.game.Service.ActiveAdventures==1),"battle lock");
                var g=pair[guest];
                UnityKeyboardAdapter.Down=g.keys.Profile.GetKey(InputActionId.Mute); g.PumpExpedition(1f/120);
                Check(g.mutes==1,"mapped mute");
                UnityKeyboardAdapter.Down=g.keys.Profile.GetKey(InputActionId.Pause); g.PumpExpedition(1f/120);
                UnityKeyboardAdapter.Down=InputKey.None;
                var start=Hub.Frame.Elapsed; for(int i=0;i<12;i++) Tick();
                Check(g.controls.Paused && Hub.Frame.Elapsed>=start+12,"no team pause"); g.controls.SetPaused(false);
                Seat(guest).Link.Interrupt();
                Wait(()=>Hub.Resumes==1 && Seat(guest).Link.Joined && View(guest).Arrived,"resume"); Stable(QuayPhase.Battle); Trace("resumed");
            }
            void Win()
            {
                int mask=0; var previous=new int[2];
                for(int n=0;n<7000 && Phase==QuayPhase.Battle;n++)
                {
                    mask |= 1<<Hub.Frame.Step;
                    foreach(int i in new[]{guest,host})
                    {
                        var v=Seat(i).View;
                        int bits=ExpeditionIntent.Encode(RaidPilot.Next(v.Battle,Seat(i).Link.LocalSeat),v.Slots);
                        Seat(i).Link.Advance(1d/120,bits & ~(previous[i] & ExpeditionIntent.Taps)); previous[i]=bits;
                    }
                }
                Check(mask==63 && Hub.Frame.State==TrialState.Cleared,"raid "+mask+" "+Hub.Frame.Failure);
                Stable(QuayPhase.Settlement); Trace("won");
                Check(pair.All(p=>p.game.Service.ActiveAdventures==0 && p.expedition.Seat.View.Receipt!=null),"durable receipts");
            }
            void Exit()
            {
                pair[guest].ReturnExpedition(ExpeditionDestination.Town);
                pair[host].ReturnExpedition(ExpeditionDestination.Lobby);
                Check(pair[guest].atlas==AtlasPage.Closed && pair[host].atlas==AtlasPage.Lobby &&
                    pair.All(p=>!p.world.AtQuay && p.world.Party==null && p.game.Service.ActiveAdventures==0),"navigation");
                foreach(var p in pair) { p.CloseLobby(); p.canvas.Dispose(); }
            }
            void VerifySaved()
            {
                foreach(var p in pair)
                {
                    var loaded=new Campaign(Common,p.path);
                    Check(loaded.Ended && Count(p)==1 && ProfileCodec.Encode(loaded.P)==ProfileCodec.Encode(p.P),"reload saved");
                }
                Trace("saved");
            }
            void Finish(bool first)
            {
                KeyBoth(InputKey.Z);
                if(!first) { Stable(QuayPhase.Results); KeyBoth(InputKey.Enter); }
                Stable(QuayPhase.Lobby);
                foreach(var p in pair)
                {
                    Check(!p.world.AtQuay && p.world.Nav.X==(first?720:782) && p.world.Nav.Y==(first?728:602),"landing");
                    if(first) { Check(p.visitPage==VisitPage.SouthGate,"handoff"); p.CloseVisit(); }
                }
                VerifySaved(); Exit();
            }
            void Recover(string[] ids)
            {
                var original=pair.Select(p=>p.expedition.Seat.View.Receipt).ToArray();
                var room=Seat(host).Link.RoomId;
                var s=Seat(host); var result=s.View.Claim(s.Link,pair[host].game.Service,pair[host].expeditionOwner,s.Authority);
                Check(result==ExpeditionClaim.FirstWin && !pair[guest].game.Ended,"host wrote without ack");
                var saved=File.ReadAllBytes(pair[host].path);
                Exit();
                var next=new Loopback(team,host);
                Check(ids.SequenceEqual(next.Connect()) && room!=next.Seat(host).Link.RoomId,"new room same roster");
                Check(next.pair.All(p=>p.HasCarry) && original.SequenceEqual(next.pair.Select(p=>p.expedition.Seat.View.Undelivered)),"old receipt");
                using(next.pair[guest].Lock()) next.pair[guest].RecoverExpedition();
                Check(next.pair[guest].HasCarry && !next.pair[guest].game.Ended,"locked receipt");
                next.KeyBoth(InputKey.Z); next.Wait(()=>next.pair.All(p=>!p.HasCarry),"ack recovery");
                Check(saved.SequenceEqual(File.ReadAllBytes(next.pair[host].path)),"no duplicate write");
                next.VerifySaved(); next.Exit();
                Console.WriteLine("PASS original tickets after room shutdown, lost ACK, guest lock and retry, re-read");
            }
            internal static void Run()
            {
                Time.unscaledDeltaTime=1f/120;
                File.WriteAllText("trace.csv","team,event,room,hostSeat,seat,id,job,preset,tick,hostSeq,guestSeq,phase,map,x,y,run,locks,claims\n");
                Solo("swordsman"); Solo("summoner");
                foreach(var team in new[]{"SS","SM","MM"})
                {
                    var one=new Loopback(team,0);
                    if(team=="SS") one.Practice();
                    string[] ids=one.Connect(); one.Travel(); one.Win();
                    if(team=="MM") one.Recover(ids); else one.Finish(true);
                    var two=new Loopback(team,1);
                    Check(ids.SequenceEqual(two.Connect()),"host swap");
                    two.Travel(); two.Win(); two.Finish(false);
                    Console.WriteLine("PASS "+team+" same 2 roster slots, host swap, 2 wins, 2 resumes, 2 first rewards");
                }
                Console.WriteLine($"PASS {checks} checks; 127.0.0.1 TCP; E2; v6; {Archive}");
            }
        }
    }
}
