using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.MirrorHall;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // J30 recorder: textures, rendering and audio are not an engine or player test.
        Font font;
        WardrobeLook WornLook => new WardrobeLook(1,game.Summoner ? 3 : 2);
        WornAppearance Appearance => new AppearanceSession().Preview("me",P,game.Service.Catalog,WornLook);
        internal sealed class MirrorPairPanel : IDisposable
        {
            internal MirrorPairPanel(M4Game p)
            {
                if (!Resources.Load<Texture2D>("P4/mirror/MirrorHall")) throw new InvalidOperationException();
            }
            internal void Listen(MirrorFrame? f,System.Collections.Generic.IReadOnlyList<MirrorEvent> e) { }
            internal void Draw(MirrorFrame? f,int seat,WornAppearance a,WornAppearance b) { }
            public void Dispose() { }
        }

        internal sealed class PairProbe
        {
            static readonly string archive=Path.GetFullPath("synthetic-"+Guid.NewGuid().ToString("N"));
            static readonly byte[] raw=File.ReadAllBytes(Root+"Data/Campaign.json");
            static readonly CombatConfig common=JsonSerializer.Deserialize<CombatConfig>(raw,json);
            readonly M4Game[] p=new M4Game[2];
            readonly string team, name;
            readonly int host;
            M4Game H=>p[host];
            M4Game G=>p[1-host];
            MirrorPair A=>H.PairDesk?.Pair;
            MirrorPair B=>G.PairDesk?.Pair;
            PairProbe(string name,string team,int host)
            {
                this.name=name; this.team=team; this.host=host;
                for (int i=0;i<2;i++)
                {
                    string dir=Path.Combine(archive,name+i);
                    var roster=new CharacterRoster(dir);
                    string job=team[i]=='S'?"swordsman":"summoner";
                    var profile=RaidProfiles.Create(new ProgressionCatalog(common),job,i==0?"A":"B");
                    if (job=="summoner" && roster.Selected=="default")
                        roster.Create("同名",job,file=>new ProfileStorage(file).Save(profile));
                    if (!File.Exists(roster.SavePath(roster.Selected)))
                        new ProfileStorage(roster.SavePath(roster.Selected)).Save(profile);
                    string file=roster.SavePath(roster.Selected);
                    string identity=Path.Combine(Path.GetDirectoryName(file),"expedition.id");
                    if (!File.Exists(identity)) File.WriteAllText(identity,new string((char)('1'+i),32));
                    var m=p[i]=new M4Game { config=common,path=file };
                    m.Host();
                    m.game.Sides=new SideStore(m.game.Service,roster.Selected);
                    m.ConfigureExpedition(dir,raw,"127.0.0.1");
                    if (!m.game.Sides.PairPending)
                    {
                        m.Frame(InputKey.F3); m.Frame();
                        m.lobbySession=new LobbySession(m.LobbyFight,msg=>m.lobbyDuel?.Receive(msg));
                        m.lobbyNick="同名";
                    }
                    m.lobbyAddress="127.0.0.1"; m.lobbyPort="0";
                }
            }
            void Check(bool pass,string message)
            {
                if (!pass) throw new Exception(name+"/"+host+" "+message+" / "+string.Join("; ",p.Select(m=>
                    $"{m.expedition.Status} {m.pairNote} {m.game.Message} {m.PairDesk?.Pair?.View?.Quay.Phase} ({m.world.Prompt}/{m.world.Near}) release={m.release} waiting={m.PairDesk?.Pair?.WaitingRelease}")));
            }
            static void Tick(M4Game m,InputKey key=InputKey.None,int x=0,int y=0)
            {
                UnityKeyboardAdapter.Down=key; UnityKeyboardAdapter.X=x; UnityKeyboardAdapter.Y=y;
                const float seconds=1f/120;
                m.PumpExpedition(seconds);
                if (m.PairFrame(seconds) && m.focused && m.PairDesk?.Pair?.View?.Quay.Phase!=QuayPhase.Battle)
                { m.captions.Clear(); m.DrawPair(); }
                UnityKeyboardAdapter.Down=InputKey.None; UnityKeyboardAdapter.X=UnityKeyboardAdapter.Y=0;
            }
            void Both(InputKey key=InputKey.None) { Tick(G,key); Tick(H,key); }
            void Wait(Func<bool> done,string label,int limit=900)
            {
                for(int n=0;n<limit && !done();n++) { Both(); if(n%16==0) Thread.Sleep(1); }
                Check(done(),label);
            }
            void Connect(bool recovery=false)
            {
                Check(H.BeginPair(true),"host");
                G.lobbyPort=H.PairDesk.Port.ToString();
                Check(G.BeginPair(false),"guest");
                Wait(()=>p.All(m=>m.PairDesk?.Pair?.Joined==true && !m.PairDesk.Pair.WaitingRelease && m.PairDesk.Pair.View!=null && !m.release),"joined");
                Check(A.LocalSeat==host && B.LocalSeat!=host && p.All(m=>m.PairDesk.RecoveryOnly==recovery && m.atlas==AtlasPage.Closed),"seats");
            }
            void Gather()
            {
                Connect();
                foreach(var m in p)
                {
                    Check(m.pairLooks[1].Look.Tone==p[1].WornLook.Tone && m.pairLooks[0].Hand.Class==p[0].P.classId,"roster appearance");
                    m.Street();
                }
                Both(InputKey.Enter);
                Wait(()=>p.All(m=>m.world.Party?.View.PartnerReady==true && m.world.Party.View.InCircle),"ready");
                Both(InputKey.Z); Both(); Both(InputKey.Z);
                Wait(()=>p.All(m=>m.world.AtQuay && m.world.Party?.MayWalk==true && !m.release),"cross");
                foreach(var m in p)
                {
                    var q=m.world.Quay;
                    Check(q.X==296+48*m.PairDesk.Pair.LocalSeat && q.Y==224,"quay landing");
                    q.PointTo(QuayMap.Summit);
                    foreach(int point in q.Route().ToArray()) q.Move(point%640-q.X,point/640-q.Y);
                    Tick(m,InputKey.Z);
                    Check(!m.world.TravelOpen && !m.PairDesk.Pair.Travel(m.world.Party.View.Ticket,QuayCommand.Open),"north gate");
                    q.Move(0,164-q.Y); q.Move(408-q.X,0);
                    Check(q.CanTouchFerry(),"board missing "+q.X+"/"+q.Y);
                }
                Wait(()=>p.All(m=>m.world.Party.View.InCircle),"board");
                Both(InputKey.Z);
                Wait(()=>p.All(m=>m.PairDesk?.Pair?.View?.Quay.Phase==QuayPhase.Battle && !m.PairDesk.Pair.WaitingRelease),"battle");
                Check(p.All(m=>m.game.Service.ActiveAdventures==1 && m.pairPanel!=null),"lock");
            }
            void End()
            {
                foreach (var m in p)
                {
                    m.StopExpedition(); m.CloseLobby(); m.canvas.Dispose();
                    Check(m.world.Party==null && !m.world.MirrorParty && m.pairPanel==null &&
                        m.game.Service.ActiveAdventures==0 && m.P.world.claimedWorldRewards.All(x=>!x.StartsWith("expedition.v1.")),"leak or old reward");
                }
            }
            void Mixed(bool oldHost)
            {
                Check(oldHost ? H.BeginExpedition(true) : H.BeginPair(true),"mixed host");
                G.lobbyPort=((ExpeditionHall)H.expedition).Port.ToString();
                Check(oldHost ? G.BeginPair(false) : G.BeginExpedition(false),"mixed guest");
                Wait(()=>p.All(m=>!m.expedition.Active),"mixed rejection");
                Check(p.All(m=>m.world.Party==null && !m.game.Sides.State.MirrorBadge),"mixed gate");
                End();
                Console.WriteLine("PASS J30 formal/mirror mismatch oldHost="+oldHost);
            }
            void Formal()
            {
                Check(H.BeginExpedition(true),"formal host");
                G.lobbyPort=((ExpeditionHall)H.expedition).Port.ToString();
                Check(G.BeginExpedition(false),"formal guest");
                Wait(()=>p.All(m=>m.expedition?.Seat?.Link?.Joined==true && m.world.Party!=null),"formal admit");
                Check(p.All(m=>m.PairDesk==null && !m.world.MirrorParty && m.world.Party.View.Phase==QuayPhase.Lobby),"formal isolation");
                End();
                Console.WriteLine("PASS old J30 room admits formal seats, no mirror");
            }
            void HostLeaves()
            {
                Gather();
                H.LeavePair(ExpeditionDestination.Lobby);
                Wait(()=>G.PairDesk==null,"host exit");
                Check(p.All(m=>m.atlas==AtlasPage.Lobby && !m.world.AtQuay && !m.game.Sides.State.MirrorBadge),"host exit location");
                End();
                Console.WriteLine("PASS host exits mid-run: both lobby, no ticket, locks released");
            }
            MirrorFrame F=>A.View.Frame.Value;
            void Play()
            {
                for (int n=0;n<1800 && A.View.Quay.Phase==QuayPhase.Battle;n++)
                {
                    int t=F.RoundTick+1;
                    int y=t>=17 && t<=41 || t>=301 && t<=371 ? -1 : t>=100 && t<=116 ? 1 : 0;
                    InputKey k=t==80 || t==86 ? InputKey.Z : t==399 || t==445 ? InputKey.X : InputKey.None;
                    int x=t>=301 && t<=371 ? 1 : 0;
                    Tick(G,k,G==p[0]?x:-x,y); Tick(H,k,H==p[0]?x:-x,y);
                }
                Wait(()=>p.All(m=>m.PairDesk?.Pair?.View?.Quay.Phase==QuayPhase.Settlement && !m.release),"settle");
                Check(F.Won && A.View.Ticket!=null && B.View.Ticket!=null && p.All(m=>m.game.Service.ActiveAdventures==0),"tickets");
            }
            void Resume()
            {
                Gather();
                var old=B.View.Quay.Ticket;
                string run=A.View.Quay.RunId;
                B.Link.Interrupt();
                Wait(()=>A?.Session.Resumes==1 && B?.Joined==true && B.View.Quay.Arrived && !B.WaitingRelease,"resume");
                Check(B.View.Quay.RunId==run && !B.Travel(old,QuayCommand.Arrived) && A.Session.Starts==1,"epoch");
                Wait(()=>p.All(m=>m.PairDesk?.Pair?.View?.Quay.Phase==QuayPhase.Results && !m.release),"defeat",2400);
                Check(!F.Won && !A.View.Outstanding && !B.View.Outstanding,"loss ticket");
                foreach(var m in p) Tick(m,m.keys.Profile.GetKey(InputActionId.Retry));
                Wait(()=>A?.Session.Starts==2 && p.All(m=>m.PairDesk?.Pair?.View?.Quay.Phase==QuayPhase.Battle && !m.PairDesk.Pair.WaitingRelease),"retry");
                Check(A.Link.RunId!=run,"reused run");
                Play();
                Both(InputKey.Z);
                Wait(()=>p.All(m=>m.PairDesk?.Pair?.View?.Quay.Phase==QuayPhase.Results && m.game.Sides.State.MirrorBadge && !m.release),"results");
                Both(InputKey.Enter);
                Wait(()=>p.All(m=>m.world.Party?.View.Phase==QuayPhase.Lobby && !m.world.AtQuay && m.pairPanel==null),"return");
                End();
                Console.WriteLine($"PASS {team} host={host} J30 lobby + J44 map + short drop + old epoch refused + loss + retry + win + return");
            }
            void Recover()
            {
                Gather(); Play();
                string ticket=B.View.Ticket;
                using (G.Lock()) Tick(G,InputKey.Z);
                Check(G.game.Sides.PairPending && File.Exists(G.path+".side.pending"),"durable request");
                G.LeavePair(ExpeditionDestination.Town);
                Check(G.PairDesk!=null,"pending switch");
                Check(A.Claim(false)==SideResult.Applied,"host lost ack");
                End();
                var wrong=new PairProbe(name,team,1-host);
                wrong.Connect(true);
                Check(!wrong.A.View.Outstanding && wrong.A.View.Ticket==null && wrong.H.game.Sides.PairPending,"wrong owner");
                wrong.Both(InputKey.Z);
                Check(wrong.H.game.Sides.PairPending && !wrong.H.game.Sides.State.MirrorBadge,"wrong owner grant");
                wrong.End();
                var next=new PairProbe(name,team,host);
                next.G.LocalPairRecovery();
                Check(next.G.game.Sides.PairPending && !next.G.game.Sides.State.MirrorBadge,"guest self-claim");
                Tick(next.G);
                next.Connect(true);
                Check(next.B.View.Ticket==ticket && next.A.View.Outstanding && next.p.All(m=>m.world.Party==null && m.PairDesk.Pair.View.Frame==null),"wrong restart");
                next.B.Link.Interrupt();
                next.Wait(()=>next.A?.Session.Resumes==1 && next.B?.Joined==true && next.B.View.Quay.Arrived && !next.B.WaitingRelease,"resume pending");
                next.Both(InputKey.Z);
                next.Wait(()=>!next.A.View.Outstanding && !next.B.View.Outstanding,"ACK");
                Check(next.p.All(m=>!m.game.Pending && m.game.Sides.State.MirrorBadge && !File.Exists(m.path+".side.pending")),"recovery");
                next.End();
                Console.WriteLine($"PASS {team} host={host} locked guest pending + lost ACK + swapped host rejected + original receipt resumed");
            }
            void Offline()
            {
                Gather(); Play();
                using (H.Lock()) Tick(H,InputKey.Z);
                Check(H.game.Sides.PairPending && File.Exists(H.path+".side.pending"),"host request");
                End();
                var next=new PairProbe(name,team,host);
                Check(next.H.game.Sides.PairPending,"host pending after reload");
                Tick(next.H,InputKey.Z);
                Check(next.H.game.Sides.State.MirrorBadge && !next.H.game.Pending && !File.Exists(next.H.path+".side.pending"),"host offline claim");
                Check(!next.G.game.Sides.State.MirrorBadge && !next.H.expedition.Active,"host offline isolation");
                next.End();
                Console.WriteLine("PASS host offline durable request, original local outbox only, guest untouched");
            }
            void Leave()
            {
                Gather();
                Wait(()=>F.RoundTick>=75,"locked mark");
                Tick(G,InputKey.Escape);
                Check(G.controls.Paused,"pause");
                G.LeavePair(ExpeditionDestination.Town);
                Wait(()=>A?.Detached==true && G.PairDesk==null,"detach");
                Check(F.ActiveMask==3 && F.LeavingMask==1<<(1-host) && !G.world.AtQuay,"early shuffle");
                for(int n=0;n<1600 && !F.Ended;n++)
                {
                    int t=F.RoundTick+1, d=-F.Screen;
                    if (t==481 || F.Stop!=MirrorStop.None && t==391 || t<=25) Tick(H,y:-1);
                    else if(t>60 && t<=206) Tick(H,x:d);
                    else if(t==207) Tick(H,InputKey.Z);
                    else if(t>207 && t<=236) Tick(H,y:1);
                    else if(t>300 && t<=372) Tick(H,x:-d,y:-1);
                    else if(t==373 || t==409) Tick(H,InputKey.X);
                    else Tick(H);
                    Check(F.Round==1 ? F.ActiveMask==3 : F.ActiveMask==1<<host && F.Owner==host,"wrong survivor");
                }
                Check(F.Won && !A.View.Outstanding,"detached ticket");
                Tick(H); Tick(H,InputKey.Z);
                Check(H.game.Sides.State.MirrorBadge && !G.game.Sides.State.MirrorBadge,"solo badge");
                H.LeavePair(ExpeditionDestination.Town);
                Check(!H.world.AtQuay && H.PairDesk==null,"detached home");
                End();
                Console.WriteLine($"PASS {team} host={host} guest pause → leave → next mark seat retained → solo win; no departed award");
            }
            public static void Main()
            {
                if (MirrorPair.Available()) throw new Exception("default enabled");
                new PairProbe("formal","SM",0).Formal();
                new PairProbe("host-exit","SM",1).HostLeaves();
                new PairProbe("host-local","SM",0).Offline();
                foreach(int i in new[]{0,1})
                {
                    new PairProbe("mixed"+i,"SM",i).Mixed(i==1);
                    new PairProbe("resume"+i,i==0?"SS":"MM",i).Resume();
                    new PairProbe("recover"+i,"SM",i).Recover();
                    new PairProbe("leave"+i,"SM",i).Leave();
                }
            }
        }
    }
}
