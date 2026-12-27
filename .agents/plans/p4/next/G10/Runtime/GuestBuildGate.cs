using System;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // One per guest room. Feed only accepted snapshots (ExpeditionView.FromGuest) on the
    // game thread. Keep across a short connection break; dispose on permanent close/timeout.
    public sealed class GuestBuildGate : IDisposable
    {
        readonly ExpeditionLink link;
        readonly ProgressionCatalog shared;
        readonly string rules, admission;
        RaidBuildLock.Hold pending;
        RaidBuildLock active;
        ProgressionService owner;
        string run;
        bool closed;

        public GuestBuildGate(ExpeditionLink guest, string rules, ProgressionCatalog shared, string originalBuild)
        {
            if (guest == null || guest.Host || shared == null || string.IsNullOrEmpty(originalBuild) ||
                string.IsNullOrWhiteSpace(rules)) throw new ArgumentException("客席握手信息缺失");
            link = guest;
            this.shared = shared;
            this.rules = rules;
            admission = originalBuild;
        }

        bool Mine(QuayTicket t) => !closed && link.Joined && t.RoomId == link.RoomId &&
            t.Seat == link.LocalSeat && t.PlayerId == link.PlayerId;

        public bool Send(ExpeditionView view, QuayCommand command, ProgressionService local)
        {
            if (view == null || active != null || pending != null) return false;
            var q = view.Quay;
            var t = q.Ticket;
            if (!Mine(t) || !q.Arrived || !q.PartnerArrived || !q.Connected || !q.PartnerConnected ||
                q.Vote != QuayExit.None || !(command == QuayCommand.Open && q.Phase == QuayPhase.Quay &&
                q.InCircle && !q.Confirmed || command == QuayCommand.Retry && q.Phase == QuayPhase.Results &&
                !q.FirstWin)) return false;
            if (!RaidBuildLock.Hold.TryReserve(t.RoomId, t.Epoch, t.Seat, t.PlayerId, local, admission, out var hold))
                return false;
            try
            {
                if (!link.Request(ExpeditionJson<ExpeditionRequest>.Write(new ExpeditionRequest {
                    Ticket = t, Action = ExpeditionAction.Travel, Command = command, BuildFingerprint = hold.Fingerprint })))
                    return false;
                pending = hold;
                return true;
            }
            finally { if (pending == null) hold.Dispose(); }
        }

        public bool Sync(ExpeditionView view, ProgressionService local)
        {
            if (view == null || !Mine(view.Quay.Ticket)) return false;
            var q = view.Quay;
            if (q.Phase != QuayPhase.Battle)
            {
                active?.Dispose();
                active = null;
                owner = null;
                run = null;
                if (pending != null && !pending.Waiting(q.Ticket.RoomId, q.Ticket.Epoch))
                {
                    pending.Dispose();
                    pending = null;
                }
                return true;
            }
            if (view.Battle == null || q.RunId != link.RunId || string.IsNullOrWhiteSpace(q.RunId)) return false;
            if (active != null) return owner == local && run == q.RunId;
            if (pending == null) return false;
            var guard = new RaidBuildLock(shared, rules, q.RunId);
            try
            {
                if (!guard.TryEnterWire(link.PeerSeat, link.PeerId, rules, link.PeerBuild, out _, out _) ||
                    !guard.TryEnterWire(link.LocalSeat, link.PlayerId, rules, admission, out _, out _) ||
                    !pending.Adopt(guard, link.RoomId, link.LocalSeat, local) || !guard.Seal(2)) return false;
                pending = null;
                owner = local;
                active = guard;
                run = q.RunId;
                return true;
            }
            finally { if (active == null) guard.Dispose(); }
        }

        public void Dispose()
        {
            closed = true;
            pending?.Dispose();
            active?.Dispose();
            pending = null;
            active = null;
            owner = null;
        }
    }
}
