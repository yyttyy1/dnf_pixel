using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public sealed class ProgressionCatalog
    {
        public const int MaxLevel = 50;
        public readonly CombatConfig Config;
        private readonly Dictionary<string, EquipmentSlotData> slots =
            new Dictionary<string, EquipmentSlotData>(StringComparer.Ordinal);

        public ProgressionCatalog(CombatConfig config)
        {
            Config = config ?? throw new ArgumentNullException(nameof(config));
            if (config.progression == null || config.progression.Length != MaxLevel)
                throw new ArgumentException($"Expected {MaxLevel} progression rows", nameof(config));
            long total = 0;
            for (int level = 1; level <= MaxLevel; level++)
            {
                var row = config.progression[level - 1];
                if (row == null || row.level != level ||
                    (level == MaxLevel ? row.expToNext != 0 : row.expToNext <= 0))
                    throw new ArgumentException($"Invalid progression at level {level}", nameof(config));
                total += row.expToNext;
            }
            if (total > int.MaxValue) throw new ArgumentException("Total XP exceeds Int32", nameof(config));
            foreach (var row in config.equipmentSlots ?? Array.Empty<EquipmentSlotData>())
            {
                if (row == null || string.IsNullOrEmpty(row.slot) || slots.ContainsKey(row.slot) ||
                    row.level < 1 || row.level > MaxLevel || (row.level > 1 && string.IsNullOrEmpty(row.unlock)))
                    throw new ArgumentException("Invalid equipment slot", nameof(config));
                if (!string.IsNullOrEmpty(row.unlock) && !Array.Exists(Level(row.level).unlocks ?? Array.Empty<string>(),
                    flag => flag == row.unlock)) throw new ArgumentException("Missing slot unlock: " + row.slot);
                slots.Add(row.slot, row);
            }
            if (slots.Count != EquipmentPreset.Slots.Count) throw new ArgumentException("Expected twelve equipment slots");
            foreach (string slot in EquipmentPreset.Slots)
                if (!slots.ContainsKey(slot)) throw new ArgumentException("Missing slot: " + slot);
        }

        public bool TrySlot(string slot, out EquipmentSlotData row) =>
            slots.TryGetValue(EquipmentPreset.Canonical(slot) ?? "", out row);

        // 仅供 v0–2 迁移调用；按旧等级恢复槽位权限，不发装备或重放其他解锁。
        public void BackfillLegacySlots(GameProfile profile)
        {
            foreach (string slot in EquipmentPreset.Slots)
            {
                var row = slots[slot];
                if (profile.level >= row.level && !string.IsNullOrEmpty(row.unlock) &&
                    !profile.unlockedFeatures.Contains(row.unlock)) profile.unlockedFeatures.Add(row.unlock);
            }
        }

        public ProgressionCode CheckEquipment(GameProfile profile, ItemDefinition item, string slot, out string reason)
        {
            if (!TrySlot(slot, out var row) || item.kind != "equipment" ||
                EquipmentPreset.Canonical(item.slot) != row.slot)
            {
                reason = "装备槽不匹配";
                return ProgressionCode.InvalidSlot;
            }
            if (row.slot == "weapon" && !CharacterClassCatalog.CanUseWeapon(profile.classId, item.id))
            {
                reason = "该武器不适用于" + CharacterClassCatalog.Name(profile.classId);
                return ProgressionCode.Locked;
            }
            int required = Math.Max(item.requiredLevel, row.level);
            if (profile.level < required)
            {
                reason = $"需要 Lv.{required}";
                return ProgressionCode.LevelTooLow;
            }
            if (!string.IsNullOrEmpty(row.unlock) && !profile.unlockedFeatures.Contains(row.unlock) &&
                !(row.slot == "necklace" && profile.unlockedFeatures.Contains("equipment.necklace")))
            {
                reason = row.name + "槽尚未解锁";
                return ProgressionCode.Locked;
            }
            reason = "";
            return ProgressionCode.Ok;
        }

        public void ValidatePreset(GameProfile profile, EquipmentPreset preset)
        {
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (string slot in EquipmentPreset.Slots)
            {
                string id = preset.Get(slot);
                if (string.IsNullOrEmpty(id)) continue;
                if (!seen.Add(id)) throw new ArgumentException("Duplicate instance in preset: " + preset.id);
                var instance = CombatBuildFactory.Find(profile, id);
                if (instance == null) throw new ArgumentException("Missing preset instance: " + id);
                if (CheckEquipment(profile, Item(instance.itemId), slot, out string reason) != ProgressionCode.Ok)
                    throw new ArgumentException($"{preset.id}/{slot}: {reason}");
            }
        }

        public CharacterLevelData Level(int level)
        {
            if (level < 1 || level > MaxLevel) throw new ArgumentException($"Unknown character level: {level}");
            return Config.progression[level - 1];
        }

        public void ValidateProgress(GameProfile profile)
        {
            CharacterClassCatalog.Require(profile.classId);
            foreach (string skill in profile.unlockedSkills)
                if (Config.Skill(skill).@class != profile.classId)
                    throw new ArgumentException("技能与角色职业不符：" + skill);
            foreach (var item in profile.inventory)
                if (item.rank != 0) AscensionAttack(profile, item);
            int threshold = Level(profile.level).expToNext;
            if (profile.experience < 0 || (threshold == 0 ? profile.experience != 0 : profile.experience >= threshold))
                throw new ArgumentException($"Invalid experience at level {profile.level}");
            foreach (var preset in profile.presets) ValidatePreset(profile, preset);
            if (profile.skillLoadout != SkillLoadout.Empty)
                profile.skillLoadout.Validate(new CombatBuildFactory(this).Create(profile).HasUnlockedSkill);
        }

        // 勘察补领的 RewardId 只说明已领经验。实战图纸只由对应节点的 clear 标志证明。
        public bool HasBlueprint(GameProfile profile, string flag)
        {
            if (string.IsNullOrEmpty(flag)) return true;
            foreach (var row in Config.firstClears ?? Array.Empty<FirstClearDefinition>())
                if (Array.IndexOf(row.blueprints ?? Array.Empty<string>(), flag) >= 0)
                    return profile.world.worldFlags.Contains("clear:" + row.nodeId);
            foreach (var level in Config.progression)
                if (Array.IndexOf(level.unlocks ?? Array.Empty<string>(), flag) >= 0)
                    return profile.level >= level.level && profile.unlockedFeatures.Contains(flag);
            return false;
        }

        public AscensionDefinition Ascension(string id)
        {
            foreach (var row in Config.ascensions ?? Array.Empty<AscensionDefinition>())
                if (row.id == id) return row;
            throw new ArgumentException("未知升阶工艺：" + id);
        }

        internal int AscensionAttack(GameProfile profile, ItemInstance item)
        {
            int bonus = 0;
            for (int rank = 0; rank < item.rank; rank++)
            {
                var step = Array.Find(Config.ascensions ?? Array.Empty<AscensionDefinition>(),
                    row => row.item == item.itemId && row.fromRank == rank);
                if (step == null || step.toRank != rank + 1 || profile.level < step.requiredLevel ||
                    !HasBlueprint(profile, step.unlockFlag))
                    throw new ArgumentException("装备阶数与进度不符：" + item.instanceId);
                bonus = checked(bonus + step.attackDelta);
            }
            return bonus;
        }

        public ItemDefinition Item(string id)
        {
            foreach (var item in Config.items ?? Array.Empty<ItemDefinition>())
                if (item.id == id) return item;
            throw new ArgumentException($"Unknown item: {id}");
        }

        public RecipeDefinition Recipe(string id)
        {
            foreach (var row in Config.recipes ?? Array.Empty<RecipeDefinition>())
                if (row.id == id) return row;
            throw new ArgumentException($"Unknown recipe: {id}");
        }

        public ModifierDefinition Modifier(string id)
        {
            foreach (var row in Config.modifiers ?? Array.Empty<ModifierDefinition>())
                if (row.id == id) return row;
            throw new ArgumentException($"Unknown modifier: {id}");
        }

        public DungeonRoomDefinition Dungeon(int layer)
        {
            foreach (var row in Config.dungeons ?? Array.Empty<DungeonRoomDefinition>())
                if (row.layer == layer) return row;
            throw new ArgumentException($"Unknown dungeon layer: {layer}");
        }

        public EnhancementDefinition Enhancement(int fromLevel)
        {
            foreach (var row in Config.enhancements ?? Array.Empty<EnhancementDefinition>())
                if (row.fromLevel == fromLevel) return row;
            throw new ArgumentException($"Unknown enhancement level: {fromLevel}");
        }
    }
}
