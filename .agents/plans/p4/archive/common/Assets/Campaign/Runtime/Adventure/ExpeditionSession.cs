using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // One authoritative, two-seat formal expedition. The host owns only its own local service.
    // Player and character IDs come from the admitted roster, never a display name or request.
    public sealed class ExpeditionSession : IDisposable
    {
        readonly ExpeditionLink host;
        readonly ProgressionCatalog catalog;
        readonly ProgressionService local;
        readonly ExpeditionOwner[] owners;
        readonly string rules;
        readonly ulong seed;
        readonly ExpeditionLedger ledger;
        readonly ExpeditionDelivery delivery;
        readonly RaidBuildLock lobby;
        readonly RaidBuildSeat[] admitted = new RaidBuildSeat[2];
        readonly string[][] slots = new string[2][];
        string[] pending = new string[2];
        readonly string[] carry = new string[2];
        RaidBuildLock frozen;
        EraserRaid raid;
        int deliveries;
        public QuayParty Party { get; }
        public RaidFrame Frame { get; private set; }
        public int Starts { get; private set; }
        public int Accepted { get; private set; }
        public int Rejected { get; private set; }
        public int Resumes { get; private set; }
        public int SharedRequests { get; private set; }
        public bool JournalBlocked { get; private set; }

        public ExpeditionSession(ExpeditionLink link, string room, string rules, ulong seed, CombatConfig config,
            ProgressionService local, ExpeditionOwner hostOwner, ExpeditionOwner guestOwner, ExpeditionLedger ledger)
        {
            if (!link.Host || link.PlayerId != hostOwner.PlayerId) throw new ArgumentException("非房主席位");
            host = link;
            this.rules = rules;
            this.seed = seed;
            this.local = local;
            this.ledger = ledger;
            owners = new ExpeditionOwner[2];
            owners[host.LocalSeat] = hostOwner;
            owners[host.PeerSeat] = guestOwner;
            catalog = new ProgressionCatalog(config);
            lobby = new RaidBuildLock(catalog, rules, room);
            delivery = new ExpeditionDelivery(local, hostOwner, false, owners);
            Party = new QuayParty(room, owners[0].PlayerId, owners[1].PlayerId, i => admitted[i] != null, Start);
            host.ValidateBuild = Admit;
            host.Capture = () => ExpeditionJson<ExpeditionView>.Write(View(host.PeerSeat));
            host.Step = Advance;
            host.Command = Receive;
            host.GuestOnlineChanged = Online;
        }

        public ExpeditionView Local => View(host.LocalSeat);
        ExpeditionView View(int seat) => new ExpeditionView {
            Quay = Party.Snapshot(seat), Battle = Party.RunId != null ? Frame : null, Slots = admitted[seat]?.Skills,
            Receipt = pending[seat], Undelivered = carry[seat], WorldId = delivery.WorldId, Deliveries = deliveries
        };

        public bool ConfirmsCarry(ExpeditionOwner owner, string token) => Party.Phase == QuayPhase.Lobby &&
            owner.Key == owners[host.LocalSeat].Key && token == carry[host.LocalSeat] && ledger.Confirms(owner, token);

        bool RefreshCarry(int seat)
        {
            try { carry[seat] = ledger.Undelivered(owners[seat]).FirstOrDefault(); return true; }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)
            { return false; }
        }

        public bool Confirms(ExpeditionOwner owner, string ticket) => owner.Key == owners[host.LocalSeat].Key &&
            ticket == pending[host.LocalSeat] && ledger.Confirms(owner, ticket);

        string Admit(int seat, string id, string wire)
        {
            if (owners[seat].PlayerId != id) return "大厅名册与远征席位不一致";
            if (!RefreshCarry(seat)) return "无法读取房主战果，请检查原账簿后重试。";
            if (!lobby.TryEnterWire(seat, id, rules, wire, out var entry, out string why)) return why;
            admitted[seat] = entry;
            return "";
        }

        bool Start(string id)
        {
            if (!lobby.TryFreeze(id, 2, host.LocalSeat, local, out var candidate, out var roster, out _)) return false;
            try
            {
                var jobs = new string[2];
                var builds = new CombatBuild[2];
                for (int seat = 0; seat < 2; seat++)
                {
                    var entry = roster[seat];
                    jobs[seat] = entry.ClassId;
                    builds[seat] = entry.Build;
                    slots[seat] = entry.Skills;
                }
                var next = new EraserRaid(catalog.Config, seed, jobs, builds);
                if (!host.SetRun(id)) return false;
                frozen = candidate;
                raid = next;
                Frame = raid.Snapshot();
                Starts++;
                return true;
            }
            finally { if (frozen != candidate) candidate.Dispose(); }
        }

        void Online(bool connected)
        {
            int peer = host.PeerSeat;
            if (!connected)
            {
                Party.Disconnect(peer);
                raid?.ClearSeat(peer);
                return;
            }
            if (Party.Snapshot(peer).Connected) return;
            if (frozen != null && !frozen.TryResume(peer, host.PeerId, host.RunId, admitted[peer].Fingerprint, out _))
            { host.Leave(); return; }
            if (Party.Reconnect(peer, host.PeerId)) Resumes++;
        }

        void Advance(int a, int b)
        {
            Party.Advance(host.Tick % 3 == 0 ? 9 : 8);
            if (Party.Phase != QuayPhase.Battle) return;
            if (Frame.State == TrialState.Fighting)
            {
                if (!Party.Snapshot(host.PeerSeat).Arrived)
                {
                    if (host.PeerSeat == 0) a = 0;
                    else b = 0;
                }
                raid.Step(ExpeditionIntent.Decode(a, slots[0]), ExpeditionIntent.Decode(b, slots[1]));
                Frame = raid.Snapshot();
                if (Frame.State == TrialState.Fighting) return;
            }
            bool won = Frame.State == TrialState.Cleared;
            if (won)
            {
                // No settlement or ticket exposure until the entire roster is durably recorded.
                if (JournalBlocked && host.Tick % 120 != 0) return;
                JournalBlocked = !RecordBoth();
                if (JournalBlocked) return;
            }
            frozen.Dispose();
            frozen = null;
            Party.Finish(host.RunId, won);
        }

        bool RecordBoth()
        {
            if (!ExpeditionSettlement.CommitPair(ledger, host.RunId, false, Frame.State == TrialState.Cleared,
                owners, out var pair)) return false;
            pending = pair;
            return true;
        }

        void Receive(int seat, string payload)
        {
            if (ExpeditionJson<ExpeditionRequest>.Read(payload, out var req) && req.Ticket.Seat == seat &&
                Party.Current(req.Ticket) && Dispatch(req)) Accepted++;
            else Rejected++;
        }

        bool Dispatch(ExpeditionRequest req)
        {
            var t = req.Ticket;
            int seat = t.Seat;
            switch (req.Action)
            {
                case ExpeditionAction.Travel:
                    if (req.Command == QuayCommand.Ready && carry[seat] != null) return false;
                    if (seat != host.PeerSeat || (req.Command != QuayCommand.Open && req.Command != QuayCommand.Retry))
                        return Party.Dispatch(seat, t, req.Command);
                    if (admitted[seat] == null || req.BuildFingerprint != admitted[seat].Fingerprint) return false;
                    if (Party.Dispatch(seat, t, req.Command)) return true;
                    // A conflicting vote can arrive in the same epoch. Fence it so the guest
                    // learns it may safely release its pending build lock on the next snapshot.
                    if (Party.Current(t) && (Party.Phase == QuayPhase.Quay || Party.Phase == QuayPhase.Results))
                        Party.Cancel(t);
                    return false;
                case ExpeditionAction.ConfirmCarry:
                    return Party.Phase == QuayPhase.Lobby && carry[seat] != null && req.Receipt == carry[seat] &&
                        ledger.Acknowledge(owners[seat], req.Receipt) && RefreshCarry(seat);
                case ExpeditionAction.ConfirmFirst:
                case ExpeditionAction.ConfirmAgain:
                    if (Party.Phase != QuayPhase.Settlement || !Party.Snapshot(seat).Arrived || Party.Snapshot(seat).Settled ||
                        string.IsNullOrEmpty(req.Receipt) || req.Receipt != pending[seat] ||
                        !ledger.Acknowledge(owners[seat], req.Receipt)) return false;
                    if (!Party.Settled(t, req.Action == ExpeditionAction.ConfirmFirst)) return false;
                    pending[seat] = null;
                    return true;
                case ExpeditionAction.RepairBridge:
                    if (Party.Phase != QuayPhase.Lobby) return false;
                    SharedRequests++;
                    var result = delivery.Submit(owners[seat], req.WorldId, "bridge");
                    if (result == WorldCode.Ok) deliveries++;
                    return result == WorldCode.Ok || result == WorldCode.DuplicateRequest;
                default: return false;
            }
        }

        public void Dispose()
        {
            host.Leave();
            Party.Close();
            frozen?.Dispose();
            lobby.Dispose();
        }
    }
}
