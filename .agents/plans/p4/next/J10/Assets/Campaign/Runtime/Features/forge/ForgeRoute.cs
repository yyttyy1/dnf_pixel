using System;
using System.Linq;
using DnfPixel.World;

namespace DnfPixel.Adventure
{
    // Planning only. A room receipt and its subsequent town delivery are different steps.
    internal sealed class ForgeRoute
    {
        internal sealed class Part
        {
            internal string Item, Name;
            internal int Stock, Pay, Others;
            internal ForgeTrail.Source[] Rooms;
            internal int Missing => Math.Max(0, Pay - Stock);
            internal int Left => Rooms.Where(r => r.CanStillEarn).Sum(r => r.Fixed);
            internal int Short => Math.Max(0, Pay + Others - Stock);
        }

        internal readonly ForgeTrail.Goal Goal, Previous;
        internal readonly ForgeBook.Entry Entry;
        internal readonly Part[] Parts;
        internal readonly string Site, Action, Detail;

        internal static ForgeTrail.Goal ForMaterial(ForgeTrail trail, string id)
        {
            var uses = trail.Goals.Where(g => g.Costs.Any(c => c.itemId == id));
            return uses.FirstOrDefault(g => g.PinAllowed) ?? uses.FirstOrDefault();
        }

        internal ForgeRoute(Campaign game, ForgeTrail trail, ForgeTrail.Goal goal, ForgeBook.Entry row,
            ForgeTrail.Line[] lines)
        {
            Goal = goal;
            Entry = goal?.Row ?? row;
            var step = goal?.Step;
            bool owned = goal == null ? Entry.Bag.Length > 0 : goal.Done || goal.Owned;
            if (step != null && !owned && !Entry.Bag.Any(i => i.rank == step.fromRank))
                Previous = trail.Goals.FirstOrDefault(g => g.Row == Entry &&
                    (step.fromRank == 0 ? g.Step == null : g.Step?.toRank == step.fromRank));

            // Only the active job drives directions. Other pins affect the post-payment shortage,
            // never the actual quote or the decision that this item is ready to make.
            if (goal == null)
                Parts = new[] { new Part { Item = Entry.Def.id, Name = Entry.Def.name, Stock = Entry.Bag.Length,
                    Pay = 1, Rooms = trail.Sources(Entry.Def.id) } };
            else
                Parts = goal.Costs.Select(c => {
                    var line = lines.FirstOrDefault(l => l.Id == c.itemId);
                    return new Part { Item = c.itemId, Name = game.Service.Catalog.Item(c.itemId).name,
                        Stock = game.Service.MaterialCount(c.itemId), Pay = owned ? 0 : line?.Pay ?? c.quantity,
                        Others = line?.Others ?? 0, Rooms = trail.Sources(c.itemId).Where(r => r.Fixed > 0).ToArray() };
                }).ToArray();

            if (owned)
            {
                Site = "storage";
                Action = "已持有 · 到仓库查看预设";
                Detail = ForgeTrail.Wear(Entry);
                return;
            }
            if (Previous != null)
            {
                Site = "workshop";
                Action = "先完成「" + Previous.Name + "」";
                Detail = "点右侧「查前置」查看原件或上一阶的材料。";
                return;
            }
            if (goal != null && goal.Blocked == null)
            {
                Site = "workshop";
                Action = step == null ? "材料已齐 · 可制作" : "材料已齐 · 可升阶";
                var shared = Parts.FirstOrDefault(p => p.Short > 0);
                Detail = shared == null ? "回工坊核对用料，确认后再扣。" :
                    $"本次可付。做完后其他钉选还差{shared.Name} ×{shared.Short}。";
                return;
            }
            var missing = Parts.FirstOrDefault(p => p.Missing > p.Left);
            if (missing != null)
            {
                var draw = missing.Rooms.FirstOrDefault(r => r.CanStillEarn && r.Random != "");
                if (goal == null && draw != null)
                {
                    Action = "仅有随机机会 · 不保证获得";
                    Detail = draw.Room + " · " + draw.State;
                }
                else
                {
                    Action = missing.Name + (missing.Left == 0 ? " · 已无首胜保底" : " · 剩余保底不足");
                    Detail = "已领房间不会重发，随机抽取不计入保底。";
                }
                return;
            }
            if (goal != null && Parts.All(p => p.Missing == 0) && game.P.level >= goal.Level &&
                game.Service.Catalog.HasBlueprint(game.P, goal.Blueprint))
            {
                Site = "workshop";
                Action = goal.Blocked;
                Detail = "请回工坊核对背包、费用和预留。";
                return;
            }

            var needed = Parts.Where(p => p.Missing > 0).ToArray();
            // Survey XP never includes the skipped items. Only detour if the mandatory rooms
            // cannot cover this job. The first actual gap may precede the desired room.
            bool detour = needed.Any(p => p.Missing > p.Rooms.Where(r => r.CanStillEarn && !r.Backfill).Sum(r => r.Fixed));
            (Site, Action, Detail) = game.ForgeNext(detour);
        }
    }

    internal sealed partial class Campaign
    {
        // Resolve only live offers. Never retain delegates, open a site, or choose a fork here.
        internal (string site, string action, string detail) ForgeNext(bool detour)
        {
            if (detour)
            {
                var gap = CampaignTables.Routes.Where(r => r.Route == "standard" &&
                    r.Trigger.StartsWith("clear:", StringComparison.Ordinal) && P.claimedRewards.Contains(r.RewardId) &&
                    !P.world.worldFlags.Contains(r.Trigger)).OrderBy(r => r.Step).FirstOrDefault();
                if (gap != null)
                {
                    string prefix = gap.Trigger.Substring(6) + " ";
                    int i = Options.FindIndex(o => o.name.StartsWith(prefix, StringComparison.Ordinal));
                    if (i >= 0) return ("gate", Options[i].name, Options[i].hint);
                }
            }
            if (CampaignTables.Routes.Any(r => r.Route == "standard" && !P.claimedRewards.Contains(r.RewardId)))
            {
                if (Options.Count == 0) return (null, "暂无可用路线", "请回镇查看冒险手记。");
                if ((ActiveSite == "bridge" || ActiveSite == "clock") && P.world.landmarkChoice == "unselected")
                    return (null, "正在预览修复", "先返回选路或确认修复，再看追料路线。");
                string site = siteOffers.Any(s => s.index == 0 && s.site == "notice_board") ? "notice_board" : GuideDestination(0);
                return (site, Options[0].name, Options[0].hint);
            }
            var options = route.Options;
            if (options.Main.Count == 0) return (null, "路线未开放", options.LockedReason);
            var next = options.Main[0];
            switch (next.Action)
            {
                case ChapterAction.Choose:
                    return ("gate", "选路 · " + string.Join(" / ", options.Main.Select(s => s.Name)),
                        "二选一。两条路的交付经验和后续首胜材料相同。");
                case ChapterAction.Deliver:
                    return ("notice_board", "交付 · " + next.Name,
                        CampaignTables.Nodes.Single(n => n.NodeId == next.NodeId).VisibleReturn);
                case ChapterAction.Fight:
                    return ("gate", $"出发 · {next.NodeId}  {next.Name}", "首胜后回公告栏交付，再看下一程。");
                default:
                    return (null, "主线已完成", "请在留料清单核对图纸与消耗。");
            }
        }
    }
}
