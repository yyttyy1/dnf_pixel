using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace M4.ClaimPrototype
{
    public sealed class RewardRow
    {
        public string RewardId, Trigger, Kind, RepeatPolicy;
        public int XP, Required;
        internal RewardRow Copy() => (RewardRow)MemberwiseClone();
    }

    public sealed class RouteRow
    {
        public string Route, WorldRouteId, Trigger, RewardId, GrantMode;
        public int Step;
        internal RouteRow Copy() => (RouteRow)MemberwiseClone();
    }

    // 只消费已确认的游戏事件；客户端没有自报 XP、物品或已跳过节点清单的入口。
    internal sealed class ChapterClaims
    {
        private readonly ProgressionService progression;
        private readonly WorldService world;
        private readonly Dictionary<string, RewardRow> ledger;
        private readonly Dictionary<string, RouteRow[]> plans;
        private readonly Dictionary<string, FirstWin> firstWins = new Dictionary<string, FirstWin>();
        private readonly RewardRow rescue;
        private const string Survey = "claim:route_survey";

        public ChapterClaims(ProgressionService progression, RewardRow[] rewards, RouteRow[] routes,
            string[] mixedRoomItems)
        {
            this.progression = progression;
            world = new WorldService(progression);
            // mixedRoomItems is retained for existing hosts only. All four rooms use FirstClear.
            ledger = rewards.ToDictionary(r => r.RewardId);
            rescue = rewards.Single(r => r.Required == 0 && r.Trigger == "resolve:C1-H1");
            plans = routes.GroupBy(r => r.Route).ToDictionary(g => g.Key, g => g.OrderBy(r => r.Step).ToArray());
            if (rewards.Any(r => r.RepeatPolicy != "once" || r.XP <= 0) || rewards.Length != 10 ||
                plans.Count != 3 || plans["standard"].Select(r => r.RewardId).Distinct().Count() != 9)
                throw new ArgumentException("首章台账、奖励策略或标准线数据不完整");
            string[] triggers = { "clear:C1-01", "claim:patrol_report", "clear:C1-02", "claim:slope_survey",
                "clear:C1-03", "claim:tower_route", "claim:tower_briefing", "clear:C1-04", "claim:chapter_close" };
            if (!plans["standard"].Select(r => r.Trigger).SequenceEqual(triggers))
                throw new ArgumentException("首章标准线触发顺序错误");
            var drops = (progression.Catalog.Config.firstClears ?? Array.Empty<FirstClearDefinition>())
                .ToDictionary(row => "clear:" + row.nodeId);
            var flags = new HashSet<string>();
            foreach (var row in rewards.Where(r => r.Trigger.StartsWith("clear:", StringComparison.Ordinal)))
            {
                if (row.Kind != "encounter" || !drops.TryGetValue(row.Trigger, out var drop) ||
                    drop.rewardId != row.RewardId || drop.grants == null || drop.grants.Length == 0)
                    throw new ArgumentException("首章首胜包与权益不匹配：" + row.Trigger);
                firstWins.Add(row.Trigger, new FirstWin(progression.Catalog, drop, flags));
            }
            foreach (string route in new[] { "standard", "bridge", "clock" })
            {
                var plan = plans[route];
                var path = world.Route(plan.Select(r => r.WorldRouteId).Distinct().Single());
                if (plan.Length != 9 || (route == "standard" ? path.mode != "standard" : path.requiredChoice != route))
                    throw new ArgumentException("世界路线不匹配: " + route);
                for (int i = 0; i < plan.Length; i++)
                {
                    var row = plan[i];
                    var reward = ledger[row.RewardId];
                    bool backfill = route != "standard" && i >= 2 && i <= 5;
                    if (row.Step != i + 1 || row.RewardId != plans["standard"][i].RewardId || reward.Required != 1 ||
                        row.GrantMode != (backfill ? "backfill" : "direct") ||
                        row.Trigger != (backfill ? Survey : reward.Trigger))
                        throw new ArgumentException("路线奖励不匹配: " + row.RewardId);
                }
            }
        }

        private sealed class FirstWin
        {
            private readonly List<(ItemDefinition item, int quantity)> grants = new List<(ItemDefinition, int)>();
            private readonly List<string> labels = new List<string>();
            private readonly DropTableEntry[] pool;
            private readonly int poolId;

            internal FirstWin(ProgressionCatalog catalog, FirstClearDefinition drop, HashSet<string> flags)
            {
                var config = catalog.Config;
                ItemDefinition Validate(string id, int quantity)
                {
                    var item = catalog.Item(id);
                    if (quantity < 1 || (item.kind != "equipment" && item.kind != "material"))
                        throw new ArgumentException("无效首胜物品：" + id);
                    return item;
                }
                foreach (var grant in drop.grants)
                    grants.Add((Validate(grant.itemId, grant.quantity), grant.quantity));
                foreach (string flag in drop.blueprints ?? Array.Empty<string>())
                {
                    var recipe = config.recipes.SingleOrDefault(r => r.unlockFlag == flag);
                    if (recipe == null || !flags.Add(flag)) throw new ArgumentException("首章图纸无效：" + flag);
                    labels.Add("图纸：" + catalog.Item(recipe.outputItem).name);
                }
                poolId = drop.optionalPool;
                if (poolId == 0) return;
                pool = (config.dropTable ?? Array.Empty<DropTableEntry>())
                    .Where(d => d.room == poolId && !d.guarantee).ToArray();
                if (poolId < 0 || pool.Length == 0 || pool.Any(d => d.entryKind != "item" || !d.firstClearOnly ||
                    !(d.weight > 0)) || float.IsInfinity(pool.Sum(d => d.weight)))
                    throw new ArgumentException("首章抽选池无效：" + drop.nodeId);
                foreach (var row in pool) Validate(row.entry, row.quantity);
            }

            internal bool TryGrant(ProgressionService service, GameProfile p, RewardSummary summary)
            {
                var selected = new List<(ItemDefinition item, int quantity)>(grants);
                if (poolId != 0)
                {
                    long seed = unchecked(service.NextEncounterSeed(poolId) + poolId * 7919L);
                    var rolled = ProgressionService.PickDrop(pool, seed);
                    selected.Add((service.Catalog.Item(rolled.entry), rolled.quantity));
                }
                long slots = selected.Where(g => g.item.kind == "equipment").Sum(g => (long)g.quantity);
                if (slots > 0 && slots > p.inventoryCapacity - p.inventory.Count) return false;
                foreach (var g in selected) GrantItem(p, g.item, summary, g.quantity);
                // Workshop proof is clear:<node> itself. Labels are display only.
                summary.items.AddRange(labels);
                return true;
            }
        }

        public string WorldRouteId(string route) => plans[route][0].WorldRouteId;

        public bool CanEnter(string route, string node, out string reason)
        {
            reason = "无效章节节点或路线";
            if (route == null || !plans.TryGetValue(route, out var plan) ||
                (node == "C1-01" && route != "standard")) return false;
            int index = Array.FindIndex(plan, row => row.Trigger == "clear:" + node);
            if (index < 0) return false;
            reason = CheckAccess(progression.Profile, route, plan, index);
            return reason == null;
        }

        private string CheckAccess(GameProfile p, string route, RouteRow[] plan, int index)
        {
            if (!p.world.worldFlags.Contains(ProgressionService.ChapterFlag)) return "请先进入章节";
            var path = world.Route(plan[index].WorldRouteId);
            if (index >= 2 && route != "standard" &&
                (!p.world.openedRoutes.Contains(path.id) || !world.CanUseRoute(path, out _)))
                return "需先确认并修通对应路线";
            if (plan.Take(index).Any(r => !p.claimedRewards.Contains(r.RewardId))) return "前置奖励尚未完成";
            if (plan.Take(index).Any(r => r.Trigger.StartsWith("clear:", StringComparison.Ordinal) &&
                !p.world.worldFlags.Contains(r.Trigger))) return "须先实际通关前一节点";
            return null;
        }

        public ProgressionResult Claim(string route, string trigger, string requestId)
        {
            if (trigger == null || !trigger.StartsWith("claim:", StringComparison.Ordinal))
                return Reject(ProgressionCode.Locked, "通关和救援须由战斗事件触发");
            return Settle(route, trigger, requestId);
        }

        public ProgressionResult OnCombat(string route, string nodeId, CombatEvent signal, string requestId)
        {
            if (signal.Type == CombatEventType.RoomCleared && signal.Detail == nodeId)
                return Settle(route, "clear:" + nodeId, requestId);
            if (nodeId == "C1-04" && signal.Type == CombatEventType.WallStunned && signal.Detail == "gate_wall_charge")
                return Settle(route, rescue.Trigger, requestId);
            return Reject(ProgressionCode.Locked, "未触发奖励");
        }

        private ProgressionResult Settle(string route, string trigger, string requestId)
        {
            if (string.IsNullOrWhiteSpace(requestId) || route == null || !plans.TryGetValue(route, out var plan))
                return Reject(ProgressionCode.NotFound, "路线或请求号无效");
            bool hidden = trigger == rescue.Trigger;
            int index = Array.FindIndex(plan, r => r.Trigger == (hidden ? "clear:C1-04" : trigger));
            if (index < 0) return Reject(ProgressionCode.NotFound, "本路线没有对应奖励");
            var targets = hidden ? new[] { rescue } : plan.Where(r => r.Trigger == trigger).Select(r => ledger[r.RewardId]).ToArray();
            return Pay(progression, requestId, targets, (p, pending) => {
                var summary = new RewardSummary();
                var path = world.Route(plan[index].WorldRouteId);
                string blocked = CheckAccess(p, route, plan, index);
                if (blocked != null) return Reject(ProgressionCode.Locked, blocked);

                // 可回头补打。勘察给过经验不代表实际打过，也不替代普通节点的首次掉落。
                bool clear = trigger.StartsWith("clear:", StringComparison.Ordinal);
                bool firstClear = clear && !p.world.worldFlags.Contains(trigger);
                bool newRoute = trigger == "clear:C1-04" && !p.world.claimedWorldRewards.Contains("route:" + path.id);
                if (pending.Length == 0 && !firstClear && !newRoute)
                    return Reject(ProgressionCode.AlreadyClaimed, "没有未领权益");
                if (firstClear)
                {
                    if (pending.Length == 0 && trigger != "clear:C1-02" && trigger != "clear:C1-03")
                        return Reject(ProgressionCode.Locked, "首通权益存在，但实战记录缺失，请核对存档");
                    if (!firstWins[trigger].TryGrant(progression, p, summary))
                        return Reject(ProgressionCode.InventoryFull, "请先整理背包，整笔结算待重试");
                    p.world.worldFlags.Add(trigger);
                    p.encounterCounter = checked(p.encounterCounter + 1);
                }
                if (newRoute) CompleteRoute(p.world, path);
                if (hidden) Rescue(p.world);
                return new ProgressionResult { Ok = true, Code = ProgressionCode.Ok, Reward = summary };
            });
        }

        // Both chapter adapters validate their event and modify only this transaction's clone.
        internal static ProgressionResult Pay(ProgressionService progression, string requestId,
            RewardRow[] targets, Func<GameProfile, RewardRow[], ProgressionResult> prepare)
        {
            ProgressionResult result = null;
            bool saved = progression.TryCommitAtomic(p => {
                var pending = targets.Where(r => !p.claimedRewards.Contains(r.RewardId)).ToArray();
                result = p.processedRequestIds.Contains(requestId)
                    ? Reject(ProgressionCode.DuplicateRequest, "请求已处理") : prepare(p, pending);
                if (!result.Ok) return result.Message;
                var summary = result.Reward;
                summary.levelBefore = p.level;
                summary.experience = progression.AddExperience(p, pending.Sum(r => r.XP));
                summary.levelAfter = p.level;
                p.claimedRewards.AddRange(pending.Select(r => r.RewardId));
                // A survey may have granted the XP already. Only a new room clear pays coins.
                if (p.encounterCounter != progression.Profile.encounterCounter)
                    summary.items.Add("金币 +" + GoldText.Format(MarketLedger.PayChapter(progression.Profile, p)));
                foreach (var plan in Refining.Plans)
                    if (pending.Any(r => r.RewardId == plan.Reward) && plan.Earned(p))
                        summary.items.Add(plan.Name + "炉印 ×1");
                p.processedRequestIds.Add(requestId);
                while (p.processedRequestIds.Count > 128) p.processedRequestIds.RemoveAt(0);
                return null;
            }, out string reason);
            if (!saved) return result?.Ok == false ? result : Reject(ProgressionCode.SaveFailed, reason);
            result.Message = result.Reward.Describe();
            return result;
        }

        internal static void GrantItem(GameProfile p, ItemDefinition item, RewardSummary summary, int quantity = 1)
        {
            if (item.kind == "equipment")
            {
                for (int i = 0; i < quantity; i++)
                {
                    p.inventory.Add(new ItemInstance { instanceId = "item_" + checked(++p.itemSequence).ToString("D4"), itemId = item.id });
                    summary.items.Add(item.name);
                }
            }
            else
            {
                var stack = p.materials.SingleOrDefault(s => s.itemId == item.id);
                if (stack == null) p.materials.Add(new MaterialStack { itemId = item.id, quantity = quantity });
                else stack.quantity = checked(stack.quantity + quantity);
                summary.materials.Add(quantity == 1 ? item.name : $"{item.name} ×{quantity}");
            }
        }

        private static void CompleteRoute(WorldState w, WorldRouteDefinition path)
        {
            AddUnique(w.claimedWorldRewards, "route:" + path.id);
            AddUnique(w.worldFlags, "route." + path.id + ".cleared");
            AddUnique(w.teleports, "teleport." + path.area);
            if (w.discoveredEvents.Contains(WorldService.HiddenEventId)) return;
            SetFacility(w, "town.lamp.gate", "lit");
            w.questStage = "route.cleared";
        }

        private static void Rescue(WorldState w)
        {
            AddUnique(w.discoveredEvents, WorldService.HiddenEventId);
            AddUnique(w.claimedWorldRewards, "event:" + WorldService.HiddenEventId);
            AddUnique(w.worldFlags, "event.lamplighter.rescued");
            SetFacility(w, "town.lamp", "all_lit");
            SetFacility(w, "town.lamplighter", "rescued");
            w.questStage = WorldService.HiddenEventId;
        }

        private static void SetFacility(WorldState w, string id, string status)
        {
            var row = w.facilities.SingleOrDefault(f => f.id == id);
            if (row == null) w.facilities.Add(new FacilityState { id = id, state = status });
            else row.state = status;
        }

        private static void AddUnique(List<string> list, string value) { if (!list.Contains(value)) list.Add(value); }
        internal static ProgressionResult Reject(ProgressionCode code, string reason) =>
            new ProgressionResult { Code = code, Message = reason };
    }
}
