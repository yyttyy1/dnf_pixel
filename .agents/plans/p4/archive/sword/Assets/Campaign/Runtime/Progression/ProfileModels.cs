using System;
using System.Collections.Generic;

namespace DnfPixel.Progression
{
    // 保留旧的数字值；旧 Accessory (3) 只在字符串接口映射到 Necklace。
    public enum EquipmentSlot
    {
        Weapon,
        Top,
        Boots,
        Shoulder = 4,
        Bottom,
        Bracelet,
        Necklace,
        Ring,
        SubEquipment,
        MagicStone,
        Earring,
        Belt
    }

    [Serializable]
    public sealed class ItemInstance
    {
        public string instanceId;
        public string itemId;
        public int enhancement;
        public int rank;

        public ItemInstance Clone() => new ItemInstance {
            instanceId = instanceId, itemId = itemId, enhancement = enhancement, rank = rank
        };
    }

    [Serializable]
    public sealed class MaterialStack
    {
        public string itemId;
        public int quantity;
    }

    [Serializable]
    public sealed class RecipeMark
    {
        public string recipeId;
        public string outputInstanceId;
    }

    [Serializable]
    public sealed class EquipmentPreset
    {
        public static readonly IReadOnlyList<string> Slots = Array.AsReadOnly(new[] {
            "weapon", "top", "shoulder", "bottom", "belt", "boots", "bracelet", "necklace",
            "ring", "sub_equipment", "magic_stone", "earring"
        });
        public ForgeSeal frontSeal, backSeal;
        public string id, name, weapon, top, shoulder, bottom, belt, boots, bracelet, necklace,
            ring, sub_equipment, magic_stone, earring;

        // 老 HUD、旧定义、旧档共用同一个实例引用，不另设第十三个槽。
        public string accessory { get => necklace; set => necklace = value; }
        public static string Canonical(string slot) => slot == "accessory" ? "necklace" : slot;

        public bool Contains(string instanceId)
        {
            if (string.IsNullOrEmpty(instanceId)) return false;
            foreach (string slot in Slots) if (Get(slot) == instanceId) return true;
            return false;
        }

        public string Get(string slot)
        {
            switch (Canonical(slot))
            {
                case "weapon": return weapon;
                case "top": return top;
                case "shoulder": return shoulder;
                case "bottom": return bottom;
                case "belt": return belt;
                case "boots": return boots;
                case "bracelet": return bracelet;
                case "necklace": return necklace;
                case "ring": return ring;
                case "sub_equipment": return sub_equipment;
                case "magic_stone": return magic_stone;
                case "earring": return earring;
                default: throw new ArgumentException($"未知装备槽: {slot}", nameof(slot));
            }
        }

        public void Set(string slot, string instanceId)
        {
            switch (Canonical(slot))
            {
                case "weapon": weapon = instanceId; break;
                case "top": top = instanceId; break;
                case "shoulder": shoulder = instanceId; break;
                case "bottom": bottom = instanceId; break;
                case "belt": belt = instanceId; break;
                case "boots": boots = instanceId; break;
                case "bracelet": bracelet = instanceId; break;
                case "necklace": necklace = instanceId; break;
                case "ring": ring = instanceId; break;
                case "sub_equipment": sub_equipment = instanceId; break;
                case "magic_stone": magic_stone = instanceId; break;
                case "earring": earring = instanceId; break;
                default: throw new ArgumentException($"未知装备槽: {slot}", nameof(slot));
            }
        }

        public EquipmentPreset Clone() => (EquipmentPreset)MemberwiseClone(); // 字符串和枚举均可直接复制
    }

    [Serializable]
    public sealed class FacilityState
    {
        public string id, state;

        public FacilityState Clone() => new FacilityState { id = id, state = state };
    }

    [Serializable]
    public sealed class WorldState
    {
        public string landmarkChoice = "unselected";
        public string questStage = "arrival";
        public List<string> worldFlags = new List<string>();
        public List<string> openedRoutes = new List<string>();
        public List<string> teleports = new List<string>();
        public List<string> discoveredEvents = new List<string>();
        public List<string> claimedWorldRewards = new List<string>();
        public List<FacilityState> facilities = new List<FacilityState>();

        public WorldState Clone()
        {
            var copy = new WorldState {
                landmarkChoice = landmarkChoice,
                questStage = questStage,
            };
            copy.worldFlags.AddRange(worldFlags ?? new List<string>());
            copy.openedRoutes.AddRange(openedRoutes ?? new List<string>());
            copy.teleports.AddRange(teleports ?? new List<string>());
            copy.discoveredEvents.AddRange(discoveredEvents ?? new List<string>());
            copy.claimedWorldRewards.AddRange(claimedWorldRewards ?? new List<string>());
            foreach (var facility in facilities ?? new List<FacilityState>())
                copy.facilities.Add(facility.Clone());
            return copy;
        }
    }

    [Serializable]
    public sealed class GameProfile
    {
        public string classId = "swordsman";
        public int level = 1;
        internal EchoLedger echo = new EchoLedger();
        internal MarketBook market = new MarketBook();
        public int experience;
        public const int DefaultCapacity = 24;
        public int inventoryCapacity = DefaultCapacity;
        public long gold;
        public long seed = 20261224;
        public int encounterCounter;
        public int itemSequence;
        public string activePresetId = "build_a";
        public List<string> unlockedSkills = new List<string>();
        public SkillLoadout skillLoadout { get; internal set; } = SkillLoadout.Empty;
        public List<string> unlockedFeatures = new List<string>();
        public List<ItemInstance> inventory = new List<ItemInstance>();
        public List<MaterialStack> materials = new List<MaterialStack>();
        public List<RecipeMark> recipes = new List<RecipeMark>();
        public List<string> claimedRewards = new List<string>();
        public List<string> processedRequestIds = new List<string>();
        public List<EquipmentPreset> presets = new List<EquipmentPreset>();
        public WorldState world = new WorldState();
        public ForgeSeal refining;
        public WeaponForgeState weaponForge = new WeaponForgeState();

        public GameProfile Clone()
        {
            var copy = new GameProfile {
                inventoryCapacity = inventoryCapacity,
                classId = classId, level = level, experience = experience, gold = gold,
                seed = seed, encounterCounter = encounterCounter, itemSequence = itemSequence,
                echo = echo.Clone(),
                market = market.Clone(),
                activePresetId = activePresetId,
                skillLoadout = skillLoadout,
                refining = refining,
                weaponForge = weaponForge.Clone(),
            };
            copy.unlockedSkills.AddRange(unlockedSkills ?? new List<string>());
            copy.unlockedFeatures.AddRange(unlockedFeatures ?? new List<string>());
            copy.claimedRewards.AddRange(claimedRewards ?? new List<string>());
            copy.processedRequestIds.AddRange(processedRequestIds ?? new List<string>());
            foreach (var item in inventory ?? new List<ItemInstance>()) copy.inventory.Add(item.Clone());
            foreach (var material in materials ?? new List<MaterialStack>())
                copy.materials.Add(new MaterialStack { itemId = material.itemId, quantity = material.quantity });
            foreach (var recipe in recipes ?? new List<RecipeMark>())
                copy.recipes.Add(new RecipeMark { recipeId = recipe.recipeId, outputInstanceId = recipe.outputInstanceId });
            foreach (var preset in presets ?? new List<EquipmentPreset>()) copy.presets.Add(preset.Clone());
            copy.world = world == null ? new WorldState() : world.Clone();
            return copy;
        }
    }
}
