using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

public static class WorldM3Tests
{
    private static readonly List<string> TempDirectories = new List<string>();

    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static string NewPath()
    {
        string directory = Path.Combine(Path.GetTempPath(), "dnf_pixel_m3_" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        TempDirectories.Add(directory);
        return Path.Combine(directory, "save.json");
    }

    private static ProgressionService NewService(CombatConfig config, string path = null) =>
        new ProgressionService(config, new ProfileStorage(path ?? NewPath()));

    private static WorldService World(ProgressionService service) => new WorldService(service);

    private static void FirstTrip(ProgressionService service, string suffix = "first")
    {
        var result = service.GrantRoomClear(1, 100 + suffix.Length, suffix);
        Check(result.Ok, "First trip did not clear: " + result.Message);
    }

    private static GameProfile Copy(GameProfile profile) =>
        ProfileCodec.Decode(ProfileCodec.Encode(profile), SaveEnvelope.CurrentVersion);

    private static void CheckGuaranteedMaterialAndBridgeReload(CombatConfig config)
    {
        for (int seed = 0; seed < 8; seed++)
        {
            var fixture = NewService(config);
            Check(fixture.GrantRoomClear(1, seed, "guaranteed-" + seed).Ok,
                "First clear failed for seed " + seed);
            Check(fixture.MaterialCount(WorldService.KeyMaterial) == 1,
                "First clear did not guarantee exactly one key material for seed " + seed);
        }

        string path = NewPath();
        var service = NewService(config, path);
        var world = World(service);
        Check(world.State.landmarkChoice == "unselected", "New save did not record explicit unselected choice");
        FirstTrip(service);
        var preview = world.PreviewRepair("bridge");
        Check(preview.CanConfirm && service.MaterialCount(WorldService.KeyMaterial) == 1,
            "Repair preview mutated or failed to preview");
        var repaired = world.Repair("bridge", "repair-bridge");
        Check(repaired.Ok && service.MaterialCount(WorldService.KeyMaterial) == 0,
            "Bridge repair did not consume exactly the key material");
        Check(world.State.landmarkChoice == "bridge" &&
              world.State.openedRoutes.Contains("sentry_route") &&
              world.State.teleports.Contains("teleport.mountain_road") &&
              world.Facility("town.bridge") == "repaired" &&
              world.Facility("town.clock") == "stopped",
            "Bridge transaction did not persist route, teleport and landmark states together");

        var reloaded = World(NewService(config, path));
        Check(reloaded.State.landmarkChoice == "bridge" &&
              reloaded.Facility("town.bridge") == "repaired" &&
              reloaded.State.openedRoutes.Contains("sentry_route") &&
              reloaded.State.teleports.Contains("teleport.mountain_road"),
            "Bridge, route or teleport state was lost after reopen");
    }

    private static void CheckClockBranchAndSameBoss(CombatConfig config)
    {
        var bridgeService = NewService(config);
        var bridgeWorld = World(bridgeService);
        FirstTrip(bridgeService);
        Check(bridgeWorld.Repair("bridge", "bridge").Ok, "Bridge branch setup failed");
        var bridgeSession = new AdventureSession(config, bridgeService, false, bridgeWorld);
        Check(bridgeSession.EnterWorldRoute(bridgeWorld.Route("sentry_route"), out _),
            "Bridge route could not enter");

        var clockService = NewService(config);
        var clockWorld = World(clockService);
        FirstTrip(clockService);
        Check(clockWorld.Repair("clock", "clock").Ok, "Clock branch setup failed");
        Check(clockWorld.State.landmarkChoice == "clock" &&
              clockWorld.Facility("town.bridge") == "broken" &&
              !clockWorld.State.openedRoutes.Contains("sentry_route"),
            "Clock choice did not leave bridge unselected/broken");
        var clockSession = new AdventureSession(config, clockService, false, clockWorld);
        Check(clockSession.EnterWorldRoute(clockWorld.Route("bell_gate"), out _),
            "Clock route could not enter");

        Check(bridgeSession.Battle.Room == 2 && clockSession.Battle.Room == 2,
            "Both branches did not reach the same boss room index");
        Check(bridgeSession.Battle.CurrentRoomName == clockSession.Battle.CurrentRoomName &&
              bridgeSession.Battle.CurrentRoomName == "双阶段守门人",
            "Branches reached different encounters");
        Check(bridgeWorld.Route("sentry_route").mode == "boss_direct" &&
              clockWorld.Route("bell_gate").mode == "boss_bell" &&
              !bridgeSession.BellAvailable && clockSession.BellAvailable,
            "Bridge/clock handling differences were not represented in the session");
        var boss = clockSession.Battle.Enemies[0];
        boss.CurrentAttack = boss.Attacks[0];
        boss.State = EnemyState.Warning;
        boss.StateMs = 100;
        boss.StateDurationMs = boss.CurrentAttack.warningMs;
        Check(clockSession.UseBell(), "Clock route could not ring its one-use bell");
        Check(!clockSession.UseBell(), "Clock route allowed bell spam in the same room");
    }

    private static void CheckCancellationInsufficientAndIdempotence(CombatConfig config)
    {
        var empty = NewService(config);
        var emptyWorld = World(empty);
        var insufficient = emptyWorld.Repair("bridge", "too-early");
        Check(insufficient.Code == WorldCode.MaterialsInsufficient &&
              empty.MaterialCount(WorldService.KeyMaterial) == 0 &&
              emptyWorld.State.landmarkChoice == "unselected",
            "Insufficient repair consumed resources or changed choice");

        var service = NewService(config);
        var world = World(service);
        FirstTrip(service);
        int before = service.MaterialCount(WorldService.KeyMaterial);
        world.PreviewRepair("clock");
        Check(service.MaterialCount(WorldService.KeyMaterial) == before &&
              world.State.landmarkChoice == "unselected",
            "Preview/cancel path changed resources before confirmation");
        var first = world.Repair("clock", "same-request");
        var duplicate = world.Repair("clock", "same-request");
        var secondChoice = world.Repair("bridge", "other-request");
        Check(first.Ok && duplicate.Code == WorldCode.DuplicateRequest &&
              secondChoice.Code == WorldCode.ChoiceLocked,
            "Rapid duplicate or second landmark was not rejected");
        Check(service.MaterialCount(WorldService.KeyMaterial) == 0 &&
              world.State.landmarkChoice == "clock",
            "Duplicate repair deducted or changed the choice twice");
    }

    private static void CheckRetryAndRewardIdempotence(CombatConfig config)
    {
        var service = NewService(config);
        var world = World(service);
        FirstTrip(service);
        Check(world.Repair("bridge", "bridge").Ok, "Bridge setup failed");
        var session = new AdventureSession(config, service, false, world);
        Check(session.EnterWorldRoute(world.Route("sentry_route"), out _), "World boss entry failed");
        string before = ProfileCodec.Encode(service.Profile);
        Check(session.RetryRoom(), "Room retry failed");
        string after = ProfileCodec.Encode(service.Profile);
        Check(before == after, "Failure/retry rewrote town repair state, materials or equipment");
        int encounter = service.Profile.encounterCounter;
        var firstClear = service.GrantRoomClear(3, 88, "boss-first");
        var duplicate = service.GrantRoomClear(3, 88, "boss-first");
        Check(firstClear.Ok && duplicate.Code == ProgressionCode.DuplicateRequest &&
              service.Profile.encounterCounter == encounter + 1,
            "Returning or retrying duplicated the boss first-clear reward");
        var routeFirst = world.CompleteRoute("sentry_route", "route-clear", false);
        var routeAgain = world.CompleteRoute("sentry_route", "route-clear", false);
        Check(routeFirst.Ok && routeAgain.Code == WorldCode.DuplicateRequest,
            "Route completion was not idempotent");
    }

    private static void CheckLegacyMigrationAndRecovery(CombatConfig config)
    {
        string sourcePath = NewPath();
        var source = NewService(config, sourcePath);
        source.GrantRoomClear(1, 11, "legacy-1");
        source.GrantRoomClear(2, 22, "legacy-2");
        var craft = source.Craft("tempered_blade", "legacy-craft");
        var enhance = source.Enhance(craft.Item.instanceId, 1, "legacy-enhance");
        Check(enhance.EnhancementSucceeded, "Legacy fixture enhancement failed");
        source.Equip(craft.Item.instanceId, "weapon", "legacy-equip");
        var legacy = Copy(source.Profile);
        string legacyPath = NewPath();
        ProfileStorage.WriteComplete(legacyPath,
            Encoding.UTF8.GetBytes(SaveEnvelope.Create(ProfileCodec.EncodeLegacyV1(legacy), 1)));
        var migrated = new ProgressionService(config, new ProfileStorage(legacyPath));
        Check(migrated.Profile.level == legacy.level &&
              migrated.Profile.inventory.Count == legacy.inventory.Count &&
              migrated.Profile.materials.Count == legacy.materials.Count &&
              migrated.Profile.recipes.Count == legacy.recipes.Count &&
              migrated.Profile.presets.Count == legacy.presets.Count,
            "M2 v1 migration lost progression assets");
        Check(migrated.Profile.inventory.Exists(item => item.itemId == "tempered_blade" && item.enhancement == 1),
            "M2 v1 migration lost enhancement");
        Check(migrated.Profile.world.landmarkChoice == "unselected" &&
              migrated.Profile.world.facilities.Count == 0,
            "M2 v1 migration did not apply safe world defaults");
        migrated.Profile.world.worldFlags.Add("future.season.4.unknown");
        Check(migrated.SaveNow(out _), "Migrated profile could not write v2");
        var reloaded = NewService(config, legacyPath);
        Check(reloaded.Profile.world.worldFlags.Contains("future.season.4.unknown"),
            "Unknown future flag was not preserved across save/reload");

        string missingPath = NewPath();
        var missingStore = new ProfileStorage(missingPath);
        var first = Copy(source.Profile); first.experience = 5; first.world.questStage = "backup";
        var second = Copy(source.Profile); second.experience = 9; second.world.questStage = "formal";
        missingStore.Save(first);
        missingStore.Save(second);
        ProfileStorage.WriteComplete(missingStore.SavePath, Encoding.UTF8.GetBytes(
            SaveEnvelope.Create(ProfileCodec.EncodeLegacyV1(second), 2)));
        var missingRecovered = missingStore.Load();
        Check(missingRecovered.Status == ProfileLoadStatus.RecoveredBackup &&
              missingRecovered.Profile.world.questStage == "backup",
            "v2 missing world state did not recover usable backup");

        string corruptPath = NewPath();
        var corruptStore = new ProfileStorage(corruptPath);
        corruptStore.Save(first);
        corruptStore.Save(second);
        string payload = ProfileCodec.Encode(second);
        string needle = "\"worldFlags\":[]";
        Check(payload.Contains(needle), "World flag fixture was unexpectedly non-empty");
        payload = payload.Replace(needle, "\"worldFlags\":[\"bad\",\"bad\"]");
        ProfileStorage.WriteComplete(corruptStore.SavePath,
            Encoding.UTF8.GetBytes(SaveEnvelope.Create(payload, 2)));
        var corruptRecovered = corruptStore.Load();
        Check(corruptRecovered.Status == ProfileLoadStatus.RecoveredBackup &&
              corruptRecovered.Profile.world.questStage == "backup",
            "Corrupt world flags did not recover backup");
    }

    private static void CheckHiddenEventAndWorldFeedback(CombatConfig config)
    {
        var normalService = NewService(config);
        var normalWorld = World(normalService);
        FirstTrip(normalService);
        Check(normalWorld.Repair("clock", "clock").Ok, "Normal route setup failed");
        Check(normalWorld.CompleteRoute("bell_gate", "normal-clear", false).Ok,
            "Normal boss completion failed");
        Check(normalWorld.Facility("town.lamp.gate") == "lit" &&
              !normalWorld.HasEvent(WorldService.HiddenEventId) &&
              normalWorld.Facility("town.lamplighter") == "",
            "Normal completion did not stay complete or lit the hidden NPC");

        var hiddenService = NewService(config);
        var hiddenWorld = World(hiddenService);
        FirstTrip(hiddenService);
        Check(hiddenWorld.Repair("bridge", "bridge").Ok, "Hidden route setup failed");
        var buildBefore = hiddenService.CreateBuild();
        var hidden = hiddenWorld.DiscoverHiddenEvent("hidden-request");
        Check(hidden.Ok && hiddenWorld.HasEvent(WorldService.HiddenEventId) &&
              hiddenWorld.Facility("town.lamp") == "all_lit" &&
              hiddenWorld.Facility("town.lamplighter") == "rescued",
            "Hidden event did not visibly change lights, NPC and world state");
        var duplicate = hiddenWorld.DiscoverHiddenEvent("hidden-request");
        var duplicateNewRequest = hiddenWorld.DiscoverHiddenEvent("hidden-other");
        Check(!duplicate.Ok && !duplicateNewRequest.Ok &&
              duplicateNewRequest.Code == WorldCode.AlreadyResolved,
            "Hidden event could be claimed twice");
        var buildAfter = hiddenService.CreateBuild();
        Check(Math.Abs(buildBefore.attackScale - buildAfter.attackScale) < .0001f &&
              Math.Abs(buildBefore.maxHp - buildAfter.maxHp) < .0001f,
            "Hidden event granted a permanent combat monopoly");
    }

    private static void CheckInputAndTownBlocking()
    {
        var profile = InputProfile.CreateDefault();
        Check(profile.Resolve(InputKey.Z) == InputActionId.Interact,
            "Default DNF Z did not resolve to Interact");
        var assigned = profile.Assign(InputActionId.Interact, InputKey.U);
        Check(assigned.Changed && profile.Resolve(InputKey.U) == InputActionId.Interact &&
              profile.Resolve(InputKey.Z) == InputActionId.None,
            "Custom interact key did not resolve to the same action");

        var area = new WorldAreaDefinition {
            id = "dusk_town", boundsMinX = 28, boundsMinY = 34, boundsMaxX = 612,
            boundsMaxY = 326, entryX = 320, entryY = 110,
        };
        var walk = new TownWalkController(area);
        walk.Tick(1, 1, 500, true);
        Check(Math.Abs(walk.X - 320) < .001f && Math.Abs(walk.Y - 110) < .001f,
            "Town moved while a settings/modal layer blocked input");
        walk.Tick(1, 1, 500, false);
        Check(walk.X > 320 && walk.Y > 110, "Town did not move through the normal input path");
        var blockedWalk = new TownWalkController(area);
        blockedWalk.SetObstacles(new[] { new TownObstacle {
            minX = 360, maxX = 430, minY = 34, maxY = 300,
        } });
        for (int i = 0; i < 40; i++) blockedWalk.Tick(1, 0, 50, false);
        Check(blockedWalk.X + 7 <= 360, "Town foot position crossed a declared obstacle boundary");
    }

    private sealed class FailingStore : IProfileStore
    {
        private GameProfile saved;
        public bool Fail;
        public string Description => "failing world store";
        public FailingStore(GameProfile profile) { saved = Copy(profile); }
        public ProfileLoad Load() => new ProfileLoad {
            Status = ProfileLoadStatus.Current, Profile = Copy(saved), Message = "fixture"
        };
        public void Save(GameProfile profile)
        {
            if (Fail) throw new IOException("injected");
            saved = Copy(profile);
        }
        public void MoveToTrash() { saved = null; }
    }

    private static void CheckAtomicSaveFailure(CombatConfig config)
    {
        var source = NewService(config);
        FirstTrip(source);
        var store = new FailingStore(source.Profile);
        var service = new ProgressionService(config, store);
        var world = World(service);
        int before = service.MaterialCount(WorldService.KeyMaterial);
        store.Fail = true;
        var result = world.Repair("bridge", "atomic-repair");
        Check(result.Code == WorldCode.SaveFailed &&
              service.MaterialCount(WorldService.KeyMaterial) == before &&
              world.State.landmarkChoice == "unselected",
            "Failed save leaked repair material, choice or route state");
        store.Fail = false;
        Check(world.Repair("bridge", "atomic-repair").Ok,
            "Repair request could not be retried after storage recovered");
    }

    public static void Run(CombatConfig config)
    {
        try
        {
            CheckGuaranteedMaterialAndBridgeReload(config);
            CheckClockBranchAndSameBoss(config);
            CheckCancellationInsufficientAndIdempotence(config);
            CheckRetryAndRewardIdempotence(config);
            CheckLegacyMigrationAndRecovery(config);
            CheckHiddenEventAndWorldFeedback(config);
            CheckInputAndTownBlocking();
            CheckAtomicSaveFailure(config);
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
