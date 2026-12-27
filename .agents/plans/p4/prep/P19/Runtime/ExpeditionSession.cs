using System;
using System.IO;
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
        readonly string[] loadouts = new string[2];
        readonly string[][] slots = new string[2][];
        readonly string[] pending = new string[2];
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
            owners = new[] { hostOwner, guestOwner };
            catalog = new ProgressionCatalog(config);
            lobby = new RaidBuildLock(catalog, rules, room);
            delivery = new ExpeditionDelivery(local, hostOwner, false, owners);
            Party = new QuayParty(room, hostOwner.PlayerId, guestOwner.PlayerId, i => admitted[i] != null, Start);
            host.ValidateBuild = Admit;
            host.Capture = () => ExpeditionJson<ExpeditionView>.Write(View(1));
            host.Step = Advance;
            host.Command = Receive;
            host.GuestOnlineChanged = Online;
        }

        public ExpeditionView Local => View(0);
        ExpeditionView View(int seat) => new ExpeditionView {
            Quay = Party.Snapshot(seat), Battle = Party.RunId != null ? Frame : null, Slots = admitted[seat]?.Skills,
            Receipt = pending[seat], WorldId = delivery.WorldId, Deliveries = deliveries
        };

        public bool Confirms(ExpeditionOwner owner, string ticket) => owner.Key == owners[0].Key &&
            ticket == pending[0] && ledger.Confirms(owner, ticket);

        string Admit(int seat, string id, string wire)
        {
            if (owners[seat].PlayerId != id) return "大厅名册与远征席位不一致";
            if (!lobby.TryEnterWire(seat, id, rules, wire, out var entry, out string why)) return why;
            admitted[seat] = entry;
            loadouts[seat] = wire;
            return "";
        }

        bool Start(string id)
        {
            var candidate = new RaidBuildLock(catalog, rules, id);
            try
            {
                var jobs = new string[2];
                var builds = new CombatBuild[2];
                for (int seat = 0; seat < 2; seat++)
                {
                    if (!candidate.TryEnterWire(seat, owners[seat].PlayerId, rules, loadouts[seat], out var entry, out _) ||
                        entry.Fingerprint != admitted[seat].Fingerprint) return false;
                    jobs[seat] = entry.ClassId;
                    builds[seat] = entry.Build;
                    slots[seat] = entry.Skills;
                }
                if (!candidate.BindLocal(0, local) || !candidate.Seal(2)) return false;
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
            if (!connected)
            {
                Party.Disconnect(1);
                raid?.ClearSeat(1);
                return;
            }
            if (Party.Snapshot(1).Connected) return;
            if (frozen != null && !frozen.TryResume(1, host.PeerId, host.RunId, admitted[1].Fingerprint, out _))
            { host.Leave(); return; }
            if (Party.Reconnect(1, host.PeerId)) Resumes++;
        }

        void Advance(int a, int b)
        {
            Party.Advance(host.Tick % 3 == 0 ? 9 : 8);
            if (Party.Phase != QuayPhase.Battle) return;
            if (Frame.State == TrialState.Fighting)
            {
                if (!Party.Snapshot(1).Arrived) b = 0;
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
            try
            {
                if (!ledger.RecordVictory(host.RunId, false, true, owners)) return false;
                var a = ledger.Pending(host.RunId, owners[0]);
                var b = ledger.Pending(host.RunId, owners[1]);
                if (a == null || b == null) return false;
                pending[0] = a;
                pending[1] = b;
                return true;
            }
            catch (Exception ex) when (ex is IOException || ex is InvalidDataException || ex is UnauthorizedAccessException)
            { return false; }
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
                case ExpeditionAction.Travel: return Party.Dispatch(seat, t, req.Command);
                case ExpeditionAction.ConfirmFirst:
                case ExpeditionAction.ConfirmAgain:
                    if (Party.Phase != QuayPhase.Settlement || !Party.Snapshot(seat).Arrived ||
                        string.IsNullOrEmpty(req.Receipt) || req.Receipt != pending[seat] ||
                        !ledger.Acknowledge(owners[seat], req.Receipt)) return false;
                    pending[seat] = null;
                    return Party.Settled(t, req.Action == ExpeditionAction.ConfirmFirst);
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
