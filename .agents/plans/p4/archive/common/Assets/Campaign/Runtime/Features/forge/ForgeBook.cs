using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A book is a read-only view over one profile revision. The service replaces
    // that revision after every successful write, invalidating all old selections.
    internal sealed class ForgeBook
    {
        internal sealed class Entry
        {
            public ItemDefinition Def;
            public ItemInstance[] Bag;
            public ItemInstance Worn;
            public EquipmentSlotData Slot;
            public RecipeDefinition Recipe;
            public string Blocked;
            public int Priority;
            public string Advice;
        }

        internal readonly GameProfile Profile;
        internal readonly EquipmentPreset Preset;
        internal readonly Entry[] Rows;
        readonly ProgressionService service;
        readonly CombatConfig config;

        internal ForgeBook(ProgressionService service)
        {
            this.service = service;
            Profile = service.Profile;
            config = service.Catalog.Config;
            Preset = CombatBuildFactory.ActivePreset(Profile);
            Rows = config.items.Where(x => x.kind == "equipment").Select(Make).ToArray();
        }

        Entry Make(ItemDefinition def)
        {
            var slot = config.equipmentSlots.First(s => s.slot == EquipmentPreset.Canonical(def.slot));
            var row = new Entry {
                Def = def, Slot = slot,
                Recipe = Array.Find(config.recipes, r => r.outputItem == def.id),
                Worn = CombatBuildFactory.Find(Profile, Preset.Get(slot.slot)),
                Bag = Profile.inventory.Where(i => i.itemId == def.id)
                    .OrderByDescending(i => i.rank).ThenByDescending(i => i.enhancement).ToArray()
            };
            service.Catalog.CheckEquipment(Profile,def,slot.slot,out row.Blocked);
            if (row.Blocked != "") row.Advice = row.Blocked;
            else if (row.Bag.Length == 0)
            {
                bool ready = row.Recipe != null && Gate(row,null,null) == null;
                row.Priority = ready ? (row.Worn == null ? 3 : 1) : 0;
                row.Advice = ready ? "材料已齐" : "未收集";
            }
            else if (row.Worn?.instanceId == row.Bag[0].instanceId) row.Advice = "穿戴中";
            else
            {
                var diff = Compare(row,row.Bag[0]);
                bool risk = diff.Any(x => !x.good);
                row.Priority = risk || diff.Count == 0 ? 0 : row.Worn == null ? 5 : 4;
                row.Advice = risk ? "有取舍" : diff.Count == 0 ? "同效" : row.Worn == null ? "补空位" : "可提升";
            }
            return row;
        }

        internal List<(bool good, string caption)> Compare(Entry row, ItemInstance item)
        {
            var changes = new List<(bool,string)>();
            if (!string.IsNullOrEmpty(row.Blocked)) return changes;
            var copy = Profile.Clone();
            if (item == null)
            {
                item = new ItemInstance { instanceId = "preview:" + row.Def.id, itemId = row.Def.id };
                copy.inventory.Add(item);
            }
            CombatBuildFactory.ActivePreset(copy).Set(row.Slot.slot,item.instanceId);
            var factory = new CombatBuildFactory(service.Catalog);
            var a = factory.Create(Profile);
            var b = factory.Create(copy);
            void Add(string name, float delta, string unit = "", bool smaller = false)
            {
                if (Math.Abs(delta) > .001f)
                    changes.Add(((delta > 0) != smaller, SummonGrowth.Caption(Profile,name) + delta.ToString("+0.##;-0.##;0") + unit));
            }
            Add("攻击",(b.attackScale-a.attackScale)*Math.Max(1,config.progression[0].baseAttack));
            Add("生命",b.maxHp-a.maxHp);
            Add("蓝量",b.maxMp-a.maxMp);
            Add("减伤",b.damageReductionPercent-a.damageReductionPercent,"%");
            Add("承伤",b.damageTakenPercent-a.damageTakenPercent,"%",true);
            Add("冷却",(b.cooldownScale-a.cooldownScale)*100,"%",true);
            Add("普攻回蓝",b.basicHitMpBonus-a.basicHitMpBonus);
            Add("高血回蓝",b.basicHitHighHpBonus-a.basicHitHighHpBonus);
            Add("追斩返还",b.chaseHitCooldownRefundMs-a.chaseHitCooldownRefundMs,"ms");
            Add("精挡破势",b.perfectBlockBreakBonusPercent-a.perfectBlockBreakBonusPercent,"%");
            return changes;
        }

        internal string Gate(Entry row, ItemInstance selected, AscensionDefinition step)
        {
            var recipe = row.Recipe;
            if (step == null && recipe == null) return "没有制作配方";
            if ((step?.materialCosts ?? recipe.materialCosts).Any(c => c.itemId == ForgeTrail.Cord)) return "桥钟专用材料";
            if (step != null && (selected == null || selected.itemId != step.item || selected.rank != step.fromRank))
                return "装备阶数已变";
            if (step == null && !recipe.repeatable && Profile.recipes.Exists(x => x.recipeId == recipe.id))
                return "图纸已用";
            int level = step?.requiredLevel ?? row.Def.requiredLevel;
            if (Profile.level < level) return "需要 Lv." + level;
            if (!service.Catalog.HasBlueprint(Profile,step?.unlockFlag ?? recipe.unlockFlag)) return "图纸未解锁";
            if (step == null && Profile.inventory.Count >= Profile.inventoryCapacity) return "背包已满";
            if (step == null && Profile.gold < recipe.goldCost) return "金币不足";
            if (step == null && service.ChapterActive)
                return ForgeTrail.Quote(service, recipe) == null ? "材料不足或预留" : null;
            foreach (var cost in step?.materialCosts ?? recipe.materialCosts)
            {
                if (service.MaterialCount(cost.itemId) < cost.quantity) return "材料不足";
                if (step == null && (recipe.repeatable || row.Bag.Length > 0))
                {
                    service.MaterialBudget(cost.itemId,out _,out int available);
                    if (available < cost.quantity) return "材料已预留";
                }
            }
            return null;
        }

        internal string[] Sources(string id)
        {
            var lines = new List<string>();
            if (id == CharacterClassCatalog.WeaponItemId(Profile.classId)) lines.Add(CharacterClassCatalog.Name(Profile.classId) + "启程时获得");
            foreach (var win in config.firstClears)
            {
                var grant = Array.Find(win.grants, x => x.itemId == id);
                var draw = win.optionalPool == 0 ? null : Array.Find(config.dropTable,
                    x => x.room == win.optionalPool && !x.guarantee && x.entryKind == "item" && x.entry == id);
                if (draw == null && grant == null) continue;
                bool cleared = Profile.world.worldFlags.Contains("clear:" + win.nodeId);
                bool credited = Profile.claimedRewards.Contains(win.rewardId);
                bool backfill = !cleared && credited && CampaignTables.Routes.Any(x =>
                    x.RewardId == win.rewardId && x.GrantMode == "backfill");
                string room = Array.Find(config.chapterRooms, r => r.nodeId == win.nodeId).name;
                string prefix = win.nodeId + "   " + room + "   ";
                string state = cleared ? "已结算" : backfill ? "补打可得" : credited ? "不可再领" : "未结算";
                if (grant != null) lines.Add(prefix + "首通保底 ×" + grant.quantity + "   " + state);
                if (draw != null)
                {
                    float sum = config.dropTable.Where(x => x.room == win.optionalPool && !x.guarantee).Sum(x => x.weight);
                    lines.Add(prefix + $"首通抽取 {100f * draw.weight / sum:0.#}%   " +
                        (cleared ? "已抽取" : backfill ? "补打可抽" : state));
                }
            }
            return lines.ToArray();
        }
    }
}
