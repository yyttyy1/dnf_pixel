// Test only. Simulate keyboard edges and held keys; all routing, fights, settlements and saves are real.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        internal static InputKey First, Second, Horizontal, Vertical;
        public static bool IsDown(InputKey key) => key != InputKey.None && (key == First || key == Second);
        public static bool IsHeld(InputKey key) => key != InputKey.None && (key == Horizontal || key == Vertical);
    }
}

public sealed class TownProbe
{
    readonly string path, way;
    readonly CombatConfig config;
    readonly string[] operations;
    Campaign game;
    InputRouter keys;
    CampaignControls controls;
    TownInput town;
    GameProfile P => game.P;
    TownVisualState Visual => game.TownVisualState;
    string Snapshot => ProfileCodec.Encode(P);
    string Receipt => Snapshot + (File.Exists(path) ? File.ReadAllText(path) : "") +
        (File.Exists(path + ".bak") ? File.ReadAllText(path + ".bak") : "");
    FileStream Block() => File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);
    int XP => config.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
    int Stock => game.Service.MaterialCount("bell_cord");
    int walls, bells;

    TownProbe(string folder, CombatConfig config, string[] ops, string way)
    {
        this.config = config;
        operations = ops;
        this.way = way;
        path = Path.Combine(folder, way + ".json");
        if (File.Exists(path)) throw new IOException("Fresh isolated save required");
        Load();
    }

    void Check(bool pass, string reason)
    {
        if (!pass) throw new Exception($"{way}: {reason} / site {game.ActiveSite} / {game.Objective} / {game.Message} / {XP} XP");
    }

    void Load()
    {
        string before = game == null ? null : Snapshot;
        game = new Campaign(config, path);
        game.Signal = e => {
            if (e.Type == CombatEventType.WallStunned && e.Detail == "gate_wall_charge") ++walls;
            if (e.Type == CombatEventType.Interrupted && e.SourceId == "world.bell") ++bells;
        };
        keys = new InputRouter(new InputSettingsStore(path + ".input"));
        controls = new CampaignControls(game, keys);
        town = new TownInput(game, controls, keys);
        Check(game.Walking && (before == null || before == Snapshot), "reload");
    }

    InputKey Key(InputActionId action) => action == InputActionId.None ? InputKey.None : keys.Profile.GetKey(action);
    (bool walk, int x, int y) Press(InputActionId edge = InputActionId.None, string near = null,
        int dx = 0, int dy = 0, bool blocked = false, InputKey raw = InputKey.None, InputKey held = InputKey.None)
    {
        UnityKeyboardAdapter.First = Key(edge);
        UnityKeyboardAdapter.Second = raw;
        UnityKeyboardAdapter.Horizontal = dx == 0 ? held : Key(dx > 0 ? MoveRight : MoveLeft);
        UnityKeyboardAdapter.Vertical = dy == 0 ? InputKey.None : Key(dy > 0 ? MoveDown : MoveUp);
        bool walk = town.Frame(CombatFrameClock.TickMs, blocked, near, out int x, out int y);
        return (walk, x, y);
    }

    void Open(string site)
    {
        Check(game.Walking && game.SitePrompt(site).Length > 0, "prompt " + site);
        Check(Press(Interact, site, 1, 1) == (false, 0, 0) && game.ActiveSite == site,
            "opening gesture must not walk/commit " + site);
    }

    void Choose(string text)
    {
        int count = game.SiteCount;
        Check(count > 0, "no rows " + text);
        for (int i = 0; i < count && !game.SiteRow(game.SiteIndex).title.Contains(text); ++i)
            Check(Press(MoveDown, dy: 1) == (false, 0, 0), "menu moved feet");
        Check(game.SiteRow(game.SiteIndex).title.Contains(text), "missing row " + text);
        Press(Interact);
    }

    void Board(string text) { Open("notice_board"); Choose(text); }

    void Start(string node)
    {
        Open("gate");
        Check(game.SiteRoutes && game.SiteCount == game.Options.Count, "gate must use Options");
        Choose(node);
        Check(game.Running && game.ActiveSite == null && !game.OpenSite("inn"), "room did not own input");
    }

    void Pilot(int t)
    {
        var c = BattlePilot.Next(game.Battle, t);
        Press(c.BasicAttack ? BasicAttack : c.Guard ? Guard : c.Break ? Break : c.Chase ? Chase :
            c.Jump ? Jump : InputActionId.None, dx: c.Horizontal, dy: c.Depth);
    }

    void Finish()
    {
        for (int t = 0; t < 21600 && game.Running; ++t) Pilot(t);
        Check(game.Cleared && !game.Pending, "room clear");
        Press(Interact, "gate");
        Check(game.Walking, "result input opened gate");
    }

    void Fresh()
    {
        Check(P.level == 1 && !Visual.BridgeOpen && !Visual.ClockRinging && !Visual.GateLit &&
            !Visual.InnOpen && !Visual.AllLit && !Visual.ClueHidden && !game.OpenSite("missing"), "new world");
        Check(keys.Assign(Interact, InputKey.Q).Changed && keys.Assign(MoveRight, InputKey.K).Changed &&
            keys.Assign(Pause, InputKey.E).Changed && keys.Assign(QuickSave, InputKey.F7).Changed, "rebind");
        Press(QuickSave);
        Load();
        string before = Receipt;
        Check(Key(Interact) == InputKey.Q && Key(MoveRight) == InputKey.K && Key(Pause) == InputKey.E &&
            Key(QuickSave) == InputKey.F7 && keys.KeyLabel(Interact) == "Q", "input reload");
        Check(Press(near: "gate", raw: InputKey.Z, held: InputKey.RightArrow) == (true, 0, 0) &&
            Press(dx: 1, dy: -1) == (true, 1, -1), "bound axes");
        Check(Press(Interact, "gate", 1, 1, true) == (false, 0, 0) && game.Walking, "settings overlay");
        Press(Pause);
        Check(controls.Paused && Press(Interact, "gate", 1) == (false, 0, 0) && game.Walking, "pause");
        Press(Pause);
        foreach (var (id, tab) in new[] { ("storage", 1), ("workshop", 2), ("dojo", 3), ("notice_board", 4) })
        {
            Open(id);
            Check(game.SiteTab == tab && !game.OpenSite("gate") && Press(Interact, "gate", 1) == (false, 0, 0), id);
            Press(Pause);
            Check(!controls.Paused && game.Walking, "tab return");
        }
        foreach (var id in new[] { "cracked_wall", "bridge", "clock" })
        {
            Open(id);
            Check(!game.SiteRoutes && game.SiteCount == 1, "early site " + id);
            Press(Interact);
        }
        Open("inn"); Press(Interact);
        Check(!Visual.InnOpen && Receipt == before, "preview or cancel wrote save");
        using (Block()) { Open("inn"); Choose("休整"); }
        Check(!Visual.InnOpen && Receipt == before, "inn failure");
        Open("inn"); Choose("休整"); Load();
        Check(Visual.InnOpen && P.world.worldFlags.Contains("town.rested.full") && XP == 0, "inn reload");
        Console.WriteLine($"PASS {way} new save, mapped Q/K/E/F7, overlay, pause, tabs, clue, rest fail/retry/reload");
    }

    void ChapterOne()
    {
        Start("C1-01"); Finish();
        Check(XP == 60 && Stock == 1, "patrol reward");
        string before = Receipt;
        Open(way);
        Check(!game.SiteRoutes && game.SiteCount == 1, "material alone unlocked repair");
        Press(Pause);
        Open("notice_board");
        Check(game.SiteCount == 2, "missing patrol delivery");
        Choose("冒险手记");
        Check(game.SiteTab == 4 && game.ReadJournal().Current == 0 && before == Receipt, "journal claimed reward");
        Press(Pause);
        Board("交巡山记录");
        Check(XP == 150 && game.Options.Count == 3, "patrol delivery");
        before = Receipt;
        Open("gate"); Choose(way == "bridge" ? "修复断桥" : "修复钟楼");
        Check(game.ActiveSite == way && game.SiteIndex == 0 && game.SiteRoutes, "gate review");
        Press(Interact, raw: Key(MoveDown));
        Check(game.Walking && before == Receipt, "simultaneous action paid");
        Open(way);
        Check(game.SiteRoutes && game.SiteCount == 2 && game.SiteIndex == 0 && !game.OpenSite("inn"), "direct review");
        Press(MoveDown); Press(Pause);
        Check(game.Walking && game.Options.Count == 3 && before == Receipt, "review not discarded");
        using (Block()) { Open(way); Choose("确认修复"); }
        Check(game.Walking && before == Receipt && Stock == 1 && !Visual.ClockRinging && !Visual.BridgeOpen, "repair failure");
        Load();
        Open(way); Choose("确认修复"); Load();
        Check(Stock == 0 && P.world.landmarkChoice == way && Visual.BridgeOpen == (way == "bridge") &&
            Visual.ClockRinging == (way == "clock"), "repair reload");
        before = Receipt;
        foreach (string id in new[] { "bridge", "clock" })
        {
            Open(id); Check(!game.SiteRoutes && game.SiteCount == 1, "choice lock");
            game.PickSiteRow(1); Press(Pause);
        }
        Check(before == Receipt && Stock == 0, "choice charged twice");
        Board("勘察"); Board("听取守门人简报");
        Check(XP == 1180 && !game.CanRevisitTower, "survey");
        Start("C1-04"); Finish(); Load();
        Check(game.CanRevisitTower && XP == 1460 && Visual.GateLit && !Visual.AllLit &&
            !Visual.ClueHidden && !Visual.LamplighterRescued && walls == 0, "normal gate light");
        Console.WriteLine($"PASS {way} report gate, cancel, locked write, exclusive repair, survey, real C1-04, gate light");
    }

    void Rescue()
    {
        string objective = game.Objective, before = Receipt;
        int wins = P.encounterCounter, xp = XP;
        Open("cracked_wall");
        Check(game.SiteCount == 2 && !game.SiteRoutes && before == Receipt, "clue bypass");
        Choose("回访");
        bool clock = way == "clock";
        Check(game.Running && game.Battle.EncounterId == "C1-04" && game.ClockFight == clock &&
            game.First.WorldRouteId == (clock ? "bell_gate" : "sentry_route"), "revisit route");
        if (clock)
        {
            for (int t = 0; t < 2400 && !game.Battle.Enemies.Any(e => e.IsWarning); ++t) Press();
            Press(raw: InputKey.Z);
            Check(game.First.BellAvailable, "old bell binding");
            Press(Interact); Press(Interact);
            Check(!game.First.BellAvailable && bells == 1, "rebound bell");
        }
        Finish();
        Check(before == Receipt && game.CanRevisitTower && game.Objective == objective, "ordinary revisit paid twice");
        Open("cracked_wall"); Choose("回访");
        using (Block())
        {
            for (int t = 0; t < 3600 && game.Running; ++t)
            {
                var boss = game.Battle.Enemies.First(e => e.Definition.kind == "boss");
                if (boss.Phase < 2) { Pilot(t); continue; }
                // Dodge off the locked lane so the real guardian charge hits the wall.
                int edge = boss.X > BattleSimulation.Width / 2 ? 1 : -1;
                bool dodge = boss.IsWarning || boss.State == EnemyState.Attacking;
                int lane = dodge ? (boss.Y > 480 ? -1 : 1) : Math.Sign(boss.Y - game.Battle.Y);
                Press(dx: edge, dy: lane);
            }
            Check(game.Pending && !Visual.AllLit && !Visual.ClueHidden && walls == 0 && !game.OpenSite("cracked_wall"),
                "failed rescue leaked");
            Press(Pause); Press(Interact, "gate");
            Check(!controls.Paused && game.Pending && game.InRoom && before == Receipt, "pending escaped");
        }
        Press(Interact, "gate"); Press();
        Check(game.Running && walls == 1 && Visual.GateLit && Visual.AllLit && Visual.ClueHidden && Visual.LamplighterRescued,
            "rescue retry did not light street");
        Finish(); Load();
        Check(game.Objective == objective && Visual.AllLit && Visual.LamplighterRescued && Visual.ClueHidden &&
            !game.CanRevisitTower && !game.OpenSite("cracked_wall") && game.SitePrompt("cracked_wall") == "" &&
            P.encounterCounter == wins && XP == xp + 80 && P.claimedRewards.Count(r => r == "c1_h01_lamplighter") == 1,
            "rescued tower after reload");
        Console.WriteLine($"PASS {way} unpaid revisit, {bells} mapped bell, real wall charge, failed settlement/retry, full lights and hidden clue after reload");
    }

    void Prepare(string node)
    {
        var service = game.Service;
        foreach (string op in operations.Where(s => s.StartsWith(node + ":")))
        {
            var parts = op.Split(':');
            string id = parts[2];
            if (parts[1] == "craft") Check(service.Craft(id, op).Ok, op);
            else if (parts[1] == "equip")
                Check(service.Equip(P.inventory.First(item => item.itemId == id).instanceId, service.Catalog.Item(id).slot).Ok, op);
            else if (parts[1] == "ascend")
                Check(service.Ascend(CombatBuildFactory.ActivePreset(P).Get("shoulder"), id, op).Ok, op);
            else
            {
                var slot = Enum.Parse<InputActionId>(parts[1]);
                Check(game.SetSkill(slot, P.skillLoadout.Resolve(slot, service.CreateBuild()), id), op);
            }
        }
    }

    void Regional()
    {
        Board("交付首章委托");
        Prepare("C1-02"); Prepare("C1-03");
        bool pending = false;
        for (int step = 0; step < 28; ++step)
        {
            string next = game.Objective;
            if (next.StartsWith("C3-04") && next.Contains("出发")) break;
            if (next.Contains("出发")) Prepare(next.Split(' ')[0]);
            if (next.StartsWith("C2-01") && next.Contains("交付"))
            {
                string before = Receipt;
                using (Block())
                {
                    Board(next);
                    Check(game.Pending && !game.InRoom && !town.CanWalk && !game.OpenSite("inn"), "pending in town");
                    game.PickSiteRow(0);
                    Press(Pause); Press(QuickSave, "gate"); Press(Interact, "inn");
                    Check(!controls.Paused && game.Pending && game.ActiveSite == null && before == Receipt,
                        "pending accepted another action");
                }
                Press(Interact, "gate", 1, 1);
                Check(!game.Pending && game.Walking && game.Objective != next, "town retry");
                pending = true;
                Load();
            }
            else if (next.Contains("交付")) Board(next);
            else { Open("gate"); Choose(next); }
            if (game.InRoom) Finish();
            Check(game.Walking, "stuck at " + next);
        }
        Check(pending && game.Objective.StartsWith("C3-04") && game.Objective.Contains("出发"), "C3 practice gate");
        string state = Receipt;
        Open("dojo");
        Check(game.SiteCount == 3, "expected skills and two drills");
        Choose("技能装配"); Check(game.SiteTab == 3, "skills"); Press(Pause);
        foreach (bool counter in new[] { false, true })
        {
            Open("dojo"); Choose(counter ? "精挡反击" : "旋风双扫");
            Check(game.Practice != null && game.Practice.CounterMode == counter && !game.OpenSite("gate"), "practice entry");
            Press(Interact, "gate");
            Check(game.Walking && game.Objective.StartsWith("C3-04") && state == Receipt, "practice exit");
        }
        Console.WriteLine("PASS C2 delivery locked/retried/reloaded, actual C3-04 skills + both offered drills, practice exit unpaid");
    }

    public static void Run(string folder, string file, string[] ops)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(file), new JsonSerializerOptions { IncludeFields = true });
        foreach (var path in new[] { "bridge", "clock" })
        {
            var probe = new TownProbe(folder, config, ops, path);
            probe.Fresh();
            probe.ChapterOne();
            probe.Rescue();
            if (path == "bridge") probe.Regional();
        }
    }
}
