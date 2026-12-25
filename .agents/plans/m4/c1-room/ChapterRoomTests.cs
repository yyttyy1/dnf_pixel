using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;

public sealed class ChapterRoomTests
{
    private readonly CombatConfig config;
    private readonly RewardRow[] ledger;
    private readonly RouteRow[] plan;
    private readonly ProfileStorage store;
    private ProgressionService p;
    private ChapterClaims claims;
    private WorldService world;

    private ChapterRoomTests(CombatConfig config, RewardRow[] ledger, RouteRow[] plan, string path)
    {
        this.config = config;
        this.ledger = ledger;
        this.plan = plan;
        store = new ProfileStorage(path);
        Load();
    }

    private static void Check(bool ok, string detail)
    {
        if (!ok) throw new InvalidOperationException(detail);
    }

    private void Load()
    {
        p = new ProgressionService(config, store);
        world = new WorldService(p);
        claims = new ChapterClaims(p, ledger, plan, ClaimTests.Drops);
    }

    private void Locked(string route, string id)
    {
        Check(!ChapterGate.CanEnter(p, route, id, out _), $"Unexpected entrance {route}/{id}");
    }

    private void Claim(string route, string task)
    {
        var result = claims.Claim(route, "claim:" + task, task);
        Check(result.Ok, task + ": " + result.Message);
    }

    private static string State(BattleSimulation b) =>
        $"{b.ElapsedMs}/{b.Phase}/{b.Hp}/{b.Mp}/{b.X}/{b.Y}/{b.Action}/" +
        string.Join(";", b.Enemies.Select(e => $"{e.InstanceId}:{e.X},{e.Y},{e.State},{e.Health},{e.CurrentAttack?.id}"));

    private void LoseAndRetry(BattleSimulation b)
    {
        var initial = State(b);
        var profile = ProfileCodec.Encode(p.Profile);
        var disk = File.ReadAllText(store.SavePath);
        b.Tick(new CombatCommand(@break: true));
        Check(b.Mp < b.MaxMp && b.BreakCooldownMs > 0, "Skill not cast");
        bool overlap = false, defeated = false;
        int tick = 1;
        for (; tick < 120 * 60 && b.RoomActive; tick++)
        {
            b.Tick(default);
            overlap |= b.Enemies.All(e => e.IsWarning) &&
                b.Enemies.Any(e => e.CurrentAttack.id == "watcher_charge") &&
                b.Enemies.Any(e => e.CurrentAttack.id == "thrower_stone");
            while (b.TryDrainEvent(out var ev))
            {
                Check(ev.Type != CombatEventType.RoomCleared, "Defeat emitted a clear");
                defeated |= ev.Type == CombatEventType.Defeated;
            }
        }
        Check(defeated && b.Phase == BattlePhase.Defeated && overlap, "Missing defeat or overlapping warnings");
        var beforeRetry = b.Enemies;
        b.RetryRoom();
        Check(b.EncounterId == "C1-03" && State(b) == initial && !b.TryDrainEvent(out _) &&
            b.Hp == b.MaxHp && b.Mp == b.MaxMp && b.BreakCooldownMs == 0 && b.BasicCooldownMs == 0 &&
            b.ChaseCooldownMs == 0 && b.GuardCooldownMs == 0 && !b.Enemies.Intersect(beforeRetry).Any(), "Retry leaked state");
        Check(profile == ProfileCodec.Encode(p.Profile) && disk == File.ReadAllText(store.SavePath), "Defeat rewrote progress");
        Console.WriteLine($"PASS C1-03 overlap, defeat at tick {tick}, clean retry, prior profile intact");
    }

    private static CombatCommand Approach(BattleSimulation battle)
    {
        var target = battle.Enemies.FirstOrDefault(e => e.IsAlive);
        if (target == null) return default;
        float dx = target.X - battle.X, dy = target.Y - battle.Y;
        bool strike = Math.Abs(dx) < 83 && Math.Abs(dy) < 22 && dx * battle.Facing >= 0;
        return new CombatCommand(strike ? 0 : Math.Sign(dx), Math.Abs(dy) > 12 ? Math.Sign(dy) : 0, strike);
    }

    private void Play(string route, string id)
    {
        Check(ChapterGate.CanEnter(p, route, id, out string reason), $"{route}/{id}: {reason}");
        var room = config.chapterRooms.Single(r => r.nodeId == id);
        var path = world.Route(room.entrances.Single(e => e.route == route).worldRouteId);
        var b = new BattleSimulation(config, true, p.CreateBuild());
        b.StartEncounter(id);
        Check(b.EncounterId == id && b.CurrentRoomName == room.name && b.RoomActive, "Node mismatch");
        Check(b.Enemies.Length == room.spawns.Length && room.spawns.Select((s, index) =>
            b.Enemies[index].InstanceId == s.instanceId && b.Enemies[index].Definition.id == s.enemyId &&
            b.Enemies[index].X == s.x && b.Enemies[index].Y == s.y).All(v => v), "Spawn data mismatch");
        if (id == "C1-04")
            Check(b.Room == 2 && b.Enemies.Single().Definition == config.Enemy("gatekeeper") && room.areaId == "old_tower",
                  "Boss identity or destination mismatch");
        if (id == "C1-03")
        {
            Check(b.Room == 3 && room.areaId == "mountain_road" && b.Enemies.Length == 2 &&
                b.Enemies[0].Definition.id == "watcher_guard" && b.Enemies[1].Definition.id == "stone_thrower", "Mixed room missing");
            LoseAndRetry(b);
        }
        var inputs = new List<CombatCommand>();
        var trace = new List<string>();
        var clear = new List<CombatEvent>();
        bool rang = false;
        while (b.RoomActive && inputs.Count < 120 * 90)
        {
            if (path.mode == "boss_bell" && !rang && b.Enemies[0].IsWarning) rang = b.RingBell();
            var input = Approach(b);
            inputs.Add(input);
            b.Tick(input);
            if (id == "C1-03") trace.Add(State(b));
            while (b.TryDrainEvent(out var ev))
                if (ev.Type == CombatEventType.RoomCleared) clear.Add(ev);
        }
        Check(rang == (route == "clock") && clear.Count == 1 && clear[0].Detail == id, $"{route}/{id} clear/bell: {State(b)}");
        if (id == "C1-03")
        {
            // Fresh scene instance, same build and ordered commands, no enemy or HP mutation.
            var copy = new BattleSimulation(config, true, p.CreateBuild());
            copy.StartEncounter(id);
            for (int i = 0; i < inputs.Count; i++)
            {
                copy.Tick(inputs[i]);
                Check(State(copy) == trace[i], "Mixed-room replay drift at tick " + i);
            }
            Console.WriteLine($"PASS C1-03 replay: seed={p.Profile.seed}, ticks={inputs.Count}, X held={inputs.Count(i => i.BasicAttack)}, HP={b.Hp}/{b.MaxHp}");
        }
        for (int i = 0; i < 240; i++) b.Tick(default);
        Check(b.Phase == BattlePhase.Completed && b.EncounterId == id, "Auto-advanced past a chapter gate");
        while (b.TryDrainEvent(out var later)) Check(later.Type != CombatEventType.RoomCleared, "Duplicate clear");
        var result = claims.OnCombat(route, b.EncounterId, clear.Single(), "win:" + id);
        Check(result.Ok, $"{id} rejected by existing claims: {result.Message}");
        Check(!p.Profile.claimedRewards.Any(key => key.StartsWith("floor:")), "M3 reward entered chapter path");
    }

    private void Journey(string route, bool partial)
    {
        Locked("standard", "C1-02");
        Locked("standard", "C1-03");
        Locked("standard", "C1-H1");
        Locked(route, "C1-04");
        Play("standard", "C1-01");
        Locked("standard", "C1-02");
        Claim("standard", "patrol_report");
        if (route == "standard" || partial)
        {
            Play("standard", "C1-02");
            Locked("standard", "C1-03");
            Claim("standard", "slope_survey");
        }
        if (route == "standard")
        {
            Load();
            Play(route, "C1-03");
            Locked(route, "C1-04");
            Claim(route, "tower_route");
        }
        else
        {
            Locked(route, "C1-04");
            Check(world.Repair(route, "repair").Ok, "M3 repair rejected");
            Locked(route, "C1-04");
            Claim(route, "route_survey");
            Locked(route, "C1-03");
            if (!partial) Locked("standard", "C1-03");
        }
        Locked(route, "C1-04");
        Claim(route, "tower_briefing");
        Load();
        if (route != "standard") Locked("standard", "C1-04");
        if (route != "bridge") Locked("bridge", "C1-04");
        if (route != "clock") Locked("clock", "C1-04");
        Play(route, "C1-04");
        Claim(route, "chapter_close");
        Load();
        Check(world.HasFlag("clear:C1-04") && world.HasFlag("clear:C1-03") == (route == "standard") &&
            world.HasFlag("clear:C1-02") == (route == "standard" || partial) && p.Profile.level == 10 &&
            p.Profile.encounterCounter == (route == "standard" ? 4 : partial ? 3 : 2), "Unexpected flags, level or encounter count");
        Console.WriteLine($"PASS {route} partial={partial}, C1-04 gatekeeper, clears={p.Profile.encounterCounter}, Lv.{p.Profile.level}");
    }

    public static void Run(CombatConfig config, RewardRow[] ledger, RouteRow[] plan, string tree)
    {
        foreach (var route in new[] { "standard", "bridge", "clock" })
            foreach (var partial in route == "standard" ? new[] { false } : new[] { false, true })
                new ChapterRoomTests(config, ledger, plan, Path.Combine(tree, $"{route}-{partial}.json")).Journey(route, partial);
    }
}
