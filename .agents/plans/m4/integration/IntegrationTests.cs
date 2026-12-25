using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;

namespace M4.Integration
{
    public sealed class IntegrationTests
    {
        private readonly CombatConfig config;
        private readonly RewardRow[] ledger;
        private readonly RouteRow[] routes;
        private readonly string directory;
        private static readonly Dictionary<string, string[]> Drops = new Dictionary<string, string[]> {
            { "clear:C1-01", new[] { "bell_cord", "watchman_blade" } },
            { "clear:C1-02", new[] { "ash_wood", "scout_jacket" } },
            { "clear:C1-03", new[] { "iron_ore", "echo_charm" } },
            { "clear:C1-04", new[] { "gate_shard", "duelist_charm" } }
        };

        private IntegrationTests(CombatConfig config, RewardRow[] ledger, RouteRow[] routes, string directory)
        {
            this.config = config;
            this.ledger = ledger;
            this.routes = routes;
            this.directory = directory;
        }

        private static void Check(bool result, string message)
        {
            if (!result) throw new InvalidOperationException(message);
        }

        private ProgressionService Open(string name) => new ProgressionService(config,
            new ProfileStorage(Path.Combine(directory, name + ".json")));
        private ChapterClaims Claims(ProgressionService p) => new ChapterClaims(p, ledger, routes, Drops);
        private int XP(GameProfile p) => config.progression.Where(row => row.level < p.level).Sum(row => row.expToNext) + p.experience;

        private void Legacy(int version)
        {
            var old = Open("old-" + version);
            if (version > 0)
                for (int n = 1; n <= 3; n++) Check(old.GrantRoomClear(n, 123 + n, "old:" + n).Ok, "legacy drop");
            if (version == 2)
            {
                var w = new WorldService(old);
                Check(w.Repair("clock", "old:clock").Ok && w.DiscoverHiddenEvent("old:rescue").Ok, "old rescue");
            }
            string data = version == 0 ? ProfileCodec.EncodeLegacyV0(old.Profile) : version == 1 ?
                ProfileCodec.EncodeLegacyV1(old.Profile) : ProfileCodec.Encode(old.Profile);
            byte[] raw = Encoding.UTF8.GetBytes(SaveEnvelope.Create(data, version));
            string name = "migration-" + version;
            string path = Path.Combine(directory, name + ".json");
            ProfileStorage.WriteComplete(path, raw);
            var p = Open(name);
            var clear = new CombatEvent(CombatEventType.RoomCleared);
            var r = Claims(p).OnCombat("standard", "C1-01", clear, "first");
            Console.WriteLine($"BASELINE v{version} C1-01: {r.Code} XP={r.Reward?.experience} cords={p.MaterialCount("bell_cord")} {r.Message}");
            Check(version == 0 ? r.Code == ProgressionCode.SaveFailed && r.Message.Contains("Duplicate item instance") :
                r.Ok && r.Reward.experience == 60 && p.MaterialCount("bell_cord") == old.MaterialCount("bell_cord") + 1,
                "Original defect changed; review migration before use");
            name += "-candidate";
            path = Path.Combine(directory, name + ".json");
            ProfileStorage.WriteComplete(path, raw);
            p = Open(name);
            string before = ProfileCodec.Encode(p.Profile);
            using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
                Check(!LegacyBridge.Prepare(p, ledger, out _), "migration must fail on a locked .tmp");
            Check(ProfileCodec.Encode(p.Profile) == before && raw.SequenceEqual(File.ReadAllBytes(path)), "migration leak");
            Check(LegacyBridge.Prepare(p, ledger, out string why), why);
            p = Open(name);
            Check(LegacyBridge.Prepare(p, ledger, out why) && raw.SequenceEqual(File.ReadAllBytes(path + ".bak")), "repeated migration wrote twice");
            var c = Claims(p);
            r = c.OnCombat("standard", "C1-01", clear, "first");
            if (version == 0)
            {
                Check(r.Ok && r.Reward.experience == 60 && p.Profile.inventory.Last().instanceId == "item_0002", "v0 new item");
                Console.WriteLine("PASS v0 item sequence rebuilt; first clear paid once, original starter retained");
                return;
            }
            Check(r.Code == ProgressionCode.AlreadyClaimed && XP(p.Profile) == (version == 1 ? 460 : 540) &&
                p.Profile.encounterCounter == 3 && p.Profile.inventory.Count == old.Profile.inventory.Count &&
                p.MaterialCount("bell_cord") == old.MaterialCount("bell_cord"), "migration duplicate XP, item or clear");
            Check(c.Claim("standard", "claim:patrol_report", "report").Ok &&
                c.OnCombat("standard", "C1-02", clear, "second").Code == ProgressionCode.AlreadyClaimed &&
                c.Claim("standard", "claim:slope_survey", "slope").Ok &&
                c.OnCombat("standard", "C1-03", clear, "third").Ok &&
                c.Claim("standard", "claim:tower_route", "tower").Ok &&
                c.Claim("standard", "claim:tower_briefing", "go").Ok &&
                c.OnCombat("standard", "C1-04", clear, "boss").Code == ProgressionCode.AlreadyClaimed &&
                c.Claim("standard", "claim:chapter_close", "close").Ok, "cannot continue legacy chapter");
            p = Open(name);
            Check(XP(p.Profile) == (version == 1 ? 1880 : 1960) && p.Profile.encounterCounter == 4 &&
                old.Profile.claimedRewards.All(p.Profile.claimedRewards.Contains) &&
                old.Profile.processedRequestIds.All(p.Profile.processedRequestIds.Contains), "lost history");
            Console.WriteLine($"PASS v{version} old=270 delta=190 hidden={(version == 1 ? 0 : 80)} after closure={XP(p.Profile)}; .tmp rollback, backup, reload and dupe checks");
        }

        private void LegacyShortcut()
        {
            // M3 bridge may have no second-floor entitlement. Never infer it from a later clear.
            const string name = "bridge-no-floor-2";
            var p = Open(name);
            var w = new WorldService(p);
            Check(p.GrantRoomClear(1, 101, "old:1").Ok && w.Repair("bridge", "old:repair").Ok &&
                p.GrantRoomClear(3, 303, "old:3").Ok && w.CompleteRoute("sentry_route", "old:route", false).Ok,
                "bridge fixture");
            p = Open(name);
            Check(LegacyBridge.Prepare(p, ledger, out var error), error);
            Check(XP(p.Profile) == 340 && !p.Profile.claimedRewards.Contains("c1_c02_clear"), "inferred middle floor");
            var claims = Claims(p);
            Check(claims.Claim("bridge", "claim:patrol_report", "report").Ok &&
                claims.Claim("bridge", "claim:route_survey", "survey").Reward.experience == 690 &&
                claims.Claim("bridge", "claim:tower_briefing", "go").Ok &&
                claims.Claim("bridge", "claim:chapter_close", "close").Ok, "old shortcut did not close");
            p = Open(name);
            Check(XP(p.Profile) == 1880 && p.Profile.encounterCounter == 2 && p.MaterialCount("bell_cord") == 0 &&
                p.Profile.world.landmarkChoice == "bridge" && !p.Profile.world.worldFlags.Contains("clear:C1-02"), "shortcut drift");
            Console.WriteLine("PASS v2 bridge floor:1+3: 180 + 160, survey 690; XP=1880 clears=2, no phantom second floor");
        }

        // Fixed tick test input only. C1-03 has no shipped room: combine one live watcher and one live thrower here.
        private void Battle(ProgressionService p, string route, int node, bool rescue = false)
        {
            var sim = new BattleSimulation(config, true, p.CreateBuild());
            sim.StartRoom(node == 4 ? 2 : node == 1 ? 0 : 1);
            if (node == 3) sim.Enemies[0] = new BattleSimulation(config).Enemies[0];
            var claims = Claims(p);
            bool rescued = false, rang = false;
            string id = "C1-0" + node;
            for (int tick = 0; tick < 120 * 90 && sim.RoomActive; tick++)
            {
                var e = sim.Enemies.FirstOrDefault(enemy => enemy.IsAlive) ?? sim.Enemies[0];
                if (node == 4 && route == "clock" && !rang && e.IsWarning) rang = sim.RingBell();
                float dx = e.X - sim.X, dy = e.Y - sim.Y;
                bool lure = rescue && !rescued && e.Phase == 2;
                bool attack = e.IsAlive && !lure && Math.Abs(dx) < 83 && Math.Abs(dy) < 22 && dx * sim.Facing >= 0;
                int move = lure ? -1 : attack ? 0 : Math.Sign(dx);
                int depth = lure && e.IsWarning ? (e.Y > 503 ? -1 : 1) : Math.Abs(dy) > 12 ? Math.Sign(dy) : 0;
                sim.Tick(new CombatCommand(horizontal: move, depth: depth, basicAttack: attack));
                while (sim.TryDrainEvent(out var signal))
                {
                    if (signal.Type == CombatEventType.WallStunned)
                    {
                        Check(rescue && signal.Detail == "gate_wall_charge", "unexpected wall hit: " + route);
                        var result = claims.OnCombat(route, id, signal, "rescue:" + tick);
                        Check(rescued ? result.Code == ProgressionCode.AlreadyClaimed : result.Ok && result.Reward.experience == 80,
                            "wall receipt: " + result.Message);
                        rescued = true;
                    }
                    if (signal.Type != CombatEventType.RoomCleared) continue;
                    Check(rescued == rescue && rang == (node == 4 && route == "clock"), "bell or rescue missing");
                    var clear = claims.OnCombat(route, id, signal, "clear:" + id);
                    Check(clear.Ok, clear.Message);
                    return;
                }
            }
            throw new InvalidOperationException($"{route}/{id} rescue={rescue}/{rescued} {sim.Phase} HP={sim.Hp}, enemy HP={sim.Enemies.Last().Health}");
        }

        private void Play(string route, bool hidden)
        {
            string name = "battle-" + route + "-" + hidden;
            var p = Open(name);
            void Claim(string id) { var result = Claims(p).Claim(route, "claim:" + id, id); Check(result.Ok, result.Message); }
            Battle(p, route, 1);
            Claim("patrol_report");
            if (route == "standard")
            {
                Battle(p, route, 2);
                Claim("slope_survey");
                Battle(p, route, 3);
                Claim("tower_route");
            }
            else
            {
                Check(new WorldService(p).Repair(route, "repair").Ok, "repair failed");
                Claim("route_survey");
            }
            Claim("tower_briefing");
            p = Open(name);
            Check(XP(p.Profile) == 1180, "wrong boss entry XP");
            Battle(p, route, 4, hidden);
            Claim("chapter_close");
            p = Open(name);
            Check(XP(p.Profile) == (hidden ? 1960 : 1880) && new WorldService(p).HasEvent(WorldService.HiddenEventId) == hidden &&
                p.Profile.encounterCounter == (route == "standard" ? 4 : 2), "battle XP or clear count");
            Console.WriteLine($"PASS BattleSimulation {route} wall={hidden} XP={XP(p.Profile)} clears={p.Profile.encounterCounter}");
        }

        public static void Run(CombatConfig config, RewardRow[] ledger, RouteRow[] routes, string directory)
        {
            var tests = new IntegrationTests(config, ledger, routes, directory);
            for (int v = 0; v < 3; v++) tests.Legacy(v);
            tests.LegacyShortcut();
            foreach (string route in new[] { "standard", "bridge", "clock" })
                foreach (bool hidden in new[] { false, true }) tests.Play(route, hidden);
        }
    }
}
