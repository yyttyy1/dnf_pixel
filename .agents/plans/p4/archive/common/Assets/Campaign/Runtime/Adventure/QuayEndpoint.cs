using System;
using DnfPixel.Adventure;

namespace DnfPixel.Expedition
{
    // Per-client map owner. Snapshot delivery and queued sends are supplied by the session adapter.
    internal sealed class QuayEndpoint : IDisposable
    {
        readonly WorldDriver world;
        readonly TownCanvas canvas;
        readonly Action<QuayTicket,QuayCommand> send;
        readonly QuayTicket identity;
        internal QuaySnapshot View { get; private set; }
        TownCanvas.Preview preview;
        long staged, placed;
        bool closed, inside, requestedOpen;
        internal bool MayWalk => !closed && View.Connected && View.Arrived &&
            (View.Phase == QuayPhase.Quay || View.Phase == QuayPhase.Lobby);

        internal QuayEndpoint(WorldDriver world, TownCanvas canvas, QuayTicket identity, Action<QuayTicket,QuayCommand> send)
        {
            this.world = world;
            this.canvas = canvas ?? throw new ArgumentNullException(nameof(canvas));
            this.identity = identity;
            this.send = send ?? throw new ArgumentNullException(nameof(send));
        }

        void ClearPreview()
        {
            preview?.Dispose(); preview = null;
        }
        public void Dispose()
        {
            if (closed) return;
            closed = true; ClearPreview(); world.UnbindParty();
        }

        internal bool Apply(QuaySnapshot next)
        {
            var t = next.Ticket;
            if (closed || t.RoomId != identity.RoomId || t.PlayerId != identity.PlayerId || t.Seat != identity.Seat ||
                t.Epoch < identity.Epoch || t.Transfer < identity.Transfer || next.Revision < View.Revision ||
                t.Epoch < View.Ticket.Epoch || t.Transfer < View.Ticket.Transfer || next.Landing < View.Landing) return false;
            if (next.Phase == QuayPhase.Closed) { Dispose(); return true; }
            if (t.Epoch != View.Ticket.Epoch)
            {
                inside = next.InCircle; requestedOpen = false;
                world.FlushParty();
            }
            View = next;
            if (!next.Connected) { ClearPreview(); return false; }
            if (staged != t.Transfer || next.Phase != QuayPhase.Loading && next.MapId == world.MapId) ClearPreview();
            if (next.Landing > placed)
            {
                if (next.MapId != world.MapId)
                {
                    // A reconnect can receive a committed snapshot without its earlier preload request.
                    try { preview ??= canvas.PreloadParty(next.MapId,t.Seat,next.FirstWin); }
                    catch (Exception) { ClearPreview(); return false; } // no acknowledgement; retry the same snapshot
                    canvas.PublishParty(preview);
                }
                world.PlaceParty(preview,next);
                placed = next.Landing;
                ClearPreview();
            }
            if (world.MapId != next.MapId) return false;
            if (next.Phase == QuayPhase.Loading)
            {
                if (preview == null)
                {
                    try
                    {
                        if (!world.AtQuay) world.Nav.ValidateRing();
                        preview = canvas.PreloadParty(next.TargetMap,t.Seat,next.FirstWin);
                        staged = t.Transfer;
                    }
                    catch (Exception)
                    {
                        ClearPreview(); send(t,QuayCommand.LoadFailed); return false;
                    }
                }
                if (!next.Loaded) send(t,QuayCommand.Loaded);
            }
            else if (!next.Arrived) send(t,QuayCommand.Arrived);
            else if (requestedOpen && next.Phase == QuayPhase.Quay && next.InCircle)
            {
                requestedOpen = false;
                if (inside && world.Near == "summit" && world.PartyEligible && !next.Confirmed &&
                    next.PartnerArrived && next.PartnerConnected) send(t,QuayCommand.Open);
            }
            return true;
        }

        internal void Track()
        {
            if (!MayWalk || !View.PartnerConnected || !View.PartnerArrived || !world.AtQuay && !View.Ready) return;
            bool at = world.Near == (world.AtQuay ? "summit" : "south_ring");
            if (at == inside) return;
            inside = at;
            if (!at) requestedOpen = false;
            send(View.Ticket,world.AtQuay ? (at ? QuayCommand.NearGate : QuayCommand.LeftGate) :
                (at ? QuayCommand.NearRing : QuayCommand.LeftRing));
        }
        internal void Decide(int gate, bool yes)
        {
            if (!MayWalk) return;
            if (!yes) { Choose(QuayCommand.Cancel); return; }
            if (gate == QuayMap.Home) { Choose(QuayCommand.Home); return; }
            if (!world.PartyEligible || gate != QuayMap.South && gate != QuayMap.Summit) return;
            Track();
            if (!inside || !View.PartnerConnected || !View.PartnerArrived || View.Confirmed) return;
            // A fast double tap can precede the NearGate acknowledgement. G10 requires
            // the current, authoritative InCircle. Never upgrade this intent to a newer ticket.
            if (gate == QuayMap.Summit && !View.InCircle) { requestedOpen = true; return; }
            send(View.Ticket,gate == QuayMap.Summit ? QuayCommand.Open : QuayCommand.ConfirmRing);
        }
        internal void Choose(QuayCommand action)
        {
            if (closed || !View.Connected) return;
            if (action == QuayCommand.Cancel || action == QuayCommand.Leave || action == QuayCommand.Home) requestedOpen = false;
            if (action == QuayCommand.Retry && (View.MustReturn || View.Phase != QuayPhase.Results || View.Vote != QuayExit.None)) return;
            if (action == QuayCommand.Ready && !world.PartyEligible) return;
            if (action == QuayCommand.Ready || action == QuayCommand.Cancel || action == QuayCommand.Home ||
                action == QuayCommand.Retry || action == QuayCommand.Leave) send(View.Ticket,action);
        }
    }
}
