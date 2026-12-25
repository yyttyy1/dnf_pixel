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
    }

    public sealed class RouteRow
    {
        public string Route, WorldRouteId, Trigger, RewardId, GrantMode;
        public int Step;
    }

    // 只消费已确认的游戏事件；客户端没有自报 XP、物品或已跳过节点清单的入口。
    public sealed class ChapterClaims
    {
        private readonly ProgressionService progression;
        private readonly WorldService world;
        private readonly Dictionary<string, RewardRow> ledger;
        private readonly Dictionary<string, RouteRow[]> plans;
        private readonly Dictionary<string, string[]> drops;
        private readonly RewardRow rescue;
        private const string Survey = "claim:route_survey";

        public ChapterClaims(ProgressionService progression, RewardRow[] rewards, RouteRow[] routes,
            Dictionary<string, string[]> encounterDrops)
        {
            this.progression = progression;
            world = new WorldService(progression);
            drops = encounterDrops;
            ledger = rewards.ToDictionary(r => r.RewardId);
            rescue = rewards.Single(r => r.Required == 0 && r.Trigger == "resolve:C1-H1");
            plans = routes.GroupBy(r => r.Route).ToDictionary(g => g.Key, g => g.OrderBy(r => r.Step).ToArray());
            if (rewards.Any(r => r.RepeatPolicy != "once" || r.XP <= 0) || rewards.Length != 10 ||
                plans.Count != 3 || plans["standard"].Select(r => r.RewardId).Distinct().Count() != 9)
                throw new ArgumentException("首章台账、奖励策略或标准线数据不完整");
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

        public ProgressionResult Claim(string route, string trigger, string requestId)
        {
            if (trigger == null || !trigger.StartsWith("claim:", StringComparison.Ordinal))
                return Reject(ProgressionCode.Locked, "通关和救援须由战斗事件触发");
            return Settle(route, trigger, requestId);
        }

        public ProgressionResult OnCombat(string route, string nodeId, CombatEvent signal, string requestId)
        {
            if (signal.Type == CombatEventType.RoomCleared) return Settle(route, "clear:" + nodeId, requestId);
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
            var summary = new RewardSummary();
            ProgressionCode failure = ProgressionCode.SaveFailed;
            bool saved = progression.TryCommitAtomic(p => {
                string Fail(ProgressionCode code, string reason) { failure = code; return reason; }
                if (p.processedRequestIds.Contains(requestId)) return Fail(ProgressionCode.DuplicateRequest, "请求已处理");
                var path = world.Route(plan[index].WorldRouteId);
                if (index >= 2 && route != "standard" &&
                    (!p.world.openedRoutes.Contains(path.id) || !world.CanUseRoute(path, out _)))
                    return Fail(ProgressionCode.Locked, "需先确认并修通对应路线");
                if (plan.Take(index).Any(r => !p.claimedRewards.Contains(r.RewardId)))
                    return Fail(ProgressionCode.Locked, "前置奖励尚未完成");

                // 可回头补打。勘察给过经验不代表实际打过，也不替代普通节点的首次掉落。
                bool clear = trigger.StartsWith("clear:", StringComparison.Ordinal);
                bool firstClear = clear && !p.world.worldFlags.Contains(trigger);
                var pending = targets.Where(r => !p.claimedRewards.Contains(r.RewardId)).ToArray();
                if (pending.Length == 0 && !firstClear) return Fail(ProgressionCode.AlreadyClaimed, "没有未领权益");
                if (route == "standard" && ((index >= 4 && !p.world.worldFlags.Contains("clear:C1-02")) ||
                    (index >= 6 && !p.world.worldFlags.Contains("clear:C1-03"))))
                    return Fail(ProgressionCode.Locked, "标准线须先实际通关前一节点");
                if (firstClear)
                {
                    var items = drops[trigger].Select(progression.Catalog.Item).ToArray();
                    if (p.inventory.Count + items.Count(i => i.kind == "equipment") > ProgressionService.InventoryCapacity)
                        return Fail(ProgressionCode.InventoryFull, "请先整理背包，整笔结算待重试");
                    foreach (var item in items) GrantItem(p, item, summary);
                    p.world.worldFlags.Add(trigger);
                    p.encounterCounter++;
                    if (trigger == "clear:C1-04") CompleteRoute(p.world, path);
                }
                if (hidden) Rescue(p.world);
                summary.levelBefore = p.level;
                summary.experience = progression.AddExperience(p, pending.Sum(r => r.XP));
                summary.levelAfter = p.level;
                p.claimedRewards.AddRange(pending.Select(r => r.RewardId));
                p.processedRequestIds.Add(requestId);
                while (p.processedRequestIds.Count > 128) p.processedRequestIds.RemoveAt(0);
                return null;
            }, out string reason);
            if (!saved) return Reject(failure, reason);
            return new ProgressionResult { Ok = true, Code = ProgressionCode.Ok, Reward = summary, Message = summary.Describe() };
        }

        private static void GrantItem(GameProfile p, ItemDefinition item, RewardSummary summary)
        {
            if (item.kind == "equipment")
            {
                p.inventory.Add(new ItemInstance { instanceId = "item_" + (++p.itemSequence).ToString("D4"), itemId = item.id });
                summary.items.Add(item.name);
            }
            else
            {
                var stack = p.materials.SingleOrDefault(s => s.itemId == item.id);
                if (stack == null) p.materials.Add(new MaterialStack { itemId = item.id, quantity = 1 });
                else stack.quantity++;
                summary.materials.Add(item.name);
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
        private static ProgressionResult Reject(ProgressionCode code, string reason) =>
            new ProgressionResult { Code = code, Message = reason };
    }
}
