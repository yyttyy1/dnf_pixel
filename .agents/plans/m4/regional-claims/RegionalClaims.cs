using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.World;
using M4.ClaimPrototype;
using static M4.ClaimPrototype.ChapterClaims;

namespace DnfPixel.Progression
{
    // The host supplies its own immutable data and room factory. No client-provided loot or XP.
    public sealed class RegionalClaims
    {
        private readonly ProgressionService progression;
        private readonly ChapterGraph graph;
        private readonly Dictionary<string, RewardRow> rewards;
        private readonly Dictionary<string, Bundle> bundles = new Dictionary<string, Bundle>();

        private sealed class Bundle
        {
            internal readonly List<(ItemDefinition item, int quantity)> Grants = new List<(ItemDefinition, int)>();
            internal readonly List<string> Labels = new List<string>();
            internal long Slots;
        }

        public static ChapterRoute Open(ProgressionService progression, RegionLink[] regions, NodeLink[] nodes,
            RewardRow[] mergedLedger, Func<string, string, BattleSimulation> startRoom)
        {
            var claims = new RegionalClaims(progression, regions, nodes, mergedLedger);
            return new ChapterRoute(new WorldService(progression), claims.graph, startRoom, claims.Submit);
        }

        internal RegionalClaims(ProgressionService progression, RegionLink[] regions, NodeLink[] nodes,
            RewardRow[] mergedLedger)
        {
            this.progression = progression;
            var byId = mergedLedger.ToDictionary(r => r.RewardId, r => r.Copy());
            graph = new ChapterGraph(regions, nodes, byId.Values.Select(r => new RewardLink {
                RewardId = r.RewardId, Trigger = r.Trigger
            }).ToArray());
            // A and B deliberately reference the same row. C1 remains the first chapter's responsibility.
            rewards = nodes.SelectMany(n => n.RewardIds.Split('|')).Distinct().Select(id => byId[id])
                .ToDictionary(r => r.Trigger);
            var config = progression.Catalog.Config;
            var drops = config.firstClears.ToDictionary(d => d.nodeId);
            var blueprints = new HashSet<string>();
            foreach (var r in rewards.Values)
            {
                bool clear = r.Trigger.StartsWith("clear:", StringComparison.Ordinal);
                bool hidden = r.Trigger.StartsWith("resolve:", StringComparison.Ordinal);
                if (r.XP <= 0 || r.RepeatPolicy != "once" || r.Required != (hidden ? 0 : 1) ||
                    r.Kind != (clear ? "encounter" : hidden ? "hidden" : "story"))
                    throw new ArgumentException("章节权益错误：" + r.RewardId);
                if (!clear) continue;
                string node = r.Trigger.Substring("clear:".Length);
                if (!drops.TryGetValue(node, out var drop) || drop.rewardId != r.RewardId ||
                    drop.optionalPool != 0 || drop.grants == null || drop.grants.Length == 0)
                    throw new ArgumentException("区域首胜包不匹配：" + node);
                var bundle = new Bundle();
                foreach (var grant in drop.grants)
                {
                    var definition = progression.Catalog.Item(grant.itemId);
                    if (grant.quantity <= 0 || (definition.kind != "equipment" && definition.kind != "material"))
                        throw new ArgumentException("无效首胜物品：" + grant.itemId);
                    if (definition.kind == "equipment") bundle.Slots += grant.quantity;
                    bundle.Grants.Add((definition, grant.quantity));
                }
                foreach (string flag in drop.blueprints ?? Array.Empty<string>())
                {
                    if (!blueprints.Add(flag)) throw new ArgumentException("重复图纸：" + flag);
                    var recipe = config.recipes.SingleOrDefault(x => x.unlockFlag == flag);
                    var rank = config.ascensions.SingleOrDefault(x => x.unlockFlag == flag);
                    if ((recipe == null) == (rank == null)) throw new ArgumentException("图纸引用错误：" + flag);
                    bundle.Labels.Add("图纸：" + (rank != null ? rank.name : progression.Catalog.Item(recipe.outputItem).name));
                }
                bundles.Add(node, bundle);
            }
        }

        // Only ChapterRoute submits these intents after its encounter or world interaction checks.
        internal ProgressionResult Submit(ChapterIntent intent)
        {
            if (intent == null || string.IsNullOrWhiteSpace(intent.RequestId) || intent.Trigger == null ||
                !rewards.TryGetValue(intent.Trigger, out var row)) return Reject(ProgressionCode.NotFound, "未知章节事件");
            return Pay(progression, intent.RequestId, new[] { row }, (p, pending) => {
                if (pending.Length == 0) return Reject(ProgressionCode.AlreadyClaimed, "该权益已领取");
                var options = graph.Read(p);
                var step = options.Main.Concat(options.Side).SingleOrDefault(s => s.NodeId == intent.NodeId);
                if (!p.world.worldFlags.Contains(ProgressionService.ChapterFlag) || step == null ||
                    step.Trigger != row.Trigger || intent.Route != (step.Branch.Length > 0 ? step.Branch : step.AreaId))
                    return Reject(ProgressionCode.Locked, "章节前置、路线或交互不符");
                if ((step.Action == ChapterAction.Fight) != intent.Victory.HasValue)
                    return Reject(ProgressionCode.Locked, "事件与通关凭据不符");
                var summary = new RewardSummary();
                switch (step.Action)
                {
                    case ChapterAction.Fight:
                        var signal = intent.Victory.Value;
                        if (signal.Type != CombatEventType.RoomCleared || signal.Detail != step.NodeId ||
                            p.world.worldFlags.Contains(row.Trigger))
                            return Reject(ProgressionCode.Locked, "未确认本房首次胜利");
                        var bundle = bundles[step.NodeId];
                        if (bundle.Slots > 0 && bundle.Slots > ProgressionService.InventoryCapacity - p.inventory.Count)
                            return Reject(ProgressionCode.InventoryFull, "请先整理背包，整笔结算待重试");
                        foreach (var grant in bundle.Grants) GrantItem(p, grant.item, summary, grant.quantity);
                        // The workshop reads clear:<node> + FirstClear.blueprints; no second writable entitlement.
                        summary.items.AddRange(bundle.Labels);
                        p.world.worldFlags.Add(row.Trigger);
                        p.encounterCounter = checked(p.encounterCounter + 1);
                        break;
                    case ChapterAction.Choose:
                        p.world.worldFlags.Add("choice:" + step.NodeId);
                        break;
                    case ChapterAction.Resolve:
                        if (!p.world.discoveredEvents.Contains(step.NodeId)) p.world.discoveredEvents.Add(step.NodeId);
                        break;
                    case ChapterAction.Deliver:
                        break; // ChapterGraph projects delivery and world changes from the durable reward key.
                    default:
                        return Reject(ProgressionCode.Locked, "该步骤没有章节奖励");
                }
                return new ProgressionResult { Ok = true, Code = ProgressionCode.Ok, Reward = summary };
            });
        }
    }
}
