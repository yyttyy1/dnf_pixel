using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public sealed partial class CombatBuildFactory
    {
        private readonly ProgressionCatalog catalog;

        public CombatBuildFactory(ProgressionCatalog catalog)
        {
            this.catalog = catalog;
        }

        internal static int WeaponLevel(GameProfile p, ItemInstance weapon) =>
            p.world.worldFlags.Contains(ProgressionService.ChapterFlag) ? p.weaponForge.level : weapon.enhancement;

        static partial void ReverseItem(GameProfile p, string presetId, string itemId,
            List<ModifierDefinition> effects, ref bool replaced);
        static partial void AddRefining(GameProfile p, string presetId, List<ModifierDefinition> effects);

        // 装备卡与战斗都只取该部位实际使用的一面；同件重复配置不叠两次。
        internal static bool AppendItem(GameProfile profile, ProgressionCatalog catalog, ItemDefinition item,
            List<ModifierDefinition> effects)
        {
            bool replaced = false;
            ReverseItem(profile, profile.activePresetId, item.id, effects, ref replaced);
            if (replaced) return true;
            var ids = item.effectIds ?? Array.Empty<string>();
            for (int i = 0; i < ids.Length; ++i)
                if (Array.IndexOf(ids, ids[i]) == i) effects.Add(catalog.Modifier(ids[i]));
            return false;
        }

        public CombatBuild Create(GameProfile profile) => Preview(profile).Build;

        public BuildPreview Preview(GameProfile profile)
        {
            var level = catalog.Level(profile.level);
            var preset = ActivePreset(profile);
            catalog.ValidatePreset(profile, preset);
            float hp = level.baseHp, mp = level.baseMp, attack = level.baseAttack, defense = 0;
            var effects = new List<ModifierDefinition>();
            foreach (var slot in EquipmentPreset.Slots)
            {
                string instanceId = preset.Get(slot);
                if (string.IsNullOrEmpty(instanceId)) continue;
                var instance = Find(profile, instanceId);
                var item = catalog.Item(instance.itemId);
                attack += catalog.AscensionAttack(profile, instance);
                foreach (var stat in item.baseStats ?? Array.Empty<StatModifierData>())
                {
                    if (stat.stat == "MaxHp") hp += stat.value;
                    else if (stat.stat == "MaxMp") mp += stat.value;
                    else if (stat.stat == "Attack") attack += stat.value;
                    else if (stat.stat == "Defense") defense += stat.value;
                }
                if (slot == "weapon")
                {
                    int weaponLevel = WeaponLevel(profile, instance);
                    for (int enhancement = 0; enhancement < weaponLevel; enhancement++)
                        attack += catalog.Enhancement(enhancement).attackBonus;
                }
                AppendItem(profile, catalog, item, effects);
            }
            AddRefining(profile, preset.id, effects);

            var build = new CombatBuild(LearnedSkills(profile)) {
                maxHp = Math.Max(1, hp),
                maxMp = Math.Max(1, mp),
                attackScale = attack / Math.Max(1, catalog.Config.progression[0].baseAttack),
                damageReductionPercent = Math.Max(0, Math.Min(75, defense)),
                cooldownScale = 1f,
            };
            return new BuildPreview(build, effects, Math.Max(1, catalog.Config.progression[0].baseAttack));
        }

        private string[] LearnedSkills(GameProfile profile)
        {
            // 读取不补发；忽略旧档中的未知、跨职业和未到等级的技能。
            var learned = new List<string>();
            foreach (var level in catalog.Config.progression)
            {
                if (level.level > profile.level) break;
                foreach (var token in level.unlocks ?? Array.Empty<string>())
                {
                    if (!token.StartsWith("skill.", StringComparison.Ordinal)) continue;
                    string id = token.Substring("skill.".Length);
                    if (profile.unlockedSkills.Contains(id) && catalog.Config.Skill(id).@class == profile.classId &&
                        !learned.Contains(id)) learned.Add(id);
                }
            }
            return learned.ToArray();
        }

        public static EquipmentPreset ActivePreset(GameProfile profile)
        {
            if (profile.presets != null)
                foreach (var preset in profile.presets)
                    if (preset.id == profile.activePresetId) return preset;
            throw new InvalidOperationException("Active equipment preset is missing");
        }

        public static ItemInstance Find(GameProfile profile, string instanceId)
        {
            if (profile.inventory == null) return null;
            foreach (var item in profile.inventory)
                if (item.instanceId == instanceId) return item;
            return null;
        }
    }
}
