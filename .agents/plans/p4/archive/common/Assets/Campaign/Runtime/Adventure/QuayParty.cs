using System;
using System.Text;

namespace DnfPixel.Expedition
{
    // Only the host's ordered command pump writes this object. P14 owns transport, clock and peer identity.
    public sealed class QuayParty
    {
        public const string Town = "dusk_town", Pier = "bell_quay";
        public const int LoadDeadlineMs = 15000;
        sealed class Member
        {
            public readonly string Id;
            public bool Online = true, Arrived = true, Ready, Near, Confirmed, Loaded, Settled, First, Handoff;
            public QuayExit Vote;
            public Member(string id) { Id = id; }
        }

        readonly Member[] seats;
        readonly Func<int,bool> eligible;
        readonly Func<string,bool> lockBoth;
        long epoch = 1, revision = 1, transfer, landing;
        int remaining, landingY, waiting;
        QuayPhase from;
        public string RoomId { get; }
        public string MapId { get; private set; } = Town;
        public string TargetMap { get; private set; }
        public string RunId { get; private set; }
        public QuayPhase Phase { get; private set; } = QuayPhase.Lobby;
        bool Together => seats[0].Online && seats[1].Online && seats[0].Arrived && seats[1].Arrived;
        bool First => seats[0].First || seats[1].First;
        bool pendingHome;

        public QuayParty(string roomId, string seat0Id, string seat1Id, Func<int,bool> eligible, Func<string,bool> lockBoth)
        {
            static bool Valid(string id) => !string.IsNullOrWhiteSpace(id) && Encoding.UTF8.GetByteCount(id) <= 128;
            if (!Valid(roomId) || !Valid(seat0Id) || !Valid(seat1Id) || seat0Id == seat1Id)
                throw new ArgumentException("需要唯一的房间号和两个不同的玩家标识。");
            RoomId = roomId;
            seats = new[] { new Member(seat0Id), new Member(seat1Id) };
            this.eligible = eligible ?? throw new ArgumentNullException(nameof(eligible));
            this.lockBoth = lockBoth ?? throw new ArgumentNullException(nameof(lockBoth));
        }

        public QuayTicket Ticket(int seat) => new QuayTicket(RoomId,seats[seat].Id,seat,transfer,epoch);
        public bool Current(QuayTicket t) => (uint)t.Seat < 2 && Phase != QuayPhase.Closed && seats[t.Seat].Online &&
            t.RoomId == RoomId && t.PlayerId == seats[t.Seat].Id && t.Transfer == transfer && t.Epoch == epoch;

        public QuaySnapshot Snapshot(int seat)
        {
            Member mine = seats[seat], other = seats[1-seat];
            return new QuaySnapshot {
                Ticket = Ticket(seat), Phase = Phase, MapId = MapId, TargetMap = TargetMap, RunId = RunId,
                Revision = revision, Landing = landing, Y = mine.Handoff ? 728 : landingY,
                X = landing == 0 ? 0 : MapId == Pier ? 296 + 48*seat : mine.Handoff ? 720 : 782,
                Facing = landing == 0 ? null : MapId == Pier ? "north" : mine.Handoff ? "east" : "west",
                Connected = mine.Online, PartnerConnected = other.Online, Ready = mine.Ready, PartnerReady = other.Ready,
                Loaded = mine.Loaded, Arrived = mine.Arrived, PartnerArrived = other.Arrived,
                InCircle = mine.Near, Confirmed = mine.Confirmed, PartnerConfirmed = other.Confirmed,
                MustReturn = First, Vote = mine.Vote, Settled = mine.Settled, FirstWin = mine.First || mine.Handoff
            };
        }

        void Fence()
        {
            waiting = 0;
            ++epoch;
            ++revision;
            foreach (var s in seats) { s.Near = s.Confirmed = false; s.Vote = QuayExit.None; }
        }

        public bool Ready(QuayTicket t)
        {
            if (!Current(t) || Phase != QuayPhase.Lobby || !Together || !eligible(t.Seat)) return false;
            seats[t.Seat].Ready = true;
            ++revision;
            return true;
        }

        // Only send transitions from WorldDriver.Near; a held key or walking onto the ring never confirms.
        public bool AtRing(QuayTicket t, bool inside) => Circle(t, inside, QuayPhase.Lobby);
        public bool AtGate(QuayTicket t, bool inside) => Circle(t, inside, QuayPhase.Quay);
        bool Circle(QuayTicket t, bool inside, QuayPhase expected)
        {
            if (!Current(t) || !Together || Phase != expected || (expected == QuayPhase.Lobby && !seats[t.Seat].Ready)) return false;
            var member = seats[t.Seat];
            if (member.Near == inside) return true;
            member.Near = inside;
            if (!inside)
            {
                ++epoch;
                waiting = 0;
                foreach (var s in seats) { s.Confirmed = false; s.Vote = QuayExit.None; }
            }
            ++revision;
            return true;
        }

        public bool ConfirmRing(QuayTicket t) => Confirm(t, QuayPhase.Lobby);
        public bool Open(QuayTicket t) => Confirm(t, QuayPhase.Quay);
        bool Confirm(QuayTicket t, QuayPhase expected)
        {
            if (!Current(t) || Phase != expected || !Together || !seats[t.Seat].Near ||
                seats[0].Vote != QuayExit.None || seats[1].Vote != QuayExit.None ||
                (expected == QuayPhase.Lobby && !(seats[0].Ready && seats[1].Ready))) return false;
            if (!eligible(t.Seat)) { Cancel(t); return false; }
            seats[t.Seat].Confirmed = true;
            ++revision;
            if (!seats[1-t.Seat].Confirmed)
            {
                // The guest reserves its build on Open, before the partner has voted.
                if (expected == QuayPhase.Quay && waiting == 0) waiting = LoadDeadlineMs;
                return true;
            }
            if (expected == QuayPhase.Quay) return Start();
            if (!eligible(1-t.Seat)) { Cancel(t); return false; }
            Begin(Pier);
            return true;
        }

        void Begin(string target)
        {
            pendingHome = false;
            from = Phase;
            Phase = QuayPhase.Loading;
            TargetMap = target;
            ++transfer;
            remaining = LoadDeadlineMs;
            foreach (var s in seats) s.Ready = s.Loaded = false;
            Fence();
        }

        // Time supplied by the host, unscaled; the deadline does not extend on duplicate acks.
        public void Advance(int milliseconds)
        {
            if (milliseconds < 0) throw new ArgumentOutOfRangeException(nameof(milliseconds));
            if (Phase == QuayPhase.Loading && (remaining -= milliseconds) <= 0) Abort();
            else if (waiting > 0 && (waiting -= milliseconds) <= 0) Abort();
        }

        void Abort()
        {
            if (Phase == QuayPhase.Loading) Phase = from;
            TargetMap = null;
            foreach (var s in seats) s.Loaded = s.Ready = false;
            Fence();
        }

        public bool Cancel(QuayTicket t)
        {
            if (!Current(t) || (Phase != QuayPhase.Lobby && Phase != QuayPhase.Loading &&
                Phase != QuayPhase.Quay && Phase != QuayPhase.Results)) return false;
            Abort();
            return true;
        }

        public bool Loaded(QuayTicket t, bool ok)
        {
            if (!Current(t) || Phase != QuayPhase.Loading || seats[t.Seat].Loaded) return false;
            if (!ok) { Abort(); return true; }
            seats[t.Seat].Loaded = true;
            ++revision;
            if (!seats[1-t.Seat].Loaded) return true;
            if (TargetMap == Pier && (!eligible(0) || !eligible(1))) { Abort(); return false; }
            MapId = TargetMap;
            TargetMap = null;
            Phase = QuayPhase.Committed;
            ++landing;
            landingY = MapId == Pier ? 224 : 602;
            foreach (var s in seats) { s.Handoff = MapId == Town && s.First; s.Arrived = s.Loaded = false; }
            return true;
        }

        public bool Arrived(QuayTicket t)
        {
            if (!Current(t) || seats[t.Seat].Arrived || Phase == QuayPhase.Loading) return false;
            seats[t.Seat].Arrived = true;
            ++revision;
            if (Together && Phase == QuayPhase.Committed)
            {
                Phase = MapId == Pier ? QuayPhase.Quay : QuayPhase.Lobby;
                if (Phase == QuayPhase.Lobby)
                {
                    RunId = null;
                    foreach (var s in seats) s.Settled = s.First = false;
                }
            }
            else if (Together && pendingHome && Phase == QuayPhase.Results) Begin(Town);
            return true;
        }

        // Both confirmations are consumed before the atomic build lock. A rejected lock requires new input.
        bool Start()
        {
            Fence();
            string candidate = Guid.NewGuid().ToString("N");
            if (!eligible(0) || !eligible(1) || !lockBoth(candidate)) return false;
            RunId = candidate;
            Phase = QuayPhase.Battle;
            foreach (var s in seats) s.First = s.Settled = false;
            return true;
        }

        // Host-only callbacks. No player command grants victory, writes a receipt or changes a campaign.
        public bool Finish(string runId, bool won)
        {
            if (Phase != QuayPhase.Battle || RunId != runId) return false;
            Phase = won ? QuayPhase.Settlement : QuayPhase.Results;
            if (!won) OutsideGate();
            Fence();
            return true;
        }

        void OutsideGate() { ++landing; landingY = 140; }

        public bool Settled(QuayTicket t, bool firstWin)
        {
            if (!Current(t) || Phase != QuayPhase.Settlement || !seats[t.Seat].Arrived || seats[t.Seat].Settled) return false;
            var s = seats[t.Seat];
            s.Settled = true;
            s.First = firstWin;
            ++revision;
            if (!seats[1-t.Seat].Settled) return true;
            Phase = QuayPhase.Results;
            OutsideGate();
            Fence();
            pendingHome = First;
            if (First && Together) Begin(Town);
            return true;
        }

        public bool Vote(QuayTicket t, QuayExit choice)
        {
            if (!Current(t) || !Together || (Phase != QuayPhase.Results && Phase != QuayPhase.Quay)) return false;
            if (choice == QuayExit.Leave) return Leave(t);
            if (choice != QuayExit.Home && (choice != QuayExit.Retry || Phase != QuayPhase.Results || First)) return false;
            var member = seats[t.Seat];
            if (member.Vote != QuayExit.None) return false;
            if (Phase == QuayPhase.Quay && (seats[0].Confirmed || seats[1].Confirmed))
            { Cancel(t); return false; }
            member.Vote = choice;
            member.Confirmed = false;
            ++revision;
            var other = seats[1-t.Seat].Vote;
            if (other == QuayExit.None)
            {
                if (choice == QuayExit.Retry) waiting = LoadDeadlineMs;
                return true;
            }
            if (other != choice) return Leave(t);
            if (choice == QuayExit.Retry) return Start();
            Begin(Town);
            return true;
        }

        public bool Disconnect(int seat)
        {
            if ((uint)seat >= 2 || Phase == QuayPhase.Closed || !seats[seat].Online) return false;
            seats[seat].Online = seats[seat].Arrived = false;
            Abort(); // A committed map is never rolled back. No battle state or settlement is reset.
            return true;
        }

        public bool Reconnect(int seat, string playerId)
        {
            if ((uint)seat >= 2 || Phase == QuayPhase.Closed || seats[seat].Online || seats[seat].Id != playerId) return false;
            seats[seat].Online = true;
            Fence();
            return true;
        }

        // Normal exit is a safe-node operation. Host shutdown / P14 timeout instead preserves outstanding receipts.
        public bool Leave(QuayTicket t)
        {
            if (!Current(t) || Phase == QuayPhase.Battle || Phase == QuayPhase.Settlement) return false;
            return Close();
        }

        public bool Close()
        {
            if (Phase == QuayPhase.Closed) return false;
            Abort();
            Phase = QuayPhase.Closed;
            return true;
        }
    }
}
