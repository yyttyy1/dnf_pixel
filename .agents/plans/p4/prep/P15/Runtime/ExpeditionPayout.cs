using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    public enum ExpeditionClaim { Rejected, Retry, FirstWin, AlreadyCompleted }

    public static class ExpeditionPayout
    {
        // confirms is the authority's durable outbox or exact ticket from its accepted snapshot.
        // Never rebuild a ticket from a client event, and never apply the snapshot's old equipment.
        public static ExpeditionClaim Claim(ProgressionService service, ExpeditionOwner owner, string committedTicket,
            Func<ExpeditionOwner, string, bool> confirms)
        {
            var receipt = ExpeditionReceipt.Read(committedTicket);
            if (receipt == null || receipt.Owner.Key != owner?.Key || !owner.Matches(service) || confirms == null)
                return ExpeditionClaim.Rejected;
            try
            {
                if (!confirms(owner, committedTicket)) return ExpeditionClaim.Rejected;
            }
            catch (InvalidDataException) { return ExpeditionClaim.Retry; }
            catch (IOException) { return ExpeditionClaim.Retry; }
            catch (UnauthorizedAccessException) { return ExpeditionClaim.Retry; }

            lock (service)
            {
                var p = service.Profile;
                // Never acknowledge a stale copy or grant from unauthorised, in-memory progress.
                var current = new ProfileStorage(service.StorageDescription).Load();
                if (current.Status != ProfileLoadStatus.Current || ProfileCodec.Encode(current.Profile) != ProfileCodec.Encode(p))
                    return ExpeditionClaim.Retry;
                // The existing solo flag is also the permanent first-win key for this roster file.
                if (p.world.worldFlags.Contains(TrialGate.CompletionFlag)) return ExpeditionClaim.AlreadyCompleted;
                var rules = CampaignTables.Rules.Single();
                if (p.level != rules.RequiredLevel || !p.world.worldFlags.Contains("clear:" + rules.Clear) ||
                    !p.claimedRewards.Contains(rules.ClearReward) || !p.claimedRewards.Contains(rules.CloseReward) ||
                    p.world.claimedWorldRewards.Contains(receipt.ClaimKey)) return ExpeditionClaim.Rejected;
                // No currency, echo pieces, XP, or items. The receipt and ending share the v6 replace.
                bool saved = service.TryCommitAtomic(candidate => {
                    candidate.world.claimedWorldRewards.Add(receipt.ClaimKey);
                    candidate.world.worldFlags.Add(TrialGate.CompletionFlag);
                    return null;
                }, out _);
                return saved ? ExpeditionClaim.FirstWin : ExpeditionClaim.Retry;
            }
        }
    }

    // Optional world interaction, separate from raid rewards. Host chooses the initiating
    // world's service when the interaction opens. Both senders target that one service.
    public sealed class ExpeditionDelivery
    {
        readonly ProgressionService service;
        readonly ExpeditionOwner[] party;
        readonly bool practice;
        public readonly string WorldId;

        public ExpeditionDelivery(ProgressionService world, ExpeditionOwner worldOwner, bool practice,
            params ExpeditionOwner[] seats)
        {
            if (worldOwner == null || !worldOwner.Matches(world) || !ExpeditionOwner.ValidParty(seats) ||
                !seats.Any(s => s.Key == worldOwner.Key)) throw new ArgumentException("交付世界与房主锁定的席位不符");
            service = world;
            WorldId = worldOwner.Key;
            party = (ExpeditionOwner[])seats.Clone();
            this.practice = practice;
        }

        public WorldCode Submit(ExpeditionOwner sender, string worldId, string eventId)
        {
            if (practice || worldId != WorldId || (eventId != "bridge" && eventId != "clock") ||
                !party.Any(s => s.Key == sender?.Key)) return WorldCode.NotFound;
            lock (service)
            {
                // The existing permanent choice survives eviction of the service's 128 recent requests.
                if (service.Profile.world.landmarkChoice == eventId) return WorldCode.DuplicateRequest;
                if (service.ActiveAdventures != 0) return WorldCode.RouteLocked;
                return new WorldService(service).Repair(eventId, "delivery.v1." + worldId + "." + eventId).Code;
            }
        }
    }
}
