using System;
using System.IO;
using System.Text;
using DnfPixel.Progression;

// Compile in a separate process against the unmodified four-slot encoder + level-cap.
public static class LegacyFixtures
{
    public static void Write(string root)
    {
        var p = new GameProfile { level = 10, itemSequence = 42, activePresetId = "build_b", gold = 702 };
        p.unlockedFeatures.Add("equipment.accessory");
        p.unlockedFeatures.Add("future.feature.untouched");
        p.unlockedSkills.Add("swordsman_basic_attack");
        p.world.landmarkChoice = "clock";
        p.world.worldFlags.Add("legacy.clock");
        p.claimedRewards.Add("floor:1");
        p.processedRequestIds.Add("legacy-request");
        p.materials.Add(new MaterialStack { itemId = "iron_ore", quantity = 13 });
        p.recipes.Add(new RecipeMark { recipeId = "tempered_blade", outputInstanceId = "item_0014" });
        p.inventory.Add(new ItemInstance { instanceId = "item_0001", itemId = "worn_sword" });
        p.inventory.Add(new ItemInstance { instanceId = "item_0014", itemId = "tempered_blade", enhancement = 2 });
        p.inventory.Add(new ItemInstance { instanceId = "item_0015", itemId = "scout_jacket" });
        p.inventory.Add(new ItemInstance { instanceId = "item_0016", itemId = "windstep_boots" });
        p.inventory.Add(new ItemInstance { instanceId = "item_0017", itemId = "echo_charm" });
        p.inventory.Add(new ItemInstance { instanceId = "item_0018", itemId = "echo_charm" });
        p.inventory.Add(new ItemInstance { instanceId = "item_0019", itemId = "duelist_charm" });
        p.presets.Add(new EquipmentPreset { id = "build_a", name = "预设 A", weapon = "item_0014",
            top = "item_0015", boots = "item_0016", accessory = "item_0017" });
        p.presets.Add(new EquipmentPreset { id = "build_b", name = "预设 B", weapon = "item_0014",
            top = "item_0015", boots = "item_0016", accessory = "item_0018" });
        if (!SaveEnvelope.CurrentVersion.Equals(2)) throw new Exception("Expected an actual four-slot v2 writer");
        WriteEnvelope(root, "v0", ProfileCodec.EncodeLegacyV0(p), 0);
        WriteEnvelope(root, "v1", ProfileCodec.EncodeLegacyV1(p), 1);
        WriteEnvelope(root, "v2", ProfileCodec.Encode(p), 2);
        p.level = 90;
        p.unlockedFeatures.Remove("equipment.accessory");
        p.unlockedFeatures.Add("equipment.necklace");
        WriteEnvelope(root, "v2-max", ProfileCodec.Encode(p), 2);
        p.level = 1;
        WriteEnvelope(root, "v2-locked", ProfileCodec.Encode(p), 2);
    }

    private static void WriteEnvelope(string dir, string id, string payload, int version)
    {
        File.WriteAllText(Path.Combine(dir, id + ".json"), SaveEnvelope.Create(payload, version), new UTF8Encoding(false));
    }
}
