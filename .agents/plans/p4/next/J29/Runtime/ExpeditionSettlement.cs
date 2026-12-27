using System;
using System.IO;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // The E2 host has already converted the connection order to permanent character seats.
    // This boundary never swaps owners when the other character hosts the next room.
    public static class ExpeditionSettlement
    {
        public static bool CommitPair(ExpeditionLedger ledger, string run, bool practice, bool cleared,
            ExpeditionOwner[] seats, out string[] receipts)
        {
            receipts = null;
            if (ledger == null || seats == null || seats.Length != 2 || !ExpeditionOwner.ValidParty(seats)) return false;
            try
            {
                if (!ledger.RecordVictory(run, practice, cleared, seats)) return false;
                var pending = new[] { ledger.Pending(run, seats[0]), ledger.Pending(run, seats[1]) };
                // A partially confirmed old victory is resumed per owner, never as a new battle.
                if (pending[0] == null || pending[1] == null) return false;
                receipts = pending;
                return true;
            }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)
            { return false; }
        }

        // The callback must read the host's durable outbox or the recipient's accepted snapshot.
        // Recovery never receives the original build, and cannot commit a victory on its own.
        public static ExpeditionClaim Resume(ProgressionService local, ExpeditionOwner owner, string ticket,
            Func<ExpeditionOwner, string, bool> confirms)
        {
            if (local == null || owner == null || !owner.Matches(local)) return ExpeditionClaim.Rejected;
            lock (local)
            {
                if (local.ActiveAdventures != 0 || local.Profile.echo.Pending != null) return ExpeditionClaim.Retry;
                return ExpeditionPayout.Claim(local, owner, ticket, confirms);
            }
        }

        // A result enum supplied by a caller is not an ACK. Re-read this seat's main file. The
        // permanent key (not FirstWin vs AlreadyCompleted) also restores the correct return door
        // if a process lost its ACK after recording a first win.
        public static bool TryConfirm(ProgressionService local, string player, string run, string ticket,
            ExpeditionClaim result, out bool first)
        {
            first = false;
            if (local == null || (result != ExpeditionClaim.FirstWin && result != ExpeditionClaim.AlreadyCompleted))
                return false;
            var receipt = ExpeditionReceipt.Read(ticket);
            if (receipt == null || receipt.RunId != run || receipt.Owner.PlayerId != player || !receipt.Owner.Matches(local))
                return false;
            lock (local)
            {
                var disk = new ProfileStorage(local.StorageDescription).Load();
                if (disk.Status != ProfileLoadStatus.Current || !disk.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag) ||
                    ProfileCodec.Encode(disk.Profile) != ProfileCodec.Encode(local.Profile)) return false;
                bool firstForRun = disk.Profile.world.claimedWorldRewards.Contains(receipt.ClaimKey);
                if (result == ExpeditionClaim.FirstWin && !firstForRun) return false;
                first = firstForRun;
                return true;
            }
        }
    }
}
