using System;
using System.Linq;
using System.IO;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using V2 = HistoricalV2;

// Only the capacity boundary is deliberately filled. Every room receipt comes from an actual battle.
public sealed class JoinTests
{
    private static CombatConfig data;
    private static RewardRow[] ledger;
    private static RouteRow[] routes;
    private static RegionLink[] regions;
    private static NodeLink[] nodes;
    private readonly string file;
    private ProgressionService service;
    private AdventureSession first;
    private WorldService world;
    private GameProfile P => service.Profile;
    private int XP => P.experience + data.progression.Where(r => r.level < P.level).Sum(r => r.expToNext);
    private string Snapshot => ProfileCodec.Encode(P);
    private int Count(string id) => service.MaterialCount(id);
    private string Instance(string id) => P.inventory.First(i => i.itemId == id).instanceId;
    private ProgressionService Read() => new ProgressionService(data, new ProfileStorage(file));
    private FileStream Block() => File.Open(file + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);
    private static void Check(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
    private JoinTests(string folder, string label) { file = Path.Combine(folder, label + ".json"); }

    private bool Activate(out string message) => first.OpenChapter(
        ledger.Where(r => r.RewardId.StartsWith("c1_", StringComparison.Ordinal)).ToArray(),
        routes, new ChapterRoomAdapter(), Array.Empty<string>(), out message);

    private void Open(bool chapter = true)
    {
        service = Read();
        world = new WorldService(service);
        first = new AdventureSession(data, service, true, world);
        if (chapter) Check(Activate(out var why), why);
    }

    private void Reopen()
    {
        var expected = Snapshot;
        var main = File.ReadAllBytes(file);
        var backup = File.ReadAllBytes(file + ".bak");
        Open();
        Check(expected == Snapshot && main.SequenceEqual(File.ReadAllBytes(file)) &&
              backup.SequenceEqual(File.ReadAllBytes(file + ".bak")), "reopening wrote or lost progress");
    }

    private void NoCommit(Action attempt)
    {
        var p = P;
        var expected = Snapshot;
        var main = File.ReadAllBytes(file);
        var backup = File.ReadAllBytes(file + ".bak");
        attempt();
        Check(p == P && expected == Snapshot && main.SequenceEqual(File.ReadAllBytes(file)) &&
            backup.SequenceEqual(File.ReadAllBytes(file + ".bak")), "rejected action changed memory or files");
    }

    // Full old bag, real M3 four-slot writer. Ore was partly spent; cord was consumed on the bridge.
    private void Migrate()
    {
        var old = new V2.GameProfile { level = 4, activePresetId = "build_b", encounterCounter = 3,
            itemSequence = 17, seed = 9007199254740993L };
        old.unlockedFeatures.AddRange(new[] { "recipe.tempered_blade", "equipment.accessory" });
        old.claimedRewards.AddRange(new[] { "floor:1", "floor:2", "floor:3" });
        old.processedRequestIds.Add("legacy:craft");
        old.materials.Add(new V2.MaterialStack { itemId = "iron_ore", quantity = 1 });
        old.materials.Add(new V2.MaterialStack { itemId = "ash_wood", quantity = 2 });
        old.materials.Add(new V2.MaterialStack { itemId = "gate_shard", quantity = 1 });
        for (int i = 1; i <= 20; i++) old.inventory.Add(new V2.ItemInstance {
            itemId = i == 1 ? "worn_sword" : "watch_charm", instanceId = "item_" + i.ToString("D4"),
            enhancement = i == 1 ? 1 : 0 });
        old.presets.Add(new V2.EquipmentPreset { id = "build_a", name = "A", weapon = "item_0001" });
        old.presets.Add(new V2.EquipmentPreset { id = "build_b", name = "B", weapon = "item_0001", accessory = "item_0020" });
        old.world.landmarkChoice = "bridge";
        old.world.openedRoutes.Add("sentry_route");
        old.world.worldFlags.Add("world.choice.bridge");
        old.world.discoveredEvents.Add(WorldService.HiddenEventId);
        string raw = V2.SaveEnvelope.Create(V2.ProfileCodec.Encode(old), 2);
        File.WriteAllText(file, raw);
        File.WriteAllText(file + ".bak", V2.SaveEnvelope.Create(V2.ProfileCodec.Encode(old), 2));
        Open(false);
        NoCommit(() => {
            using (Block()) Check(!Activate(out _), "old migration bypassed actual temp-file lock");
            Check(service.GrantRoomClear(1, 1, "bypass").Code == ProgressionCode.Locked, "legacy bypass");
        });
        Open();
        SaveEnvelope.Decode(File.ReadAllText(file), out int version, out string payload);
        Check(version == 3 && payload == Snapshot && File.ReadAllText(file + ".bak") == raw, "v3 upgrade or v2 backup");
        Check(P.seed == old.seed && XP == 540 && P.inventoryCapacity == 42 && P.inventory.Count == 22 &&
            P.itemSequence == 22 && P.encounterCounter == 3 && Count("iron_ore") == 4 && Count("ash_wood") == 7 &&
            Count("tower_seal") == 2 && Count("bell_cord") == 0 && Count("gate_shard") == 1 &&
            P.inventory.Count(i => i.itemId == "watchman_blade" || i.itemId == "windstep_boots") == 2,
            "incorrect guaranteed difference, random reroll, world material recreation or sequence collision");
        Check(P.activePresetId == "build_b" && P.presets.Count == 3 && P.inventory[0].enhancement == 1 &&
              CombatBuildFactory.ActivePreset(P).necklace == "item_0020" && P.world.landmarkChoice == "bridge" &&
              service.Catalog.HasBlueprint(P, "recipe.echo_charm"), "preset, upgrade, bridge or boss proof lost");
        Reopen();
        Check(service.Craft("echo_charm", "legacy:craft").Code == ProgressionCode.DuplicateRequest &&
            service.Craft("echo_charm", "old:seal").Ok && Count("tower_seal") == 1, "migrated blueprint consumption");
        Reopen();
        Check(P.inventory.Count == 23 && Count("tower_seal") == 1, "migration paid twice");
        Console.WriteLine("PASS historical v2 -> v3: rollback, backup, 20 -> 22/42, XP 270+190+80, no second cord or bonus; crafted 23/42");
    }

    private void Fight(string id, string route = "standard")
    {
        Check(first.EnterChapter(route, id, out string message), message);
        for (int i = 0; i < 120 * 90 && !first.Completed && !first.GateReached && !first.RewardBlocked; i++)
            first.Tick(BattlePilot.Next(first.Battle, i));
        Check((first.Completed || first.GateReached) && !first.RewardBlocked && first.Battle.EncounterId == id &&
            P.world.worldFlags.Contains("clear:" + id), id + ": " + first.LastMessage);
        Check(first.LeaveDungeon(out message), message);
    }

    private void Survey()
    {
        Open();
        Fight("C1-01");
        Check(Count("iron_ore") == 6 && Count("ash_wood") == 5 && Count("bell_cord") == 1, "first guarantee");
        Check(first.ClaimChapter("standard", "claim:patrol_report", "report").Ok && world.Repair("bridge", "bridge").Ok,
            "bridge prerequisites");
        var stale = Read();
        NoCommit(() => {
            using (Block()) Check(first.ClaimChapter("bridge", "claim:route_survey", "survey").Code ==
                ProgressionCode.SaveFailed, "survey write failure");
        });
        Reopen();
        var result = first.ClaimChapter("bridge", "claim:route_survey", "survey");
        Check(result.Ok && result.Reward.experience == 690 && XP == 840 && P.encounterCounter == 1 &&
            Count("ash_wood") == 5 && !P.world.worldFlags.Contains("clear:C1-02") &&
            !P.world.worldFlags.Contains("clear:C1-03"), "survey created unearned items");
        NoCommit(() => {
            Check(!stale.SaveNow(out _) && !world.RestAtInn("survey").Ok &&
                service.Craft("tempered_blade", "survey").Code == ProgressionCode.DuplicateRequest &&
                service.GrantRoomClear(3, 2, "floor3").Code == ProgressionCode.Locked &&
                !world.CompleteRoute("sentry_route", "world", false).Ok &&
                !first.ClaimChapter("bridge", "claim:route_survey", "again").Ok, "other entry paid twice");
        });
        Reopen();
        Fight("C1-02");
        Fight("C1-03");
        Check(XP == 840 && Count("iron_ore") == 7 && Count("ash_wood") == 8 && P.encounterCounter == 3,
            "first real clears after survey should pay materials only");
        NoCommit(() => Fight("C1-03"));
        Check(first.ClaimChapter("bridge", "claim:tower_briefing", "brief").Ok &&
            service.Craft("echo_charm", "seal").Code == ProgressionCode.Locked, "unearned boss plan");
        Fight("C1-04", "bridge");
        Check(Count("tower_seal") == 2 && service.Craft("echo_charm", "seal").Ok &&
              service.Craft("gatebreaker_edge", "blade").Ok && service.SwitchPreset("build_c").Ok &&
              service.Equip(Instance("echo_charm"), "accessory", "neck").Ok &&
              service.Equip(Instance("gatebreaker_edge"), "weapon", "equip").Ok &&
              first.ClaimChapter("bridge", "claim:chapter_close", "close").Ok, "C1 workshop chain");
        Reopen();
        Check(XP == 1880 && P.level == 10 && Count("tower_seal") == 1 && P.activePresetId == "build_c" &&
            CombatBuildFactory.ActivePreset(P).necklace == Instance("echo_charm"), "first chapter handoff");
        Console.WriteLine("PASS new v3: C1-01 -> bridge, failed survey/reopen/same ID +690 XP, C1-02/03 real clear +0 XP, C1-04 -> 2 crafts, preset C, Lv10");
    }

    private void Fill()
    {
        Check(service.TryCommitAtomic(p => {
            while (p.inventory.Count < p.inventoryCapacity)
                p.inventory.Add(new ItemInstance { itemId = "worn_sword", instanceId = "filler:" + p.inventory.Count });
            return null;
        }, out string why), why);
    }

    private void Free(int count)
    {
        Check(service.TryCommitAtomic(p => {
            while (count-- > 0)
                p.inventory.Remove(p.inventory.Last(i => i.instanceId.StartsWith("filler:", StringComparison.Ordinal)));
            return null;
        }, out string why), why);
    }

    private void Mine()
    {
        var graph = new ChapterGraph(regions, nodes, ledger.Select(r => new RewardLink {
            RewardId = r.RewardId, Trigger = r.Trigger }).ToArray());
        var claims = new RegionalClaims(service, regions, nodes, ledger);
        ChapterIntent proof = null;
        ProgressionResult result = null;
        BattleSimulation room = null;
        var route = new ChapterRoute(world, graph,
            (node, branch) => room = ChapterBattle.Start(service, node, branch), intent => {
                if (proof == null) proof = intent;
                Check(proof == intent, "changed evidence on retry");
                return result = claims.Submit(intent);
            });
        Fill();
        NoCommit(() => {
            Check(route.Enter("C2-01") && room.Enemies.Single().Definition.id == "mine_shield" &&
                  !service.SwitchPreset("build_b").Ok && !service.Unequip("weapon", "lock").Ok, "C2 admission or lock");
            for (int i = 0; i < 120 * 90 && route.Phase == ChapterPhase.Fighting; i++)
                route.Tick(BattlePilot.Next(room, i));
            Check(result?.Code == ProgressionCode.InventoryFull && route.PendingNode == "C2-01" &&
                !service.Catalog.HasBlueprint(P, "recipe.rail_trousers"), "real full bag was not blocked: " + route.Message);
        });
        route.ReturnToTown();
        Free(1);
        NoCommit(() => {
            using (Block()) Check(!route.RetrySettlement() && result.Code == ProgressionCode.SaveFailed &&
                result.Reward == null, "C2-01 ignored disk failure");
        });
        Check(ProfileCodec.Encode(Read().Profile) == Snapshot, "read after failed payment");
        Check(route.RetrySettlement() && !route.RetrySettlement() && P.processedRequestIds.Last() == proof.RequestId &&
            P.inventory.Count == P.inventoryCapacity && XP == 3404 && Count("rail_copper") == 2 &&
            service.Catalog.HasBlueprint(P, "recipe.rail_trousers"), "C2-01 same proof payment");
        Reopen();
        NoCommit(() => {
            Check(new RegionalClaims(service, regions, nodes, ledger).Submit(proof).Code == ProgressionCode.DuplicateRequest &&
                service.Craft("rail_trousers", proof.RequestId).Code == ProgressionCode.DuplicateRequest &&
                service.Craft("rail_trousers", "pants").Code == ProgressionCode.InventoryFull, "C2-01 duplicate or overflow");
        });
        Free(3);
        NoCommit(() => {
            using (Block()) Check(service.Craft("rail_trousers", "pants").Code == ProgressionCode.SaveFailed,
                "workshop ignored disk failure");
        });
        Reopen();
        Check(service.Craft("rail_trousers", "pants").Ok && Count("rail_copper") == 0 &&
              service.Equip(Instance("pit_shoulders"), "shoulder", "shoulder").Ok &&
              service.Equip(Instance("rail_trousers"), "bottom", "bottom").Ok, "craft/slot after reopen");
        Reopen();
        NoCommit(() => Check(service.Craft("rail_trousers", "pants").Code == ProgressionCode.DuplicateRequest &&
            service.Craft("rail_trousers", "pants2").Code == ProgressionCode.AlreadyCrafted &&
            !first.ClaimChapter("bridge", "claim:chapter_close", "pants").Ok && !world.RestAtInn("pants").Ok,
            "duplicate craft or cross-entry credit"));
        Console.WriteLine("PASS C2-01 mine_shield victory -> 24/24 rejected -> temp-file failure -> same live proof -> +1524 XP, 1 shoulder, 2 copper, blueprint; full craft -> blocked disk -> reopen -> same ID -> equipped");

        route = RegionalClaims.Open(service, regions, nodes, ledger,
            (node, branch) => room = ChapterBattle.Start(service, node, branch));
        bool Deliver() => route.OnInteraction(route.Current.NodeId, route.Current.Trigger);
        Check(route.Enter("C2-01") && Deliver() && route.Enter("C2-02"), "missing mine delivery");
        for (int i = 0; i < 120 * 90 && route.Phase == ChapterPhase.Fighting; i++) route.Tick(BattlePilot.Next(room, i));
        const string skill = "swordsman_whirlwind";
        var f = InputActionId.SkillSlotF;
        Check(route.Phase == ChapterPhase.Interaction && P.level < 20 && !service.TrySetSkill(f, null, skill, out _),
            "premature skill or incomplete fight: " + route.Message);
        Check(Deliver() && P.level == 20 && route.Enter("C2-A") && Deliver() && !route.Enter("C2-B"),
            "delivery and branch: " + route.Message);
        Check(service.TrySetSkill(f, null, skill, out var error), error);
        var belt = service.Craft("signal_belt", "belt");
        Check(belt.Ok && service.Equip(belt.Item.instanceId, "belt", "belt-slot").Ok, belt.Message);
        Reopen();
        route = RegionalClaims.Open(service, regions, nodes, ledger,
            (node, branch) => room = ChapterBattle.Start(service, node, branch));
        NoCommit(() => {
            Check(route.Enter("C2-03") && room.GetSkillAvailability(skill) == SkillAvailability.Ready &&
                !service.TrySetSkill(f, skill, null, out _) && service.ActiveAdventures == 1, "mine skill snapshot or lock");
            route.ReturnToTown();
            Check(first.EnterChapter("standard", "C1-02", out _) && first.BuildCommand(0, 0, a => a == f).EquippedSkillId == skill &&
                !service.TrySetSkill(f, skill, null, out _) && first.LeaveDungeon(out _) && service.ActiveAdventures == 0,
                "first chapter skill snapshot or lock");
        });
        Console.WriteLine($"PASS C2-02 -> C2-A Lv{P.level} XP {XP}, F learned and equipped with belt; C2-03 and C1-02 reopen with same skill and balanced lock");
    }

    // Structurally valid v3 payloads: only the joined catalog has all four facts needed to reject them.
    private void CatalogFallback()
    {
        var good = File.ReadAllBytes(file);
        void Reject(string name, Action<GameProfile> alter)
        {
            NoCommit(() => Check(!service.TryCommitAtomic(p => { alter(p); return null; }, out _), "saved invalid " + name));
            var candidate = P.Clone();
            alter(candidate);
            var malformed = SaveEnvelope.Create(ProfileCodec.Encode(candidate), 3);
            string path = file + "." + name;
            File.WriteAllText(path, malformed);
            File.WriteAllBytes(path + ".bak", good);
            var recovered = new ProgressionService(data, new ProfileStorage(path));
            Check(ProfileCodec.Encode(recovered.Profile) == Snapshot && File.ReadAllText(path) == malformed &&
                  File.ReadAllBytes(path + ".bak").SequenceEqual(good), "invalid " + name + " bypassed backup fallback");
        }
        Reject("xp", p => p.experience = service.LevelData.expToNext);
        Reject("rank", p => p.inventory.Single(i => i.itemId == "pit_shoulders").rank = 1);
        Reject("inactive-slot", p => p.presets.Single(t => t.id == "build_b").ring = Instance("rail_trousers"));
        Reject("skill", p => {
            p.level = 19; p.experience = 0;
            CombatBuildFactory.ActivePreset(p).belt = null;
        });
        Console.WriteLine("PASS joined v3 validation: XP / unsupported rank / inactive preset slot / premature equipped skill blocked on write and recovered from backup on read");
    }

    public static void Run(CombatConfig config, RewardRow[] all, RouteRow[] plans, RegionLink[] areas,
        NodeLink[] links, string folder)
    {
        data = config; ledger = all; routes = plans; nodes = links; regions = areas;
        new JoinTests(folder, "historical").Migrate();
        var fresh = new JoinTests(folder, "new");
        fresh.Survey();
        fresh.Mine();
        fresh.CatalogFallback();
    }
}
