using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

public sealed class ChapterRouteTests
{
    private CombatConfig config;
    private ChapterGraph graph;
    private Dictionary<string, string> keys;
    private string path;
    private ProgressionService service;
    private ChapterRoute route;
    private BattleSimulation room;
    private string fork;
    private bool bagFull;
    private readonly List<ChapterIntent> calls = new List<ChapterIntent>();
    private GameProfile P => service.Profile;

    private static void Check(bool valid, string detail)
    {
        if (!valid) throw new InvalidOperationException(detail);
    }

    private void Open()
    {
        service = new ProgressionService(config, new ProfileStorage(path));
        route = new ChapterRoute(new WorldService(service), graph, (id, branch) => {
            fork = branch;
            room = new BattleSimulation(config);
            room.StartEncounter(id);
            return room;
        }, Record);
    }

    // Settlement test double: publish receipt facts only. No XP, items or level calculation.
    private ProgressionResult Record(ChapterIntent intent)
    {
        calls.Add(intent);
        bool fight = intent.Trigger == "clear:" + intent.NodeId;
        Check(fight == intent.Victory.HasValue, "wrong proof type");
        if (fight) Check(intent.Victory.Value.Type == CombatEventType.RoomCleared &&
            intent.Victory.Value.Detail == intent.NodeId, "victory evidence");
        if (bagFull) return new ProgressionResult { Code = ProgressionCode.InventoryFull };
        bool saved = service.TryCommitAtomic(p => {
            p.claimedRewards.Add(keys[intent.Trigger]);
            if (fight) p.world.worldFlags.Add(intent.Trigger);
            if (intent.NodeId == intent.Route) p.world.worldFlags.Add("choice:" + intent.NodeId);
            p.processedRequestIds.Add(intent.RequestId);
            return null;
        }, out string message);
        return new ProgressionResult { Ok = saved, Message = message,
            Code = saved ? ProgressionCode.Ok : ProgressionCode.SaveFailed };
    }

    private void Win()
    {
        for (int i = 0; i < 3600 && route.Phase == ChapterPhase.Fighting; i++)
        {
            var enemy = room.Enemies[0];
            if (!enemy.IsAlive) { route.Tick(new CombatCommand(basicAttack: true)); continue; }
            float dx = enemy.X - room.X, dy = enemy.Y - room.Y;
            bool hit = Math.Abs(dx) < 83 && Math.Abs(dy) < 22 && dx * room.Facing >= 0;
            route.Tick(new CombatCommand(horizontal: hit ? 0 : Math.Sign(dx),
                depth: Math.Abs(dy) > 12 ? Math.Sign(dy) : 0, basicAttack: hit));
        }
        Check(room.Phase == BattlePhase.RoomCleared,
            $"{room.EncounterId} {room.Phase}/{route.Phase} player={room.X},{room.Y} HP={room.Hp} " +
            $"enemy={room.Enemies[0].X},{room.Enemies[0].Y} alive={room.Enemies[0].IsAlive} {route.Message}");
    }

    private void Confirm()
    {
        var step = route.Current;
        Check(route.OnInteraction(step.NodeId, step.Trigger), step.NodeId + " " + route.Message);
        Check(!route.OnInteraction(step.NodeId, step.Trigger), "repeated interaction");
    }

    private void Start(int mask)
    {
        Open();
        P.level = 90;
        P.claimedRewards.Add("future.claim");
        P.world.worldFlags.Add("choice:C5-Z");
        P.world.worldFlags.Add("future.event");
        P.world.questStage = "future.stage";
        P.world.teleports.Add("future.port");
        P.world.landmarkChoice = new[] { "unselected", "bridge", "clock" }[mask % 3];
        P.claimedRewards.Add("c1_c04_boss");
        Check(!route.Enter("C2-01"), "missing C1 clear and delivery");
        P.claimedRewards.Add("c1_q05_chapter_close");
        Check(!route.Enter("C2-01"), "C1 claims without real clear");
        P.world.worldFlags.Add("clear:C1-04");
        P.claimedRewards.Remove("c1_q05_chapter_close");
        Check(!route.Enter("C2-01"), "C1 missing close");
        P.claimedRewards.Add("c1_q05_chapter_close");
        P.level = 9;
        Check(!route.Enter("C2-01") && route.Options.LockedReason.Contains("10"), "entry level");
        P.level = 10;
        Check(!route.Enter("C2-02") && !route.Enter("C3-01") && !route.Enter(ChapterGraph.Trial), "skip");
        Check(service.SaveNow(out string error), error);
        Check(route.Enter("C2-01"), "C2 unreachable");
        Check(!route.OnInteraction("C2-01", "clear:C2-01"), "synthetic clear");
        if (mask == 0)
        {
            string before = File.ReadAllText(path);
            for (int i = 0; i < 20000 && route.Phase == ChapterPhase.Fighting; i++) route.Tick(default);
            Check(route.Phase == ChapterPhase.Defeated && room.Hp <= 0 && calls.Count == 0, "defeat");
            Check(route.RetryRoom() && room.Hp == room.MaxHp && room.Mp == room.MaxMp &&
                room.BasicCooldownMs == 0 && room.EncounterId == "C2-01", "retry state");
            bagFull = true;
            Win();
            Check(route.Phase == ChapterPhase.Pending && !route.RetryRoom(), "lost pending victory");
            route.ReturnToTown();
            Check(!route.Enter("C2-01") && !route.Enter("C2-02") && File.ReadAllText(path) == before,
                "capacity failure advanced route");
            bagFull = false;
            Check(route.RetrySettlement() && calls[0] == calls[1] && !route.RetrySettlement(), "same receipt");
            Check(route.Enter("C2-01") && route.Phase == ChapterPhase.Interaction, "town return");
        }
        else Win();
        Confirm();
        Check(!route.Enter("C2-02") && route.Options.LockedReason.Contains("15"), "level gate");
        P.level = 90; // Exercise every subsequent predecessor check even at the level cap.
    }

    private void Chapter(string chapter, int mask, int bit)
    {
        string prefix = chapter + "-", hidden = prefix + "H1", boss = prefix + "04";
        string choice = prefix + ((mask & bit) == 0 ? "A" : "B");
        if (chapter != "C2")
        {
            Check(route.Enter(prefix + "01") && fork == "", "branch leaked across chapters");
            Win();
            Confirm();
        }
        Check(route.Enter(prefix + "02") && fork == "", "second room");
        Win();
        route.ReturnToTown();
        Open();
        Check(!route.Enter(choice) && route.Enter(prefix + "02") &&
            route.Current.Action == ChapterAction.Deliver, "missing task after reload");
        Confirm();
        Check(route.Options.Main.Count == 2 && !route.Enter(prefix + "03"), "choice gate");
        Check(route.Enter(choice) && !route.OnInteraction(choice, "claim:chapter_close"), "wrong interaction");
        if (mask == 0)
        {
            string before = File.ReadAllText(path);
            using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
                Check(!route.OnInteraction(choice, route.Current.Trigger) && route.PendingNode == choice,
                    "write error ignored");
            var failed = calls.Last();
            Check(route.Options.Main.Count == 2 && File.ReadAllText(path) == before &&
                route.RetrySettlement() && calls.Last() == failed, "choice retry changed request");
        }
        else Confirm();
        Open();
        Check(route.Options.Changes.ContainsKey(choice) && !route.Enter(prefix + "A") &&
            !route.Enter(prefix + "B") && !route.Enter(hidden), "choice lock");
        Check(route.Enter(prefix + "03") && fork == choice, "wrong branch spawn");
        Win();
        Check(!route.Options.Side.Any(s => s.NodeId == hidden), "before elite task");
        Confirm();
        if (chapter == "C3") Check(!route.Enter(hidden), "C3 side before boss");
        else if (mask == 0) Side(hidden, boss);
        Check(route.Enter(boss) && fork == choice, "boss entry");
        Win();
        Check(route.Options.Main.Single().Action == ChapterAction.Deliver &&
            !route.Options.Main.Any(x => x.NodeId == ChapterGraph.Trial), "boss clear bypassed delivery");
        if (chapter == "C3") Check(!route.Options.Side.Any(s => s.NodeId == hidden), "C3 before delivery");
        Confirm();
        if (chapter == "C3" && mask == 0) Side(hidden, "C4-01");
    }

    private void Side(string id, string expected)
    {
        var origin = route.Phase;
        Check(route.Enter(id) && !route.OnInteraction(id, "resolve:C1-H1"), "hidden event " + id);
        Confirm();
        Check(route.Phase == origin && route.Options.Main.Single().NodeId == expected &&
            !route.Enter(id) && route.Options.Changes.ContainsKey(id), "side did not return");
    }

    private void Finish(int mask)
    {
        Open();
        P.level = 89;
        Check(!route.Enter(ChapterGraph.Trial), "trial below Lv90");
        P.level = 90;
        Check(route.Enter(ChapterGraph.Trial), "trial locked");
        route.ReturnToTown();
        if (mask != 0)
            foreach (string id in new[] { "C4-H1", "C2-H1", "C3-H1" }) Side(id, ChapterGraph.Trial);
        Open();
        Check(route.Options.Side.Count == 0 && route.Options.Changes.Count == 18, "missing changes");
        Check(P.claimedRewards.Contains("future.claim") && P.world.worldFlags.Contains("choice:C5-Z") &&
            P.world.worldFlags.Contains("future.event") && P.world.questStage == "future.stage" &&
            P.world.teleports.Contains("future.port") &&
            P.world.landmarkChoice == new[] { "unselected", "bridge", "clock" }[mask % 3], "unknown flags");
        Check(P.processedRequestIds.Count == 30 && calls.Select(i => i.RequestId).Distinct().Count() == 30,
            "wrong request count");
        P.world.worldFlags.Remove("clear:C4-04");
        Check(!route.Enter(ChapterGraph.Trial), "missing C4 clear");
        P.world.worldFlags.Add("clear:C4-04");
        P.world.worldFlags.Add((mask & 1) == 0 ? "choice:C2-B" : "choice:C2-A");
        Check(!route.Enter(ChapterGraph.Trial), "dual choice");
    }

    private static void RejectPrematureSide(RegionLink[] regions, NodeLink[] nodes, RewardLink[] ledger)
    {
        var elite = nodes.Single(n => n.NodeId == "C3-03");
        var boss = nodes.Single(n => n.NodeId == "C3-04");
        elite.Side = boss.Side;
        boss.Side = "";
        try { new ChapterGraph(regions, nodes, ledger); }
        catch (ArgumentException e) when (e.Message.Contains("C3-03")) { return; }
        finally { boss.Side = elite.Side; elite.Side = ""; }
        throw new InvalidOperationException("C3-H1 was moved before the boss");
    }

    public static void Run(CombatConfig cfg, RegionLink[] regions, NodeLink[] nodes, RewardLink[] ledger, string dir)
    {
        Array.Reverse(nodes);
        Array.Reverse(regions);
        RejectPrematureSide(regions, nodes, ledger);
        var graph = new ChapterGraph(regions, nodes, ledger);
        var template = cfg.chapterRooms.Single(r => r.nodeId == "C1-01");
        cfg.chapterRooms = nodes.Where(n => n.EncounterKind != "hidden" && n.EncounterKind != "branch")
            .Select(n => new ChapterRoomDefinition { nodeId = n.NodeId, name = n.Name, spawns = template.spawns })
            .ToArray();
        for (int mask = 0; mask < 8; mask++)
        {
            var test = new ChapterRouteTests { config = cfg, graph = graph,
                keys = ledger.ToDictionary(r => r.Trigger, r => r.RewardId),
                path = Path.Combine(dir, "route-" + mask + ".json") };
            test.Start(mask);
            test.Chapter("C2", mask, 1);
            test.Chapter("C3", mask, 2);
            test.Chapter("C4", mask, 4);
            test.Finish(mask);
            Console.WriteLine($"PASS route {mask} => ENDGAME_TRIAL: 12 single-room wins, 30 unique intents");
        }
    }
}
