using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using static DnfPixel.Adventure.CampaignTables;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal static (string id, string name, int x, int y) CheckSite(string id) => mapSites.Single(s => s.id == id);
    }

    // Use real town menus, transactions and disk reloads. Only battle victories are injected.
    internal static class Check
    {
        static void Expect(bool ok, string what) { if (!ok) throw new Exception(what); }
        static void Main(string[] args)
        {
            Maps(File.ReadAllBytes(args[1]), File.ReadAllBytes(args[2]));
            var config = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            foreach (var row in config.firstClears) row.optionalPool = 0;
#if J10_G03
            Console.WriteLine("Mode: G03 ApplyOutfit; optionalPool = 0");
#else
            Console.WriteLine("Mode: J07 Equip; optionalPool = 0");
#endif
            foreach (string route in new[] { "standard", "bridge", "clock" }) Run(config, route);
        }

        static void Maps(byte[] broken, byte[] repaired)
        {
            const int w = TownWalkV02.Width;
            var walk = new TownWalkV02(broken,repaired);
            var path = new GuidePath();
            foreach (bool bridge in new[] { false,true })
            {
                walk.Reset();
                foreach (string site in new[] { "workshop", "notice_board", "gate", "workshop", "storage", "gate" })
                {
                    var p = M4Game.CheckSite(site);
                    Expect(path.Find(bridge ? repaired : broken,walk.X,walk.Y,p.x,p.y),"unreachable: "+site);
                    foreach (int point in path.Points.Skip(1))
                        Expect(walk.Move(point%w-walk.X,point/w-walk.Y,bridge,false),"blocked approach: "+site);
                    Expect(walk.Nearby(false) == site,"wrong interaction at "+site);
                }
            }
            Console.WriteLine("PASS 12 GuidePath walks on broken/repaired TownV02 masks; Nearby confirms each destination");
        }

        static void Run(CombatConfig c, string route)
        {
            string path = Path.GetFullPath(route + "-synthetic.json");
            if (File.Exists(path)) throw new IOException("Use an empty test directory");
            var game = new Campaign(c,path);
            var s = game.Service;
            var first = new ChapterClaims(s, Ledger.Where(l => l.RewardId.StartsWith("c1_")).ToArray(), Routes, null);
            var claims = new RegionalClaims(s, Regions, Nodes, Ledger);
            var graph = new ChapterGraph(Regions,Nodes,Ledger.Select(r => new RewardLink { RewardId = r.RewardId, Trigger = r.Trigger }).ToArray());
            long salt = Enumerable.Range(0,1000).First(x => new[] { 2,3 }.All(n =>
                !DeterministicRng.Chance(x + n*104729L,s.Catalog.Enhancement(n-1).successChance)));
            s.Profile.weaponForge.salt = salt;
            var sets = new Dictionary<string,string[]> {
                ["build_a"] = new[] { "tempered_blade", "reckless_boots", "pulley_bracelet", "dial_compass" },
                ["build_b"] = new[] { "gatebreaker_edge", "ashguard_mail", "duelist_charm" },
                ["build_c"] = new[] { "watchman_blade", "echo_charm", "tide_ring", "reflection_stone" }
            };
            var pinned = new HashSet<string>(c.recipes.Select(r => "make:"+r.id).Concat(c.ascensions.Select(a => "up:"+a.id)));
            ForgeTrail View() => new ForgeTrail(s,new ForgeBook(s));
            ForgeRoute Read(string target)
            {
                var before = ProfileCodec.Encode(game.P);
                var trail = View();
                var goal = trail.Goals.Single(g => g.Key == target);
                var plan = new ForgeRoute(game,trail,goal,null,trail.Plan(goal,pinned));
                Expect(before == ProfileCodec.Encode(game.P),"map altered profile");
                Expect(plan.Parts.Sum(p => 28+p.Rooms.Length*26) <= 245,"source panel clipped: "+target);
                return plan;
            }
            void Site(string site, string option)
            {
                Expect(game.OpenSite(site),"cannot open "+site);
                int pick = Enumerable.Range(0,game.SiteCount).Single(i => game.SiteRow(i).title.Contains(option));
                game.PickSiteRow(pick);
                Expect(!game.Pending && game.Walking,"town action did not settle: "+option+" / "+game.Message);
            }
            void Win(string node)
            {
                var win = new CombatEvent(CombatEventType.RoomCleared,detail:node);
                var result = node.StartsWith("C1-") ? first.OnCombat(node == "C1-04" ? route : "standard",node,win,"won:"+node) :
                    claims.Submit(new ChapterIntent(graph.Read(game.P).Main.Single(r => r.Action == ChapterAction.Fight && r.NodeId == node), win));
                Expect(result.Ok,node+" "+result.Message);
                game.Refresh();
            }
            void Make(string recipe)
            {
                var before = Read("make:"+recipe);
                Expect(before.Site == "workshop" && before.Goal.Blocked == null,"not ready: "+recipe+" / "+before.Action);
                string ticket = s.NextForgeRequest;
                if (recipe == "tide_ring")
                {
                    string original = ProfileCodec.Encode(game.P);
                    using (new FileStream(path+".writer",FileMode.Create,FileAccess.Write,FileShare.None))
                        Expect(s.Craft(recipe,ticket).Code == ProgressionCode.SaveFailed && ProfileCodec.Encode(game.P) == original,"locked craft");
                }
                var result = s.Craft(recipe,ticket);
                Expect(result.Ok,recipe+" "+result.Message);
                Expect(before.Parts.All(p => s.MaterialCount(p.Item) == p.Stock-p.Pay),"quote vs paid "+recipe);
                Expect(Read("make:"+recipe).Site == "storage" && s.Craft(recipe,ticket).Code == ProgressionCode.DuplicateRequest,"spent "+recipe);
            }
            const string ring = "make:tide_ring", compass = "make:dial_compass";
            void Step(string target,string site,string hint)
            {
                var map = Read(target);
                Expect(map.Site == site && map.Action.Contains(hint),target+" expected "+site+" "+hint+", got "+map.Site+" "+map.Action);
            }
            foreach (string key in pinned) Read(key);
            Expect(Read("up:moon_temper").Previous.Key == "up:rift_temper" && Read("up:rift_temper").Previous.Key == "make:forge_steel", "previous step");
            Step("make:tempered_blade","gate","C1-01");
            Win("C1-01");
            Step("make:tempered_blade","notice_board","交巡山记录");
            Site("notice_board","交巡山记录");
            Make("tempered_blade");
            Make("reckless_boots");
            if (route == "standard")
            {
                Win("C1-02"); Site("notice_board","回报碎石坡");
                Win("C1-03"); Site("notice_board","提交哨塔勘察");
            }
            else
            {
                Site(route,"确认修复");
                Step(ring,"notice_board","勘察");
                Site("notice_board","勘察");
                Expect(game.ForgeNext(true).action.Contains("C1-02") && View().Sources("iron_ore").Any(r => r.Backfill),"backfill");
            }
            Make("ashguard_mail");
            Site("notice_board","守门人简报");
            Win("C1-04");
            Make("gatebreaker_edge"); Make("duelist_charm"); Make("echo_charm");
            Site("notice_board","交付首章");
            Expect(game.P.level == 10 && ForgeRoute.ForMaterial(View(),"rail_copper").Key == "make:rail_trousers", "mine unlock");

            foreach (int chapter in new[] { 2,3,4 })
            for (int room = 1; room <= 4; room++)
            {
                string node = $"C{chapter}-0{room}";
                string focus = chapter == 2 ? ring : chapter == 3 ? compass : "make:moon_earring";
                Step(focus,"gate",node);
                Win(node);
                if (node != "C4-04") Step(focus,"notice_board","交付");
                switch (node)
                {
                    case "C2-01": Make("rail_trousers"); break;
                    case "C2-04":
                        Expect(ForgeRoute.ForMaterial(View(),"rail_core").Key == ring && s.MaterialCount("rail_core") == 1 &&
                            Read(ring).Parts.Single(p => p.Item == "rift_salt").Missing == 2,"core -> ring");
                        break;
                    case "C3-01":
                        var saltRow = Read(ring).Parts.Single(p => p.Item == "rift_salt");
                        Expect(saltRow.Missing == 1 && saltRow.Left == 5 && saltRow.Rooms.Single(r => r.Node == node).Spent,"salt ledger");
                        break;
                    case "C3-02": Step(ring,"notice_board","回流堤"); break;
                    case "C3-03": case "C4-03":
                        string step = chapter == 3 ? "rift_temper" : "moon_temper";
                        Expect(Read("up:"+step).Goal.Blocked == null,"ascend ready");
                        Expect(s.Ascend(game.P.inventory.Single(x => x.itemId == "rail_shoulders").instanceId,step,s.NextForgeRequest).Ok,"ascend");
                        break;
                    case "C3-04":
                        Expect(ForgeRoute.ForMaterial(View(),"tide_core").Key == compass && s.MaterialCount("tide_core") == 1 &&
                            Read(compass).Parts.Single(p => p.Item == "moon_quartz").Missing == 1,"eye -> compass");
                        break;
                    case "C4-01": Step(compass,"notice_board","月晷外廊"); break;
                    case "C4-02": Make("reflection_stone"); break;
                    case "C4-04": Make("moon_earring"); break;
                }
                Site("notice_board",node);
                if (node == "C2-02") Make("signal_belt");
                if (node == "C2-03") { Make("pulley_bracelet"); Make("forge_steel"); }
                if (node == "C2-04")
                {
                    var sword = game.P.inventory.Single(i => i.itemId == "tempered_blade");
                    foreach (bool success in new[] { true,false,true,false,true })
                    {
                        var hit = s.Enhance(sword.instanceId,0,s.NextForgeRequest);
                        Expect(hit.Ok && hit.EnhancementSucceeded == success,"weapon guarantee");
                    }
                    Step(ring,"gate","潮尺滩");
                }
                if (node == "C3-04") Step(compass,"gate","月晷外廊");
                if (node == "C4-01")
                {
                    Expect(game.P.level == 70 && Read(compass).Parts.Single(p => p.Item == "moon_quartz").Short == 8,"reserved crystal");
                    Make("dial_compass");
                }
                if (room == 2)
                {
                    string branch = $"C{chapter}-" + (route == "bridge" ? "B" : "A");
                    if (chapter == 3) Step(ring,"gate","东泄口 / 西泄口");
                    Site("gate",branch);
                    Expect(game.P.world.worldFlags.Contains("choice:"+branch),"branch");
                    if (chapter == 3)
                    {
                        Expect(game.P.level == 50 && Read(ring).Parts.Single(p => p.Item == "rift_salt").Short == 4,"reserved salt");
                        Make("tide_ring");
                    }
                }
            }

            bool longWay = route == "standard";
            Expect(game.P.level == 90 && game.P.inventory.Count == 18 && game.P.recipes.Count == 14 &&
                game.P.encounterCounter == (longWay ? 16 : 14) && game.P.weaponForge.level == 3 &&
                game.P.inventory.Single(i => i.itemId == "rail_shoulders").rank == 2,"final inventory");
            foreach (var item in c.items.Where(i => i.kind == "material"))
            {
                int expected = !longWay ? 0 : item.id == "ash_wood" ? 3 : item.id == "iron_ore" || item.id == "bell_cord" ? 1 : 0;
                Expect(s.MaterialCount(item.id) == expected,"balance "+item.id);
            }
            foreach (var set in sets)
            {
#if J10_G03
                Expect(s.ApplyOutfit(set.Key).Ok,"G03 fit "+set.Key);
#else
                Expect(s.SwitchPreset(set.Key).Ok,"switch preset");
                foreach (var id in set.Value)
                {
                    string instance = game.P.inventory.Single(i => i.itemId == id).instanceId;
                    Expect(s.Equip(instance,s.Catalog.Item(id).slot).Ok,"equip "+id);
                }
#endif
            }
            var reload = new Campaign(c,path);
            foreach (var set in sets)
            {
                Expect(reload.Service.SwitchPreset(set.Key).Ok && reload.Trial.Enter(5),"trial gate "+set.Key);
                foreach (string id in set.Value)
                    Expect(reload.Trial.EquippedItem(s.Catalog.Item(id).slot)?.itemId == id,"trial slot "+id);
                reload.Trial.ReturnToTown();
            }
            Expect(!View().Sources("rift_salt").Any(r => r.CanStillEarn) && !View().Sources("moon_quartz").Any(r => r.CanStillEarn),"no repeat");
            Console.WriteLine($"PASS {route}: {game.P.encounterCounter} victories; Lv50 ring, Lv70 compass; Lv90 14 crafts + 2 ranks + forge 3 (2 failures); 18 items; 3 presets reloaded into trial; ore/wood/cord {s.MaterialCount("iron_ore")}/{s.MaterialCount("ash_wood")}/{s.MaterialCount("bell_cord")}");
        }
    }
}
