using System;

namespace DnfPixel.Expedition
{
    // J30 supplies the approved roster and ledger through the factory, once per room.
    // Only J28 reads combat keys. The map always consumes the original, local seat ticket.
    internal sealed class QuaySeat : IQuayRoom
    {
        readonly Func<bool,ExpeditionSeat> create;
        readonly string bind;
        public ExpeditionSeat Seat { get; private set; }
        public string Status { get; private set; }
        public bool Active => Seat != null && !Seat.Link.Closed;
        long seen = -1, seenEpoch = -1;
        bool interrupted;
        float nextConnect;

        internal QuaySeat(ExpeditionSeat seat) { Seat = seat; }

        internal QuaySeat(Func<bool,ExpeditionSeat> create, string bindAddress="127.0.0.1")
        {
            this.create = create ?? throw new ArgumentNullException(nameof(create));
            bind = bindAddress;
        }

        public void Open(bool host,string address,string port)
        {
            Close();
            if (!int.TryParse(port,out int number) || number < 0 || number > 65535 || (!host && number == 0))
            { Status = "端口无效，请核对房主端口。"; return; }
            try { Seat = create(host); }
            catch (ArgumentException e) { Status = e.Message; return; }
            if (Seat == null || Seat.Link.Host != host) { Status = "双方名册尚未确认。"; Close(); return; }
            if (!(host ? Seat.Listen(number,bind) : Seat.Join(address,number)))
            { Status = Seat.Message; Close(); return; }
            Status = host ? $"等待队友加入 · 端口 {Seat.Link.Port}" : "正在加入远征…";
        }

        public void Poll(float seconds,bool focused,bool menu)
        {
            if (!Active) return;
            Seat.Poll(seconds,focused,menu);
            var link = Seat.Link;
            if (link.Closed) { Status = Seat.Message; Close(); return; }
            if (link.Reconnecting)
            {
                Status = "连接中断，等待恢复。";
                if (!link.Host)
                {
                    // Give the authority a frame to detect EOF and re-open its listener.
                    // An immediate connect can land on a closed port and stall in the OS.
                    if (!interrupted) nextConnect = .2f;
                    interrupted = true;
                    if ((nextConnect -= seconds) <= 0) { nextConnect = .5f; link.Reconnect(); }
                }
            }
            else if (link.Joined) Status = null;
        }

        public bool Read(out QuaySnapshot snapshot)
        {
            snapshot = default;
            if (!Active) return false;
            var link = Seat.Link;
            // No world gets a ticket before handshake. Never reapply the cached pre-drop view.
            if (!link.Joined && !link.Reconnecting) return false;
            var view = Seat.HudView;
            if (view == null) return false;
            snapshot = view.Quay;
            if (interrupted && (!link.Joined || snapshot.Ticket.Epoch <= seenEpoch))
            {
                snapshot.Connected = false;
                return true;
            }
            interrupted = false;
            seenEpoch = snapshot.Ticket.Epoch;
            // Guest retries unanswered loads/arrivals on a fresh server snapshot, not every UI pass.
            if (!link.Host && seen == link.Revision && !link.WaitingRelease) return false;
            seen = link.WaitingRelease ? -1 : link.Revision;
            return true;
        }

        public void Send(QuayTicket ticket,QuayCommand command)
        {
            if (!Active || interrupted) return;
            if (!Seat.Send(ticket,command) && (command == QuayCommand.Open || command == QuayCommand.Retry))
                Status = "请核对当前构筑，或重新确认。";
        }

        public void Close()
        {
            Seat?.Dispose(); Seat = null;
            interrupted = false; seen = seenEpoch = -1; nextConnect = 0;
        }
    }
}
