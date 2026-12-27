using System;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace DnfPixel.Expedition
{
    // Test harness only. Use a new private root per synthetic player; never a live roster.
    public static class ExpeditionFixture
    {
        static string PathFor(string isolatedRoot, ExpeditionOwner owner)
        {
            if (string.IsNullOrWhiteSpace(isolatedRoot)) throw new ArgumentException(nameof(isolatedRoot));
            return Path.Combine(Path.GetFullPath(isolatedRoot), owner.CharacterId == "default" ? "" :
                Path.Combine("Characters", owner.CharacterId), "save.json");
        }

        public static ProgressionService Open(CombatConfig config, string isolatedRoot, ExpeditionOwner owner,
            string classId, GameProfile profile = null)
        {
            string path = PathFor(isolatedRoot, owner);
            if (File.Exists(path)) return Reload(config, isolatedRoot, owner, classId);
            if (File.Exists(path + ".bak")) throw new IOException("fixture backup already exists");
            var store = new ProfileStorage(path);
            var service = new ProgressionService(config, store, classId);
            GameProfile p = profile?.Clone() ?? service.Profile.Clone();
            if (p.classId != classId) throw new ArgumentException("fixture class mismatch");
            if (profile == null)
            {
                p.world.worldFlags.AddRange(new[] { ProgressionService.ChapterFlag, "choice:C2-A", "choice:C3-B", "choice:C4-A" });
                foreach (var row in CampaignTables.Ledger)
                {
                    if (row.Required != 1) continue;
                    service.AddExperience(p, row.XP);
                    p.claimedRewards.Add(row.RewardId);
                    if (row.Kind == "encounter") p.world.worldFlags.Add(row.Trigger);
                }
                p.materials.Add(new MaterialStack { itemId = WorldService.KeyMaterial, quantity = 1 });
            }
            service.Catalog.ValidateProgress(p);
            store.Save(p);
            return Reload(config, isolatedRoot, owner, classId);
        }

        public static ProgressionService Reload(CombatConfig config, string isolatedRoot, ExpeditionOwner owner,
            string classId)
        {
            var store = new ProfileStorage(PathFor(isolatedRoot, owner));
            if (store.Load().Status != ProfileLoadStatus.Current) throw new IOException("missing/invalid fixture");
            return new ProgressionService(config, store, classId);
        }
    }
}
