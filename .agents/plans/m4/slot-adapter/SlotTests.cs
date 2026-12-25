using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

public static class SlotTests
{
    private static void Check(bool ok, string reason)
    {
        if (!ok) throw new InvalidOperationException(reason);
    }

    private static void Reject(Action action, string reason)
    {
        try { action(); }
        catch (ArgumentException) { return; }
        throw new InvalidOperationException(reason);
    }

    private static ProgressionService Open(CombatConfig config, string path) =>
        new ProgressionService(config, new ProfileStorage(path));

    private static string Items(GameProfile p) => string.Join(";", p.inventory.Select(x =>
        x.instanceId + ":" + x.itemId + ":" + x.enhancement));

    private static string Id(GameProfile p, string key) => p.inventory.Single(i => i.itemId == key).instanceId;

    private static void Legacy(CombatConfig config, string tree)
    {
        foreach (string name in new[] { "v0", "v1", "v2", "v2-max" })
        {
            string path = Path.Combine(tree, name + ".json");
            var before = File.ReadAllBytes(path);
            var raw = SaveEnvelope.Decode(File.ReadAllText(path), out int version, out string legacy);
            var service = Open(config, path);
            var p = service.Profile;
            Check(before.SequenceEqual(File.ReadAllBytes(path)), name + ": changed file on read");
            Check(p.presets.Count == 2 && p.inventory.Count == 7 && Items(p) == Items(raw), name + ": instances");
            Check(p.inventory[1].enhancement == 2 && p.materials.Single().quantity == 13, name + ": inventory");
            Check(p.level == (name == "v2-max" ? 90 : 10), name + ": level lost");
            foreach (var slot in config.equipmentSlots.Where(r => !string.IsNullOrEmpty(r.unlock)))
                Check(p.unlockedFeatures.Contains(slot.unlock) == (p.level >= slot.level), name + ": " + slot.slot);
            Check(!p.unlockedFeatures.Any(s => s.StartsWith("recipe.")), name + ": unrelated unlock granted");
            if (version == 0)
            {
                Check(p.presets.All(r => r.weapon == "item_0001" && string.IsNullOrEmpty(r.necklace)),
                    "v0 invented a necklace or lost starter");
            }
            else
            {
                Check(legacy.Contains("\"accessory\":") && !legacy.Contains("\"necklace\":"), "not legacy");
                Check(p.activePresetId == "build_b" && p.presets[0].necklace == "item_0017" &&
                      p.presets[1].necklace == "item_0018" && p.presets.All(r => r.weapon == "item_0014" &&
                      r.top == "item_0015" && r.boots == "item_0016" && r.Get("accessory") == r.necklace),
                      name + ": active preset, slots or same-definition IDs lost");
                Check(p.itemSequence == 42 && p.gold == 702 && p.recipes.Single().outputInstanceId == "item_0014" &&
                    p.processedRequestIds.Single() == "legacy-request" && p.claimedRewards.Single() == "floor:1" &&
                    p.unlockedFeatures.Contains("future.feature.untouched"), name + ": unrelated state lost");
                var build = service.CreateBuild();
                Check(build.maxMp == service.LevelData.baseMp + 35 && build.basicHitHighHpBonus == 6 &&
                    Math.Abs(build.attackScale - (service.LevelData.baseAttack + 13) / config.progression[0].baseAttack) < .001f,
                    name + ": alias doubled stats or changed enhancement");
            }
            if (version == 2) Check(p.world.landmarkChoice == "clock" && p.world.worldFlags.Single() == "legacy.clock", name);
            var snapshot = ProfileCodec.Encode(p);
            Check(service.SaveNow(out var why), why);
            var reread = Open(config, path);
            SaveEnvelope.Decode(File.ReadAllText(path), out int now, out string saved);
            Check(now == 3 && saved == snapshot && saved.Contains("\"necklace\":") &&
                !saved.Contains("\"accessory\":") && before.SequenceEqual(File.ReadAllBytes(path + ".bak")) &&
                ProfileCodec.Encode(reread.Profile) == snapshot, name + ": upgrade/backup/reload");
            if (version != 0)
            {
                Check(reread.Equip("item_0019", "accessory").Ok && reread.Profile.presets[0].necklace == "item_0017" &&
                    reread.Profile.presets[1].necklace == "item_0019", "old equipment command changed the wrong slot");
                Check(reread.Unequip("accessory").Ok && reread.CreateBuild().perfectBlockBreakBonusPercent == 0 &&
                    Items(reread.Profile) == Items(raw), "legacy unequip lost an instance or left effects");
            }
        }
        string locked = Path.Combine(tree, "v2-locked.json");
        File.Copy(Path.Combine(tree, "v2.json.bak"), locked + ".bak");
        Check(Open(config, locked).LoadMessage.Contains("回退"), "low level legacy preset bypassed check");
        Console.WriteLine("PASS four-slot v0/v1/v2, max-level alias, no drops, old bytes backed up and v3 reload");
    }

    // Synthetic owned instances only. No drop, claim, craft or enhancement action.
    private static ProgressionService Fixture(CombatConfig config, string path, int level)
    {
        var service = Open(config, path);
        var p = service.Profile;
        service.AddExperience(p, config.progression.Take(level - 1).Sum(x => x.expToNext));
        Check(p.level == level, "fixture level");
        foreach (var preset in p.presets) preset.weapon = null;
        foreach (var item in config.items.Where(r => r.kind == "equipment" && r.id != "worn_sword"))
            p.inventory.Add(new ItemInstance { itemId = item.id, instanceId = "owned_" + (++p.itemSequence) });
        Check(p.inventory.Count == 20 && p.inventory.Count <= ProgressionService.InventoryCapacity, "fixture overflow");
        Check(service.SaveNow(out var why), why);
        return service;
    }

    private static void Gates(CombatConfig config, string tree)
    {
        int locked = 0;
        foreach (var slot in config.equipmentSlots)
        {
            var definition = config.items.First(x => x.slot == slot.slot && x.requiredLevel == slot.level);
            var service = Fixture(config, Path.Combine(tree, slot.slot + ".json"), slot.level);
            var p = service.Profile;
            string id = Id(p, definition.id);
            if (slot.level > 1)
            {
                ++locked;
                Check(p.unlockedFeatures.Contains(slot.unlock), slot.slot + ": missing unlock");
                p.level--;
                Check(service.Equip(id, slot.slot, "gate").Code == ProgressionCode.LevelTooLow, slot.slot + ": too early");
                // The real first items match their slot threshold. Simulate a stale lower
                // requiredLevel so the slot gate must independently reject the instance.
                int actual = definition.requiredLevel;
                try
                {
                    definition.requiredLevel = 1;
                    Check(service.Equip(id, slot.slot, "gate").Code == ProgressionCode.LevelTooLow,
                        slot.slot + ": stale definition bypassed slot");
                }
                finally { definition.requiredLevel = actual; }
                p.level++;
                p.unlockedFeatures.Remove(slot.unlock);
                Check(service.Equip(id, slot.slot, "gate").Code == ProgressionCode.Locked, slot.slot + ": no flag");
                if (slot.slot == "necklace") p.unlockedFeatures.Add("equipment.necklace");
                else p.unlockedFeatures.Add(slot.unlock);
            }
            Check(service.Equip(id, slot.slot, "gate").Ok, slot.slot + ": threshold or duplicate request");
            Check(service.Equip(id, slot.slot, "gate").Code == ProgressionCode.DuplicateRequest, "request lost");
            Check(service.Unequip(slot.slot).Ok && !service.Profile.presets[0].Contains(id), slot.slot + ": remove");
            if (slot.slot == "shoulder")
                Check(service.Equip(Id(p, "rail_shoulders"), "shoulder").Code == ProgressionCode.LevelTooLow,
                    "Lv.30 shoulder entered at Lv.10");
        }
        Check(locked == 9, "missing level checks");
        Console.WriteLine("PASS 12 equip/unequip boundaries, 9 level and feature locks, stronger item gate and request retry");
    }

    private static void AssertBuild(ProgressionService service, Dictionary<string,string> spec)
    {
        int N(string k) => spec.TryGetValue(k, out string value) ? int.Parse(value) : 0;
        var build = service.CreateBuild();
        var level = service.LevelData;
        float attack = (level.baseAttack + N("Attack")) / service.Catalog.Config.progression[0].baseAttack;
        Check(build.maxHp == level.baseHp + N("MaxHp") && build.maxMp == level.baseMp + N("MaxMp") &&
            Math.Abs(build.attackScale - attack) < .001f && build.damageReductionPercent == N("Defense") &&
            build.damageTakenPercent == N("DamageTakenPercent") && build.basicHitMpBonus == N("RestoreMp") &&
            build.basicHitHighHpBonus == N("RestoreMpHpAbove:70") &&
            build.highHpThresholdPercent == (N("RestoreMpHpAbove:70") == 0 ? 0 : 70) &&
            build.chaseHitCooldownRefundMs == N("RefundCooldownMs") &&
            build.perfectBlockBreakBonusPercent == N("EmpowerNextBreakPercent") &&
            Math.Abs(build.cooldownScale - (1 - N("CooldownReductionPercent") / 100f)) < .001f,
            "Build mismatch: " + spec["Id"]);
    }

    private static void Builds(CombatConfig config, string tree, Dictionary<string,string>[] templates)
    {
        string path = Path.Combine(tree, "builds.json");
        var service = Fixture(config, path, 90);
        string items = Items(service.Profile);
        var empty = new Dictionary<string,string> { ["Id"] = "empty" };
        AssertBuild(service, empty);
        Check(templates.Length == 3 && EquipmentPreset.Slots.SequenceEqual(config.equipmentSlots.Select(r => r.slot)),
            "wrong slot order or template count");
        // Keep the original two saved presets. Reuse A for template 3; B must retain its references.
        for (int i = 0; i < templates.Length; i++)
        {
            var template = templates[i];
            string selected = i == 1 ? "build_b" : "build_a";
            Check(service.SwitchPreset(selected).Ok, "preset selection");
            foreach (string slot in EquipmentPreset.Slots)
            {
                string id = Id(service.Profile, template[slot]);
                Check(service.Equip(id, slot).Ok, template["Id"] + ": " + slot);
            }
            var expected = ProfileCodec.Encode(service.Profile);
            service = Open(config, path);
            Check(ProfileCodec.Encode(service.Profile) == expected && Items(service.Profile) == items, "reload drift");
            var active = CombatBuildFactory.ActivePreset(service.Profile);
            foreach (string slot in EquipmentPreset.Slots)
                Check(active.Get(slot) == Id(service.Profile, template[slot]), "wrong instance after reload: " + slot);
            AssertBuild(service, template);
            if (i > 0)
            {
                Check(service.Profile.presets[0].ring == service.Profile.presets[1].ring, "ring no longer shared");
                Check(service.SwitchPreset(i == 1 ? "build_a" : "build_b").Ok, "switch lost");
                AssertBuild(service, templates[i - 1]);
            }
        }
        Check(service.SwitchPreset("build_a").Ok, "select A");
        foreach (string slot in EquipmentPreset.Slots) Check(service.Unequip(slot).Ok, "unequip " + slot);
        service = Open(config, path);
        AssertBuild(service, empty);
        Check(!service.Profile.presets[0].Contains("") && !service.Profile.presets[0].Contains(null), "empty id equipped");
        Check(service.SwitchPreset("build_b").Ok && Items(service.Profile) == items, "bag mutation");
        AssertBuild(service, templates[1]);
        Console.WriteLine("PASS 3 x 12 owned slots against rank-zero economy projection, 2 presets, empty effects and reload");
    }

    private static void Invalid(CombatConfig config, string tree)
    {
        string path = Path.Combine(tree, "invalid.json");
        var service = Fixture(config, path, 90);
        var p = service.Profile;
        string weapon = Id(p, "worn_sword"), ring = Id(p, "tide_ring");
        Check(service.Equip(weapon, "weapon").Ok, "weapon equip");
        p = service.Profile;
        var before = File.ReadAllBytes(path);
        string snapshot = ProfileCodec.Encode(p);
        Check(service.Equip(weapon, "ring").Code == ProgressionCode.InvalidSlot &&
            service.Equip("worn_sword", "weapon").Code == ProgressionCode.NotFound &&
            service.Unequip("head").Code == ProgressionCode.InvalidSlot &&
            service.SwitchPreset("ghost").Code == ProgressionCode.NotFound, "bad command accepted");
        Check(before.SequenceEqual(File.ReadAllBytes(path)) && ProfileCodec.Encode(p) == snapshot, "bad command committed");
        var dup = p.Clone();
        dup.presets[0].top = weapon;
        Reject(() => ProfileCodec.Encode(dup), "double equip saved");
        Reject(() => new CombatBuildFactory(service.Catalog).Create(dup), "double equip applied");
        dup.presets[0].top = "orphan";
        Reject(() => ProfileCodec.Encode(dup), "dangling reference saved");
        p.presets[1].weapon = ring;
        Check(service.SwitchPreset("build_b").Code == ProgressionCode.InvalidSlot &&
            p.activePresetId == "build_a" && !service.SaveNow(out _) && before.SequenceEqual(File.ReadAllBytes(path)),
            "invalid inactive preset committed");
        p.presets[1].weapon = null;
        string bad = snapshot.Replace("\"weapon\":\"" + weapon + "\"", "\"weapon\":\"" + ring + "\"");
        File.WriteAllBytes(path + ".bak", before);
        File.WriteAllText(path, SaveEnvelope.Create(bad, SaveEnvelope.CurrentVersion));
        var recovered = Open(config, path);
        Check(recovered.LoadMessage.Contains("回退") && ProfileCodec.Encode(recovered.Profile) == snapshot,
            "valid checksum wrong slot did not recover backup");
        var blocked = p.Clone();
        blocked.presets[1].ring = ring;
        blocked.unlockedFeatures.Remove("equipment.ring");
        File.WriteAllText(path, SaveEnvelope.Create(ProfileCodec.Encode(blocked), SaveEnvelope.CurrentVersion));
        Check(Open(config, path).LoadMessage.Contains("回退"), "v3 silently repaired a locked inactive slot");
        var fault = new FailStore { Saved = recovered.Profile };
        var simulated = new ProgressionService(config, fault);
        Check(simulated.Equip(ring, "ring", "retry").Code == ProgressionCode.SaveFailed &&
            ProfileCodec.Encode(simulated.Profile) == snapshot, "failed save leaked request or instance");
        fault.Fail = false;
        Check(simulated.Equip(ring, "ring", "retry").Ok && fault.Saved.presets[0].ring == ring, "retry lost");
        Console.WriteLine("PASS duplicate, wrong slot, ghost, dangling, bad inactive preset, backup and failed-save rollback");
    }

    private sealed class FailStore : IProfileStore
    {
        public bool Fail = true;
        public GameProfile Saved;
        public ProfileLoad Load() => new ProfileLoad { Profile = Saved.Clone() };
        public string Description => "synthetic";
        public void MoveToTrash() => throw new NotSupportedException();
        public void Save(GameProfile p)
        {
            if (Fail) throw new IOException("synthetic failure");
            Saved = p.Clone();
        }
    }

    public static void Run(CombatConfig config, string tree, Dictionary<string,string>[] templates)
    {
        Legacy(config, tree);
        Gates(config, tree);
        Builds(config, tree, templates);
        Invalid(config, tree);
    }
}
