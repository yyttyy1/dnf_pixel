// Test-only extension to J01's TrailProbe. Campaign code, profiles and awards are not patched.
using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

public sealed partial class TrailProbe
{
    int XP => game.P.experience + config.progression.Where(p => p.level < game.P.level).Sum(p => p.expToNext);
    int Stock(string id) => game.Service.MaterialCount(id);
    int Cord => Stock("bell_cord");
    bool Won(string node) => game.P.world.worldFlags.Contains("clear:" + node);
    readonly GuidePath path = new GuidePath();

    public static void Chapter(string folder, string assets)
    {
        foreach (string route in new[] { "standard", "bridge", "clock" })
        foreach (bool custom in new[] { false, true })
        {
            Console.WriteLine($"BEGIN {route} custom={custom}");
            var dir = Directory.CreateDirectory(Path.Combine(folder, route));
            var probe = new TrailProbe(dir.FullName, assets, custom);
            probe.Exercise(); // actual J01 bypass, returns, pause picker, locked first clear and retry
            probe.Continue(route);
        }
    }

    // Follow the guide with real collision checks; don't teleport or bypass a site menu.
    void At(string id)
    {
        var (x,y) = id switch {
            "gate" => (720,764), "notice_board" => (635,351),
            "bridge" => (228,466), "clock" => (1304,303),
            _ => throw new ArgumentOutOfRangeException(nameof(id))
        };
        var nav = world.Nav;
        bool open = world.Visual.BridgeOpen;
        Check(game.Walking && path.Find(open ? repaired : broken, nav.X, nav.Y, x, y), "no path to " + id);
        const int w = TownWalkV02.Width;
        foreach (int p in path.Points.Skip(1))
            Check(nav.Move(p%w - nav.X, p/w - nav.Y, open, false), "blocked on path to " + id);
        Check(world.Near == id, "wrong arrival: " + id);
        Use();
        Check(game.SiteMenu && game.ActiveSite == id, "missing menu: " + id);
    }

    void Pick(int row)
    {
        Check(row >= 0 && row < game.SiteCount, "row unavailable");
        for (int i = game.SiteCount; i > 0 && game.SiteIndex != row; --i) Frame(Key(MoveDown));
        Check(game.SiteIndex == row, "cursor did not reach " + row);
        Use();
    }

    void Deliver(string title, int total)
    {
        At("notice_board");
        var row = Enumerable.Range(0,game.SiteCount).Single(i => game.SiteRow(i).title.Contains(title));
        Pick(row);
        Check(game.Walking && XP == total, "delivery: " + title);
    }

    void Choice(string route)
    {
        Check(game.P.world.landmarkChoice == (route == "standard" ? "unselected" : route) &&
            world.Visual.BridgeOpen == (route == "bridge") && world.Visual.ClockRinging == (route == "clock") &&
            Cord == (route == "standard" ? 1 : 0), "wrong landmark/cord: " + route);
    }

    void Reopen(string route)
    {
        string committed = Receipt;
        Load();
        Check(Receipt == committed && Key(Interact) == (rebind ? InputKey.V : InputKey.Z) &&
            world.Near == "gate", "reload or binding changed");
        Choice(route);
    }

    void Preview(string site)
    {
        At(site);
        Check(game.SiteRoutes && game.SiteIndex == 0 && game.SiteCount == 2 &&
            game.SiteRow(1).title.Contains("确认修复"), "repair must start at cancel");
    }

    void Repair(string route)
    {
        string initial = Receipt;
        foreach (string site in new[] { "bridge", "clock" })
        {
            Preview(site);
            Frame(Key(Interact), other:Key(MoveDown)); // direction cannot purchase on the same frame
            Check(game.Walking && Receipt == initial, "cancel charged " + site);
            Preview(site);
            Frame(Key(MoveDown)); Frame(Key(Pause));
            Check(game.Walking && Receipt == initial, "escape charged " + site);
            Preview(site);
            using (File.Open(save + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
                Pick(1);
            Check(game.Walking && Receipt == initial && !game.Pending && game.Message.Contains("未提交"),
                "blocked repair changed or not attempted: " + site);
            Choice("standard");
        }
        if (route != "standard")
        {
            Preview(route); Pick(1);
            Choice(route);
            Check(Stock("iron_ore") == 6 && Stock("ash_wood") == 5 && XP == 150, "repair cost");
            string paid = Receipt;
            At(route == "clock" ? "bridge" : "clock");
            Check(game.SiteCount == 1 && !game.SiteRoutes, "second landmark still available");
            Pick(0);
            Check(game.Walking && paid == Receipt, "second landmark charged");
        }
        Reopen(route);
        Console.WriteLine($"PASS cancellation, Esc, writer lock, reload: {route} cord={Cord}");
    }

    // At the landmark the default row still returns to town. Test both real entry points.
    void LandmarkOrGate(string route, string title)
    {
        string before = Receipt;
        At(route);
        Check(game.SiteCount == 2 && game.SiteIndex == 0 && game.SiteRow(1).title.Contains(title),
            route + " missing equivalent offer: " + title);
        if (!rebind)
        {
            Pick(0);
            Check(game.Walking && before == Receipt, "landmark cancel changed progress");
            At("gate");
            Check(game.SiteRow(0).title.Contains(title), "gate missing " + title);
            Pick(0);
        }
        else Pick(1);
    }

    void GateRoom(string node, bool backfill = false)
    {
        At("gate");
        int i = Enumerable.Range(0, game.SiteCount).Single(n => game.SiteRow(n).title.StartsWith(node + " "));
        Check(game.SiteRow(i).title.Contains(backfill ? "补打" : "出发") && (backfill || i == 0), "wrong offer: " + node);
        Pick(i);
    }

    void Fight(string node, int gain, string route = "standard")
    {
        string id = route == "bridge" ? "sentry_route" : route == "clock" ? "bell_gate" : "mountain_trial";
        bool bell = route == "clock";
        Check(game.Running && game.Battle.EncounterId == node && game.First.WorldRouteId == id &&
            game.ClockFight == bell && game.First.BellAvailable == bell && !trail.Active, "entry: " + node + " / " + id);
        int start = XP, clears = game.P.encounterCounter, rings = 0;
        string claims = string.Join(",", game.P.claimedRewards);
        int wood = Stock("ash_wood"), ore = Stock("iron_ore");
        var report = new BattleReport();
        void Observe(CombatEvent e)
        {
            report.Bind(game.Battle);
            report.Read(e);
            if (e.Type == CombatEventType.Interrupted && e.SourceId == "world.bell") ++rings;
        }
        game.Signal += Observe;
        if (node == "C1-02" && gain > 0)
        {
            string before = Receipt;
            for (int t = 0; t < 21600 && game.Running; ++t) Frame(ms:CombatFrameClock.TickMs);
            Check(game.Defeated && !game.Pending && before == Receipt && report.HitsTaken > 0 &&
                !string.IsNullOrEmpty(report.LastAttack), "defeat report missing or paid");
            Console.WriteLine($"PASS defeat: {report.LastAttack}, hits={report.HitsTaken}, no award");
            Frame(Key(Retry)); report.Bind(game.Battle);
            Check(game.Running && before == Receipt && report.HitsTaken == 0 && report.LastAttack == null,
                "retry retained report or changed progress");
        }
        for (int t = 0; t < 21600 && game.Running; ++t)
        {
            var c = BattlePilot.Next(game.Battle,t);
            var attack = c.BasicAttack ? Key(BasicAttack) : c.Break ? Key(Break) : c.Guard ? Key(Guard) : InputKey.None;
            bool ring = bell && game.Battle.Enemies.Any(e => e.IsWarning || e.State == EnemyState.Attacking);
            Frame(attack, c.Horizontal, c.Depth, CombatFrameClock.TickMs, other:ring ? Key(Interact) : InputKey.None);
            report.Step(CombatFrameClock.TickMs / 1000f);
        }
        game.Signal -= Observe;
        Check(game.Cleared && !game.Pending && Won(node) && report.Best > 0 && game.P.encounterCounter == clears + 1,
            "missing clear/report: " + node);
        Check(game.First.LastReward?.experience == gain && XP == start + gain && rings == (bell ? 1 : 0)
            && !game.First.BellAvailable && !game.First.UseBell(), "wrong payout/bell: " + node);
        if (gain == 0)
            Check(claims == string.Join(",", game.P.claimedRewards) &&
                Stock("ash_wood") >= wood + (node == "C1-02" ? 2 : 1) && Stock("iron_ore") >= ore + (node == "C1-03" ? 1 : 0),
                "backfill missing items or changed entitlements: " + node);
        Use();
        Check(game.Walking && world.Near == "gate" && !game.First.BellAvailable, "cannot return after " + node);
        Console.WriteLine($"PASS {node} {id} XP+{gain} total={XP} clears={game.P.encounterCounter} rings={rings}");
    }

    void Continue(string route)
    {
        Check(XP == 60 && Cord == 1 && game.P.claimedRewards.SequenceEqual(new[] { "c1_c01_clear" }), "first victory");
        Deliver("交巡山记录",150);
        Repair(route);
        if (route == "standard")
        {
            GateRoom("C1-02"); Fight("C1-02",120); Deliver("回报碎石坡",420);
            GateRoom("C1-03"); Fight("C1-03",190); Deliver("提交哨塔勘察",840);
            Deliver("听取守门人简报",1180);
            GateRoom("C1-04");
        }
        else
        {
            LandmarkOrGate(route, route == "bridge" ? "勘察哨塔侧路" : "勘察钟楼旧门");
            Check(XP == 840 && game.P.encounterCounter == 1 && !Won("C1-02") && !Won("C1-03") &&
                game.P.claimedRewards.Count == 6 && Stock("iron_ore") == 6 && Stock("ash_wood") == 5 &&
                !game.Options.Any(o => o.name.StartsWith("C1-03 ") || o.name.StartsWith("C1-04 ")), "survey gave loot or bypassed briefing");
            LandmarkOrGate(route,"听取守门人简报");
            Check(XP == 1180, "briefing");
            Reopen(route);
            LandmarkOrGate(route,"C1-04");
        }
        Fight("C1-04",280,route);
        Deliver("交付首章委托",1880);
        Reopen(route);
        Check(game.P.level == 10 && game.P.encounterCounter == (route == "standard" ? 4 : 2) &&
            game.P.claimedRewards.Count == 9 && game.Objective.StartsWith("C2-01") && world.Visual.GateLit &&
            !world.Visual.AllLit && !world.Visual.LamplighterRescued && game.CanRevisitTower, "boss state/reload");
        if (route != "standard")
        {
            foreach (string node in new[]{"C1-02", "C1-03"})
            {
                GateRoom(node,true); Fight(node,0); Reopen(route);
                Check(!game.Options.Any(o => o.name.StartsWith(node + " ")), "backfill still offered: " + node);
            }
        }
        Check(game.P.encounterCounter == 4 && XP == 1880 && game.P.claimedRewards.Distinct().Count() == 9 &&
            world.Visual.GateLit && !world.Visual.AllLit && game.CanRevisitTower, "chapter ledger or lights");
        Console.WriteLine($"PASS chapter {route} {Key(Interact)}: XP={XP}, claims=9, clears=4, cord={Cord}, gate only");
    }
}
