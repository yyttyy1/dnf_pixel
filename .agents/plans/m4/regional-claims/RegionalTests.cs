using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;

public sealed class RegionalTests
{
    private static CombatConfig data;
    private static RegionLink[] regions;
    private static NodeLink[] nodes;
    private static RewardRow[] ledger;
    private static string root;
    private readonly string path;
    private ProgressionService service;
    private ChapterRoute route;
    private BattleSimulation room;
    private RegionalClaims claims;
    private GameProfile P => service.Profile;
    private string Snapshot => ProfileCodec.Encode(P);
    private int XP => data.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
    private string[] Plans => data.firstClears.Where(r => !r.nodeId.StartsWith("C1-") &&
        P.world.worldFlags.Contains("clear:" + r.nodeId)).SelectMany(r => r.blueprints).ToArray();

    private static void Check(bool valid, string why)
    {
        if (!valid) throw new InvalidOperationException(why);
    }

    private RegionalTests(string label, string source)
    {
        path = Path.Combine(root, label + ".json");
        File.Copy(Path.Combine(root, source + ".json"), path);
        Reload();
        Check(P.level == 10 && route.Options.Main.Single().NodeId == "C2-01", "C1 seed did not load");
    }

    private void Reload()
    {
        service = new ProgressionService(data, new ProfileStorage(path));
        claims = new RegionalClaims(service, regions, nodes, ledger);
        route = RegionalClaims.Open(service, regions, nodes, ledger, (id, branch) => {
            room = new BattleSimulation(data, true, service.CreateBuild());
            room.StartEncounter(id);
            return room;
        });
    }

    private void Win()
    {
        for (int i = 0; i < 3600 && route.Phase == ChapterPhase.Fighting; i++)
        {
            var target = room.Enemies.Single();
            float dx = target.X - room.X, dy = target.Y - room.Y;
            bool hit = Math.Abs(dx) < 83 && Math.Abs(dy) < 22 && dx * room.Facing >= 0;
            route.Tick(new CombatCommand(horizontal: hit ? 0 : Math.Sign(dx),
                depth: Math.Abs(dy) > 12 ? Math.Sign(dy) : 0, basicAttack: hit));
        }
        Check(room.Phase == BattlePhase.RoomCleared, "fixture combat did not end");
    }

    private void Confirm()
    {
        var step = route.Current;
        Check(route.OnInteraction(step.NodeId, step.Trigger), step.NodeId + ": " + route.Message);
        Check(!route.OnInteraction(step.NodeId, step.Trigger), "double click paid");
    }

    private void Deny(ChapterIntent intent, ProgressionCode code = ProgressionCode.Locked)
    {
        string original = Snapshot, disk = File.ReadAllText(path);
        var result = claims.Submit(intent);
        Check(!result.Ok && result.Reward == null && result.Code == code && original == Snapshot &&
            disk == File.ReadAllText(path), "invalid submission changed state: " + result.Message);
    }

    private void Blocked()
    {
        var graph = new ChapterGraph(regions, nodes, ledger.Select(r => new RewardLink {
            RewardId = r.RewardId, Trigger = r.Trigger }).ToArray());
        ChapterIntent original = null;
        ProgressionResult last = null;
        route = new ChapterRoute(new WorldService(service), graph, (id, branch) => {
            room = new BattleSimulation(data);
            room.StartEncounter(id);
            return room;
        }, intent => {
            if (original == null) original = intent;
            Check(intent == original, "lost pending request/evidence");
            return last = claims.Submit(intent);
        });
        while (P.inventory.Count < ProgressionService.InventoryCapacity)
            P.inventory.Add(new ItemInstance { instanceId = "filler" + P.inventory.Count, itemId = "worn_sword" });
        Check(service.SaveNow(out var why), why);
        string before = Snapshot, disk = File.ReadAllText(path);
        var first = route.Options.Main.Single();
        Deny(new ChapterIntent(first, null));
        Deny(new ChapterIntent(first, new CombatEvent(CombatEventType.RoomCleared, detail: "C2-02")));
        Deny(new ChapterIntent(first, new CombatEvent(CombatEventType.Defeated, detail: first.NodeId)));
        Check(route.Enter(first.NodeId), "first room");
        Win();
        Check(route.PendingNode == first.NodeId && last.Code == ProgressionCode.InventoryFull &&
            Snapshot == before && File.ReadAllText(path) == disk && !Plans.Any(), "full bag partial commit");
        route.ReturnToTown();
        // Synthetic storage action. No real player inventory or UI is involved.
        Check(service.TryCommitAtomic(p => { p.inventory.RemoveAt(p.inventory.Count - 1); return null; }, out why), why);
        before = Snapshot;
        disk = File.ReadAllText(path);
        using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Check(!route.RetrySettlement() && last.Code == ProgressionCode.SaveFailed && last.Reward == null &&
                Snapshot == before && File.ReadAllText(path) == disk && !Plans.Any(), "disk error partial commit");
        Check(route.RetrySettlement() && last.Ok && last.Reward.experience == 1524 &&
            P.processedRequestIds.Last() == original.RequestId && !route.RetrySettlement(), "same request retry");
        Reload();
        Check(XP == 3404 && service.MaterialCount("rail_copper") == 2 && Plans.Single() == "recipe.rail_trousers" &&
            P.inventory.Count(i => i.itemId == "pit_shoulders") == 1, "retry grant");
        Deny(original, ProgressionCode.DuplicateRequest);
        Deny(new ChapterIntent(first, original.Victory), ProgressionCode.AlreadyClaimed);
        P.processedRequestIds.Clear(); // Simulate eviction from the bounded request cache.
        Deny(original, ProgressionCode.AlreadyClaimed);
        Console.WriteLine("PASS C2-01 wrong proof / capacity / actual write failure / same intent / reload / replay after eviction");
    }

    private void Journey(int branches, int hidden)
    {
        int initialXP = XP, counters = P.encounterCounter, requestCount = P.processedRequestIds.Count;
        int items = P.inventory.Count, priorOre = service.MaterialCount("iron_ore");
        int nominal = initialXP;
        Check(!route.Enter("C2-H1") && !route.Enter("C2-A"), "premature interaction");
        for (int c = 2; c <= 4; c++)
        {
            string prefix = "C" + c + "-", side = prefix + "H1";
            int bit = 1 << (c - 2);
            string choice = prefix + ((branches & bit) == 0 ? "A" : "B");
            for (int i = 1; i <= 4; i++)
            {
                string id = prefix + "0" + i;
                Check(route.Enter(id), "cannot enter " + id + " " + route.Options.LockedReason);
                Win();
                Check(route.Phase == ChapterPhase.Interaction && route.Current.Action == ChapterAction.Deliver &&
                    P.world.worldFlags.Contains("clear:" + id), "waiting for task " + id + ": " + route.Message);
                if (c == 4 && i == 4)
                {
                    Check(!route.Options.Main.Any(s => s.NodeId == ChapterGraph.Trial), "early trial");
                    if (hidden == 7) Check(P.level == 90, "all hidden should cap on last boss");
                }
                if (c == 3 && i == 4) Check(!route.Options.Side.Any(s => s.NodeId == side), "early C3 hidden");
                Confirm();
                if (i == 2)
                {
                    var other = route.Options.Main.Single(s => s.NodeId != choice);
                    var stale = new ChapterIntent(other, null);
                    Check(route.Enter(choice), "fork");
                    Confirm();
                    Deny(stale, ProgressionCode.AlreadyClaimed);
                    Check(!route.Enter(other.NodeId) && P.world.worldFlags.Contains("choice:" + choice) &&
                        !P.world.worldFlags.Contains("choice:" + other.NodeId), "split branch");
                }
                if (i == 3 && c == 3) Check(!route.Enter(side), "C3 hidden before boss");
                if (i == (c == 3 ? 4 : 3) && (hidden & bit) != 0)
                {
                    Check(route.Enter(side), "missing side " + side);
                    Confirm();
                    Check(!route.Enter(side), "hidden repeated");
                }
            }
            nominal += ledger.Where(r => r.RewardId.StartsWith("c" + c + "_") &&
                (r.Required == 1 || (hidden & bit) != 0)).Sum(r => r.XP);
            Reload();
            Check(XP == Math.Min(nominal, 76433), "chapter XP mismatch");
        }
        Check(route.Enter(ChapterGraph.Trial), "trial inaccessible");
        route.ReturnToTown();
        foreach (var extra in route.Options.Side.AsEnumerable().Reverse())
        {
            Check(route.Enter(extra.NodeId), "cannot backtrack");
            Confirm();
        }
        Reload();
        Check(XP == 76433 && P.level == 90 && P.experience == 0 && route.Options.Side.Count == 0,
            "cap/backtrack");
        Check(Plans.Distinct().Count() == 9 && service.MaterialCount("rail_copper") == 9 &&
            service.MaterialCount("rift_salt") == 6 && service.MaterialCount("moon_quartz") == 9 &&
            service.MaterialCount("iron_ore") == priorOre + 5 && P.inventory.Count == items + 1 &&
            new[] { "rail_core", "tide_core", "dial_core" }.All(id => service.MaterialCount(id) == 1), "goods");
        Check(P.encounterCounter == counters + 12 && P.processedRequestIds.Count == requestCount + 30 &&
            ledger.Where(r => !r.RewardId.StartsWith("c1_")).All(r => P.claimedRewards.Count(k => k == r.RewardId) == 1) &&
            new[] { "C2-H1", "C3-H1", "C4-H1" }.All(id => P.world.discoveredEvents.Contains(id)), "receipt coverage");
        Check(P.unlockedSkills.Contains("swordsman_skyfall") && P.unlockedSkills.Contains("swordsman_edge_storm"), "skills");
        P.level = 89;
        Check(!route.Enter(ChapterGraph.Trial), "trial at level 89");
        P.level = 90;
        P.claimedRewards.Remove("c4_q05_close");
        Check(!route.Enter(ChapterGraph.Trial), "trial without delivery");
    }

    public static void Run(CombatConfig baseline, CombatConfig bridge, RegionLink[] areas,
        NodeLink[] links, RewardRow[] rows, string directory, bool quick)
    {
        data = bridge;
        regions = areas.Reverse().ToArray();
        nodes = links.Reverse().ToArray();
        ledger = rows.Reverse().ToArray();
        root = directory;
        // Real BattleSimulation, substitute C1-01 opponents; not an authored C2-C4 combat test.
        var template = baseline.chapterRooms.Single(r => r.nodeId == "C1-01");
        data.chapterRooms = nodes.Where(n => n.EncounterKind != "hidden" && n.EncounterKind != "branch")
            .Select(n => new ChapterRoomDefinition { nodeId = n.NodeId, name = n.Name, spawns = template.spawns }).ToArray();
        new RegionalTests("regional-errors", "standardFalse").Blocked();
        for (int b = 0; b < 8; b++)
        {
            string source = new[] { "standard", "bridge", "clock" }[b % 3] + (b % 2 == 1);
            for (int h = 0; h < (quick ? 1 : 8); h++)
                new RegionalTests($"regional-{b}-{h}", source).Journey(b, h);
            if (quick) { Console.WriteLine("PASS branch 0 / late sides"); return; }
            Console.WriteLine($"PASS branches {b} from {source} / 8 side masks / XP 76433 / 9 blueprints / ENDGAME_TRIAL");
        }
        Console.WriteLine("PASS 64 journeys; fixture fights 768; durable regional receipts 1920; actual regional enemies untested");
    }
}
