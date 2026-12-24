using System;
using System.Collections.Generic;

namespace DnfPixel.Progression
{
    // 正式十二槽先保留数据语义；M2 UI 与校验只开放前四个槽。
    public enum EquipmentSlot
    {
        Weapon,
        Top,
        Boots,
        Accessory,
        Head,
        Bottom,
        Bracelet,
        Necklace,
        Ring,
        SubEquipment,
        MagicStone,
        Earring
    }

    [Serializable]
    public sealed class ItemInstance
    {
        public string instanceId;
        public string itemId;
        public int enhancement;

        public ItemInstance Clone() => new ItemInstance {
            instanceId = instanceId, itemId = itemId, enhancement = enhancement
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
        public string id, name, weapon, top, boots, accessory;

        public string Get(string slot)
        {
            if (slot == "weapon") return weapon;
            if (slot == "top") return top;
            if (slot == "boots") return boots;
            if (slot == "accessory") return accessory;
            throw new ArgumentException($"M2 未开放装备槽: {slot}", nameof(slot));
        }

        public void Set(string slot, string instanceId)
        {
            if (slot == "weapon") weapon = instanceId;
            else if (slot == "top") top = instanceId;
            else if (slot == "boots") boots = instanceId;
            else if (slot == "accessory") accessory = instanceId;
            else throw new ArgumentException($"M2 未开放装备槽: {slot}", nameof(slot));
        }

        public EquipmentPreset Clone() => new EquipmentPreset {
            id = id, name = name, weapon = weapon, top = top, boots = boots, accessory = accessory
        };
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
        public int experience;
        public long gold;
        public long seed = 20261224;
        public int encounterCounter;
        public int itemSequence;
        public string activePresetId = "build_a";
        public List<string> unlockedSkills = new List<string>();
        public List<string> unlockedFeatures = new List<string>();
        public List<ItemInstance> inventory = new List<ItemInstance>();
        public List<MaterialStack> materials = new List<MaterialStack>();
        public List<RecipeMark> recipes = new List<RecipeMark>();
        public List<string> claimedRewards = new List<string>();
        public List<string> processedRequestIds = new List<string>();
        public List<EquipmentPreset> presets = new List<EquipmentPreset>();
        public WorldState world = new WorldState();

        public GameProfile Clone()
        {
            var copy = new GameProfile {
                classId = classId, level = level, experience = experience, gold = gold,
                seed = seed, encounterCounter = encounterCounter, itemSequence = itemSequence,
                activePresetId = activePresetId,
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
