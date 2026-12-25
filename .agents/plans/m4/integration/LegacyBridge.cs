using System;
using System.Globalization;
using System.Linq;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;

namespace M4.Integration
{
    // Candidate only: run on explicit chapter entry BEFORE exposing ChapterClaims.
    // Prices here are the historical M2/M3 values, not the live drop table.
    public static class LegacyBridge
    {
        public static bool Prepare(ProgressionService service, RewardRow[] ledger, out string error)
        {
            if (!Pending(service.Profile)) { error = null; return true; }
            return service.TryCommitAtomic(p => {
                p.itemSequence = LastItem(p);
                void Credit(string trigger, int paid)
                {
                    var row = ledger.Single(r => r.Trigger == trigger);
                    if (p.claimedRewards.Contains(row.RewardId)) return;
                    if (row.XP < paid) throw new InvalidOperationException("Review migration: " + trigger);
                    service.AddExperience(p, row.XP - paid);
                    p.claimedRewards.Add(row.RewardId);
                }
                void Cleared(int floor, string trigger, int paid)
                {
                    if (!p.claimedRewards.Contains("floor:" + floor)) return;
                    Credit(trigger, paid);
                    if (!p.world.worldFlags.Contains(trigger)) p.world.worldFlags.Add(trigger);
                }
                Cleared(1, "clear:C1-01", 60);
                Cleared(2, "clear:C1-02", 90);
                Cleared(3, "clear:C1-04", 120);
                if (p.world.discoveredEvents.Contains(WorldService.HiddenEventId)) Credit("resolve:C1-H1", 0);
                return null;
            }, out error);

            bool Pending(GameProfile p)
            {
                bool Unpaid(string key) => !p.claimedRewards.Contains(ledger.Single(r => r.Trigger == key).RewardId);
                bool Floor(int n, string key) => p.claimedRewards.Contains("floor:" + n) &&
                    (Unpaid(key) || !p.world.worldFlags.Contains(key));
                return p.itemSequence != LastItem(p) || Floor(1, "clear:C1-01") || Floor(2, "clear:C1-02") ||
                    Floor(3, "clear:C1-04") || (p.world.discoveredEvents.Contains(WorldService.HiddenEventId) && Unpaid("resolve:C1-H1"));
            }
        }

        private static int LastItem(GameProfile p)
        {
            int last = p.itemSequence;
            foreach (var item in p.inventory)
                if (item.instanceId.StartsWith("item_", StringComparison.Ordinal) &&
                    int.TryParse(item.instanceId.Substring(5), NumberStyles.None, CultureInfo.InvariantCulture, out int id))
                    last = Math.Max(last, id);
            return last;
        }
    }
}
