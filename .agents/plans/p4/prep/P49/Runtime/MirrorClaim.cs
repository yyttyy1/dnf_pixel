using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

namespace DnfPixel.MirrorHall
{
    // A claim is produced only by the accepted guest view or the host's durable outbox.
    public sealed class MirrorClaim
    {
        readonly ExpeditionOwner owner;
        readonly ExpeditionLedger ledger;
        public readonly string RunId, Ticket;

        internal MirrorClaim(ExpeditionOwner owner, string run, string ticket, ExpeditionLedger ledger)
        { this.owner=owner; RunId=run; Ticket=ticket; this.ledger=ledger; }

        internal static bool Matches(ExpeditionOwner owner, string run, string ticket)
        {
            var row=ExpeditionReceipt.Read(ticket,true);
            return row!=null && row.Owner.Key==owner.Key && row.RunId==run && Guid.TryParseExact(run,"N",out _);
        }

        public bool Confirms(string runId, string characterId, string ticket) =>
            runId==RunId && characterId==owner.CharacterId && ticket==Ticket && Matches(owner,runId,ticket) &&
            (ledger==null || ledger.IsMirror && ledger.Confirms(owner,ticket));

        public SideResult Apply(ProgressionService local, SideStore store)
        {
            if (!owner.Matches(local) || store==null || store.State.CharacterId!=owner.CharacterId)
                return SideResult.Rejected;
            try
            {
                var result=store.FinishPair(RunId,Ticket,Confirms);
                if (result!=SideResult.Applied && result!=SideResult.AlreadyApplied) return result;
                var disk=new ProfileStorage(local.StorageDescription).WithCatalog(local.Catalog).Load();
                if (store.Pending || !store.State.MirrorBadge || disk.Status!=ProfileLoadStatus.Current ||
                    ProfileCodec.Encode(disk.Profile)!=ProfileCodec.Encode(local.Profile)) return SideResult.Retry;
                return result;
            }
            catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)
            { return SideResult.Retry; }
        }

        // For a closed room, use only the original host archive. No award is inferred from a local pending file.
        public static IEnumerable<MirrorClaim> Recover(string journalRoot, ExpeditionOwner owner)
        {
            var journal=new ExpeditionLedger(journalRoot,true);
            foreach (var ticket in journal.Undelivered(owner))
            {
                var row=ExpeditionReceipt.Read(ticket,true);
                if (row!=null && Matches(owner,row.RunId,ticket))
                    yield return new MirrorClaim(owner,row.RunId,ticket,journal);
            }
        }

        public bool CompleteRecovery(ProgressionService service, SideStore store)
        {
            if (ledger==null || !ledger.IsMirror) return false;
            var result=Apply(service,store);
            return (result==SideResult.Applied || result==SideResult.AlreadyApplied) && ledger.Acknowledge(owner,Ticket);
        }
    }
}
