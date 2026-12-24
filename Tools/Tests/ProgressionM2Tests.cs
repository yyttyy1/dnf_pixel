using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;

public static class ProgressionM2Tests
{
    private static readonly List<string> TempDirectories = new List<string>();

    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static string NewTempStore()
    {
        string directory = Path.Combine(Path.GetTempPath(), "dnf_pixel_m2_" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        TempDirectories.Add(directory);
        return Path.Combine(directory, "save.json");
    }

    private static ProgressionService NewService(CombatConfig config, string path = null)
    {
        return new ProgressionService(config, new ProfileStorage(path ?? NewTempStore()));
    }

    private static ProgressionService ServiceWithProfile(CombatConfig config, GameProfile profile)
    {
        string path = NewTempStore();
        var store = new ProfileStorage(path);
        store.Save(profile);
        return new ProgressionService(config, store);
    }

    private static GameProfile Copy(GameProfile profile) => ProfileCodec.Decode(ProfileCodec.Encode(profile), 1);

    private static ItemInstance FindItem(ProgressionService service, string itemId)
    {
        foreach (var item in service.Profile.inventory) if (item.itemId == itemId) return item;
        return null;
    }

    private static void AddMaterial(GameProfile profile, string id, int quantity)
    {
        foreach (var stack in profile.materials)
            if (stack.itemId == id) { stack.quantity += quantity; return; }
        profile.materials.Add(new MaterialStack { itemId = id, quantity = quantity });
    }

    private static long FindSeedForDrop(CombatConfig config, int room, string desired)
    {
        for (long seed = 0; seed < 100000; seed++)
        {
            var entries = new List<DropTableEntry>();
            float total = 0;
            foreach (var row in config.dropTable)
                if (row.room == room && !row.guarantee && row.firstClearOnly)
                { entries.Add(row); total += row.weight; }
            ulong state = unchecked((ulong)seed);
            float roll = (float)(DeterministicRng.Next(ref state) % 1000000UL) / 1000000f * total;
            foreach (var row in entries)
            {
                if (roll < row.weight) { if (row.entry == desired) return seed; break; }
                roll -= row.weight;
            }
        }
        throw new InvalidOperationException("No drop seed for " + desired);
    }

    private static void ClearCurrentRoom(AdventureSession session)
    {
        for (int safety = 0; safety < 200 && session.Active && !session.GateReached &&
             !session.Completed && session.Battle.Phase == BattlePhase.Fighting; safety++)
        {
            foreach (var enemy in session.Battle.Enemies)
            {
                if (!enemy.IsAlive) continue;
                enemy.X = 360;
                enemy.Y = 500;
            }
            session.Tick(new CombatCommand(basicAttack: true));
            for (int tick = 0; tick < 75 && session.Battle.Phase == BattlePhase.Fighting; tick++)
                session.Tick(default);
        }
        Check(session.Battle.Phase == BattlePhase.RoomCleared || session.Completed ||
              session.GateReached, "Adventure room was not cleared by repeated real basic attacks (room " +
              (session.Battle == null ? -1 : session.Battle.Room + 1) + ", phase " +
              (session.Battle == null ? "none" : session.Battle.Phase.ToString()) + ", hp " +
              (session.Battle == null ? 0 : session.Battle.Hp) + ", active " + session.Active + ")");
    }

    private static void AdvanceTransition(AdventureSession session)
    {
        for (int tick = 0; tick < 120 && session.Battle.Phase == BattlePhase.RoomCleared &&
             !session.GateReached && !session.Completed; tick++) session.Tick(default);
    }

    private static void CheckDropsAndFirstClear(CombatConfig config)
    {
        string pathA = NewTempStore(), pathB = NewTempStore();
        var a = NewService(config, pathA);
        var b = NewService(config, pathB);
        const long seed = 78123;
        var ra = a.GrantRoomClear(1, seed, "clear-a");
        var rb = b.GrantRoomClear(1, seed, "clear-b");
        Check(ra.Ok && rb.Ok, "First clear reward did not resolve");
        Check(a.Profile.materials[0].quantity == 3 && b.Profile.materials[0].quantity == 3,
            "Guaranteed material changed with seed");
        Check(a.Profile.inventory.Count == b.Profile.inventory.Count, "Fixed seed item count diverged");
        Check(a.Profile.inventory[a.Profile.inventory.Count - 1].itemId ==
              b.Profile.inventory[b.Profile.inventory.Count - 1].itemId, "Fixed seed random drop diverged");
        Check(a.Profile.level == 2 && a.Profile.experience == 0, "First clear XP did not reach Lv.2 exactly");
        Check(a.Profile.unlockedFeatures.Contains("equipment.accessory"), "Lv.2 did not unlock accessory slot");

        int materials = a.MaterialCount("iron_ore");
        var duplicate = a.GrantRoomClear(1, seed, "clear-a");
        Check(duplicate.Code == ProgressionCode.DuplicateRequest && a.MaterialCount("iron_ore") == materials,
            "Duplicate reward request deducted or granted again");
        var again = a.GrantRoomClear(1, seed, "clear-new-request");
        Check(again.Code == ProgressionCode.AlreadyClaimed && a.MaterialCount("iron_ore") == materials,
            "First clear reward was granted twice");
    }

    private static void CheckBuildAndActionModifiers(CombatConfig config)
    {
        var service = NewService(config);
        long bladeSeed = FindSeedForDrop(config, 1, "watchman_blade");
        Check(service.GrantRoomClear(1, bladeSeed, "blade").Ok, "Could not grant watchman blade fixture");
        var blade = FindItem(service, "watchman_blade");
        Check(blade != null, "Random fixture did not produce watchman blade");
        Check(service.Equip(blade.instanceId, "weapon", "equip-1").Ok, "Could not equip weapon");
        var equipped = service.CreateBuild();
        Check(Math.Abs(equipped.basicHitMpBonus - 4) < .001f, "Weapon effect was not applied to build");

        var battle = new BattleSimulation(config, false, equipped);
        battle.Enemies[0].X = 360;
        battle.Tick(new CombatCommand(@break: true));
        for (int i = 0; i < 120 && battle.Action != CombatAction.None; i++) battle.Tick(default);
        battle.Tick(new CombatCommand(basicAttack: true));
        for (int i = 0; i < 55; i++) battle.Tick(default);
        Check(Math.Abs(battle.Mp - (battle.MaxMp - 13)) < .01,
            "Basic-hit MP equipment did not add exactly four MP (actual " + battle.Mp +
            ", max=" + battle.MaxMp + ")");

        Check(service.SwitchPreset("build_b").Ok, "Could not switch to preset B");
        Check(service.CreateBuild().basicHitMpBonus == 0, "Preset B leaked preset A modifier");
        Check(service.SwitchPreset("build_a").Ok, "Could not switch back to preset A");
        Check(service.Unequip("weapon", "unequip-1").Ok, "Could not unequip weapon");
        Check(service.CreateBuild().basicHitMpBonus == 0, "Unequip left an equipment modifier behind");

        long bootSeed = FindSeedForDrop(config, 2, "reckless_boots");
        Check(service.GrantRoomClear(2, bootSeed, "boots").Ok, "Could not grant reckless boots fixture");
        var boots = FindItem(service, "reckless_boots");
        Check(service.Equip(boots.instanceId, "boots", "equip-boots").Ok, "Could not equip boots");
        var reckless = service.CreateBuild();
        Check(Math.Abs(reckless.cooldownScale - .75f) < .001f &&
              Math.Abs(reckless.damageTakenPercent - 20) < .001f &&
              reckless.maxHp == service.LevelData.baseHp - 15,
            "Sacrifice-defense/cooldown equipment did not change all expected build values");
    }

    private static void CheckCraftAndEnhancement(CombatConfig config)
    {
        var service = NewService(config);
        Check(service.GrantRoomClear(1, 11, "room-1").Ok, "Room 1 drop failed");
        Check(service.GrantRoomClear(2, 22, "room-2").Ok, "Room 2 drop failed");
        Check(service.Profile.level == 3, "First clears did not reach Lv.3");
        int iron = service.MaterialCount("iron_ore"), ash = service.MaterialCount("ash_wood");
        var craft = service.Craft("tempered_blade", "craft-1");
        Check(craft.Ok && craft.Item != null, "Craft failed with guaranteed materials");
        Check(service.MaterialCount("iron_ore") == iron - 2 && service.MaterialCount("ash_wood") == ash - 1,
            "Craft deducted wrong materials");
        int afterIron = service.MaterialCount("iron_ore"), afterAsh = service.MaterialCount("ash_wood");
        var duplicate = service.Craft("tempered_blade", "craft-1");
        Check(duplicate.Code == ProgressionCode.DuplicateRequest && service.MaterialCount("iron_ore") == afterIron,
            "Duplicate craft request deducted resources");
        var repeated = service.Craft("tempered_blade", "craft-2");
        Check(repeated.Code == ProgressionCode.AlreadyCrafted && service.MaterialCount("iron_ore") == afterIron,
            "Non-repeatable recipe produced twice");
        var shortMate = service.Craft("reckless_boots", "craft-3");
        Check(!shortMate.Ok && shortMate.Code == ProgressionCode.MaterialsInsufficient &&
              service.MaterialCount("iron_ore") == afterIron &&
              service.MaterialCount("ash_wood") == afterAsh,
            "Insufficient materials were not rejected without deduction");

        var enhance = service.Enhance(craft.Item.instanceId, 123, "enhance-1");
        Check(enhance.Ok && enhance.EnhancementSucceeded && enhance.Item.enhancement == 1,
            "Guaranteed +0 to +1 enhancement failed");
        Check(service.MaterialCount("iron_ore") == 0 && service.MaterialCount("ash_wood") == 0,
            "Enhancement cost did not match the data row");
        int processedCount = service.Profile.processedRequestIds.Count;
        var duplicateEnhance = service.Enhance(craft.Item.instanceId, 999, "enhance-1");
        Check(duplicateEnhance.Code == ProgressionCode.DuplicateRequest &&
              service.Profile.processedRequestIds.Count == processedCount,
            "Duplicate enhancement request was not idempotent");

        // Add fixture materials, then prove failure loses only this attempt and leaves the instance intact.
        var fixture = Copy(service.Profile);
        AddMaterial(fixture, "iron_ore", 20);
        AddMaterial(fixture, "ash_wood", 20);
        AddMaterial(fixture, "gate_shard", 3);
        var failureService = ServiceWithProfile(config, fixture);
        long failSeed = 0;
        while (DeterministicRng.Chance(failSeed, .75f)) failSeed++;
        int ironBefore = failureService.MaterialCount("iron_ore"), ashBefore = failureService.MaterialCount("ash_wood");
        var failed = failureService.Enhance(craft.Item.instanceId, failSeed, "enhance-fail");
        Check(failed.Ok && !failed.EnhancementSucceeded && failed.Item.enhancement == 1,
            "Failed enhancement broke or downgraded equipment");
        Check(failureService.MaterialCount("iron_ore") == ironBefore - 2 &&
              failureService.MaterialCount("ash_wood") == ashBefore - 1,
            "Failed enhancement did not consume exactly the attempt cost");
        var failDuplicate = failureService.Enhance(craft.Item.instanceId, failSeed, "enhance-fail");
        Check(failDuplicate.Code == ProgressionCode.DuplicateRequest &&
              failureService.MaterialCount("iron_ore") == ironBefore - 2,
            "Failed enhancement request duplicated its material loss");

        long successSeed = 0;
        while (!DeterministicRng.Chance(successSeed, .75f)) successSeed++;
        Check(failureService.Enhance(craft.Item.instanceId, successSeed, "enhance-2").EnhancementSucceeded,
            "Successful +1 to +2 training seed did not succeed");
        long thirdSeed = 0;
        while (!DeterministicRng.Chance(thirdSeed, .50f)) thirdSeed++;
        Check(failureService.Enhance(craft.Item.instanceId, thirdSeed, "enhance-3").EnhancementSucceeded,
            "Successful +2 to +3 training seed did not succeed");
        int ironAtMax = failureService.MaterialCount("iron_ore");
        var max = failureService.Enhance(craft.Item.instanceId, successSeed, "enhance-4");
        Check(max.Code == ProgressionCode.MaxEnhancement &&
              failureService.MaterialCount("iron_ore") == ironAtMax,
            "Enhancement above +3 was allowed or consumed materials");

        var full = Copy(service.Profile);
        while (full.inventory.Count < ProgressionService.InventoryCapacity)
            full.inventory.Add(new ItemInstance {
                instanceId = "filler_" + full.inventory.Count, itemId = "worn_sword", enhancement = 0
            });
        full.itemSequence += 100;
        AddMaterial(full, "iron_ore", 10);
        AddMaterial(full, "ash_wood", 10);
        var fullService = ServiceWithProfile(config, full);
        int before = fullService.MaterialCount("iron_ore");
        var fullResult = fullService.Craft("reckless_boots", "full-craft");
        Check(fullResult.Code == ProgressionCode.InventoryFull &&
              fullService.MaterialCount("iron_ore") == before,
            "Full inventory craft deducted resources or emitted an item");
    }

    private static void CheckActionRulePairs(CombatConfig config)
    {
        var service = NewService(config);
        service.GrantRoomClear(1, 11, "r1");
        long successSeed = 0;
        while (!DeterministicRng.Chance(successSeed, .75f)) successSeed++;
        service.GrantRoomClear(2, 22, "r2");
        var craft = service.Craft("tempered_blade", "craft");
        var enhance = service.Enhance(craft.Item.instanceId, 1, "plus-one");
        Check(enhance.EnhancementSucceeded, "+1 recipe weapon did not succeed");
        Check(service.Equip(craft.Item.instanceId, "weapon", "equip").Ok, "Could not equip crafted weapon");
        var modified = service.CreateBuild();

        var plain = new BattleSimulation(config, false);
        var clean = new BattleSimulation(config, false, modified);
        foreach (var battle in new[] { plain, clean })
        {
            battle.Enemies[0].X = 360;
            battle.Tick(new CombatCommand(basicAttack: true));
            for (int i = 0; i < 35; i++) battle.Tick(default);
            battle.Tick(new CombatCommand(chase: true));
            for (int i = 0; i < 70; i++) battle.Tick(default);
        }
        Check(plain.ChaseCooldownMs - clean.ChaseCooldownMs > 700,
            "Chase-hit cooldown refund modifier did not change battle cooldown");
    }

    private static void CheckStorageRecovery()
    {
        string path = NewTempStore();
        var store = new ProfileStorage(path);
        // Use a complete M2 profile for storage, independent of drop configuration.
        var config = new CombatConfig {
            progression = new[] { new CharacterLevelData { id = "lv1", level = 1, expToNext = 60,
                baseHp = 100, baseMp = 100, baseAttack = 10, unlocks = new string[0] } },
            items = new ItemDefinition[0], recipes = new RecipeDefinition[0],
            modifiers = new ModifierDefinition[0], dropTable = new DropTableEntry[0],
            dungeons = new DungeonRoomDefinition[0], enhancements = new EnhancementDefinition[0],
        };
        store = new ProfileStorage(path);
        var profile1 = NewService(config, NewTempStore()).Profile;
        profile1.level = 2; profile1.experience = 10;
        store.Save(profile1);
        var profile2 = Copy(profile1); profile2.level = 2; profile2.experience = 20;
        store.Save(profile2);
        File.WriteAllText(store.TempPath, "{\"format\":\"half", Encoding.UTF8);
        var clean = store.Load();
        Check(clean.Status == ProfileLoadStatus.Current && clean.Profile.experience == 20,
            "Half-written temp file was not ignored");

        File.WriteAllText(store.SavePath, "not json", Encoding.UTF8);
        var recovered = store.Load();
        Check(recovered.Status == ProfileLoadStatus.RecoveredBackup && recovered.Profile.experience == 10,
            "Corrupt formal save did not fall back to the previous usable backup");
        string backupCopy = Path.Combine(Path.GetDirectoryName(path), "", "backup-copy.json");
        backupCopy = path + ".backup-copy.json";
        File.Copy(store.BackupPath, backupCopy, true);
        var profile3 = Copy(profile2); profile3.experience = 30;
        store.Save(profile3);
        Check(store.Load().Profile.experience == 30, "Save after corrupt formal did not replace formal");
        var backupCheck = new ProfileStorage(backupCopy);
        Check(backupCheck.Load().Profile.experience == 10,
            "Recovery save overwrote the last usable backup");

        string missingPath = NewTempStore();
        var missing = new ProfileStorage(missingPath);
        missing.Save(profile1);
        var formal = Copy(profile1); formal.experience = 40;
        missing.Save(formal);
        ProfileStorage.WriteComplete(missing.SavePath,
            Encoding.UTF8.GetBytes(SaveEnvelope.Create("{\"classId\":\"swordsman\"}", 1)));
        var missingRecovered = missing.Load();
        Check(missingRecovered.Status == ProfileLoadStatus.RecoveredBackup &&
              missingRecovered.Profile.experience == 10, "Missing-field save did not recover backup");

        string legacyPath = NewTempStore();
        var legacy = new ProfileStorage(legacyPath);
        string legacyEnvelope = SaveEnvelope.Create(ProfileCodec.EncodeLegacyV0(profile1), 0);
        ProfileStorage.WriteComplete(legacyPath, Encoding.UTF8.GetBytes(legacyEnvelope));
        var migrated = legacy.Load();
        Check(migrated.Status == ProfileLoadStatus.Current && migrated.Profile.level == 2 &&
              migrated.Profile.presets.Count == 2, "Version 0 save was not migrated");

        string futurePath = NewTempStore();
        var future = new ProfileStorage(futurePath);
        future.Save(profile1);
        var currentProfile = Copy(profile1); currentProfile.experience = 15;
        future.Save(currentProfile);
        ProfileStorage.WriteComplete(future.SavePath,
            Encoding.UTF8.GetBytes(SaveEnvelope.Create(ProfileCodec.Encode(currentProfile), 99)));
        Check(future.Load().Status == ProfileLoadStatus.RecoveredBackup,
            "Unsupported future version was not rejected in favor of backup");
    }

    private sealed class FailingStore : IProfileStore
    {
        private GameProfile saved;
        public bool Fail;
        public string Description => "failing test store";
        public FailingStore(GameProfile profile) { saved = Copy(profile); }
        public ProfileLoad Load() => new ProfileLoad {
            Status = ProfileLoadStatus.Current, Profile = Copy(saved), Message = "fixture"
        };
        public void Save(GameProfile profile)
        {
            if (Fail) throw new IOException("injected before replace");
            saved = Copy(profile);
        }
        public void MoveToTrash() { saved = null; }
    }

    private static void CheckAtomicFailure(CombatConfig config)
    {
        var source = NewService(config);
        source.GrantRoomClear(1, 11, "r1");
        source.GrantRoomClear(2, 22, "r2");
        var crafted = source.Craft("tempered_blade", "craft");
        var fixture = Copy(source.Profile);
        var store = new FailingStore(fixture);
        var service = new ProgressionService(config, store);
        int iron = service.MaterialCount("iron_ore");
        store.Fail = true;
        var result = service.Enhance(crafted.Item.instanceId, 9, "retryable");
        Check(result.Code == ProgressionCode.SaveFailed && result.Message.Contains("原子结算未提交"),
            "Save failure was not reported as an uncommitted transaction");
        Check(service.MaterialCount("iron_ore") == iron && FindItem(service, "tempered_blade").enhancement == 0,
            "Failed persistence leaked material or item mutation into memory");
        store.Fail = false;
        Check(service.Enhance(crafted.Item.instanceId, 9, "retryable").Ok,
            "Idempotent request could not be retried after storage recovered");
    }

    private static void CheckEndToEndClosedLoop(CombatConfig config)
    {
        string path = NewTempStore();
        var service = NewService(config, path);
        // 自动闭环使用固定站桩敌人推进真实命中/房间/结算；带 AI 的真人操作仍由正常游戏入口验证。
        var session = new AdventureSession(config, service, false);
        Check(session.Enter(1, out _), "New profile could not enter floor 1");
        ClearCurrentRoom(session);
        Check(service.Profile.level == 2 && session.Battle.Room == 0 && !session.GateReached,
            "Floor 1 first clear did not unlock Lv.2 or opened the wrong gate");
        AdvanceTransition(session);
        Check(session.Battle.Room == 1, "Unlocked floor 2 did not load after floor 1");
        ClearCurrentRoom(session);
        Check(session.GateReached && service.Profile.level == 3,
            "Craft/enhancement gate did not stop before the harder third layer (level " +
            service.Profile.level + ", gate " + session.GateReached + ", phase " +
            session.Battle.Phase + ", reason " + session.LastMessage + ", can3 " +
            service.CanEnterLayer(3, out string canReason) + "/" + canReason + ", flags " +
            string.Join("|", service.Profile.unlockedFeatures) + ")");
        Check(session.LeaveDungeon(out _), "Could not leave dungeon and save");

        ItemInstance dropped = null;
        foreach (var item in service.Profile.inventory)
            if (item.itemId != "worn_sword") { dropped = item; break; }
        Check(dropped != null, "First clears did not grant any equipment drop");
        string dropSlot = service.Catalog.Item(dropped.itemId).slot;
        Check(service.Equip(dropped.instanceId, dropSlot, "equip-drop").Ok,
            "Dropped equipment could not be equipped after its level unlock");

        var craft = service.Craft("tempered_blade", "e2e-craft");
        Check(craft.Ok, "End-to-end craft failed with guaranteed materials");
        var enhance = service.Enhance(craft.Item.instanceId, 20261224, "e2e-enhance");
        Check(enhance.EnhancementSucceeded, "+1 guaranteed enhancement failed in closed loop");
        Check(service.Equip(craft.Item.instanceId, "weapon", "e2e-equip").Ok,
            "Crafted weapon could not be equipped");
        Check(service.CanEnterLayer(3, out _), "Forged +1 weapon did not open third layer");
        Check(service.SaveNow(out _), "Manual save before reopening failed");

        // 模拟退出重进：不保留任何旧对象，只从磁盘构造新的规则服务。
        var reloaded = new ProgressionService(config, new ProfileStorage(path));
        Check(reloaded.Profile.level == 3 && reloaded.Profile.recipes.Count == 1,
            "Reload lost level or recipe mark");
        Check(FindItem(reloaded, "tempered_blade").enhancement == 1,
            "Reload lost enhancement level");
        var slot = CombatBuildFactory.ActivePreset(reloaded.Profile).weapon;
        Check(slot == craft.Item.instanceId && reloaded.CreateBuild().chaseHitCooldownRefundMs == 800,
            "Reload lost equipped preset or its rule effect");
        var second = new AdventureSession(config, reloaded, false);
        Check(second.Enter(3, out _), "Reloaded progress did not open floor 3");
        ClearCurrentRoom(second);
        AdvanceTransition(second);
        Check(second.Completed, "Third layer did not complete after boss defeat");
        Check(second.LeaveDungeon(out _), "Could not save after final exit");

        var final = new ProgressionService(config, new ProfileStorage(path));
        Check(final.Profile.level == 4 && final.Profile.claimedRewards.Count == 3,
            "Final reload lost level or first-clear claims");
        Check(final.Profile.unlockedFeatures.Contains("weapon.enhancement.1") &&
              final.Profile.materials.Exists(stack => stack.itemId == "gate_shard"),
            "Final reload lost unlock flag or guaranteed floor-3 material");
    }

    public static void Run(CombatConfig config)
    {
        try
        {
            CheckDropsAndFirstClear(config);
            CheckBuildAndActionModifiers(config);
            CheckCraftAndEnhancement(config);
            CheckActionRulePairs(config);
            CheckStorageRecovery();
            CheckAtomicFailure(config);
            CheckEndToEndClosedLoop(config);
        }
        finally
        {
            foreach (string directory in TempDirectories)
            {
                try { if (Directory.Exists(directory)) Directory.Delete(directory, true); }
                catch { }
            }
        }
    }
}
