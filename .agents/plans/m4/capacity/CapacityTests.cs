using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;

public static partial class CapacityTests
{
    static CombatConfig config;
    static string root;
    static int limit => ProgressionService.InventoryCapacity;
    static bool original => limit == 20;
    public static Action<GameProfile> AfterDebit;
    public static void Run(CombatConfig cfg, string path)
    {
        config = cfg;
        root = path;
        CheckHud();
        CheckStorage();
        Console.WriteLine($"PASS {limit}: UI { (original ? "scroll" : "paging") } (2 x 12), v0/v1/v2 x 5 sizes + write failure/recovery");
        CheckCraft();
        CheckClaims();
        CheckSession();
        CheckHeadroom();
    }
    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException($"capacity {limit}: {label}");
    }

    static ProfileStorage Store() => new ProfileStorage(Path.Combine(root, Guid.NewGuid().ToString("N") + ".json"));

    static ProgressionService Seed(int count)
    {
        var store = Store();
        var service = new ProgressionService(config, store);
        var p = service.Profile;
        p.level = 3;
        p.gold = 13;
        p.unlockedFeatures.Add("test.legacy");
        p.materials.Add(new MaterialStack { itemId = "iron_ore", quantity = 1 });
        p.materials.Add(new MaterialStack { itemId = "ash_wood", quantity = 2 });
        p.world.worldFlags.Add("test.world");
        p.inventory[0].enhancement = 2;
        for (int i = 1; i < count; i++)
            p.inventory.Add(new ItemInstance { instanceId = $"item_{++p.itemSequence:D4}", itemId = "worn_sword" });
        store.Save(p);
        return new ProgressionService(config, store);
    }

    static string State(ProgressionService s)
    {
        string FileText(string path) => File.Exists(path) ? Convert.ToBase64String(File.ReadAllBytes(path)) : "-";
        return ProfileCodec.Encode(s.Profile) + "|" + FileText(s.StorageDescription) + "|" + FileText(s.StorageDescription + ".bak");
    }
    static void Reload(ProgressionService s)
    {
        var load = new ProfileStorage(s.StorageDescription).Load();
        Check(load.Status == ProfileLoadStatus.Current && ProfileCodec.Encode(load.Profile) == ProfileCodec.Encode(s.Profile),
            "disk and RAM diverged");
    }
    static FileStream LockTemp(string path) => new FileStream(path + ".tmp", FileMode.Create, FileAccess.Write, FileShare.None);

    static DropTableEntry Drop(string id, int n, bool once = true, bool guaranteed = true) => new DropTableEntry {
        room = 1, entryKind = id == "xp" ? "xp" : "item", entry = id,
        firstClearOnly = once, guarantee = guaranteed, quantity = n, weight = 1
    };

    static void CheckHeadroom()
    {
        // Use a deliberately pessimistic count, not an alternate chapter ledger or drop curve.
        var actual = config.dropTable;
        try
        {
            config.dropTable = new[] { Drop("worn_sword", 1, false) };
            foreach (var pair in new[] { (1, 22), (20, 42), (25, 47), (27, 49) })
            {
                var s = Seed(pair.Item1);
                for (int i = pair.Item1 + 1; i <= pair.Item2; i++)
                {
                    string before = State(s);
                    var r = s.GrantRoomClear(1, i, "grant-" + i);
                    if (i > limit)
                    {
                        Check(r.Code == ProgressionCode.InventoryFull && State(s) == before, "first blocked item");
                        break;
                    }
                    Check(r.Ok && s.Profile.inventory.Count == i, "fill");
                }
                int expected = Math.Max(pair.Item1, Math.Min(limit, pair.Item2));
                Check(s.Profile.inventory.Count == expected && s.Profile.inventory[0].enhancement == 2, "retained assets");
                Reload(s);
                Console.WriteLine($"  {limit}: {pair.Item1} -> target {pair.Item2}: retained {expected}, {(expected == pair.Item2 ? "fits" : $"blocked #{expected+1}")}");
            }
        }
        finally { config.dropTable = actual; }
    }

    static void CheckSession()
    {
        var s = Seed(limit);
        var session = new AdventureSession(config, s, false);
        long seed = s.NextEncounterSeed(1);
        Check(session.Enter(1, out _), "enter");
        string before = State(s);
        typeof(ProgressionM2Tests).GetMethod("ClearCurrentRoom", BindingFlags.NonPublic | BindingFlags.Static)
            .Invoke(null, new object[]{session});
        Check(session.RewardBlocked && !session.RetryReward(out _) && session.RewardBlocked && State(s) == before, "full room blocked");
        // A fixture simulates the missing town storage action. No player data, never remove an equipped item.
        var spare = s.Profile.inventory.Last().Clone();
        Check(s.TryCommitAtomic(p => {
            if (p.presets.Any(a => a.weapon == spare.instanceId)) return "in use";
            p.inventory.RemoveAt(p.inventory.Count - 1);
            return null;
        }, out _), "fixture frees a slot");
        var control = Seed(limit-1);
        control.Profile.itemSequence = limit;
        Check(control.GrantRoomClear(1, seed+7919L, $"clear:{seed}:1").Ok, "clean reference reward");
        before = State(s);
        using (LockTemp(s.StorageDescription))
            Check(!session.RetryReward(out _) && session.RewardBlocked && State(s) == before, "room disk failure");
        Check(session.RetryReward(out _) && !session.RewardBlocked &&
            ProfileCodec.Encode(s.Profile) == ProfileCodec.Encode(control.Profile), "same request, same RNG, no double credit");
        string done = State(s);
        Check(!session.RetryReward(out _) && State(s) == done, "no pending duplicate");
        Reload(s);
        Console.WriteLine($"PASS {limit}: AdventureSession real room -> full -> full -> free fixture slot -> locked .tmp -> exact retry");
    }

    static void CheckClaims()
    {
        var actual = config.dropTable;
        try
        {
            const string sword = "worn_sword";
            var xp = Drop("xp", 7);
            var material = Drop("iron_ore", 3);
            config.dropTable = new[] {xp, material, Drop(sword, 2)};
            var edge = Seed(limit - 1);
            string before = State(edge);
            var batch = edge.GrantRoomClear(1, 50, "batch");
            if (original) Check(batch.Ok && edge.Profile.inventory.Count == 21, "reproduce row vs quantity bug");
            else Check(batch.Code == ProgressionCode.InventoryFull && State(edge) == before, "quantity must not overfill");
            Reload(edge);

            config.dropTable = new[] {xp, material, Drop(sword, 1), Drop(sword, 1, true, false)};
            var combined = Seed(limit - 1);
            before = State(combined);
            Check(combined.GrantRoomClear(1, 50, "both").Code == ProgressionCode.InventoryFull &&
                State(combined) == before, "guarantee + rolled equipment one transaction");
            var fit = Seed(limit - 2);
            before = State(fit);
            using (LockTemp(fit.StorageDescription))
                Check(fit.GrantRoomClear(1, 50, "both").Code == ProgressionCode.SaveFailed && State(fit) == before, "mixed claim rollback");
            Check(fit.GrantRoomClear(1, 50, "both").Ok && fit.Profile.inventory.Count == limit && fit.Profile.itemSequence == limit &&
                fit.Profile.inventory.Select(i=>i.instanceId).Distinct().Count() == limit && fit.MaterialCount("iron_ore") == 4 &&
                fit.Profile.experience == 7 && fit.Profile.encounterCounter == 1, "retry with same ID and two copies");
            string full = State(fit);
            Check(fit.GrantRoomClear(1, 50, "both").Code == ProgressionCode.DuplicateRequest &&
                fit.GrantRoomClear(1, 51, "new").Code == ProgressionCode.AlreadyClaimed && State(fit) == full, "duplicate requests");
            Reload(fit);

            config.dropTable = new[] {xp, material, Drop(sword, 1, false)};
            var repeat = Seed(limit - 2);
            Check(repeat.GrantRoomClear(1, 1, "a").Ok && repeat.GrantRoomClear(1, 2, "b").Ok &&
                repeat.Profile.inventory.Count == limit && repeat.Profile.encounterCounter == 2 &&
                repeat.Profile.experience == 7 && repeat.MaterialCount("iron_ore") == 4, "repeatable equipment, once XP");
            before = State(repeat);
            Check(repeat.GrantRoomClear(1, 3, "c").Code == ProgressionCode.InventoryFull && State(repeat) == before, "repeatable still bounded");
            config.dropTable = new[] {xp, material};
            foreach (int count in new[]{limit, limit+1})
            {
                var s = Seed(count);
                before = State(s);
                var r = s.GrantRoomClear(1, 55, "zero");
                if (original && count > limit) Check(r.Code == ProgressionCode.InventoryFull && State(s) == before, "overload baseline");
                else Check(r.Ok && s.Profile.inventory.Count == count && s.Profile.experience == 7 && s.MaterialCount("iron_ore") == 4, "zero-slot reward");
                Reload(s);
            }
        }
        finally { config.dropTable = actual; }
        Console.WriteLine($"PASS {limit}: quantity=2 with 1 free {(original ? "OVERFILLS" : "rejected")}; over-limit XP+material {(original ? "BLOCKED" : "accepted")}; repeated drops, mixed rollback and retry");
    }

    static void CheckCraft()
    {
        const string recipe = "reckless_boots";
        var def = config.recipes.Single(r => r.id == recipe);
        int gold = def.goldCost;
        def.goldCost = 7; // make an accidental debit observable, including in the failed-save path
        try
        {
            foreach (int n in new[] {limit-1, limit, limit+1})
            {
                var s = Seed(n);
                string before = State(s);
                var result = s.Craft(recipe, "craft");
                if (n >= limit)
                    Check(result.Code == ProgressionCode.InventoryFull && before == State(s), "two depleted stacks do not free gear slots");
                else
                    Check(result.Ok && s.Profile.inventory.Count == limit && s.Profile.materials.Count == 0 && s.Profile.gold == 6,
                        "material-only craft at limit-1");
                Reload(s);
            }
            // Test seam in both builds. No shipped recipe consumes an equipment instance.
            AfterDebit = p => {
                var spare = p.inventory.Last();
                Check(p.materials.Count == 0 && p.gold == 6 && !p.presets.Any(a => a.weapon == spare.instanceId), "debit order");
                p.inventory.Remove(spare);
            };
            var swap = Seed(limit);
            string snapshot = State(swap);
            if (original)
                Check(swap.Craft(recipe, "swap").Code == ProgressionCode.InventoryFull && snapshot == State(swap), "original checks before debit");
            else
            {
                using (LockTemp(swap.StorageDescription))
                    Check(swap.Craft(recipe, "swap").Code == ProgressionCode.SaveFailed && snapshot == State(swap), "swap failure");
                var item = swap.Craft(recipe, "swap");
                Check(item.Ok && item.Item.instanceId == $"item_{limit+1:D4}" && swap.Profile.inventory.Count == limit &&
                    !swap.Profile.inventory.Any(i => i.instanceId == $"item_{limit:D4}") && swap.Profile.gold == 6 &&
                    swap.Profile.recipes.Single().outputInstanceId == item.Item.instanceId, "full swap");
                string committed = State(swap);
                Check(swap.Craft(recipe, "swap").Code == ProgressionCode.DuplicateRequest && committed == State(swap), "same craft ID");
                Reload(swap);
                var over = Seed(limit+1);
                string start = State(over);
                Check(over.Craft(recipe, "swap").Code == ProgressionCode.InventoryFull && State(over) == start, "over-limit swap rollback");
            }
            Console.WriteLine($"PASS {limit}: real material-only craft at N-1/N/N+1; synthetic full 1:1 swap {(original ? "blocked" : "committed")}");
        }
        finally { def.goldCost = gold; AfterDebit = null; }
    }

    static void CheckHud()
    {
        foreach (bool town in new[] {false, true})
        foreach (int count in new[] {0, 1, 8, 9, 20, 21, 22, 24, 25, 42, 48, 49})
        {
            var p = new GameProfile();
            for (int i = 1; i <= count; i++) p.inventory.Add(new ItemInstance { instanceId = $"id{i}", itemId = "worn_sword" });
            var hud = new HudProbe();
            hud.Draw(p, town);
            Check(GUI.Calls[0].text.EndsWith($" {count}/{limit}"), "capacity label");
            if (original)
            {
                Check(GUI.Calls.Count == count + 1 && GUI.Height == count * 38 + (town ? 6 : 4), "baseline scroll rows");
                continue;
            }
            Check(GUI.Calls[0].text.StartsWith(count > limit ? "超载" : count == limit ? "已满" : "背包"), "status");
            Check(hud.selectedInstanceId == (count == 0 ? null : town ? "id1" : $"id{count}"), "initial visible selection");
            hud.selectedInstanceId = count == 0 ? null : "id1";
            var seen = new List<string>();
            for (int i = 0; i < Math.Max(1, count); i += 8)
            {
                if (i > 0) hud.Draw(p, town, "下页");
                hud.Draw(p, town);
                var cells = GUI.Calls.Where(c => c.box.Y >= (town ? 250 : 142)).ToList();
                Check(cells.Count == Math.Min(8, count - i), "row count");
                Check(GUI.Calls.Any(c => c.text == $"{1+i/8}/{Math.Max(1,(count+7)/8)}"), "page label");
                Check(GUI.Calls.Any(c => c.text == "上页") == (i > 0) &&
                    GUI.Calls.Any(c => c.text == "下页") == (i+8 < count), "nav bounds");
                foreach (var c in GUI.Calls)
                {
                    var b = c.box;
                    Check(b.X >= (town ? 470 : 434) && b.X+b.W <= (town ? 840 : 800) &&
                        b.Y+b.H <= (town ? 584 : 536), "panel bounds");
                    Check(GUI.Calls.Count(o => o.box.X < b.X+b.W && o.box.X+o.box.W > b.X &&
                        o.box.Y < b.Y+b.H && o.box.Y+o.box.H > b.Y) == 1, "overlapping controls");
                }
                foreach (var c in cells) seen.Add(c.text.Replace("▶ ", ""));
                if (cells.Count > 0)
                {
                    hud.Draw(p, town, cells.Last().text);
                    Check(hud.selectedInstanceId == seen.Last(), "last row click");
                }
            }
            Check(seen.SequenceEqual(p.inventory.Select(i => i.instanceId)), "page traversal");
            if (count > 8) hud.Draw(p, town, "上页");
            hud.selectedInstanceId = "stale";
            hud.Draw(p, town);
            Check(hud.selectedInstanceId == (count == 0 ? null : town ? "id1" : $"id{count}"), "stale selection");
        }
    }

    static void CheckStorage()
    {
        foreach (int version in new[]{0, 1, 2})
        foreach (int n in new[]{20, 21, 24, 25, 49})
        {
            var p = Seed(n).Profile;
            p.itemSequence = 0; // stale pre-migration counter
            p.claimedRewards.Add("floor:3");
            p.processedRequestIds.Add("earlier-request");
            p.presets[1].weapon = p.inventory[n-1].instanceId;
            p.recipes.Add(new RecipeMark { recipeId = "historical", outputInstanceId = p.inventory[0].instanceId });
            var store = Store();
            string payload = version == 0 ? ProfileCodec.EncodeLegacyV0(p) : version == 1 ? ProfileCodec.EncodeLegacyV1(p) : ProfileCodec.Encode(p);
            string old = SaveEnvelope.Create(payload, version);
            ProfileStorage.WriteComplete(store.SavePath, Encoding.UTF8.GetBytes(old));
            var service = new ProgressionService(config, store);
            var loaded = service.Profile;
            Check(loaded.inventory.Count == n && loaded.inventory[0].enhancement == 2 && service.MaterialCount("ash_wood") == 2, "old inventory");
            Check(loaded.inventory.Select(i => i.instanceId).SequenceEqual(p.inventory.Select(i => i.instanceId)), "ID order");
            if (version > 0) Check(ProfileCodec.EncodeLegacyV1(loaded) == ProfileCodec.EncodeLegacyV1(p), "legacy fields");
            if (version == 2) Check(ProfileCodec.Encode(loaded) == payload, "world fields");
            Check(File.ReadAllText(store.SavePath) == old && !File.Exists(store.BackupPath), "read must not rewrite");
            string before = State(service);
            bool Repair() => service.TryCommitAtomic(c => { c.itemSequence = LastItem(c); return null; }, out _);
            using (LockTemp(store.SavePath)) Check(!Repair() && State(service) == before, "failed migration rollback");
            Check(Repair() && service.Profile.itemSequence == n && File.ReadAllText(store.BackupPath) == old, "retain legacy .bak");
            Reload(service);
            Check(service.Equip($"item_{n:D4}", "weapon", "equip").Ok && service.Profile.inventory.Count == n, "equip in place");
            Check(service.Unequip("weapon", "remove").Ok && service.SwitchPreset("build_b").Ok &&
                service.Profile.inventory.Count == n, "unequip does not free space");
            Reload(service);
            string backup = File.ReadAllText(store.BackupPath);
            File.WriteAllText(store.SavePath, "{incomplete");
            var fallback = store.Load();
            Check(fallback.Status == ProfileLoadStatus.RecoveredBackup && fallback.Profile.inventory.Count == n &&
                File.ReadAllText(store.BackupPath) == backup, "over-capacity recovery");
        }
    }
}
