using System;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

namespace DnfPixel.MirrorHall
{
    public sealed class MirrorPair : IDisposable
    {
        public const string Kind="mirror";
        const int Mask=63, Edges=48;
        readonly string room;
        readonly ExpeditionOwner owner, partner;
        readonly ProgressionService service;
        readonly SideStore store;
        readonly ExpeditionLedger journal;
        readonly GuestBuildGate guest;
        readonly byte[] mask;
        MirrorView remote;
        bool disposed, routed;
        double budget;
        internal ExpeditionLink Link { get; }
        internal ExpeditionSession Session { get; }
        public int Port => Link.Port;
        public bool Reconnecting => Link.Reconnecting;
        public bool Joined => Link.Joined;
        public bool Detached => Session?.Detached==true;
        public bool Closed => disposed || Link.Closed && !Detached;
        public int LocalSeat => Link.LocalSeat;
        public bool Host => Link.Host;
        public bool WaitingRelease => Link.WaitingRelease && !Detached;
        internal bool CanTouch(double x,double y) => FerryBoard.CanTouch(x,y,mask);
        public string Message => Detached ? "队友已离队，下一轮由你独自拨镜。" : Link.Error;
        public MirrorView View => Closed ? null : Link.Host ? Session.MirrorFor(Link.LocalSeat) :
            Link.Joined ? remote : null;
        public ExpeditionControls Controls { get; }

        // The release menu must supply the exact build's two-device sign-off. Defaults closed.
        public static bool Available(bool twoDeviceVerified=false) =>
            FerryBoard.CanBoard(new FerryTrip(FerryBoard.Mirror,FerryMode.Full,true),true,twoDeviceVerified);

        public MirrorPair(bool host,int hostSeat,string roomId,string version,byte[] campaign,CombatConfig config,
            InputRouter keys,ProgressionService local,ExpeditionOwner mine,ExpeditionOwner other,byte[] walkmask,
            string hostJournal=null,bool twoDeviceVerified=false,SideStore sharedStore=null)
        {
            if (!Available(twoDeviceVerified)) throw new InvalidOperationException("双影馆双人演武尚未开放。");
            if (mine==null || other==null || !mine.Matches(local) || mine.PlayerId==other.PlayerId ||
                (uint)hostSeat>1 || walkmask?.Length!=640*360 || keys==null || string.IsNullOrWhiteSpace(version) ||
                host && string.IsNullOrWhiteSpace(hostJournal)) throw new ArgumentException("演武名册、规则或摆渡牌缺失。");
            room=roomId; owner=mine; partner=other; service=local; mask=(byte[])walkmask.Clone();
            store=sharedStore ?? new SideStore(service,owner.CharacterId);
            if (store.State.CharacterId!=owner.CharacterId) throw new ArgumentException("纪念存档与角色不符。");
            var seats=new ExpeditionOwner[2];
            int index=host ? hostSeat : 1-hostSeat;
            seats[index]=mine; seats[1-index]=other;
            string rules=ExpeditionSeat.Rules(campaign,room,seats[0],seats[1]);
            string build=RaidBuildLock.Pack(local.Profile);
            var shared=new ProgressionCatalog(config);
            Link=new ExpeditionLink(host,Kind+"/1/"+version,rules,mine.PlayerId,build,Mask,Edges,hostSeat);
            Controls=new ExpeditionControls(Link,keys,false,(c,held,_) => Encode(new MirrorInput(
                c.Horizontal,c.Depth,keys.IsPressed(InputActionId.Interact),c.BasicAttack)));
            if (host)
            {
                journal=new ExpeditionLedger(hostJournal,true);
                Session=new ExpeditionSession(Link,room,rules,shared,service,seats,journal,mask);
            }
            else
            {
                guest=new GuestBuildGate(Link,rules,shared,build);
                Link.SnapshotReceived=_=>Receive();
            }
        }

        public bool Listen(int port=0,string bind="127.0.0.1") => Link.Listen(room,port,bind);
        public bool Join(string address,int port) => Link.Join(address,port);
        public bool Reconnect() => Link.Reconnect();
        internal static int Encode(MirrorInput i) => (i.MoveX<0?1:i.MoveX>0?2:0) | (i.MoveY<0?4:i.MoveY>0?8:0) |
            (i.Interact?16:0) | (i.Attack?32:0);
        internal static MirrorInput Decode(int bits) => new MirrorInput(((bits>>1)&1)-(bits&1),
            ((bits>>3)&1)-((bits>>2)&1),(bits&16)!=0,(bits&32)!=0);

        void Receive()
        {
            var view=MirrorView.Read(Link,owner,remote);
            if (view==null || Link.PeerId!=partner.PlayerId || room!=Link.RoomId ||
                !guest.Sync(view.Quay,view.Frame.HasValue,service))
            { Dispose(); return; }
            remote=view;
        }

        // Outside the encounter J44 already polls the map router once. No duplicate key reads.
        public void Poll(double seconds,bool focused,bool menu)
        {
            if (Detached) return;
            if (View?.Quay.Phase==QuayPhase.Battle) Controls.Frame(seconds,focused,menu,
                View.Quay.Arrived && View.Frame?.Ended==false,Array.Empty<string>());
            else Controls.WorldFrame(seconds,focused,menu);
            if (Closed) Dispose();
        }

        public void ContinueAlone(double seconds,MirrorInput input)
        {
            if (!Detached || disposed || !(seconds>=0) || double.IsInfinity(seconds)) return;
            budget+=Math.Min(0.25,seconds)*MirrorHallMap.Hz;
            while (budget>=1 && Session.Party.Phase==QuayPhase.Battle)
            {
                budget--;
                int bits=Encode(input);
                Session.MirrorStep(Link.LocalSeat==0?bits:0,Link.LocalSeat==1?bits:0);
                input=new MirrorInput(input.MoveX,input.MoveY);
            }
        }

        bool Send(ExpeditionRequest req,double x=0,double y=0,string ticket=null) => Link.Request(
            ExpeditionJson<MirrorOrder>.Write(new MirrorOrder { Kind=Kind, Travel=req, X=x, Y=y, Ticket=ticket }));

        // The north gate's Near/Open commands are intentionally inaccessible here.
        public bool Travel(QuayTicket t,QuayCommand command)
        {
            if (command==QuayCommand.NearGate || command==QuayCommand.LeftGate || command==QuayCommand.Open)
                return false;
            return Submit(t,command,0,0);
        }

        public bool Board(QuayTicket t,double x,double y,bool confirmed,bool mapLoaded)
        {
            var view=View;
            if (view==null || view.Quay.Phase!=QuayPhase.Quay || !view.Quay.Ticket.Equals(t)) return false;
            if (!mapLoaded || !CanTouch(x,y))
            { if (view.Quay.InCircle) Submit(t,QuayCommand.LeftGate,0,0); return false; }
            if (!view.Quay.InCircle) return !confirmed && Submit(t,QuayCommand.NearGate,x,y);
            return confirmed && !view.Quay.Confirmed && Submit(t,QuayCommand.Open,x,y);
        }

        bool Submit(QuayTicket t,QuayCommand cmd,double x,double y)
        {
            var view=View;
            if (view==null || !Link.Joined || Link.WaitingRelease || !view.Quay.Ticket.Equals(t) ||
                store.Pending && cmd!=QuayCommand.Arrived) return false;
            if (guest!=null && (cmd==QuayCommand.Open || cmd==QuayCommand.Retry))
                return guest.Send(view.Quay,cmd,service,req=>Send(req,x,y));
            return Send(new ExpeditionRequest { Ticket=t, Command=cmd, Action=ExpeditionAction.Travel },x,y);
        }

        public SideResult Claim(bool acknowledge=true)
        {
            var view=View;
            if (view==null) return SideResult.Rejected;
            bool recover=view.Quay.Phase==QuayPhase.Lobby && view.Quay.RunId==null && view.Ticket!=null;
            if (!recover && (view.Frame?.Eligible!=true || view.Quay.RunId!=Link.RunId)) return SideResult.Rejected;
            if (Detached && view.Quay.Phase==QuayPhase.Results)
                return store.FinishSolo(SideActivity.MirrorHall,Link.RunId,true,false);
            if (!recover && view.Quay.Phase!=QuayPhase.Settlement || !Link.Joined || !view.Quay.Arrived ||
                view.Quay.Settled || view.Ticket==null) return SideResult.Rejected;
            string run=recover ? ExpeditionReceipt.Read(view.Ticket,true)?.RunId : Link.RunId;
            var claim=new MirrorClaim(owner,run,view.Ticket,journal);
            var result=claim.Apply(service,store);
            if (acknowledge && (result==SideResult.Applied || result==SideResult.AlreadyApplied))
                Send(new ExpeditionRequest { Ticket=view.Quay.Ticket, Action=ExpeditionAction.Travel },ticket:view.Ticket);
            return result;
        }

        public bool Return(ExpeditionDestination where,Action<ExpeditionDestination> navigate)
        {
            if (routed || navigate==null || store.Pending || where!=ExpeditionDestination.Lobby &&
                where!=ExpeditionDestination.Town || View?.Quay.Phase==QuayPhase.Settlement && !View.Quay.Settled ||
                Session?.JournalBlocked==true) return false;
            routed=true; Dispose(); navigate(where); return true;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed=true;
            Link.Leave(); Controls.Clear(); Session?.Dispose(); guest?.Dispose(); remote=null;
        }
    }
}
