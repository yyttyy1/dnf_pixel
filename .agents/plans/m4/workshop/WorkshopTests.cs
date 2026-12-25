using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.ClaimPrototype;
using M4.Integration;
using Code = DnfPixel.Progression.ProgressionCode;
using V1 = HistoricalV1;
using V2 = HistoricalV2;

public static class WorkshopTests
{
    public static void Run(CombatConfig data, string dir, RewardRow[] ledger, Dictionary<string, string>[] sets)
    {
        config = data;
        root = dir;
        Reserve();
        Craft();
        Gates();
        Presets(sets);
        Legacy(ledger);
    }

    static CombatConfig config;
    static string root;
    static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
    static string FileAt(string name) => Path.Combine(root, name + ".json");
    static ProgressionService Open(string name) => new ProgressionService(config, new ProfileStorage(FileAt(name)));
    static void Save(ProgressionService service) => Check(service.SaveNow(out string why), why);
    static string Data(string path) => File.Exists(path) ? Convert.ToBase64String(File.ReadAllBytes(path)) : "-";

    static void Reject(ProgressionService service, Code code, Func<ProgressionResult> action)
    {
        var before = service.Profile;
        string path = service.StorageDescription, disk = Data(path), backup = Data(path + ".bak");
        string payload = ProfileCodec.Encode(before);
        var result = action();
        Check(!result.Ok && result.Code == code && result.Item == null, code + " expected: " + result.Message);
        Check(service.Profile == before && ProfileCodec.Encode(service.Profile) == payload &&
              Data(path) == disk && Data(path + ".bak") == backup, "Failure mutated state: " + code);
    }

    static ItemInstance Crafted(ProgressionResult result)
    {
        Check(result.Ok && result.Item != null && result.Code == Code.Ok, result.Message);
        return result.Item;
    }

    static void Stock(GameProfile p, string id, int qty)
    {
        var stack = p.materials.Find(x => x.itemId == id);
        if (stack == null) p.materials.Add(stack = new MaterialStack { itemId = id });
        stack.quantity += qty;
    }

    static void Pack(GameProfile p, string id) => p.inventory.Add(new ItemInstance {
        instanceId = "item_" + (++p.itemSequence).ToString("D4"), itemId = id
    });

    // Assemble input snapshots only. No optional drop, survey payout or gameplay entry point.
    static ProgressionService Snapshot(string name, int level, params string[] actualWins)
    {
        var service = Open(name);
        var p = service.Profile;
        service.AddExperience(p, config.progression.Take(level - 1).Sum(r => r.expToNext));
        Check(p.level == level, "Fixture level");
        p.world.worldFlags.Add(ProgressionService.ChapterFlag);
        foreach (var node in actualWins)
        {
            var row = config.firstClears.Single(r => r.nodeId == node);
            p.world.worldFlags.Add("clear:" + node);
            foreach (var grant in row.grants)
                if (service.Catalog.Item(grant.itemId).kind == "material") Stock(p, grant.itemId, grant.quantity);
                else for (int i = 0; i < grant.quantity; i++) Pack(p, grant.itemId);
        }
        Save(service);
        return service;
    }

    static void Budget(ProgressionService service, string id, int held, int free)
    {
        service.MaterialBudget(id, out int actualHeld, out int actualFree);
        Check(actualHeld == held && actualFree == free, id + ": " + actualHeld + "/" + actualFree);
    }

    static void Gates()
    {
        var s = Snapshot("steps", 49, "C2-03", "C3-03");
        var id = Crafted(s.Craft("forge_steel", "steel")).instanceId;
        Reject(s, Code.LevelTooLow, () => s.Ascend(id, "rift_temper", "first"));
        s.AddExperience(s.Profile, s.LevelData.expToNext);
        s.Profile.world.worldFlags.Remove("clear:C3-03");
        s.Profile.claimedRewards.Add("c3_c03_clear");
        s.Profile.unlockedFeatures.Add("ascend.rift_temper");
        Save(s);
        Reject(s, Code.NotFound, () => s.Ascend("rail_shoulders", "rift_temper", "first"));
        Reject(s, Code.InvalidSlot, () => s.Ascend("item_0001", "rift_temper", "first"));
        Reject(s, Code.Locked, () => s.Ascend(id, "moon_temper", "skip"));
        Reject(s, Code.Locked, () => s.Ascend(id, "rift_temper", "first"));
        s.Profile.world.worldFlags.Add("clear:C3-03");
        Stock(s.Profile, "rift_salt", -1);
        Reject(s, Code.MaterialsInsufficient, () => s.Ascend(id, "rift_temper", "first"));
        Stock(s.Profile, "rift_salt", 1);
        while (s.Profile.inventory.Count < s.Profile.inventoryCapacity) Pack(s.Profile, "worn_sword");
        Save(s);
        using (File.Open(FileAt("steps") + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Reject(s, Code.SaveFailed, () => s.Ascend(id, "rift_temper", "first"));
        var attempts = new ProgressionResult[2];
        Parallel.For(0, 2, i => attempts[i] = s.Ascend(id, "rift_temper", "first"));
        Check(attempts.Count(r => r.Ok) == 1 && attempts.Count(r => r.Code == Code.DuplicateRequest) == 1,
              "Concurrent repeated request");
        s = Open("steps");
        Check(s.MaterialCount("rift_salt") == 0 && s.Profile.inventory.Count == 24, "Full bag step");
        Reject(s, Code.LevelTooLow, () => s.Ascend(id, "moon_temper", "second"));
        s.AddExperience(s.Profile, config.progression.Where(r => r.level >= 50 && r.level < 80).Sum(r => r.expToNext));
        Stock(s.Profile, "moon_quartz", 4);
        Reject(s, Code.Locked, () => s.Ascend(id, "moon_temper", "second"));
        s.Profile.world.worldFlags.Add("clear:C4-03");
        Save(s);
        using (File.Open(FileAt("steps") + ".writer", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Reject(s, Code.SaveFailed, () => s.Ascend(id, "moon_temper", "second"));
        Check(Crafted(s.Ascend(id, "moon_temper", "second")).rank == 2, "At Lv80");
        var invalid = s.Profile.Clone();
        invalid.inventory.First(i => i.itemId == "worn_sword").rank = 1;
        bool rejected = false;
        try { s.Catalog.ValidateProgress(invalid); } catch (ArgumentException) { rejected = true; }
        Check(rejected, "Unconfigured weapon rank accepted");
        Console.WriteLine("PASS Lv49/50 and 80 gates, clear-only, wrong/skip, shortage, full-bag ascension, .tmp/.writer rollback, concurrent retry");
    }

    static void Presets(Dictionary<string, string>[] sets)
    {
        var nodes = config.firstClears.Select(r => r.nodeId).Where(n => n != "C1-02" && n != "C1-03").ToArray();
        var s = Snapshot("builds", 90, nodes);
        s.Profile.presets.Add(new EquipmentPreset { id = "build_c", name = "fixture C" });
        foreach (var recipe in config.recipes) Crafted(s.Craft(recipe.id, "make:" + recipe.id));
        var p = s.Profile;
        Check(p.inventory.Count == 18 && p.recipes.Count == 14, "Guaranteed inventory");
        string id = p.inventory.Single(i => i.itemId == "rail_shoulders").instanceId;
        var indexes = p.inventory.ToDictionary(i => i.itemId, i => i.instanceId);
        var builds = p.presets.Select(x => x.id).ToArray();
        for (int i = 0; i < 3; i++)
        {
            Check(s.SwitchPreset(builds[i]).Ok, "Switch preset");
            foreach (var slot in EquipmentPreset.Slots)
                Check(s.Equip(indexes[sets[i][slot]], slot).Ok, "Equip " + slot);
        }
        var weapon = indexes["gatebreaker_edge"];
        Check(s.Enhance(weapon, 1, "plus").EnhancementSucceeded, "+1 before ascent");
        int seq = s.Profile.itemSequence;
        void Compare(int rank, int bonus)
        {
            s = Open("builds");
            var z = s.Profile;
            Check(z.itemSequence == seq && z.inventory.Count == 18 && z.recipes.Count == 14 &&
                  z.recipes.Single(m => m.recipeId == "forge_steel").outputInstanceId == id &&
                  CombatBuildFactory.Find(z, weapon).enhancement == 1 && z.presets.All(t => t.shoulder == id) &&
                  CombatBuildFactory.Find(z, id).rank == rank && CombatBuildFactory.Find(z, id).enhancement == 0,
                  "Instance, mark, rank or enhancement changed");
            Check(z.presets.SelectMany(t => EquipmentPreset.Slots.Select(t.Get)).Distinct().Count() == 16,
                  "16 shared equipment instances");
            foreach (var build in builds)
            {
                Check(s.SwitchPreset(build).Ok, "Preset");
                float before = s.CreateBuild().attackScale;
                Check(s.Unequip("shoulder").Ok, "Unequip");
                float delta = (before - s.CreateBuild().attackScale) * config.progression[0].baseAttack;
                Check(Math.Abs(delta - bonus) < .001f, build + " attack delta " + delta);
                Check(s.Equip(id, "shoulder").Ok, "Restore");
            }
        }
        Compare(0, 12);
        Crafted(s.Ascend(id, "rift_temper", "first"));
        Compare(1, 32);
        Reject(s, Code.DuplicateRequest, () => s.Ascend(id, "moon_temper", "first"));
        Reject(s, Code.Locked, () => s.Ascend(id, "rift_temper", "repeat"));
        Crafted(s.Ascend(id, "moon_temper", "second"));
        Compare(2, 62);
        Reject(s, Code.Locked, () => s.Ascend(id, "moon_temper", "again"));
        Check(s.MaterialCount("rift_salt") == 0 && s.MaterialCount("moon_quartz") == 0, "Ascent debit");
        Console.WriteLine("PASS guaranteed-only 14 recipes, 18 items, three full builds sharing 16, " + id + " +12/+32/+62; weapon +1 intact");
    }

    static string OldEnvelope(int version)
    {
        var p = new V1.GameProfile { level = 9, itemSequence = 20 };
        for (int i = 1; i <= 20; i++) p.inventory.Add(new V1.ItemInstance {
            instanceId = "item_" + i.ToString("D4"), itemId = "worn_sword", enhancement = i == 1 ? 2 : 0
        });
        foreach (var id in new[] { "build_a", "build_b" })
            p.presets.Add(new V1.EquipmentPreset { id = id, name = id, weapon = "item_0001" });
        p.claimedRewards.Add("floor:3");
        p.materials.Add(new V1.MaterialStack { itemId = "gate_shard", quantity = 1 });
        p.materials.Add(new V1.MaterialStack { itemId = "tower_seal", quantity = 1 });
        if (version == 0) return V1.SaveEnvelope.Create(V1.ProfileCodec.EncodeLegacyV0(p), 0);
        string payload = V1.ProfileCodec.Encode(p);
        if (version == 1) return V1.SaveEnvelope.Create(payload, 1);
        var v2 = V2.ProfileCodec.Decode(payload, 1);
        v2.world.landmarkChoice = "bridge";
        return V2.SaveEnvelope.Create(V2.ProfileCodec.Encode(v2), 2);
    }

    static void Legacy(RewardRow[] ledger)
    {
        for (int version = 0; version <= 2; version++)
        {
            string name = "legacy-" + version;
            string raw = OldEnvelope(version);
            File.WriteAllText(FileAt(name), raw);
            var s = Open(name);
            Check(s.Profile.inventory.All(i => i.rank == 0) && s.Profile.inventoryCapacity == 42 &&
                s.Profile.inventory.Count == 20 && s.Profile.presets.Count == 2, "Legacy capacity/rank");
            Reject(s, Code.Locked, () => s.Craft("echo_charm", "echo"));
            Check(File.ReadAllText(FileAt(name)) == raw, "Legacy eagerly written");
            Check(LegacyBridge.Prepare(s, ledger, out string error), error);
            Check(File.ReadAllText(FileAt(name) + ".bak") == raw, "Missing legacy backup");
            if (version == 0) Reject(s, Code.Locked, () => s.Craft("echo_charm", "echo"));
            else Crafted(s.Craft("echo_charm", "echo"));
            var edge = Crafted(s.Craft("gatebreaker_edge", "edge"));
            s = Open(name);
            Reject(s, Code.DuplicateRequest, () => s.Craft("gatebreaker_edge", "edge"));
            Check(CombatBuildFactory.Find(s.Profile, edge.instanceId).rank == 0 &&
                s.Profile.presets.All(p => p.weapon == "item_0001") && s.Profile.presets.Count == 2 &&
                CombatBuildFactory.Find(s.Profile, "item_0001").enhancement == 2 &&
                s.Profile.inventoryCapacity == 42 && s.MaterialCount("gate_shard") == 0 &&
                (version != 2 || s.Profile.world.landmarkChoice == "bridge"), "Old inventory/route changed");
        }
        Console.WriteLine("PASS historical v0/1/2, 20 -> 42 frozen slots, evidence only after LegacyBridge, weapon +2 and both presets retained");
    }

    static void Reserve()
    {
        var s = Snapshot("reserve", 9, "C1-01", "C1-04");
        string id = s.Profile.inventory[0].instanceId;
        Budget(s, "iron_ore", 6, 0); Budget(s, "ash_wood", 5, 0); Budget(s, "gate_shard", 1, 0);
        Reject(s, Code.MaterialsInsufficient, () => s.Enhance(id, 1, "plus"));
        Crafted(s.Craft("tempered_blade", "blade"));
        Budget(s, "iron_ore", 4, 0); Budget(s, "ash_wood", 4, 0);
        Pack(s.Profile, "ashguard_mail"); // Optional drop frees only its own 3/2.
        Budget(s, "iron_ore", 1, 3); Budget(s, "ash_wood", 2, 2);
        Check(s.Enhance(id, 1, "plus").EnhancementSucceeded, "Surplus unavailable");
        Reject(s, Code.MaterialsInsufficient, () => s.Craft("ashguard_mail", "extra"));
        long hit = Enumerable.Range(1, 100).First(seed => DeterministicRng.Chance(seed, .75f));
        Check(s.Enhance(id, hit, "two").EnhancementSucceeded, "Surplus +2");
        Stock(s.Profile, "iron_ore", 2);
        Save(s);
        Reject(s, Code.MaterialsInsufficient, () => s.Enhance(id, 1, "three"));
        Crafted(s.Craft("gatebreaker_edge", "edge"));
        Stock(s.Profile, "gate_shard", 1);
        long miss = Enumerable.Range(1, 100).First(seed => !DeterministicRng.Chance(seed, .5f));
        Check(s.Enhance(id, miss, "three").Code == Code.EnhancementFailed, "Expected paid +3 miss");
        Reject(s, Code.DuplicateRequest, () => s.Enhance(id, miss, "three"));
        Budget(s, "iron_ore", 1, 0); Budget(s, "ash_wood", 2, 0);
        Crafted(s.Craft("reckless_boots", "boots"));
        Check(s.MaterialCount("bell_cord") == 1 && s.MaterialCount("gate_shard") == 0, "Quest cord / shard");
        Console.WriteLine("PASS 6/5/1 protected; owned gear releases 3/2; surplus +1,+2 and paid +3 miss; cord intact");
    }

    static void Craft()
    {
        var low = Snapshot("low", 5, "C1-04");
        Reject(low, Code.LevelTooLow, () => low.Craft("gatebreaker_edge", "gate"));
        var s = Snapshot("gate", 6);
        Stock(s.Profile, "tower_seal", 1); Stock(s.Profile, "gate_shard", 1);
        s.Profile.claimedRewards.Add("c1_c04_boss");
        s.Profile.unlockedFeatures.Add("recipe.echo_charm");
        while (s.Profile.inventory.Count < s.Profile.inventoryCapacity) Pack(s.Profile, "worn_sword");
        Save(s);
        Reject(s, Code.Locked, () => s.Craft("echo_charm", "echo"));
        Reject(s, Code.InventoryFull, () => s.Craft("gatebreaker_edge", "gate"));
        s.Profile.inventory.RemoveAt(s.Profile.inventory.Count - 1);
        Save(s);
        using (File.Open(FileAt("gate") + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Reject(s, Code.SaveFailed, () => s.Craft("gatebreaker_edge", "gate"));
        var old = Open("gate");
        var edge = Crafted(s.Craft("gatebreaker_edge", "gate"));
        Check(edge.itemId == "gatebreaker_edge" && s.MaterialCount("gate_shard") == 0, "No-blueprint recipe");
        Reject(old, Code.SaveFailed, () => old.Craft("gatebreaker_edge", "stale"));
        s = Open("gate");
        Reject(s, Code.DuplicateRequest, () => s.Craft("gatebreaker_edge", "gate"));
        Reject(s, Code.AlreadyCrafted, () => s.Craft("gatebreaker_edge", "other"));
        s.Profile.inventory.RemoveAt(1);
        s.Profile.world.worldFlags.Add("clear:C1-04");
        Crafted(s.Craft("echo_charm", "echo"));
        Check(s.MaterialCount("tower_seal") == 0, "One seal");
        Console.WriteLine("PASS Lv5/6, receipt and feature insufficient, no-blueprint edge, full bag, locked .tmp, stale writer, reload");
    }
}
