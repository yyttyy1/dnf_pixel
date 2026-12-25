using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;

public sealed class SettlementTests
{
    private static CombatConfig config;
    private static RewardRow[] ledger;
    private static RouteRow[] routes;
    private static string directory;
    private static readonly string[] mixedItems = { "iron_ore", "ash_wood", "echo_charm" };
    private readonly string path;
    private ProgressionService p;
    private AdventureSession session;
    private WorldService world;
    private int XP => config.progression.Where(r => r.level < p.Profile.level).Sum(r => r.expToNext) + p.Profile.experience;
    private string Snapshot => ProfileCodec.Encode(p.Profile);
    private string Disk => File.ReadAllText(path);
    private FileStream FailWrites() => File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);
    private static void Assert(bool ok, string detail) { if (!ok) throw new InvalidOperationException(detail); }
    private SettlementTests(string name, bool chapter = true)
    {
        path = Path.Combine(directory, name + ".json");
        Reload(chapter);
    }

    private ProgressionService Read() => new ProgressionService(config, new ProfileStorage(path));
    private bool Activate(out string why) => session.OpenChapter(ledger, routes, new ChapterRoomAdapter(), mixedItems, out why);
    private void Reload(bool chapter = true)
    {
        p = Read();
        world = new WorldService(p);
        session = new AdventureSession(config, p, true, world);
        if (chapter) Assert(Activate(out string reason), reason);
    }

    private void Claim(string route, string trigger, int xp)
    {
        string id = "town:" + trigger;
        var r = session.ClaimChapter(route, "claim:" + trigger, id);
        Assert(r.Ok && r.Reward.experience == xp, trigger + ": " + r.Message);
        Assert(session.ClaimChapter(route, "claim:" + trigger, id).Code == ProgressionCode.DuplicateRequest &&
            session.ClaimChapter(route, "claim:" + trigger, "again:" + id).Code == ProgressionCode.AlreadyClaimed,
            "repeat town reward: " + trigger);
    }

    private void Enter(string route, int node)
    {
        string id = "C1-0" + node;
        Assert(session.EnterChapter(route, id, out string reason), route + "/" + id + ": " + reason);
        Assert(session.ChapterNode == id && session.Battle.EncounterId == id &&
            session.WorldAreaId == (node == 4 ? "old_tower" : "mountain_road") &&
            session.BellAvailable == (route == "clock" && node == 4), "wrong room or bell");
        Assert(!session.ClaimChapter(route, "claim:chapter_close", "in-fight").Ok, "town claim in fight");
        if (node == 3) Assert(session.Battle.Enemies.Select(e => e.Definition.id).SequenceEqual(
            new[] { "watcher_guard", "stone_thrower" }), "C1-03 must use authored enemies");
    }

    // Fixed input policy, real 120 Hz simulation and session event queue. Never inject a receipt.
    private void Drive(bool lure = false, bool stopAtRescue = false)
    {
        var sim = session.Battle;
        bool bell = session.BellAvailable, rang = false;
        for (int tick = 0; tick < 120 * 90; tick++)
        {
            var e = sim.Enemies.FirstOrDefault(enemy => enemy.IsAlive) ?? sim.Enemies[0];
            if (bell && !rang && e.IsWarning)
            {
                rang = session.UseBell();
                Assert(rang && !session.UseBell() && !session.BellAvailable, "bell not consumed exactly once");
            }
            float dx = e.X - sim.X, dy = e.Y - sim.Y;
            bool avoid = lure && !session.HiddenEventResolved && e.Phase == 2;
            bool attack = e.IsAlive && !avoid && Math.Abs(dx) < 83 && Math.Abs(dy) < 22 && dx * sim.Facing >= 0;
            int move = avoid ? -1 : attack ? 0 : Math.Sign(dx);
            int depth = avoid && e.IsWarning ? (e.Y > 503 ? -1 : 1) : Math.Abs(dy) > 12 ? Math.Sign(dy) : 0;
            session.Tick(new CombatCommand(horizontal: move, depth: depth, basicAttack: attack));
            if (session.RewardBlocked || session.GateReached || session.Completed || (stopAtRescue && session.HiddenEventResolved))
            {
                Assert(rang == bell, "missing bell interruption");
                return;
            }
            if (sim.Phase == BattlePhase.Defeated) break;
        }
        throw new InvalidOperationException($"{session.ChapterNode} did not settle, {sim.Phase}, HP={sim.Hp}");
    }

    private void Return(int expectedXP)
    {
        Assert(!session.RewardBlocked && (session.Completed || session.GateReached) && XP == expectedXP,
            $"{session.ChapterNode} expected {expectedXP}, saw {XP}: {session.LastMessage}");
        int clears = 0;
        while (session.TryDrainEvent(out var signal))
            if (signal.Type == CombatEventType.RoomCleared && signal.Detail == session.ChapterNode) clears++;
        Assert(clears == 1, "wrong number of confirmed RoomCleared events");
        string before = Snapshot, file = Disk, backup = File.ReadAllText(path + ".bak");
        for (int i = 0; i < 300; i++) session.Tick(default);
        Assert(session.Battle.EncounterId == session.ChapterNode && !session.RetryReward(out _) &&
            session.LeaveDungeon(out _) && !session.Active && !session.RetryReward(out _), "exit or duplicate reward");
        Reload();
        Assert(Snapshot == before && file == Disk && backup == File.ReadAllText(path + ".bak"), "return/reopen rewrote save");
    }

    private void Fight(string route, int node, int xp, bool hidden = false)
    {
        Enter(route, node);
        Drive(hidden);
        Return(xp);
    }

    private void ToBoss(string route)
    {
        Assert(!session.EnterChapter(route, "C1-04", out _) && !session.EnterChapter("clock", "C1-01", out _) &&
            !session.ClaimChapter(route, "clear:C1-04", "spoof").Ok &&
            !session.ClaimChapter(route, "resolve:C1-H1", "spoof").Ok, "unearned chapter access");
        Fight("standard", 1, 60);
        Assert(p.MaterialCount("bell_cord") == 1 && p.MaterialCount("iron_ore") == 3 &&
            p.Profile.inventory.Count == 2 && !session.EnterChapter("standard", "C1-02", out _), "first drop/town gate");
        Claim("standard", "patrol_report", 90);
        if (route == "standard")
        {
            Fight(route, 2, 270);
            Assert(p.MaterialCount("ash_wood") == 2, "wrong second floor materials");
            Claim(route, "slope_survey", 150);
            Fight(route, 3, 610);
            Claim(route, "tower_route", 230);
        }
        else
        {
            Assert(!session.ClaimChapter(route, "claim:route_survey", "locked").Ok && world.Repair(route, "repair").Ok,
                "shortcut repair");
            Claim(route, "route_survey", 690);
            Assert(!world.HasFlag("clear:C1-02") && !world.HasFlag("clear:C1-03") &&
                p.MaterialCount("bell_cord") == 0 && p.Profile.encounterCounter == 1, "survey faked battle rewards");
        }
        Claim(route, "tower_briefing", 340);
        Reload();
        Assert(XP == 1180 && !session.ClaimChapter(route, "claim:chapter_close", "early").Ok, "boss gate");
    }

    private void Play(string route, bool hidden)
    {
        ToBoss(route);
        Fight(route, 4, hidden ? 1540 : 1460, hidden);
        var pathId = routes.First(r => r.Route == route).WorldRouteId;
        Assert(world.State.claimedWorldRewards.Contains("route:" + pathId) &&
            world.HasEvent(WorldService.HiddenEventId) == hidden &&
            (hidden ? world.Facility("town.lamp") == "all_lit" : world.Facility("town.lamp.gate") == "lit"), "route state");
        Claim(route, "chapter_close", 420);
        Reload();
        int expected = hidden ? 1960 : 1880;
        Assert(XP == expected && p.Profile.level == 10 && p.Profile.encounterCounter == (route == "standard" ? 4 : 2) &&
            !p.Profile.claimedRewards.Any(k => k.StartsWith("floor:")), "unexpected double XP or floor key");
        string settled = Snapshot;
        Fight(route, 4, expected);
        Assert(Snapshot == settled, "repeated boss changed profile");
        Console.WriteLine($"PASS {route} hidden={hidden} XP={expected} encounters={p.Profile.encounterCounter} replay/reload");
    }

    private void Legacy(int version)
    {
        var drops = config.dropTable;
        try
        {
            // M2 b716d4a had no bell cord. M3 855361f introduced it. Both paid 60/90/120.
            if (version == 1) config.dropTable = drops.Where(d => d.entry != "bell_cord").ToArray();
            for (int n = 1; n <= 3; n++) Assert(p.GrantRoomClear(n, 1000 + n, "legacy:" + n).Ok, "old floor");
        }
        finally { config.dropTable = drops; }
        if (version == 2) Assert(world.Repair("clock", "legacy:repair").Ok &&
            world.DiscoverHiddenEvent("legacy:rescue").Ok, "old rescue");
        Assert(XP == 270, "unexpected historical XP");
        int count = p.Profile.inventory.Count, cords = p.MaterialCount("bell_cord");
        string payload = version == 0 ? ProfileCodec.EncodeLegacyV0(p.Profile) :
            version == 1 ? ProfileCodec.EncodeLegacyV1(p.Profile) : ProfileCodec.Encode(p.Profile);
        string original = SaveEnvelope.Create(payload, version);
        ProfileStorage.WriteComplete(path, Encoding.UTF8.GetBytes(original));
        Reload(false);
        string prior = Snapshot;
        using (FailWrites())
            Assert(!Activate(out _) && !session.EnterChapter("standard", "C1-01", out _) &&
                !session.ClaimChapter("standard", "claim:patrol_report", "failed").Ok, "migration opened on error");
        Assert(!session.Enter(1, out _) && p.GrantRoomClear(1, 101, "fallback").Code == ProgressionCode.Locked,
            "failed migration fell back to legacy reward");
        Assert(prior == Snapshot && Disk == original, "migration changed original on error");
        Assert(Activate(out string why), why);
        Reload();
        Assert(File.ReadAllText(path + ".bak") == original && p.Profile.inventory.Count == count &&
            p.MaterialCount("bell_cord") == cords && p.Profile.itemSequence == count, "old items/backup changed");
        if (version == 0)
        {
            Assert(XP == 270 && p.Profile.claimedRewards.Count == 0 && p.Profile.encounterCounter == 0 &&
                !world.HasFlag("clear:C1-01"), "v0 inferred a floor from inventory or XP");
            Fight("standard", 1, 330);
            Assert(p.Profile.inventory.Last().instanceId == "item_" + (count + 1).ToString("D4"), "v0 item sequence");
            Console.WriteLine("PASS v0 retained 270, no inferred floor or retroactive grant; item sequence repaired");
            return;
        }
        int extra = version == 2 ? 80 : 0;
        Assert(XP == 460 + extra && p.Profile.encounterCounter == 3 && !world.HasFlag("clear:C1-03") &&
            world.HasFlag("clear:C1-04") && p.Profile.processedRequestIds.Contains("legacy:3"), "old entitlement mapping");
        Fight("standard", 1, 460 + extra);
        Claim("standard", "patrol_report", 90);
        Fight("standard", 2, 550 + extra);
        Assert(p.Profile.inventory.Count == count && p.MaterialCount("bell_cord") == cords, "historic loot duplicated");
        Claim("standard", "slope_survey", 150);
        Fight("standard", 3, 890 + extra);
        Claim("standard", "tower_route", 230);
        Claim("standard", "tower_briefing", 340);
        int shards = p.MaterialCount("gate_shard");
        Fight("standard", 4, 1460 + extra);
        Claim("standard", "chapter_close", 420);
        Reload();
        Assert(p.MaterialCount("gate_shard") == shards && XP == 1880 + extra && p.Profile.encounterCounter == 4 &&
            world.HasFlag("route.mountain_trial.cleared") && p.Profile.claimedRewards.Contains("floor:3"), "legacy replay");
        Console.WriteLine($"PASS v{version} 270 + 190 + hidden {extra}; migration rollback, replay, route recovery, closure {XP}");
    }

    private void ExistingReceipts()
    {
        Assert(p.GrantRoomClear(2, 102, "old:2").Ok, "old floor");
        Assert(p.TryCommitAtomic(q => {
            p.AddExperience(q, 30);
            q.claimedRewards.Add("c1_c02_clear");
            q.claimedRewards.Add("floor:4");
            q.claimedRewards.Add("floor:01");
            return null;
        }, out string why), why);
        Reload();
        Assert(XP == 120 && world.HasFlag("clear:C1-02") && !world.HasFlag("clear:C1-01") &&
            !world.HasFlag("clear:C1-04") && p.Profile.encounterCounter == 1, "credit paid twice or inferred floor");
        Console.WriteLine("PASS old + current receipt only restores the clear; unrelated floor keys ignored");
    }

    private void SparseHistory()
    {
        Assert(p.GrantRoomClear(1, 111, "old:1").Ok && world.Repair("bridge", "old:repair").Ok &&
            p.GrantRoomClear(3, 333, "old:3").Ok && world.CompleteRoute("sentry_route", "old:route", false).Ok, "sparse seed");
        Assert(p.TryCommitAtomic(q => {
            q.processedRequestIds.Add("clear:123:2");
            q.world.claimedWorldRewards.Add("event:" + WorldService.HiddenEventId);
            q.world.worldFlags.Add("event.lamplighter.rescued");
            return null;
        }, out string why), why);
        Reload();
        Assert(XP == 340 && !world.HasFlag("clear:C1-02") && !p.Profile.claimedRewards.Contains("c1_c02_clear") &&
            !p.Profile.claimedRewards.Contains("c1_h01_lamplighter"), "weak history triggered payment");
        Claim("bridge", "patrol_report", 90);
        Claim("bridge", "route_survey", 690);
        Claim("bridge", "tower_briefing", 340);
        Claim("bridge", "chapter_close", 420);
        Reload();
        Assert(XP == 1880 && p.Profile.encounterCounter == 2 && p.MaterialCount("bell_cord") == 0,
            "old bridge needed a phantom clear");
        Fight("standard", 2, 1880);
        Fight("standard", 3, 1880);
        Assert(p.Profile.encounterCounter == 4 && p.MaterialCount("ash_wood") == 3, "skipped items lost");
        Console.WriteLine("PASS v2 floors 1+3: 180 + 160, no inferred second floor or hidden XP; 690 survey, later loot only");
    }

    private void BlockedBoss()
    {
        ToBoss("standard");
        Enter("standard", 4);
        void Blocked(bool rescue)
        {
            string before = Snapshot, file = Disk, backup = File.ReadAllText(path + ".bak");
            using (FailWrites())
            {
                Drive(rescue, rescue);
                Assert(session.RewardBlocked && !session.Completed && !session.RetryRoom() &&
                    !session.RetryReward(out _) && !session.UseBell(), "blocked fight advanced");
                Assert(before == Snapshot && file == Disk && backup == File.ReadAllText(path + ".bak"), "partial save");
                while (session.TryDrainEvent(out var e))
                    Assert(e.Type != CombatEventType.RoomCleared && e.Type != CombatEventType.WallStunned, "early receipt");
            }
            Assert(session.RetryReward(out string message) && !session.RetryReward(out _), message);
            Assert(File.ReadAllText(path + ".bak") == file && ProfileCodec.Encode(Read().Profile) == Snapshot, "retry commit");
        }
        Blocked(true);
        Assert(XP == 1260 && session.HiddenEventResolved && world.Facility("town.lamp") == "all_lit" &&
            !world.HasFlag("clear:C1-04"), "failed hidden reward");
        for (int tick = 0; tick < 120 * 180 && session.Battle.RoomActive; tick++) session.Tick(default);
        Assert(session.Battle.Phase == BattlePhase.Defeated && session.RetryRoom() && session.HiddenEventResolved &&
            XP == 1260 && session.Battle.EncounterId == "C1-04", "rescue lost on death");
        Blocked(false);
        Assert(world.HasFlag("route.mountain_trial.cleared") && p.MaterialCount("gate_shard") > 0 &&
            world.Facility("town.lamp") == "all_lit", "boss retry incomplete");
        Return(1540);
        Console.WriteLine("PASS real rescue and boss writes locked: no partial receipt; retry once; defeat preserved rescue");
    }

    private void FullBag()
    {
        Assert(p.TryCommitAtomic(q => {
            while (q.inventory.Count < ProgressionService.InventoryCapacity)
                q.inventory.Add(new ItemInstance { itemId = "worn_sword", instanceId = "fixture:" + (++q.itemSequence) });
            return null;
        }, out string why), why);
        string before = Snapshot, file = Disk;
        Enter("standard", 1);
        Drive();
        Assert(session.RewardBlocked && !session.RetryReward(out _) && before == Snapshot && file == Disk && XP == 0,
            "full bag leaked XP, items or world flag");
        Assert(session.LeaveDungeon(out _) && !session.RetryReward(out _), "stale reward after exit");
        Reload();
        Enter("standard", 1);
        Drive();
        Assert(session.RewardBlocked && p.TryCommitAtomic(q => { q.inventory.RemoveAt(q.inventory.Count - 1); return null; },
            out _), "free slot fixture");
        Assert(session.RetryReward(out why), why);
        Return(60);
        Claim("standard", "patrol_report", 90);
        Assert(p.Profile.inventory.Count == ProgressionService.InventoryCapacity && XP == 150 &&
            p.MaterialCount("bell_cord") == 1, "full bag pure XP");
        Console.WriteLine("PASS inventory full and return: no partials, stale retry rejected, free slot retry, full bag pure XP");
    }

    private void Competing()
    {
        var stale = Read();
        var earlierSession = new AdventureSession(config, p, true, world);
        Assert(earlierSession.Enter(1, out _), "legacy start");
        Assert(Activate(out string why), why);
        earlierSession.Tick(default);
        Assert(earlierSession.GateReached && !earlierSession.Enter(1, out _) &&
            !earlierSession.EnterWorldRoute(world.Route("mountain_trial"), out _), "old session still active");
        Assert(stale.GrantRoomClear(1, 1, "stale").Code == ProgressionCode.SaveFailed &&
            !stale.SaveNow(out _) && stale.Profile.encounterCounter == 0, "stale service replaced chapter save");
        var left = new SettlementTests(Path.GetFileNameWithoutExtension(path));
        var right = new SettlementTests(Path.GetFileNameWithoutExtension(path));
        left.Enter("standard", 1);
        right.Enter("standard", 1);
        Parallel.Invoke(() => left.Drive(), () => right.Drive());
        Assert(left.session.RewardBlocked != right.session.RewardBlocked, "competing files paid twice");
        Reload();
        Assert(XP == 60 && p.MaterialCount("bell_cord") == 1 && p.Profile.encounterCounter == 1, "competing receipts");
        Claim("standard", "patrol_report", 90);
        Assert(world.Repair("bridge", "repair").Ok, "repair");
        string before = Snapshot, file = Disk;
        Assert(p.GrantRoomClear(2, 22, "legacy").Code == ProgressionCode.Locked &&
            !world.DiscoverHiddenEvent("legacy").Ok && !world.CompleteRoute("sentry_route", "legacy", false).Ok &&
            !session.Enter(1, out _) && !session.EnterWorldRoute(world.Route("sentry_route"), out _), "M3 bypass");
        using (FailWrites())
            Assert(session.ClaimChapter("bridge", "claim:route_survey", "a").Code == ProgressionCode.SaveFailed,
                "survey lock ignored");
        Assert(Snapshot == before && file == Disk, "survey leak");
        ProgressionResult a = null, b = null;
        Parallel.Invoke(() => a = session.ClaimChapter("bridge", "claim:route_survey", "a"),
                        () => b = session.ClaimChapter("bridge", "claim:route_survey", "b"));
        Assert(a.Ok != b.Ok && XP == 840, "parallel survey");
        Assert(p.TryCommitAtomic(q => {
            q.processedRequestIds.Clear();
            for (int i = 0; i < 128; i++) q.processedRequestIds.Add("history:" + i);
            return null;
        }, out why), why);
        Reload();
        Assert(session.ClaimChapter("bridge", "claim:route_survey", "a").Code == ProgressionCode.AlreadyClaimed &&
            XP == 840 && !session.EnterChapter("standard", "C1-03", out _) &&
            !session.EnterChapter("standard", "C1-04", out _), "request eviction or fake clear");
        Console.WriteLine("PASS superseded legacy entry, stale quicksave, two stores racing, concurrent survey, cache eviction");
    }

    private void DamagedFiles()
    {
        string current = SaveEnvelope.Create(Snapshot, SaveEnvelope.CurrentVersion);
        string future = SaveEnvelope.Create(Snapshot, SaveEnvelope.CurrentVersion + 1);
        void Put(string main, string backup)
        {
            File.WriteAllText(path, main);
            File.WriteAllText(path + ".bak", backup);
            Reload(false);
        }
        foreach (var pair in new[] { (future, current), (current, future), ("broken", "bad") })
        {
            Put(pair.Item1, pair.Item2);
            Assert(!Activate(out _) && !p.SaveNow(out _) && Disk == pair.Item1 && File.ReadAllText(path + ".bak") == pair.Item2,
                "overwrote a newer or doubly unreadable save");
        }
        Put("bad-main", current);
        Assert(Activate(out _) && File.ReadAllText(path + ".bak") == current, "backup recovery lost");
        Put(current, "bad-backup");
        Assert(Activate(out _) && File.ReadAllText(path + ".bak") == current, "backup rotation");
        var copies = Directory.GetFiles(directory, Path.GetFileName(path) + ".rejected-*").Select(File.ReadAllText).ToList();
        Assert(copies.Contains("bad-main") && copies.Contains("bad-backup"), "damaged evidence not retained");
        Console.WriteLine("PASS future primary/backup and double corruption protected; rejected originals retained");
    }

    public static void Run(CombatConfig data, RewardRow[] rewards, RouteRow[] plans, string folder)
    {
        config = data;
        ledger = rewards;
        routes = plans;
        directory = folder;
        new SettlementTests("damaged", false).DamagedFiles();
        new SettlementTests("race", false).Competing();
        new SettlementTests("full").FullBag();
        new SettlementTests("failed-boss").BlockedBoss();
        for (int v = 0; v < 3; v++) new SettlementTests("legacy-" + v, false).Legacy(v);
        new SettlementTests("overlap", false).ExistingReceipts();
        new SettlementTests("sparse", false).SparseHistory();
        foreach (string route in new[] { "standard", "bridge", "clock" })
            foreach (bool hidden in new[] { false, true })
                new SettlementTests(route + hidden).Play(route, hidden);
    }
}
