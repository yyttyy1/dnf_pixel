// Probe only: use the review keyboard shim and the real 120 Hz CampaignControls loop.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

public sealed class RouteProbe
{
    readonly CombatConfig config;
    readonly string path, settings, name;
    Campaign game;
    InputRouter keys;
    CampaignControls controls;
    InputKey confirm = InputKey.Z;
    int rings, clears;
    GameProfile P => game.P;
    int XP => config.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
    int Stock(string key) => game.Service.MaterialCount(key);
    string Disk => File.ReadAllText(path);
    string Snapshot => ProfileCodec.Encode(P);
    string Receipt => Snapshot + Disk + (File.Exists(path + ".bak") ? File.ReadAllText(path + ".bak") : "");
    FileStream FailWrites() => File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);

    RouteProbe(CombatConfig config, string folder, string name)
    {
        this.name = name;
        this.config = config;
        path = Path.Combine(folder, name + ".json");
        settings = Path.Combine(folder, name + "-keys.json");
        if (File.Exists(path)) throw new IOException("Expected a fresh profile");
        Load();
    }

    void Check(bool ok, string condition)
    {
        if (!ok) throw new Exception($"{name}: {condition} / {game.Objective} / {game.Message} / {XP} XP");
    }

    void Load()
    {
        string expected = game == null ? null : Snapshot;
        game = new Campaign(config, path);
        game.Signal = signal => {
            if (signal.Type == CombatEventType.Interrupted && signal.SourceId == "world.bell") ++rings;
            if (signal.Type == CombatEventType.RoomCleared) ++clears;
        };
        keys = new InputRouter(new InputSettingsStore(settings));
        controls = new CampaignControls(game, keys);
        controls.ToggleSound = () => { };
        Check(expected == null || Snapshot == expected, "v3 reload changed profile");
        Check(!game.InRoom && !game.Pending && game.Options.Count is > 0 and <= 5, "town options");
    }

    void Press(InputKey key = InputKey.None, int x = 0, int y = 0, float ms = CombatFrameClock.TickMs)
    {
        UnityKeyboardAdapter.Down = key;
        UnityKeyboardAdapter.X = x;
        UnityKeyboardAdapter.Y = y;
        controls.Frame(ms);
    }

    void Choose(string option)
    {
        int index = game.Options.FindIndex(o => o.name.Contains(option));
        Check(!game.InRoom && index >= 0, "missing option " + option);
        for (int i = 0; i < game.Options.Count && game.Selected != index; i++) Press(InputKey.DownArrow);
        Check(game.Selected == index, "router selection " + option);
        Press(confirm);
    }

    void Deliver(string title, int xp)
    {
        Choose(title);
        Check(!game.InRoom && !game.Pending && XP == xp, "delivery " + title);
        Load();
    }

    void Drive()
    {
        for (int tick = 0; tick < 21600 && game.Running; tick++)
        {
            var c = BattlePilot.Next(game.Battle, tick);
            Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
                c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);
        }
    }

    void Fight(string node, int xp, bool block = false)
    {
        int prior = P.encounterCounter, paid = XP, signals = clears;
        string before = Receipt;
        var retryOldOption = game.Options.Single(o => o.name.StartsWith(node)).go;
        Choose(node);
        Check(game.Running && game.Battle.EncounterId == node, "fight " + node);
        if (node == "C1-04") TestBell();
        using (block ? FailWrites() : null)
        {
            Drive();
            if (block)
            {
                Check(game.Pending && !game.Cleared && clears == signals && before == Receipt, "partly paid after save fault");
                Press(confirm);
                Check(game.Pending && clears == signals && before == Receipt, "retry under lock");
            }
        }
        if (block) Press(confirm);
        Check(game.Cleared && !game.Pending && XP == xp && P.encounterCounter == prior + 1 &&
            game.First.LastReward.experience == xp - paid && P.world.worldFlags.Contains("clear:" + node), "win " + node);
        string after = Receipt;
        Check(!game.First.RetryReward(out _) && after == Receipt, "paid twice");
        Press(confirm);
        Check(!game.InRoom && after == Receipt, "town exit changed receipt");
        if (paid == xp || node == "C1-04")
        {
            // A stale UI callback can still request a real replay; it must not pay again.
            retryOldOption();
            Check(game.Running, "replay denied");
            Drive();
            Check(game.Cleared && !game.Pending && game.First.LastReward == null && after == Receipt, "duplicate loot");
            Press(confirm);
        }
        Load();
    }

    void TestBell()
    {
        bool clock = P.world.landmarkChoice == "clock";
        string before = Receipt;
        Check(game.ClockFight == clock && game.First.BellAvailable == clock, "bell route gate");
        void Warning()
        {
            for (int t = 0; t < 2400 && !game.Battle.Enemies.Any(e => e.IsWarning); ++t) Press();
            Check(game.Running && game.Battle.Enemies.Any(e => e.IsWarning), "no warning");
        }
        Press(confirm);
        Check(rings == 0 && game.First.BellAvailable == clock, "idle press consumed bell");
        Warning();
        if (!clock)
        {
            Press(confirm);
            Check(!game.First.BellAvailable && rings == 0, "bell on other route");
            return;
        }
        Press(InputKey.Escape);
        Press(confirm);
        Press(InputKey.Escape);
        if (confirm != InputKey.Z) Press(InputKey.Z);
        Press(confirm, ms:0);
        Check(game.First.BellAvailable && rings == 0, "paused/unbound/zero tick rang");
        Press();
        Check(!game.First.BellAvailable && rings == 1, "buffered bell failed");
        Warning();
        Press(confirm);
        Check(rings == 1, "second bell same attempt");
        for (int tick = 0; tick < 21600 && game.Running; tick++) Press();
        Check(game.Defeated && before == Receipt, "defeat changed progress");
        Press(InputKey.R);
        Check(game.Running && game.First.BellAvailable && game.Battle.Hp == game.Battle.MaxHp && before == Receipt,
            "retry did not reset bell, HP or save");
        Warning();
        Press(confirm);
        Check(rings == 2 && !game.First.BellAvailable, "second attempt");
    }

    void Repair(string way)
    {
        string label = way == "clock" ? "修复钟楼" : "修复断桥";
        string other = way == "clock" ? "bridge" : "clock";
        string before = Receipt;
        Check(!game.First.ClaimChapter(way, "claim:route_survey", "locked").Ok, "survey before repair");
        Choose(label);
        Press(confirm);
        Check(Receipt == before && Stock("bell_cord") == 1, "cancel charged cord");
        Choose(label);
        using (FailWrites()) Choose("确认修复");
        Check(Receipt == before && P.world.landmarkChoice == "unselected", "failed repair committed");
        Load();
        Choose(label);
        Choose("确认修复");
        Check(P.world.landmarkChoice == way && Stock("bell_cord") == 0, "repair missing");
        Load();
        var world = new WorldService(game.Service);
        before = Receipt;
        Check(world.Repair(other, "wrong-way").Code == WorldCode.ChoiceLocked &&
            world.Repair(way, "town:repair:" + way).Code == WorldCode.DuplicateRequest &&
            !game.First.ClaimChapter(other, "claim:route_survey", "opposite").Ok &&
            P.world.openedRoutes.Contains(way == "bridge" ? "sentry_route" : "bell_gate") &&
            !P.world.openedRoutes.Contains(way == "bridge" ? "bell_gate" : "sentry_route") &&
            !game.Options.Any(o => o.name.Contains("修复")) && before == Receipt, "cross-route or stale payment");
        int due = 840 - XP, fights = P.encounterCounter, bag = P.inventory.Count;
        Check(game.Objective.Contains("勘察") && game.Options[0].hint.Contains(due.ToString()), "survey preview");
        using (FailWrites()) Press(confirm);
        Check(before == Receipt, "failed survey committed");
        Load();
        Deliver("勘察", 840);
        before = Receipt;
        Check(P.claimedRewards.Count == 6 && P.encounterCounter == fights && bag == P.inventory.Count &&
            P.world.worldFlags.Contains("clear:C1-02") == (fights == 2) &&
            !P.world.worldFlags.Contains("clear:C1-03") &&
            game.First.ClaimChapter(way, "claim:route_survey", "town:survey:" + way).Code == ProgressionCode.DuplicateRequest &&
            game.First.ClaimChapter(way, "claim:route_survey", "second").Code == ProgressionCode.AlreadyClaimed &&
            before == Receipt, "survey replay or virtual win");
        Console.WriteLine($"PASS {name}: recovery, exclusive {way}, {due} XP once, {fights} real win(s)");
    }

    void ThroughChapter(string way, bool mixed)
    {
        Check(P.level == 1 && game.Options.Count == 1 && new WorldService(game.Service).Repair("bridge", "early").Code ==
            WorldCode.MaterialsInsufficient, "missing initial material gate");
        Fight("C1-01", 60);
        Check(game.Options.Count == 1 && Stock("bell_cord") == 1, "repair before patrol report");
        Deliver("交巡山记录", 150);
        Check(game.Options.Count == 3 && game.Objective.StartsWith("C1-02"), "default route");
        if (way == "standard" || mixed)
        {
            Fight("C1-02", 270);
            Deliver("回报碎石坡", 420);
        }
        if (way == "standard")
        {
            Fight("C1-03", 610);
            Deliver("提交哨塔勘察", 840);
        }
        else Repair(way);
        if (mixed) Fight("C1-03", 840);
        Deliver("听取守门人简报", 1180);
        if (way == "clock" && !mixed)
        {
            confirm = InputKey.Q;
            Check(keys.Assign(InputActionId.Interact, confirm).Changed, "rebind failed");
            Load();
            Check(keys.KeyLabel(InputActionId.Interact) == "Q", "binding lost");
        }
        Fight("C1-04", 1460, way == "bridge");
        int wins = mixed || way == "standard" ? 4 : 2;
        var pathId = way == "standard" ? "mountain_trial" : way == "bridge" ? "sentry_route" : "bell_gate";
        Check(P.world.claimedWorldRewards.Count(s => s == "route:" + pathId) == 1 &&
            P.encounterCounter == wins && Stock("tower_seal") == 2 && Stock("gate_shard") >= 1 &&
            Stock("bell_cord") == (way == "standard" ? 1 : 0) && P.inventory.Any(i => i.itemId == "windstep_boots") &&
            P.inventory.Any(i => i.itemId == "watchman_blade") && game.Service.Catalog.HasBlueprint(P, "recipe.echo_charm") &&
            game.Service.Catalog.HasBlueprint(P, "recipe.duelist_charm"), "boss receipts");
        Deliver("交付首章委托", 1880);
        Check(P.level == 10 && P.claimedRewards.Count == 9 && game.Objective.StartsWith("C2-01"), "C2 locked");
        if (wins == 2)
        {
            Check(Stock("iron_ore") == 6 && Stock("ash_wood") == 5 && !game.Options.Any(o => o.name.Contains("C1-03")),
                "backtrack order");
            Fight("C1-02", 1880);
            Fight("C1-03", 1880);
        }
        Check(Stock("iron_ore") == 7 && Stock("ash_wood") == 8 && P.claimedRewards.Count == 9 && P.encounterCounter == 4 &&
            !game.Options.Any(o => o.name.Contains("补打")), "backtrack receipts");
        Press(confirm);
        Check(game.Running && game.Battle.EncounterId == "C2-01" && !game.ClockFight, "regional handoff");
        Console.WriteLine($"PASS {name}: Lv10, 1880 XP, {wins} wins at close, {rings} rings, replay safe, C2-01 entered");
    }

    public static void Run(string folder, string json)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        foreach (var way in new[] { "standard", "bridge", "clock" })
            new RouteProbe(config, folder, way).ThroughChapter(way, false);
        new RouteProbe(config, folder, "mixed").ThroughChapter("clock", true);
    }
}
