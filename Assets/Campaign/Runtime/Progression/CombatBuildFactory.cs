using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public sealed class CombatBuildFactory
    {
        private readonly ProgressionCatalog catalog;

        public CombatBuildFactory(ProgressionCatalog catalog)
        {
            this.catalog = catalog;
        }

        internal static int WeaponLevel(GameProfile p, ItemInstance weapon) =>
            p.world.worldFlags.Contains(ProgressionService.ChapterFlag) ? p.weaponForge.level : weapon.enhancement;

        public CombatBuild Create(GameProfile profile)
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
                foreach (var effectId in item.effectIds ?? Array.Empty<string>())
                    effects.Add(catalog.Modifier(effectId));
            }

            var build = new CombatBuild(LearnedSkills(profile)) {
                maxHp = Math.Max(1, hp),
                maxMp = Math.Max(1, mp),
                attackScale = attack / Math.Max(1, catalog.Config.progression[0].baseAttack),
                damageReductionPercent = Math.Max(0, Math.Min(75, defense)),
                cooldownScale = 1f,
            };
            float cooldownReduction = 0;
            float basicMp = 0, basicHighMp = 0, chaseRefund = 0, breakBonus = 0;
            foreach (var modifier in effects)
            {
                float value = Math.Min(Math.Max(0, modifier.value), Math.Max(0, modifier.cap));
                if (modifier.trigger == "Build")
                {
                    if (modifier.operation == "AddMaxHp") build.maxHp = Math.Max(1, build.maxHp + modifier.value);
                    else if (modifier.operation == "AddMaxMp") build.maxMp = Math.Max(1, build.maxMp + modifier.value);
                    else if (modifier.operation == "AddAttack") build.attackScale += modifier.value / Math.Max(1, catalog.Config.progression[0].baseAttack);
                    else if (modifier.operation == "DamageReduction")
                        build.damageReductionPercent = Math.Min(75, build.damageReductionPercent + value);
                    else if (modifier.operation == "DamageTakenPercent")
                        build.damageTakenPercent = Math.Min(modifier.cap, build.damageTakenPercent + value);
                    else if (modifier.operation == "CooldownReductionPercent")
                        cooldownReduction = Math.Min(modifier.cap, cooldownReduction + value);
                }
                else if (modifier.trigger == "BasicHit")
                {
                    if (string.IsNullOrEmpty(modifier.condition))
                        basicMp = Math.Min(modifier.cap, basicMp + value);
                    else if (modifier.condition.StartsWith("HpAbove:", StringComparison.Ordinal))
                    {
                        float threshold;
                        if (!float.TryParse(modifier.condition.Substring("HpAbove:".Length),
                            System.Globalization.NumberStyles.Float,
                            System.Globalization.CultureInfo.InvariantCulture, out threshold)) threshold = 100;
                        build.highHpThresholdPercent = threshold;
                        basicHighMp = Math.Min(modifier.cap, basicHighMp + value);
                    }
                }
                else if (modifier.trigger == "ChaseHit" && modifier.operation == "RefundCooldownMs")
                    chaseRefund = Math.Min(modifier.cap, chaseRefund + value);
                else if (modifier.trigger == "PerfectBlock" && modifier.operation == "EmpowerNextBreakPercent")
                    breakBonus = Math.Min(modifier.cap, breakBonus + value);
            }
            build.cooldownScale = Math.Max(.1f, 1f - cooldownReduction / 100f);
            build.basicHitMpBonus = basicMp;
            build.basicHitHighHpBonus = basicHighMp;
            build.chaseHitCooldownRefundMs = chaseRefund;
            build.perfectBlockBreakBonusPercent = breakBonus;
            return build;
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
