using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            void Tick()
            {
                foreach(int i in new[]{guest,host}) { pair[i].PumpExpedition(1f/120); pair[i].Frame(); }
            }
            void FenceViews()
            {
                Check(H.Publish(),"publish");
                for(int i=0;i<180 && G.Revision!=H.Revision;i++) { G.Advance(0); if(i%16==15) Thread.Sleep(1); }
                Check(G.Revision==H.Revision && H.Snapshot==G.Snapshot && G.Tick==H.Tick && G.RunId==H.RunId &&
                    G.RoomId==H.RoomId && G.HostSequence==H.HostSequence && G.GuestSequence==H.GuestSequence &&
                    FrameText(Hub.Frame)==FrameText(Seat(guest).View.Battle),"guest snapshot");
            }
            static string FrameText(RaidFrame f) => ExpeditionJson<RaidFrame>.Write(f);
            void Cut(string label)
            {
                var phase=Phase.Value; string run=H.RunId; var tickets=pair.Select(p=>p.expedition.Seat.View.Receipt).ToArray();
                long epoch=View(guest).Ticket.Epoch; int n=Hub.Resumes; var before=pair.Select(Disk).ToArray();
                FenceViews(); Save("cut-"+label);
                G.Interrupt();
                Check(G.Reconnecting && G.WaitingRelease && Seat(guest).View==null,"not blocked");
                Wait(()=>H.Reconnecting,"host EOF",22);
                Check(!Hub.Party.Snapshot(H.PeerSeat).Connected,"peer online");
                Wait(()=>Hub.Resumes==n+1 && G.Joined && H.Joined && View(guest).Arrived && View(guest).Ticket.Epoch>epoch,"resume");
                Stable(phase); FenceViews();
                Check(Hub.Starts==1 && H.RunId==run && before.SequenceEqual(pair.Select(Disk)) &&
                    tickets.SequenceEqual(pair.Select(p=>p.expedition.Seat.View.Receipt)),"reset/reissue");
                Save("back-"+label);
            }

            // Run a fresh projection of the same two profiles from tick zero. The control has no
            // connection or resume path. Apply only the documented input clear and gate on arrival.
            void Control()
            {
                using var gate=new RaidBuildLock(new ProgressionCatalog(Common),"control",H.RoomId);
                var entries=new RaidBuildSeat[2];
                for(int i=0;i<2;i++) Check(gate.TryEnter(Side(i),Seat(i).Link.PlayerId,"control",pair[i].P,
                    out entries[Side(i)],out string why),"build "+why);
                var sim=new EraserRaid(Common,BitConverter.ToUInt64(Guid.ParseExact(H.RoomId,"N").ToByteArray(),0),
                    entries.Select(x=>x.ClassId).ToArray(),entries.Select(x=>x.Build).ToArray());
                var network=H.GuestOnlineChanged;
                H.GuestOnlineChanged=online=>{ if(!online && Phase==QuayPhase.Battle) sim.ClearSeat(H.PeerSeat); network(online); };
                var step=H.Step;
                H.Step=(a,b)=>{
                    bool fighting=Phase==QuayPhase.Battle && Hub.Frame.State==TrialState.Fighting;
                    bool away=fighting && !Hub.Party.Snapshot(H.PeerSeat).Arrived;
                    step(a,b);
                    if(!fighting) return;
                    if(away) { if(H.PeerSeat==0) a=0; else b=0; }
                    sim.Step(ExpeditionIntent.Decode(a,entries[0].Skills),ExpeditionIntent.Decode(b,entries[1].Skills));
                    var f=Hub.Frame; var control=sim.Snapshot();
                    var actual=FrameText(f); var expected=FrameText(control);
                    Check(actual==expected,"resource drift "+f.Elapsed);
                    tape.WriteLine(string.Join(",",id,H.RunId,f.Elapsed,f.Step,away?1:0,a,b,Hash(actual),Hash(expected)));
                };
            }
            void Fight()
            {
                Control(); Travel(); var previous=new int[2]; int mask=0;
                Check(pair.All(p=>p.game.Service.ActiveAdventures==1),"active guards");
                for(int n=0;n<7000 && Phase==QuayPhase.Battle;n++)
                {
                    var frame=Hub.Frame; mask|=1<<frame.Step;
                    if(frame.Step==2 && Hub.Resumes==0)
                    {
                        Check(frame.Seats.All(s=>s.Mp==0),"not drained"); Cut("drain"); Array.Clear(previous);
                    }
                    if(frame.Step==4 && Hub.Resumes==1)
                    {
                        Check(frame.Seats.All(s=>s.Mp<s.MaxMp && s.Swaps==1),"no spent resource"); Cut("fold"); Array.Clear(previous);
                    }
                    foreach(int i in new[]{guest,host})
                    {
                        var v=Seat(i).View;
                        int bits=ExpeditionIntent.Encode(RaidPilot.Next(v.Battle,Side(i)),v.Slots);
                        Seat(i).Link.Advance(1d/120,bits & ~(previous[i]&ExpeditionIntent.Taps)); previous[i]=bits;
                    }
                }
                Check(mask==63 && Hub.Frame.State==TrialState.Cleared && Hub.Frame.Seats.All(s=>s.Swaps==2 && s.CoreDamage>0),"clear");
                Stable(QuayPhase.Settlement); FenceViews();
                Check(pair.All(p=>p.game.Service.ActiveAdventures==0 && p.expedition.Seat.View.Receipt!=null),"unlocked settlement");
                Save("victory");
            }

            static int PracticeInput(BellRaid f,int i)
            {
                var seat=f.Team[i]; int x=f.Exposed?BellRaid.X+(i==0?-80:80):f.PadX(i), y=f.Exposed?BellRaid.Y:f.PadY(i);
                return (seat.X<x-10?BellRaid.Right:seat.X>x+10?BellRaid.Left:0) |
                    (seat.Y<y-8?BellRaid.Down:seat.Y>y+8?BellRaid.Up:0) |
                    (f.Exposed?BellRaid.Slash|BellRaid.Heavy:0) | (f.BeamIn<=40?BellRaid.Jump:0);
            }
            void Practice()
            {
                Save("before-practice",false);
                var listener=new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback,0); listener.Start();
                string port=((System.Net.IPEndPoint)listener.LocalEndpoint).Port.ToString(); listener.Stop();
                foreach(int i in new[]{host,guest}) { pair[i].lobbyPort=port; pair[i].LobbyConnect(i==host); }
                Wait(()=>pair.All(p=>p.lobbySession.Joined),"practice");
                foreach(var p in pair) { Check(!p.HasExpedition && !p.BeginExpedition(true),"isolation"); p.lobbySession.Toggle(); }
                Wait(()=>pair[host].lobbySession.CanStart,"practice ready"); pair[host].lobbySession.Start();
                Wait(()=>pair.All(p=>p.lobbyDuel!=null),"practice start");
                // Access the actual practice links in CoopDuel. Supply masks at their normal Tick boundary.
                var field=typeof(CoopDuel).GetField("link",BindingFlags.Instance|BindingFlags.NonPublic);
                var links=pair.Select(p=>(BellLink)field.GetValue(p.lobbyDuel)).ToArray();
                for(int n=0;n<11300 && !links.All(l=>l.Raid.Over);n++)
                {
                    foreach(int i in new[]{guest,host})
                    {
                        pair[i].lobbySession.Tick(1f/120);
                        links[i].Advance(1f/120,PracticeInput(links[i].Raid,i==host?0:1));
                    }
                    if(n%64==0) Thread.Sleep(1);
                }
                var f=links[host].Raid;
                Check(links.All(l=>l.Raid.Hp==0 && l.Raid.Time==f.Time && l.Raid.Team.All(s=>s.Damage>0)) &&
                    f.Team.Sum(s=>s.Damage)==BellRaid.Core,"practice victory");
                practice.WriteLine(string.Join(",",id,f.Time,f.Pairs,f.Team[0].Damage,f.Team[1].Damage,f.Hp,links[guest].Raid.Hp));
                pair[guest].lobbySession.Return(); Wait(()=>pair.All(p=>p.lobbyDuel==null),"practice return");
                foreach(var p in pair) { p.LeaveLobbyRoom(); p.Frame(); p.lobbyPort="0"; }
                for(int i=0;i<2;i++) Check(!File.Exists(Path.Combine(Archive,folder+i,"expedition.id")) &&
                    !Directory.Exists(Path.Combine(Archive,folder+i,"Expedition")),"practice formal state");
                Save("after-practice",false);
            }
        }
    }
}
