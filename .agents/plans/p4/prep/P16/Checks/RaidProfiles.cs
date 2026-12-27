using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // In-memory integration fixture only. No storage access, no Main, no dependency on P16 runtime.
    public static class RaidProfiles
    {
        public static GameProfile Create(ProgressionCatalog catalog, string classId, string presetId)
        {
            CharacterClassCatalog.Require(classId);
            var local = new ProgressionCatalog(SummonGrowth.Project(catalog.Config, classId));
            var p = new GameProfile { classId = classId, level = ProgressionCatalog.MaxLevel, seed = 103 };
            p.weaponForge.salt = 19;
            p.world.worldFlags.AddRange(new[] { ProgressionService.ChapterFlag, "choice:C2-A", "choice:C3-A", "choice:C4-A" });
            foreach (var r in CampaignTables.Ledger.Where(r => r.Required == 1))
            {
                p.claimedRewards.Add(r.RewardId);
                if (r.Kind == "encounter") p.world.worldFlags.Add(r.Trigger);
            }
            foreach (var row in local.Config.progression)
                foreach (var token in row.unlocks ?? Array.Empty<string>())
                    if (token.StartsWith("skill.", StringComparison.Ordinal)) p.unlockedSkills.Add(token.Substring(6));
                    else if (!p.unlockedFeatures.Contains(token)) p.unlockedFeatures.Add(token);

            // G09: starter, three guaranteed pieces and fourteen recipes, no optional drop.
            void Add(string itemId, string recipe = null)
            {
                string id = "p16_" + (++p.itemSequence).ToString(CultureInfo.InvariantCulture);
                p.inventory.Add(new ItemInstance { instanceId = id, itemId = itemId });
                if (recipe != null) p.recipes.Add(new RecipeMark { recipeId = recipe, outputInstanceId = id });
            }
            Add(CharacterClassCatalog.WeaponItemId(classId));
            foreach (var drop in local.Config.firstClears.SelectMany(r => r.grants))
                if (local.Item(drop.itemId).kind == "equipment") Add(drop.itemId);
            foreach (var r in local.Config.recipes) Add(r.outputItem, r.id);
            foreach (var plan in FixedOutfit.Plans)
            {
                p.presets.Add(new EquipmentPreset { id = plan.Id });
                if (plan.Fit(p, local, null, out var reason) != ProgressionCode.Ok) throw new ArgumentException(reason);
            }
            p.activePresetId = presetId switch { "A" => "build_a", "B" => "build_b", "C" => "build_c", _ => presetId };
            var build = new CombatBuildFactory(local).Create(p);
            foreach (var id in p.unlockedSkills)
            {
                var key = p.skillLoadout.PreferredEmptySlot(id, build);
                if (key == InputActionId.None) continue;
                string why = p.skillLoadout.Change(key, null, id, build, out var next);
                if (why != null) throw new ArgumentException(why);
                p.skillLoadout = next;
            }
            ProfileCodec.Validate(p);
            local.ValidateProgress(p);
            return p;
        }
    }
}
