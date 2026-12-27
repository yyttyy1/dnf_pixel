using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

// Compile against the unpatched campaign. Synthetic evidence, not a player's save.
public static class G02Replay
{
    public static void Run(CombatConfig cfg, string dir)
    {
        if (SaveEnvelope.CurrentVersion != 3) throw new InvalidOperationException("Expected v3 source");
        string samples = Directory.CreateDirectory(Path.Combine(dir,"sources")).FullName;
        void Source(string name, GameProfile p, int version = 3)
        {
            string payload = version == 2 ? ProfileCodec.EncodeLegacyV2(p) : ProfileCodec.Encode(p);
            File.WriteAllText(Path.Combine(samples,name+".json"), SaveEnvelope.Create(payload, version), new UTF8Encoding(false));
        }
        var original = new ProgressionService(cfg, new ProfileStorage(Path.Combine(dir,"never-written.json"))).Profile;
        original.level = 3;
        original.inventory[0].enhancement = 1;
        original.inventory.Add(new ItemInstance { itemId="watchman_blade", instanceId="item_0002", enhancement=2 });
        original.itemSequence = 2;
        original.claimedRewards.Add("floor:1");
        Source("v2", original, 2);

        var p = original.Clone();
        p.presets.Add(new EquipmentPreset { id="build_c", name="C" });
        p.claimedRewards.Clear();
        p.world.worldFlags.Add(ProgressionService.ChapterFlag);
        p.world.worldFlags.Add("choice:C2-A");
        foreach (var row in CampaignTables.Ledger.TakeWhile(x=>x.RewardId!="c2_q05_close").Where(x=>x.Required==1))
        {
            p.claimedRewards.Add(row.RewardId);
            if (row.Trigger.StartsWith("clear:") && row.Trigger != "clear:C1-03") p.world.worldFlags.Add(row.Trigger);
        }
        p.level = 34;
        foreach (var key in new [] { "recipe.ashguard_mail", "recipe.tempered_blade", "weapon.enhancement.3" })
            if (!p.unlockedFeatures.Contains(key)) p.unlockedFeatures.Add(key);
        p.inventory[0].enhancement = 0;
        p.inventory[1].enhancement = 1;
        p.materials.Add(new MaterialStack { itemId="iron_ore", quantity=6 });
        p.materials.Add(new MaterialStack { itemId="ash_wood", quantity=2 });
        // Pick a reproducible input whose two paid stages both fail. Never mutate the migrated state.
        using (var sha = SHA256.Create())
        {
            for (p.seed = 100; p.seed < 10000; ++p.seed)
            {
                var salt = BitConverter.ToInt64(sha.ComputeHash(Encoding.UTF8.GetBytes(ProfileCodec.Encode(p))), 0);
                if (!DeterministicRng.Chance(unchecked(salt + 2*104729L), .75f) &&
                    !DeterministicRng.Chance(unchecked(salt + 3*104729L), .5f)) break;
            }
        }
        if (p.seed == 10000) throw new InvalidOperationException("Missing double failure sample");
        Source("before-close",p);
        p.claimedRewards.Add("c2_q05_close");
        p.level = 35;
        p.materials.Clear();
        for (int tier=0; tier<=3; tier++)
        {
            p.inventory[0].enhancement = Math.Max(0,tier-1);
            p.inventory[1].enhancement = tier;
            Source("tier"+tier,p);
        }
        var invalid = p.Clone();
        invalid.classId = "summoner";
        Source("wrong-class",invalid);
        invalid = p.Clone();
        invalid.inventory[1].itemId = "unknown_sword";
        Source("unknown",invalid);
        invalid = p.Clone();
        invalid.world.worldFlags.Remove("clear:C2-04");
        Source("missing-clear", invalid);
        invalid = p.Clone();
        invalid.claimedRewards.Remove("c2_c04_boss");
        Source("missing-boss", invalid);
        var held = p.Clone();
        held.inventory.Add(new ItemInstance { instanceId="item_0003", itemId="tempered_blade", enhancement=1 });
        held.inventory.Add(new ItemInstance { instanceId="item_0004", itemId="ashguard_mail" });
        held.itemSequence=4;
        held.recipes.Add(new RecipeMark { recipeId="ashguard_mail", outputInstanceId="item_0004" });
        Source("owned",held);
        held.materials.Add(new MaterialStack { itemId="iron_ore", quantity=3 });
        held.materials.Add(new MaterialStack { itemId="ash_wood", quantity=3 });
        Source("extra",held);
    }
}
