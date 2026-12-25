// Test only. Commands enter through the same input router as the private player.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

public sealed class RescueProbe
{
    const string Visit = "C1-04   回访", Hidden = "c1_h01_lamplighter";
    readonly CombatConfig config;
    readonly string path, way, name;
    readonly string[] operations;
    Campaign g;
    CampaignControls controls;
    InputRouter keys;
    InputKey confirm = InputKey.Z;
    int walls, rings;
    GameProfile P => g.P;
    bool Offered => g.Options.Any(o => o.name.StartsWith(Visit));
    int XP => config.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
    string Snapshot => ProfileCodec.Encode(P);
    string Files => File.ReadAllText(path) + File.ReadAllText(path + ".bak");
    string Receipt => Snapshot + Files;
    string Loot => JsonSerializer.Serialize(new { P.gold, P.itemSequence, P.encounterCounter, P.inventory, P.materials,
        P.world.landmarkChoice, P.world.openedRoutes, P.world.teleports }, new JsonSerializerOptions { IncludeFields = true });
    FileStream Block() => File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);

    RescueProbe(CombatConfig config, string folder, string way, string name, string[] operations)
    {
        this.config = config;
        this.way = way;
        this.name = name;
        this.operations = operations;
        path = Path.Combine(folder, name + ".json");
        if (File.Exists(path)) throw new IOException("Expected fresh private profile");
        Load();
    }

    void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception($"{name} {reason} / Lv.{P.level} {XP} XP / {g.Objective} / {g.Message}");
    }

    void Load()
    {
        string before = g == null ? null : Snapshot;
        g = new Campaign(config, path);
        keys = new InputRouter(new InputSettingsStore(path + ".input"));
        controls = new CampaignControls(g, keys);
        controls.ToggleSound = () => { };
        g.Signal = e => {
            if (e.Type == CombatEventType.WallStunned && e.Detail == "gate_wall_charge") ++walls;
            if (e.Type == CombatEventType.Interrupted && e.SourceId == "world.bell") ++rings;
        };
        Check(before == null || before == Snapshot, "reload changed profile");
        Check(g.Selected == 0 && !g.InRoom && !g.Pending && g.Options.Count > 0, "town");
    }

    void Press(InputKey key = InputKey.None, int x = 0, int y = 0)
    {
        UnityKeyboardAdapter.Down = key;
        UnityKeyboardAdapter.X = x;
        UnityKeyboardAdapter.Y = y;
        controls.Frame(CombatFrameClock.TickMs);
    }

    void Choose(string text)
    {
        Check(!g.InRoom && !g.Pending, "menu not available");
        for (int i = 0; i < g.Options.Count && !g.Objective.Contains(text); i++) Press(InputKey.DownArrow);
        Check(g.Objective.Contains(text), "missing " + text);
        Press(confirm);
    }

    void Pilot(int t)
    {
        var c = BattlePilot.Next(g.Battle, t);
        Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
            c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);
    }

    void Finish(string result = null)
    {
        for (int t = 0; t < 21600 && g.Running; ++t) Pilot(t);
        Check(g.Cleared && !g.Pending, "clear " + g.Battle?.EncounterId);
        if (result != null) Check(g.Message.Contains(result), "revisit outcome");
        Press(confirm);
        Check(!g.InRoom && !g.Pending, "return");
    }

    void FirstChapter(bool rescueFirst = false)
    {
        Check(!Offered && !g.CanRevisitTower, "premature");
        Choose("C1-01"); Finish();
        Choose("交巡山记录");
        if (way == "standard")
        {
            Choose("C1-02"); Finish(); Choose("回报碎石坡");
            Choose("C1-03"); Finish(); Choose("提交哨塔勘察");
        }
        else
        {
            Choose(way == "bridge" ? "修复断桥" : "修复钟楼");
            Choose("确认修复"); Choose("勘察");
        }
        Choose("听取守门人简报");
        Check(!Offered && !g.CanRevisitTower && XP == 1180, "pre-boss");
        Choose("C1-04");
        if (rescueFirst) Lure();
        Finish();
        Load();
        Check(XP == (rescueFirst ? 1540 : 1460) && Offered == !rescueFirst && g.CanRevisitTower == Offered &&
            P.claimedRewards.Contains(Hidden) == rescueFirst && g.Objective.Contains("交付首章委托"), "first win");
        if (!rescueFirst) Check(walls == 0 && g.Options.Last().name.StartsWith(Visit), "unexpected rescue or slot");
    }

    void Lure()
    {
        for (int t = 0; t < 3600 && g.Running && !g.First.HiddenEventResolved; t++)
        {
            var boss = g.Battle.Enemies.First(e => e.Definition.kind == "boss");
            if (boss.Phase < 2) { Pilot(t); continue; }
            // Run behind it to the closest edge; step out of the line after the warning locks.
            int side = boss.X > BattleSimulation.Width / 2 ? 1 : -1;
            bool dodge = boss.IsWarning || boss.State == EnemyState.Attacking;
            int lane = dodge ? (boss.Y > 480 ? -1 : 1) : Math.Sign(boss.Y - g.Battle.Y);
            Press(x: side, y: lane);
        }
        Check(g.Pending || g.First.HiddenEventResolved, $"no wall charge: {g.Battle.Phase}, hp {g.Battle.Hp}");
    }

    void Revisit()
    {
        bool clock = way == "clock";
        string route = clock ? "bell_gate" : way == "bridge" ? "sentry_route" : "mountain_trial";
        string objective = g.Objective, before = Receipt, stock = Loot;
        int xp = XP, due = P.level == 90 ? 0 : 80, claims = P.claimedRewards.Count;
        if (clock)
        {
            confirm = InputKey.Q;
            Check(keys.Assign(InputActionId.Interact, confirm).Changed, "bind Q");
            Load();
        }
        var action = g.Options.Single(o => o.name.StartsWith(Visit)).go;
        Choose(Visit);
        Check(g.Running && g.First.Active && !g.CanRevisitTower && g.Battle.EncounterId == "C1-04" &&
            g.First.WorldRouteId == route && g.ClockFight == clock && g.First.BellAvailable == clock, "entry route");
        var battle = g.Battle;
        action();
        Check(g.Battle == battle && g.Service.ActiveAdventures == 1, "stale callback in fight");
        Press(confirm);
        Check(g.First.BellAvailable == clock && rings == 0, "idle bell");
        for (int i = 0; i < 2400 && !battle.Enemies.Any(e => e.IsWarning); ++i) Press();
        Check(battle.Enemies.Any(e => e.IsWarning), "no warning");
        if (clock)
        {
            Press(InputKey.Z);
            Check(g.First.BellAvailable, "old binding");
        }
        Press(confirm);
        Check(!g.First.BellAvailable && rings == (clock ? 1 : 0), "bell gate");
        for (int t = 0; t < 21600 && g.Running; t++) Press(battle.Enemies.Any(e => e.IsWarning) ? confirm : InputKey.None);
        Check(g.Defeated && before == Receipt && rings == (clock ? 1 : 0), "death or extra bell");
        Press(InputKey.R);
        Check(g.Running && g.First.BellAvailable == clock && g.Battle.Hp == g.Battle.MaxHp, "retry");
        Finish("微光还在");
        Check(g.Objective == objective && Offered && before == Receipt, "second ordinary victory paid");
        Load();
        action = g.Options.Single(o => o.name.StartsWith(Visit)).go;
        Choose(Visit);
        using (Block())
        {
            Lure();
            Check(g.Pending && !g.Running && !g.First.HiddenEventResolved && walls == 0, "blocked event leaked");
            action(); g.Leave(); Press(InputKey.R); Press(confirm);
            Check(g.InRoom && g.Pending && !g.CanRevisitTower && before == Receipt, "pending bypass");
        }
        Press(confirm);
        Press(); // drain the committed event
        Check(g.Running && g.First.HiddenEventResolved && walls == 1 && g.First.LastReward.experience == due &&
            XP == xp + due && P.claimedRewards.Count == claims + 1 && P.claimedRewards.Count(x => x == Hidden) == 1 &&
            P.world.discoveredEvents.Contains(WorldService.HiddenEventId) && P.world.worldFlags.Contains("event.lamplighter.rescued") &&
            P.world.facilities.Any(f => f.id == "town.lamp" && f.state == "all_lit") &&
            P.world.facilities.Any(f => f.id == "town.lamplighter" && f.state == "rescued") && stock == Loot, "rescue receipt");
        string paid = Receipt;
        Check(!g.First.RetryReward(out _) && paid == Receipt, "retry double paid");
        if (way == "bridge") g.Leave(); // same handler as pause > abandon
        else Finish("点灯人已回镇");
        Check(g.Objective == objective && !Offered && !g.CanRevisitTower && paid == Receipt, "post-rescue town");
        action();
        Check(!g.InRoom && paid == Receipt, "old entry accepted");
        Load();
        Check(!Offered && !g.CanRevisitTower && paid == Receipt && g.Objective == objective, "lost on reload");
        Console.WriteLine($"PASS {name}: {route}, {rings} bell, failed fight + R, repeat win unpaid, lock/retry, wall +{due} XP, lit, {P.encounterCounter} clears, reload -> {objective}");
    }

    // Same AAA chase purchases as the baseline, resolving actual item ids after skipping two rooms.
    void Prepare(string node)
    {
        var s = g.Service;
        foreach (var op in operations.Where(o => o.StartsWith(node + ":")))
        {
            var parts = op.Split(':');
            string id = parts[2];
            if (parts[1] == "craft") Check(s.Craft(id, op).Ok, op);
            else if (parts[1] == "equip")
                Check(s.Equip(P.inventory.First(i => i.itemId == id).instanceId, s.Catalog.Item(id).slot).Ok, op);
            else if (parts[1] == "ascend")
                Check(s.Ascend(CombatBuildFactory.ActivePreset(P).Get("shoulder"), id, op).Ok, op);
            else
            {
                var slot = Enum.Parse<InputActionId>(parts[1]);
                Check(g.SetSkill(slot, P.skillLoadout.Resolve(slot, s.CreateBuild()), id), op);
            }
        }
    }

    void Late()
    {
        FirstChapter();
        Choose("交付首章委托");
        Prepare("C1-02"); Prepare("C1-03");
        bool practice = false, blocked = false;
        for (int step = 0; step < 35 && !g.Objective.StartsWith("终局试炼"); step++)
        {
            string next = g.Objective;
            Check(g.Selected == 0 && Offered && g.CanRevisitTower, "main route");
            var old = g.Options.Last().go;
            if (next.StartsWith("C3-04") && next.Contains("出发"))
            {
                Check(g.Options.Count == 6 && g.TownPages == 2, "practice page count");
                Choose("舟册练习"); old();
                Check(g.Practice != null && !g.First.Active, "revisit stole practice");
                Press(confirm);
                Check(g.Objective == next && g.Selected == 0 && g.TownPage == 0, "practice exit");
                practice = true;
            }
            if (next.Contains("出发")) Prepare(next.Split(' ')[0]);
            if (next.StartsWith("C2-01") && next.Contains("交付"))
            {
                using (Block())
                {
                    Press(confirm); old();
                    Check(g.Pending && !g.InRoom && !g.CanRevisitTower, "town pending bypass");
                    g.Refresh();
                    Check(!Offered, "pending offered");
                    blocked = true;
                }
            }
            Press(confirm);
            if (g.InRoom) Finish();
            Check(!g.Pending && !g.InRoom, next);
        }
        Load();
        Check(practice && blocked && P.level == 90 && g.Objective.StartsWith("终局试炼") &&
            g.Options.Count == 6 && g.TownPages == 2 && g.TownPage == 0, "trial menu");
        Console.WriteLine("PASS pending delivery, practice, Lv.90 menu: " + string.Join(" | ", g.Options.Select(o => o.name)));
        string before = Receipt;
        g.TurnTownPage(1);
        Check(g.Selected == 5 && g.Objective.StartsWith(Visit), "next page");
        g.TurnTownPage(-1);
        Check(g.Selected == 0, "previous page");
        Press(InputKey.UpArrow);
        Check(g.TownPage == 1 && g.Selected == 5, "up wraps to second page");
        Press(InputKey.DownArrow);
        Check(g.Selected == 0 && !g.InRoom && before == Receipt, "page changed save");
        var stale = g.Options.Last().go;
        Press(confirm); stale();
        Check(g.InTrial && !g.First.Active, "trial takeover");
        g.Leave();
        Revisit();
        Check(g.TownPages == 1 && g.Options.Count == 5 && g.Selected == 0, "page after rescue");
        Press(confirm);
        Check(g.InTrial && g.Running, "trial after rescue");
        Console.WriteLine("PASS page buttons + keyboard, capped XP, trial re-entry");
    }

    public static void Run(string folder, string json, string[] operations)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        foreach (var way in new[] { "standard", "bridge", "clock" })
        {
            var test = new RescueProbe(config, folder, way, way, operations);
            test.FirstChapter();
            if (way != "standard") test.Choose("交付首章委托");
            test.Revisit();
            if (way == "standard") test.Choose("交付首章委托");
            test.Check(test.XP == 1960 && test.g.Objective.StartsWith("C2-01"), "C2 handoff");
            test.Press(test.confirm);
            test.Check(test.g.Running && !test.g.ClockFight && test.g.Battle.EncounterId == "C2-01", "regional entry");
        }
        new RescueProbe(config, folder, "standard", "first", operations).FirstChapter(true);
        Console.WriteLine("PASS all C2-01 entries; initial rescue hides revisit");
        new RescueProbe(config, folder, "bridge", "late", operations).Late();
    }
}
