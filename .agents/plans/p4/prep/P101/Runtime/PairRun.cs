using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.P101
{
    // Equivalent to the host's Start/Advance/RecordBoth boundary with local command
    // tapes. The caller cannot submit a frame, a cleared flag, or a seed at payout.
    internal sealed class PairRun
    {
        readonly ExpeditionOwner[] seats;
        readonly string run;
        readonly ulong seed;
        readonly EraserRaid battle;
        readonly string[][] slots;
        readonly bool practice;

        internal PairRun(CombatConfig config, Guid runId, ulong seed, ExpeditionOwner[] owners,
            RaidBuildSeat[] roster, bool practice = false)
        {
            if (runId == Guid.Empty || !ExpeditionOwner.ValidParty(owners) || owners.Length != 2 ||
                roster?.Length != 2 || owners[0].PlayerId != roster[0].PlayerId || owners[1].PlayerId != roster[1].PlayerId)
                throw new ArgumentException("fixed pair required");
            seats = (ExpeditionOwner[])owners.Clone();
            run = runId.ToString("N");
            this.seed = seed;
            this.practice = practice;
            slots = roster.Select(x => x.Skills).ToArray();
            battle = new EraserRaid(config, seed, roster.Select(x => x.ClassId).ToArray(), roster.Select(x => x.Build).ToArray());
        }

        internal RaidFrame Frame => battle.Snapshot();
        internal void Step(RaidPress a, RaidPress b)
        {
            RaidPress Input(RaidPress p, int i) => ExpeditionIntent.Decode(ExpeditionIntent.Encode(p, slots[i]), slots[i]);
            battle.Step(Input(a, 0), Input(b, 1));
        }

        internal WinStamp[] Publish(ExpeditionLedger ledger, bool synthetic = false)
        {
            var end = Frame;
            if (!synthetic || practice || end.State != TrialState.Cleared || end.BossHp != 0 || end.Step != 5 ||
                !ExpeditionSettlement.CommitPair(ledger, run, false, true, seats, out var tickets)) return null;
            return seats.Select((owner, i) => new WinStamp(owner, run, unchecked((long)seed), tickets[i])).ToArray();
        }

        // Selection by (run,owner) in the authority's retained outbox precedes this call.
        // A ticket on its own has no seed. Never infer one from a reconnecting lobby.
        internal static bool Confirm(WinStamp stamp, ExpeditionLedger ledger, ExpeditionOwner owner,
            ProgressionService service, string ticket, out ExpeditionClaim claim)
        {
            claim = ExpeditionClaim.Rejected;
            var receipt = ExpeditionReceipt.Read(ticket);
            if (receipt == null || ticket != stamp.Ticket || receipt.Owner.Key != owner.Key ||
                receipt.RunId != stamp.Share.Id || !ledger.Confirms(owner, ticket)) return false;
            claim = ExpeditionSettlement.Resume(service, owner, ticket, ledger.Confirms);
            return ExpeditionSettlement.TryConfirm(service, owner.PlayerId, receipt.RunId, ticket, claim, out _);
        }
    }
}
