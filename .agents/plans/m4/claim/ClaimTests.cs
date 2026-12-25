using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace M4.ClaimPrototype
{
    public sealed class ClaimTests
    {
        private const string Survey = "claim:route_survey", Briefing = "claim:tower_briefing";
        private const string Close = "claim:chapter_close", Patrol = "claim:patrol_report";
        private static readonly string[] Middle = { "clear:C1-02", "claim:slope_survey", "clear:C1-03", "claim:tower_route" };
        private static readonly int[] Amounts = { 120, 150, 190, 230 };
        // 固定物品夹具，覆盖材料、装备与修复所需的铜丝绳；不假定正式 M4 掉落池。
        private static readonly Dictionary<string, string[]> Drops = new Dictionary<string, string[]> {
            { "clear:C1-01", new[] { "bell_cord", "iron_ore", "watchman_blade" } },
            { "clear:C1-02", new[] { "ash_wood", "scout_jacket" } },
            { "clear:C1-03", new[] { "iron_ore", "echo_charm" } },
            { "clear:C1-04", new[] { "gate_shard", "duelist_charm" } }
        };
        private readonly CombatConfig config;
        private readonly RewardRow[] ledger;
        private readonly RouteRow[] plans;
        private readonly string directory;
        private ProfileStorage store;
        private ProgressionService progress;
        private ChapterClaims claims;
        private WorldService world;
        private GameProfile P => progress.Profile;
        private string route;
        private int nextId;

        public static void Run(CombatConfig config, RewardRow[] ledger, RouteRow[] plans, string directory)
        {
            var tests = new ClaimTests(config, ledger, plans, directory);
            foreach (string route in new[] { "standard", "bridge", "clock" })
                foreach (bool hidden in new[] { false, true }) tests.Journey(route, hidden);
            foreach (string route in new[] { "bridge", "clock" })
            {
                for (int mask = 0; mask < 16; mask++) tests.Partial(route, mask);
                Console.WriteLine($"PASS {route}: all 16 previously claimed subsets, XP only");
            }
            tests.SwitchAndReturn();
            tests.SaveAndRetry();
            tests.FullInventory();
            tests.ParallelClaims();
        }

        private ClaimTests(CombatConfig config, RewardRow[] ledger, RouteRow[] plans, string directory)
        {
            this.config = config;
            this.ledger = ledger;
            this.plans = plans;
            this.directory = directory;
        }

        private static void Check(bool ok, string message)
        {
            if (!ok) throw new InvalidOperationException(message);
        }

        private void Reload()
        {
            progress = new ProgressionService(config, store);
            claims = new ChapterClaims(progress, ledger, plans, Drops);
            world = new WorldService(progress);
        }

        private void Start(string selected)
        {
            route = selected;
            store = new ProfileStorage(Path.Combine(directory, Guid.NewGuid().ToString("N") + ".json"));
            Reload();
            Grant("clear:C1-01", 60);
            Check(progress.MaterialCount("bell_cord") == 1, "首通缺铜丝绳");
            Grant(Patrol, 90);
            Check(P.level == 3 && P.experience == 0, "巡山报告后应恰达 Lv.3");
            if (selected != "standard") Repair(selected);
        }

        private void Repair(string selected)
        {
            Check(world.Repair(selected, "repair:" + selected).Ok, "实际修复失败");
            Check(progress.MaterialCount("bell_cord") == 0, "修复应消耗铜丝绳");
            route = selected;
        }

        private ProgressionResult Trigger(string action, string request)
        {
            if (action == "rescue") return claims.OnCombat(route, "C1-04",
                new CombatEvent(CombatEventType.WallStunned, detail: "gate_wall_charge"), request);
            if (action.StartsWith("clear:")) return claims.OnCombat(route, action.Substring(6),
                new CombatEvent(CombatEventType.RoomCleared), request);
            return claims.Claim(route, action, request);
        }

        private void Grant(string action, int xp, string request = null)
        {
            var result = Trigger(action, request ?? "r:" + ++nextId);
            Check(result.Ok && result.Reward.experience == xp, $"{route} {action} 预期 +{xp}，实际 {result.Code}: {result.Message}");
        }

        private void Refuse(string action, ProgressionCode code, string request = null)
        {
            string before = ProfileCodec.Encode(P);
            string file = File.ReadAllText(store.SavePath);
            var result = Trigger(action, request ?? "r:" + ++nextId);
            Check(!result.Ok && result.Code == code && result.Reward == null, $"{action} 预期 {code}，实际 {result.Code}");
            Check(before == ProfileCodec.Encode(P) && file == File.ReadAllText(store.SavePath), "拒绝后仍修改档案: " + action);
        }

        private void EditFixture(Action<GameProfile> setup)
        {
            bool ok = progress.TryCommitAtomic(p => { setup(p); return null; }, out string error);
            Check(ok, "夹具初始化失败: " + error);
        }

        private void Partial(string selected, int mask)
        {
            Start(selected);
            // 含非连续子集，避免实现偷看总经验或仅取最后一步。
            int earned = 0;
            EditFixture(p => {
                for (int i = 0; i < 4; i++)
                {
                    if ((mask & (1 << i)) == 0) continue;
                    p.claimedRewards.Add(ledger.Single(r => r.Trigger == Middle[i]).RewardId);
                    earned += Amounts[i];
                }
                progress.AddExperience(p, earned);
            });
            Reload();
            var before = P;
            if (mask == 15) Refuse(Survey, ProgressionCode.AlreadyClaimed);
            else Grant(Survey, 690 - earned);
            Reload();
            Check(P.claimedRewards.Count == 6 && P.level == 7 && P.experience == 0 &&
                !P.claimedRewards.Contains("c1_q04_tower_briefing"), "补领越界或未补齐");
            var result = P.Clone();
            result.level = before.level;
            result.experience = before.experience;
            result.unlockedSkills = before.unlockedSkills;
            result.unlockedFeatures = before.unlockedFeatures;
            result.claimedRewards = before.claimedRewards;
            result.processedRequestIds = before.processedRequestIds;
            Check(ProfileCodec.Encode(result) == ProfileCodec.Encode(before), "勘察额外修改世界状态、物品或通关记录");
            Grant(Briefing, 340);
        }

        private void SwitchAndReturn()
        {
            Start("standard");
            route = "clock";
            Refuse(Survey, ProgressionCode.Locked);
            route = "standard";
            Grant(Middle[0], 120);
            Repair("bridge");
            route = "clock";
            Refuse(Survey, ProgressionCode.Locked);
            route = "bridge";
            Grant(Survey, 570);
            Reload();
            route = "standard";
            Refuse(Middle[0], ProgressionCode.AlreadyClaimed);
            Grant(Middle[2], 0);
            Refuse(Middle[2], ProgressionCode.AlreadyClaimed);
            Check(P.inventory.Count(i => i.itemId == "echo_charm") == 1 && P.encounterCounter == 3, "补打首次掉落或通关次数错误");
            route = "bridge";
            Refuse(Survey, ProgressionCode.AlreadyClaimed);
            Grant(Briefing, 340);
            Grant("clear:C1-04", 280);
            route = "standard";
            Refuse("clear:C1-04", ProgressionCode.AlreadyClaimed);
            Grant(Close, 420);
            Check(P.level == 10 && P.experience == 0, "切线导致首章经验漂移");
            Console.WriteLine("PASS switch at 120, backfill 570, return for actual drops, shared boss");
        }

        private void FailWriteAndRetry(string action, int xp)
        {
            string request = "retry:" + action;
            string old = ProfileCodec.Encode(P);
            // 独占锁住本次隔离档的 .tmp，令真实 ProfileStorage.WriteComplete 失败。
            using (File.Open(store.TempPath, FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
                Refuse(action, ProgressionCode.SaveFailed, request);
            Reload();
            Check(ProfileCodec.Encode(P) == old, "失败后重入读到未提交状态");
            Grant(action, xp, request);
            Check(ProfileCodec.Encode(new ProfileStorage(store.BackupPath).Load().Profile) == old, "重试备份不等于旧档");
            Reload();
            Refuse(action, ProgressionCode.DuplicateRequest, request);
            Refuse(action, ProgressionCode.AlreadyClaimed);
        }

        private void SaveAndRetry()
        {
            Start("clock");
            FailWriteAndRetry(Survey, 690);
            Grant(Briefing, 340);
            FailWriteAndRetry("rescue", 80);
            Check(world.Facility("town.lamp") == "all_lit" && world.HasEvent(WorldService.HiddenEventId), "救援重试未更新世界");
            FailWriteAndRetry("clear:C1-04", 280);
            Check(progress.MaterialCount("gate_shard") == 1 && P.world.claimedWorldRewards.Contains("route:bell_gate"), "首领重试未提交掉落或路线");
            Grant(Close, 420);
            Check(P.level == 10 && P.experience == 80, "写失败后重试多发或少发经验");
            Console.WriteLine("PASS real .tmp write failures: survey, hidden event, boss; backup, reload and same-ID retry");
        }

        private void FullInventory()
        {
            Start("bridge");
            EditFixture(p => {
                while (p.inventory.Count < ProgressionService.InventoryCapacity)
                    p.inventory.Add(new ItemInstance { itemId = "worn_sword", instanceId = "fixture_" + ++p.itemSequence });
            });
            Grant(Survey, 690);
            Grant(Briefing, 340);
            Refuse("clear:C1-04", ProgressionCode.InventoryFull, "bag");
            Reload();
            Check(!P.world.worldFlags.Contains("clear:C1-04") && progress.MaterialCount("gate_shard") == 0,
                "背包满仍提交了部分首通");
            EditFixture(p => p.inventory.RemoveAt(p.inventory.Count - 1));
            Grant("clear:C1-04", 280, "bag");
            Grant(Close, 420);
            Check(P.inventory.Count == ProgressionService.InventoryCapacity && progress.MaterialCount("gate_shard") == 1,
                "整理背包重试未恰发一次物品");
            Console.WriteLine("PASS full inventory: XP only succeeds; mixed grant rolls back and retries");
        }

        private void ParallelClaims()
        {
            Start("bridge");
            var results = new ProgressionResult[2];
            Parallel.For(0, 2, i => results[i] = Trigger(Survey, "parallel:" + i));
            Check(results.Count(r => r.Ok && r.Reward.experience == 690) == 1 &&
                results.Count(r => r.Code == ProgressionCode.AlreadyClaimed) == 1, "并发重入重复发奖");
            EditFixture(p => p.processedRequestIds = Enumerable.Range(0, 128).Select(i => "stale_" + i).ToList());
            Reload();
            Refuse(Survey, ProgressionCode.AlreadyClaimed, "parallel:0");
            Grant(Briefing, 340);
            Check(P.processedRequestIds.Count == 128 && !P.processedRequestIds.Contains("stale_0"), "请求缓存未按窗口逐出");
            Console.WriteLine("PASS concurrent claims; RewardId survives request cache eviction");
        }

        private void Journey(string selected, bool hidden)
        {
            Start(selected);
            Refuse(Briefing, ProgressionCode.Locked);
            if (selected == "standard")
            {
                Refuse(Survey, ProgressionCode.NotFound);
                for (int i = 0; i < 4; i++) Grant(Middle[i], Amounts[i]);
            }
            else
            {
                Grant(Survey, 690, "survey");
                Refuse(Survey, ProgressionCode.DuplicateRequest, "survey");
                Refuse(Survey, ProgressionCode.AlreadyClaimed);
            }
            Refuse("clear:C1-04", ProgressionCode.Locked);
            Refuse("rescue", ProgressionCode.Locked);
            Grant(Briefing, 340);
            Check(P.level == 8 && P.experience == 60, "出发前累计应为 1180");
            Refuse(Close, ProgressionCode.Locked);
            if (hidden)
            {
                Grant("rescue", 80);
                Check(!claims.OnCombat(route, "C1-04", new CombatEvent(CombatEventType.Defeated), "loss").Ok, "战败误发奖励");
                Reload();
                Check(world.HasEvent(WorldService.HiddenEventId) && !P.claimedRewards.Contains("c1_c04_boss"), "战败应保留已提交救援，不能算首通");
                Refuse("rescue", ProgressionCode.AlreadyClaimed);
            }
            Grant("clear:C1-04", 280);
            Check(P.level == 9 && P.experience == (hidden ? 80 : 0), "首通后经验不符");
            Grant(Close, 420, "end");
            Reload();
            Refuse(Close, ProgressionCode.DuplicateRequest, "end");
            Refuse(Close, ProgressionCode.AlreadyClaimed);
            Refuse("clear:C1-04", ProgressionCode.AlreadyClaimed);
            Check(P.level == 10 && P.experience == (hidden ? 80 : 0) && progress.Catalog.Level(10).expToNext == 500,
                "首章末应为 Lv.10，隐藏 80 单独保留");
            Check(P.claimedRewards.Count == (hidden ? 10 : 9) && ledger.Where(r => r.Required == 1).All(r => P.claimedRewards.Contains(r.RewardId)), "领取键不完整");
            Check(hidden ? world.Facility("town.lamp") == "all_lit" && world.Facility("town.lamplighter") == "rescued"
                : world.Facility("town.lamp.gate") == "lit" && !world.HasEvent(WorldService.HiddenEventId), "城镇灯层不匹配");
            Check(P.encounterCounter == (selected == "standard" ? 4 : 2), "补领增加了战斗计数");
            Console.WriteLine($"PASS {route}: required=1880 hidden={(hidden ? 80 : 0)} Lv.{P.level}+{P.experience} clears={P.encounterCounter}");
        }
    }
}
