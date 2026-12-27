using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // Pending exists only while decoding a pre-v4 payload. It is never inferred from shortages.
    public enum ForgeOrigin { New = 0, Pending = 1, Waiting = 2, Active = 3, Settled = 4 }

    [Serializable]
    public sealed class WeaponForgeState
    {
        public int level;
        public bool guaranteed;
        public long salt = BitConverter.ToInt64(Guid.NewGuid().ToByteArray(), 0);
        public List<string> requests = new List<string>(); // permanent; Count is the operation sequence
        public ForgeOrigin origin;
        public int ore, wood, shard;

        internal WeaponForgeState Clone()
        {
            var copy = (WeaponForgeState)MemberwiseClone();
            copy.requests = new List<string>(requests);
            return copy;
        }

        internal void Validate(GameProfile p)
        {
            if (level < 0 || level > 3 || (guaranteed && (level == 0 || level == 3)) ||
                requests == null || requests.Count > 21 || !Enum.IsDefined(typeof(ForgeOrigin), origin) ||
                ore < 0 || wood < 0 || shard < 0 || (origin != ForgeOrigin.Active && (ore | wood | shard) != 0))
                throw new ArgumentException("武器炉阶或旧炉凭单无效");
            if (origin == ForgeOrigin.Pending && (level != 0 || requests.Count != 0))
                throw new ArgumentException("旧炉不能预置强化记录");
            if (origin == ForgeOrigin.New || origin == ForgeOrigin.Pending) return;
            if (p.classId != "swordsman" || !p.world.worldFlags.Contains(ProgressionService.ChapterFlag) ||
                (origin == ForgeOrigin.Active && !LegacyForge.Closed(p)) ||
                (origin == ForgeOrigin.Settled && level != 3))
                throw new ArgumentException("旧炉凭单与角色进度不符");
        }
    }

    public static class LegacyForge
    {
        const string Ore = "iron_ore", Wood = "ash_wood", Shard = "gate_shard";

        internal static bool Closed(GameProfile p) => p.claimedRewards.Contains("c2_q05_close") &&
            p.claimedRewards.Contains("c2_c04_boss") && p.world.worldFlags.Contains("clear:C2-04");

        // Called after v2 floor differentials, inside LegacyBridge's existing transaction.
        internal static void Register(GameProfile p, ProgressionCatalog catalog)
        {
            var forge = p.weaponForge;
            if (forge.origin != ForgeOrigin.Pending) return;
            ProfileCodec.Validate(p);
            catalog.ValidateProgress(p);
            if (p.classId != "swordsman") throw new ArgumentException("旧炉只支持剑士战役");
            int highest = 0;
            foreach (var instance in p.inventory)
            {
                var item = catalog.Item(instance.itemId);
                if (item.kind != "equipment") throw new ArgumentException("背包实例并非装备");
                if (item.slot != "weapon") continue;
                // The v0.71 table has no class column. Whitelist the four swords, never a future staff.
                if (item.id != "worn_sword" && item.id != "watchman_blade" &&
                    item.id != "tempered_blade" && item.id != "gatebreaker_edge")
                    throw new ArgumentException("旧武器职业不符");
                if (catalog.CheckEquipment(p, item, "weapon", out _) == ProgressionCode.Ok)
                    highest = Math.Max(highest, instance.enhancement);
            }
            forge.level = highest; // per-instance enhancement survives as provenance only
            forge.origin = ForgeOrigin.Waiting;
        }

        static bool Required(GameProfile p, RecipeDefinition r) => !r.repeatable &&
            !p.recipes.Exists(m => m.recipeId == r.id) && !p.inventory.Exists(i => i.itemId == r.outputItem);

        static int Amount(MaterialCostData[] costs, string id) => Array.Find(costs, c => c.itemId == id)?.quantity ?? 0;
        static int Stock(GameProfile p, string id) => p.materials.Find(m => m.itemId == id)?.quantity ?? 0;
        static bool Covered(string id) => id == Ore || id == Wood || id == Shard;

        static int Recipes(GameProfile p, ProgressionCatalog c, string id, string except = null)
        {
            int total = 0;
            foreach (var row in c.Config.recipes)
                if (row.id != except && Required(p, row)) total = checked(total + Amount(row.materialCosts, id));
            return total;
        }

        static int Fees(GameProfile p, ProgressionCatalog c, string id)
        {
            int total = 0;
            // The first failure already paid for the next level. Its guaranteed retry has zero cost.
            for (int from = p.weaponForge.level + (p.weaponForge.guaranteed ? 1 : 0); from < 3; ++from)
                total = checked(total + Amount(c.Enhancement(from).materialCosts, id));
            return total;
        }

        static int Due(GameProfile p, ProgressionCatalog c, string id) =>
            Math.Max(0, checked(Recipes(p, c, id) + Fees(p, c, id)) - Stock(p, id));

        // Recompute on every candidate save, including delivery and later first-clear rewards.
        // A voucher can shrink, never grow. Neither the source inventory nor a preview is mutated.
        internal static void Reconcile(GameProfile p, ProgressionCatalog c)
        {
            var f = p.weaponForge;
            if (f.origin != ForgeOrigin.Waiting && f.origin != ForgeOrigin.Active) return;
            if (f.level == 3 && Recipes(p, c, Ore) == 0 && Recipes(p, c, Wood) == 0 && Recipes(p, c, Shard) == 0)
            {
                f.ore = f.wood = f.shard = 0;
                f.origin = ForgeOrigin.Settled;
                return;
            }
            if (!Closed(p)) return;
            bool first = f.origin == ForgeOrigin.Waiting;
            int Balance(string id, int old) => Math.Min(first ? int.MaxValue : old, Due(p, c, id));
            f.ore = Balance(Ore, f.ore);
            f.wood = Balance(Wood, f.wood);
            f.shard = Balance(Shard, f.shard);
            f.origin = ForgeOrigin.Active;
        }

        public static int Credit(GameProfile p, ProgressionCatalog catalog, string itemId)
        {
            var f = p.weaponForge;
            if (f.origin != ForgeOrigin.Active || !Closed(p) || !Covered(itemId)) return 0;
            int cap = itemId == Ore ? f.ore : itemId == Wood ? f.wood : f.shard;
            return Math.Min(cap, Due(p, catalog, itemId));
        }

        // Only the host chooses a recipe ID or the next paid level (null). Never accept caller-supplied prices.
        // The caller still checks unlocks, capacity, gold and duplicate requests, then consumes payable atomically.
        public static bool TryQuote(GameProfile p, ProgressionCatalog catalog, string recipeId, out MaterialCostData[] payable)
        {
            payable = Array.Empty<MaterialCostData>();
            if (p.weaponForge.origin == ForgeOrigin.Pending || !p.world.worldFlags.Contains(ProgressionService.ChapterFlag))
                return false;
            bool enhance = recipeId == null;
            if (enhance && (p.weaponForge.guaranteed || p.weaponForge.level == 3)) return false;
            var recipe = enhance ? null : catalog.Recipe(recipeId);
            if (!enhance && !recipe.repeatable && p.recipes.Exists(m => m.recipeId == recipeId)) return false;
            bool extra = !enhance && !Required(p, recipe);
            var costs = enhance ? catalog.Enhancement(p.weaponForge.level).materialCosts : recipe.materialCosts;
            if (costs == null || costs.Length == 0) return false;
            var seen = new HashSet<string>(StringComparer.Ordinal);
            var bill = new List<MaterialCostData>(costs.Length);
            foreach (var cost in costs)
            {
                string id = cost.itemId;
                if (cost.quantity <= 0 || id == "bell_cord" || !seen.Add(id)) return false;
                int credit = extra ? 0 : Credit(p, catalog, id);
                int available = Stock(p, id);
                if (extra || enhance || credit > 0) available -= Recipes(p, catalog, id, recipeId);
                if (extra && Covered(id)) available -= Fees(p, catalog, id);
                int paid = Math.Min(cost.quantity, Math.Max(0, available));
                if (cost.quantity - paid > credit) return false;
                if (paid > 0) bill.Add(new MaterialCostData { itemId = id, quantity = paid });
            }
            payable = bill.ToArray();
            return true;
        }
    }
}
