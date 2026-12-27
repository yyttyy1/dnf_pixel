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
            try
            {
                var store = new ProfileStorage(local.StorageDescription).WithCatalog(local.Catalog);
                var disk = store.Load();
                if (disk.Status != ProfileLoadStatus.Current || !disk.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag) ||
                    ProfileCodec.Encode(disk.Profile) != ProfileCodec.Encode(local.Profile)) return false;
                bool firstForRun = disk.Profile.world.claimedWorldRewards.Contains(receipt.ClaimKey);
                if (result == ExpeditionClaim.FirstWin && !firstForRun) return false;

                // The host can retire this receipt only when losing the main file will not
                // also lose its first-win key. A repeat may refer to a different original run.
                bool BackedUp()
                {
                    var copy = new ProfileStorage(store.BackupPath).WithCatalog(local.Catalog).Load();
                    if (copy.Status != ProfileLoadStatus.Current || copy.Profile.classId != disk.Profile.classId ||
                        !copy.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag)) return false;
                    foreach (string claim in disk.Profile.world.claimedWorldRewards)
                        if (claim.StartsWith("expedition.v1.", StringComparison.Ordinal) &&
                            !copy.Profile.world.claimedWorldRewards.Contains(claim)) return false;
                    return true;
                }
                if (!BackedUp())
                {
                    // Reuse the catalog-bound writer's observed-file check. Never replay the
                    // award or write an older in-memory character over another session.
                    store.Save(disk.Profile);
                    if (!BackedUp()) return false;
                }
                var current = store.Load();
                if (current.Status != ProfileLoadStatus.Current ||
                    ProfileCodec.Encode(current.Profile) != ProfileCodec.Encode(disk.Profile)) return false;
                first = firstForRun;
                return true;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException || e is InvalidDataException)
            { return false; }
        }
    }
}
