using System;
using DnfPixel.Adventure;
using DnfPixel.Expedition;

namespace DnfPixel.MirrorHall
{
    // One J44 endpoint owns the south-ring, preload and return ACKs. Its north-gate commands
    // are filtered by MirrorPair.Travel. Only the board below can confirm entry to this room.
    internal sealed class MirrorMap : IDisposable
    {
        readonly MirrorPair seat;
        readonly WorldDriver world;
        readonly QuayEndpoint endpoint;
        long seen=-1, landing;
        bool inside;

        internal MirrorMap(MirrorPair pair, WorldDriver driver, TownCanvas canvas)
        {
            seat=pair; world=driver;
            if (!pair.Joined || pair.View==null) throw new InvalidOperationException("两席还没完成确认。");
            endpoint=world.BindParty(canvas,pair.View.Quay.Ticket,(ticket,cmd)=>seat.Travel(ticket,cmd));
            if (endpoint==null) throw new InvalidOperationException("请先离开其他队伍，回镇重新集结。");
        }

        internal bool Apply(bool confirmed,bool panelLoaded)
        {
            var view=seat.View;
            if (view==null || seat.WaitingRelease || !seat.Joined && !seat.Detached) return false;
            var q=view.Quay;
            if (seat.Host || seen!=seat.Link.Revision)
            {
                seen=seat.Link.Revision;
                if (!endpoint.Apply(q)) return false;
                if (q.Landing!=landing)
                {
                    landing=q.Landing;
                    if (q.MapId==FerryBoard.Quay) world.MirrorLanding();
                }
                inside=q.InCircle;
            }
            if (!world.AtQuay || !endpoint.MayWalk || !q.PartnerConnected || !q.PartnerArrived) return false;
            double x=world.Quay.X,y=world.Quay.Y;
            bool at=panelLoaded && seat.CanTouch(x,y);
            if (inside!=at)
            {
                inside=at;
                seat.Board(q.Ticket,x,y,false,panelLoaded);
            }
            return at && confirmed && q.InCircle && seat.Board(q.Ticket,x,y,true,panelLoaded);
        }

        public void Dispose() => endpoint.Dispose();
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class WorldDriver
    {
        internal void MirrorLanding()
        {
            UnmarkDoor();
            game.Message="前往摆渡牌，两人各自确认后进入双影馆。";
        }
    }
}
