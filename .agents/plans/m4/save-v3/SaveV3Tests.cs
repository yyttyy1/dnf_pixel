using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.ClaimPrototype;
using M4.Integration;
using V1 = HistoricalV1;
using V2 = HistoricalV2;

public sealed class SaveV3Tests
{
    private readonly CombatConfig config;
    private readonly RewardRow[] ledger;
    private readonly string dir;
    private const string Unknown = "future.灯\"\\:✨";
    private const long Gold = 9007199254740993L;
    private const long Seed = -9007199254740995L;
    private SaveV3Tests(CombatConfig config, RewardRow[] ledger, string dir)
    {
        this.config = config;
        this.ledger = ledger;
        this.dir = dir;
    }

    private static void Check(bool pass, string detail)
    {
        if (!pass) throw new InvalidOperationException(detail);
    }

    private string FileName(string name) => Path.Combine(dir, name + ".json");
    private ProgressionService Open(string path) => new ProgressionService(config, new ProfileStorage(path));
    private static void Write(string path, string content) => ProfileStorage.WriteComplete(path, Encoding.UTF8.GetBytes(content));
    private static bool Same(string path, string content) => File.ReadAllBytes(path).SequenceEqual(Encoding.UTF8.GetBytes(content));
    private static string Encode(GameProfile p) => ProfileCodec.Encode(p);

    // Use the writers in b716d4a (M2) and 855361f (M3), not the candidate's fixture helpers.
    private static string Historical(int version, int count = 20)
    {
        var p = new V1.GameProfile {
            level = 3, experience = 7, gold = Gold, seed = Seed, itemSequence = count,
            encounterCounter = 5, activePresetId = "build_b"
        };
        p.unlockedSkills.AddRange(new[] { "swordsman_chase", Unknown });
        p.unlockedFeatures.AddRange(new[] { "recipe.tempered_blade", Unknown });
        p.claimedRewards.AddRange(new[] { "floor:1", "floor:2", Unknown });
        p.processedRequestIds.AddRange(new[] { "old:req", Unknown });
        p.materials.Add(new V1.MaterialStack { itemId = "iron_ore", quantity = 17 });
        p.materials.Add(new V1.MaterialStack { itemId = Unknown, quantity = 2 });
        var kinds = new[] { "worn_sword", "scout_jacket", "windstep_boots", "watch_charm", "tempered_blade" };
        for (int n = 1; n <= count; ++n)
            p.inventory.Add(new V1.ItemInstance { itemId = n <= kinds.Length ? kinds[n - 1] : "watch_charm",
                instanceId = "item_" + n.ToString("D4"), enhancement = n == 5 ? 3 : 0 });
        if (version == 0)
        {
            // Coexistence of a missing ID and one already allocated by an earlier migration.
            p.inventory[1].instanceId = null;
            p.inventory[2].instanceId = "migrated_1";
            return V1.SaveEnvelope.Create(V1.ProfileCodec.EncodeLegacyV0(p), 0);
        }
        p.recipes.Add(new V1.RecipeMark { recipeId = "tempered_blade", outputInstanceId = "item_0005" });
        p.recipes.Add(new V1.RecipeMark { recipeId = Unknown, outputInstanceId = "item_0001" });
        p.presets.Add(new V1.EquipmentPreset { id = "build_a", name = "旧甲", weapon = "item_0001" });
        p.presets.Add(new V1.EquipmentPreset { id = "build_b", name = "旧乙", weapon = "item_0005",
            top = "item_0002", boots = "item_0003", accessory = "item_0004" });
        if (version == 1) return V1.SaveEnvelope.Create(V1.ProfileCodec.Encode(p), V1.SaveEnvelope.CurrentVersion);
        var old = V2.ProfileCodec.Decode(V1.ProfileCodec.Encode(p), 1);
        // Historical readers round large numbers through double. The writer itself supports full Int64.
        old.gold = Gold;
        old.seed = Seed;
        old.world.landmarkChoice = "clock";
        old.world.questStage = "saved";
        old.world.worldFlags.AddRange(new[] { "choice:C2-B", "clear:C2-01", Unknown });
        old.world.openedRoutes.Add(Unknown);
        old.world.teleports.Add(Unknown);
        old.world.discoveredEvents.Add(Unknown);
        old.world.claimedWorldRewards.Add(Unknown);
        old.world.facilities.Add(new V2.FacilityState { id = Unknown, state = "lit" });
        return V2.SaveEnvelope.Create(V2.ProfileCodec.Encode(old), V2.SaveEnvelope.CurrentVersion);
    }

    private void CheckRights(GameProfile p, int version)
    {
        Check(p.inventoryCapacity == 42 && p.inventory.Count >= 20 && p.inventory[4].enhancement == 3 &&
            p.inventory.Take(20).All(i => i.rank == 0), "old inventory, enhancement, rank or capacity");
        Check(p.materials.Any(i => i.itemId == Unknown && i.quantity == 2) &&
            p.unlockedSkills.Contains(Unknown) && p.unlockedFeatures.Contains("equipment.accessory"), "unlocks");
        if (version == 0)
        {
            Check(p.inventory[1].instanceId == "migrated_2" && p.inventory[2].instanceId == "migrated_1" &&
                p.presets.All(s => s.weapon == "item_0001") && !p.claimedRewards.Any(), "v0 fabricated rights");
            return;
        }
        Check(p.gold == Gold && p.seed == Seed && p.encounterCounter == 5 && p.unlockedFeatures.Contains(Unknown) &&
            p.claimedRewards.Contains(Unknown) && p.claimedRewards.Contains("floor:2") &&
            p.processedRequestIds.Contains(Unknown) && p.recipes.Any(r => r.recipeId == Unknown) &&
            p.recipes.Any(r => r.outputInstanceId == "item_0005") && p.activePresetId == "build_b", "rights lost");
        var b = p.presets.Single(s => s.id == "build_b");
        Check(b.weapon == "item_0005" && b.top == "item_0002" && b.boots == "item_0003" &&
            b.necklace == "item_0004" && b.accessory == b.necklace && string.IsNullOrEmpty(b.ring), "four-slot mapping");
        var w = p.world;
        if (version == 1) Check(w.landmarkChoice == "unselected" && !w.facilities.Any(), "v1 world defaults");
        else Check(w.landmarkChoice == "clock" && w.questStage == "saved" && w.worldFlags.Contains(Unknown) &&
            w.worldFlags.Contains("choice:C2-B") && w.worldFlags.Contains("clear:C2-01") &&
            w.teleports.Contains(Unknown) && w.discoveredEvents.Contains(Unknown) && w.openedRoutes.Contains(Unknown) &&
            w.claimedWorldRewards.Contains(Unknown) && w.facilities.Any(f => f.id == Unknown && f.state == "lit"),
            "world change or unknown marks lost");
    }

    private void Migrate(int version)
    {
        string path = FileName("legacy-" + version);
        string raw = Historical(version);
        Write(path, raw);
        var service = Open(path);
        CheckRights(service.Profile, version);
        Check(service.Profile.experience == 7 && service.Profile.level == 3 && Same(path, raw) &&
            !File.Exists(path + ".bak"), "read mutated the original or issued XP");
        string before = Encode(service.Profile);
        using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Check(!LegacyBridge.Prepare(service, ledger, out _), "locked migration succeeded");
        Check(before == Encode(service.Profile) && Same(path, raw) && !File.Exists(path + ".bak"), "failed migration leaked");
        Check(LegacyBridge.Prepare(service, ledger, out string why), why);
        Check(Same(path + ".bak", raw), "backup is not the historical original");
        string migrated = File.ReadAllText(path);
        var decoded = SaveEnvelope.Decode(migrated, out int written, out string payload);
        Check(written == 3 && payload == Encode(decoded) && !payload.Contains("\"accessory\":") &&
            payload.Contains("\"necklace\":") && payload.Contains("\"earring\":"), "wrong v3 shape");
        service = Open(path);
        CheckRights(service.Profile, version);
        Check(service.Profile.itemSequence == 20 && service.Profile.experience == (version == 0 ? 7 : 37), "bridge result");
        Check(LegacyBridge.Prepare(service, ledger, out why) && Same(path, migrated) && Same(path + ".bak", raw),
            "repeated credit or repeated save");
        var original = config.dropTable;
        var fixture = new DropTableEntry { room = 88, entryKind = "item", entry = "watch_charm",
            guarantee = true, firstClearOnly = false, quantity = 21 };
        try
        {
            config.dropTable = new[] { fixture };
            Check(service.GrantRoomClear(88, 1, "bulk").Ok, "old archive still limited to 24");
            service = Open(path);
            Check(service.Profile.inventory.Count == 41 && service.Profile.inventoryCapacity == 42, "capacity grew on reload");
            fixture.quantity = 1;
            Check(service.GrantRoomClear(88, 2, "last").Ok, "last available slot denied");
            service = Open(path);
            string full = File.ReadAllText(path);
            Check(service.Profile.inventoryCapacity == 42 && service.Profile.inventory.Count == 42 &&
                service.GrantRoomClear(88, 3, "excess").Code == ProgressionCode.InventoryFull && Same(path, full),
                "full archive grew or recorded a partial grant");
        }
        finally { config.dropTable = original; }
        Console.WriteLine($"PASS v{version} → v3: historical writer, locked rollback, backup bytes, bridge once, rights, 20→41→42, 43 denied");
    }

    private void Capacities()
    {
        Check(Open(FileName("empty")).Profile.inventoryCapacity == 24, "new profile capacity");
        foreach (int version in new[] { 0, 1, 2 })
        {
            var old = SaveEnvelope.Decode(Historical(version, 49), out _, out string payload);
            Check(old.inventoryCapacity == 71 && old.inventory.Count == 49, "oversize archive lost assets");
            var explicitCapacity = ProfileCodec.Decode("{\"inventoryCapacity\":85," + payload.Substring(1), version);
            Check(explicitCapacity.inventoryCapacity == 85, "larger prior capacity reduced");
        }
        Console.WriteLine("PASS capacity: new 24; legacy 49→71; explicit higher 85 kept");
    }

    private string RoundTrip()
    {
        string path = FileName("all-slots");
        var service = Open(path);
        Check(service.TryCommitAtomic(p => {
            service.AddExperience(p, 76433);
            p.seed = long.MinValue;
            p.gold = long.MaxValue;
            p.world.worldFlags.Add("chapter:C1:active");
            p.world.worldFlags.Add("choice:C4-A");
            p.world.worldFlags.Add("clear:C4-04");
            p.claimedRewards.Add("c4_boss");
            p.presets.Add(new EquipmentPreset { id = "build_c", name = "丙" });
            p.activePresetId = "build_c";
            int index = 0;
            foreach (string slot in EquipmentPreset.Slots)
            {
                var item = new ItemInstance { instanceId = "equipped_" + slot, itemId = "fixture_" + slot,
                    rank = index++ % 3, enhancement = slot == "weapon" ? 3 : 0 };
                p.inventory.Add(item);
                p.presets.Last().Set(slot, item.instanceId);
            }
            return null;
        }, out string why), why);
        Check(service.TrySetSkill(InputActionId.SkillSlotF, null, "swordsman_whirlwind", out why), why);
        Check(service.TrySetSkill(InputActionId.SkillSlotG, null, "swordsman_parry", out why), why);
        Check(service.TrySetSkill(InputActionId.SkillSlotH, null, "swordsman_skyfall", out why), why);
        var loaded = Open(path);
        var p = loaded.Profile;
        string raw = File.ReadAllText(path);
        string payload = Encode(p);
        Check(p.gold == long.MaxValue && p.seed == long.MinValue && p.level == 90 && p.activePresetId == "build_c" &&
            Encode(p.Clone()) == Encode(service.Profile) && raw == SaveEnvelope.Create(payload, 3), "v3 clone or disk differs");
        Check(p.skillLoadout.Snapshot(loaded.CreateBuild()).SequenceEqual(new[] {
            "swordsman_whirlwind", "swordsman_parry", "swordsman_skyfall" }), "skill bindings changed");
        Check(EquipmentPreset.Slots.Count == 12 && EquipmentPreset.Slots.All(s => p.presets.Last().Get(s) == "equipped_" + s)
            && p.inventory.Select(i => i.rank).Distinct().Count() == 3 && !payload.Contains("\"accessory\":"), "rank/slots");
        string backup = File.ReadAllText(path + ".bak");
        using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Check(!loaded.TryCommitAtomic(c => { c.inventory[1].rank = 1; c.claimedRewards.Add("late"); return null; },
                out _), "locked write accepted");
        Check(payload == Encode(loaded.Profile) && Same(path, raw) && Same(path + ".bak", backup), "v3 rollback failed");
        Console.WriteLine("PASS v3 → v3: Lv90, 12 slots, 3 presets, rank 0/1/2, F/G/H, chapter flags, Int64, atomic failure");
        return raw;
    }

    private void Recovery(string good)
    {
        SaveEnvelope.Decode(good, out _, out string payload);
        var invalid = new List<string> { "{", good.Replace("c4_boss", "changed"),
            SaveEnvelope.Create(ProfileCodec.EncodeLegacyV1(Open(FileName("source")).Profile), 2),
            SaveEnvelope.Create(payload, 2) };
        foreach (string bad in new[] {
            payload.Replace("\"necklace\":", "\"accessory\":"),
            payload.Replace("\"necklace\":", "\"accessory\":\"\",\"necklace\":"),
            payload.Replace("\"rank\":2", "\"rank\":3"),
            payload.Replace("\"rank\":2", "\"rank\":1.5"),
            payload.Replace(",\"rank\":0", ""),
            payload.Replace("\"inventoryCapacity\":24", "\"inventoryCapacity\":23"),
            payload.Replace("\"inventoryCapacity\":24,", ""),
            payload.Replace("\"ring\":\"equipped_ring\"", "\"ring\":\"equipped_belt\""),
            payload.Replace("\"ring\":\"equipped_ring\"", "\"ring\":\"missing\""),
            payload.Replace("\"reserved.skill.f\"", "\"invalid.slot\""),
            payload.Replace("\"choice:C4-A\"", "\"chapter:C1:active\"") })
        {
            Check(bad != payload, "fixture did not mutate");
            invalid.Add(SaveEnvelope.Create(bad, 3));
        }
        int i = 0;
        foreach (var bad in invalid)
        {
            string path = FileName("bad-" + ++i);
            Write(path, bad);
            Write(path + ".bak", good);
            var service = Open(path);
            Check(service.Profile.level == 90 && Same(path, bad) && Same(path + ".bak", good), "fallback mutated files");
            Check(service.SaveNow(out string why), why);
            Check(Same(path, good) && Same(path + ".bak", good) &&
                Directory.GetFiles(dir, Path.GetFileName(path) + ".rejected-*").Any(f => Same(f, bad)), "discarded bad original " + i);
        }
        string damaged = FileName("damaged-backup");
        Write(damaged, good);
        Write(damaged + ".bak", "damaged");
        Check(Open(damaged).SaveNow(out _) && Directory.GetFiles(dir, Path.GetFileName(damaged) + ".rejected-*")
            .Any(f => Same(f, "damaged")), "damaged backup not retained");
        string future = SaveEnvelope.Create(payload, 4);
        int blocked = 0;
        foreach (var pair in new[] { (future, good), (good, future), ("broken", "also broken"),
            ("{\"format\":\"dnf_pixel_save\",\"version\":4}", good), (future, (string)null), ("bad", (string)null) })
        {
            string path = FileName("blocked-" + ++blocked);
            Write(path, pair.Item1);
            if (pair.Item2 != null) Write(path + ".bak", pair.Item2);
            var service = Open(path);
            string before = Encode(service.Profile);
            Check(!service.SaveNow(out _) && !service.TryCommitAtomic(c => { c.claimedRewards.Add("new"); return null; }, out _),
                "automatic overwrite of blocked archive " + blocked);
            Check(before == Encode(service.Profile) && Same(path, pair.Item1) &&
                (pair.Item2 == null ? !File.Exists(path + ".bak") : Same(path + ".bak", pair.Item2)), "blocked bytes changed");
        }
        Console.WriteLine($"PASS recovery: {i} damaged mains retained, damaged backup retained, {blocked} unsafe writes blocked");
    }

    public static void Run(CombatConfig config, RewardRow[] ledger, string dir)
    {
        var tests = new SaveV3Tests(config, ledger, dir);
        foreach (int v in new[] { 0, 1, 2 }) tests.Migrate(v);
        tests.Capacities();
        tests.Recovery(tests.RoundTrip());
    }
}
