using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.World
{
    // Input projections: regions.csv, nodes.csv and both ledgers. No reward amounts.
    public sealed class RegionLink
    {
        public string Chapter, AreaId, EntryId;
        public int EntryLevel, ExitLevel;
    }

    public sealed class NodeLink
    {
        public string NodeId, AreaId, EncounterKind, Next, Side, RewardIds, Name, VisibleReturn;
        public int RequiredLevel;
    }

    public sealed class RewardLink { public string RewardId, Trigger; }

    public enum ChapterAction { Fight, Deliver, Choose, Resolve, EnterTrial }

    public sealed class ChapterStep
    {
        public readonly string NodeId, AreaId, Name, Branch, Trigger;
        public readonly ChapterAction Action;
        public readonly int RequiredLevel;

        internal ChapterStep(NodeLink node, string branch, ChapterAction action, string trigger)
        {
            NodeId = node.NodeId;
            AreaId = node.AreaId;
            Name = node.Name;
            RequiredLevel = node.RequiredLevel;
            Branch = branch;
            Action = action;
            Trigger = trigger;
        }
    }

    public sealed class ChapterOptions
    {
        public readonly List<ChapterStep> Main = new List<ChapterStep>();
        public readonly List<ChapterStep> Side = new List<ChapterStep>();
        public readonly Dictionary<string, string> Changes = new Dictionary<string, string>();
        public string LockedReason { get; internal set; } = "";

        internal ChapterOptions Lock(string message)
        {
            Main.Clear();
            LockedReason = message;
            return this;
        }
    }

    // Project the saved prefix each time: TryCommitAtomic swaps the profile on success.
    // No second cursor, branch inventory, or questStage overwrite is needed.
    public sealed class ChapterGraph
    {
        public const string Trial = "ENDGAME_TRIAL";
        private readonly Dictionary<string, RegionLink> areas;
        private readonly Dictionary<string, NodeLink> nodes;
        private readonly Dictionary<string, string> triggers;
        private readonly string entry, bossReward, closeReward;

        public ChapterGraph(RegionLink[] regions, NodeLink[] links, RewardLink[] ledger)
        {
            areas = regions.ToDictionary(r => r.AreaId);
            nodes = links.ToDictionary(n => n.NodeId);
            triggers = ledger.ToDictionary(r => r.RewardId, r => r.Trigger);
            entry = regions.Single(r => r.Chapter == "C2").EntryId;
            bossReward = ledger.Single(r => r.Trigger == "clear:C1-04").RewardId;
            closeReward = ledger.Single(r => r.Trigger == "claim:chapter_close").RewardId;
            foreach (var region in regions)
            {
                var first = nodes[region.EntryId];
                if (first.AreaId != region.AreaId || first.RequiredLevel != region.EntryLevel)
                    throw new ArgumentException("地区入口不符：" + region.Chapter);
            }
            foreach (var row in links) Validate(row);
        }

        private void Validate(NodeLink n)
        {
            var area = areas[n.AreaId];
            var ids = n.RewardIds.Split('|');
            bool hidden = n.EncounterKind == "hidden", branch = n.EncounterKind == "branch";
            if (hidden || branch)
            {
                if (ids.Length != 1 || (hidden ? triggers[ids[0]] != "resolve:" + n.NodeId : !IsClaim(ids[0])))
                    throw new ArgumentException("机关或隐藏权益不符：" + n.NodeId);
            }
            else if (ids.Length != 2 || triggers[ids[0]] != "clear:" + n.NodeId || !IsClaim(ids[1]))
                throw new ArgumentException("战斗权益顺序不符：" + n.NodeId);

            if (!string.IsNullOrEmpty(n.Side) && (nodes[n.Side].EncounterKind != "hidden" ||
                nodes[n.Side].AreaId != n.AreaId || (area.Chapter == "C3" && n.EncounterKind != "boss")))
                throw new ArgumentException("隐藏入口错误：" + n.NodeId);
            if (hidden)
            {
                if (!string.IsNullOrEmpty(n.Next) || !string.IsNullOrEmpty(n.Side))
                    throw new ArgumentException("隐藏事件应返回原路线：" + n.NodeId);
                return;
            }
            var next = n.Next.Split('|');
            if (next.Length == 2)
            {
                var a = nodes[next[0]];
                var b = nodes[next[1]];
                if (a == b || a.EncounterKind != "branch" || b.EncounterKind != "branch" ||
                    a.AreaId != n.AreaId || b.AreaId != n.AreaId || a.RewardIds != b.RewardIds || a.Next != b.Next)
                    throw new ArgumentException("分支须共用权益并汇合：" + n.NodeId);
            }
            else if (next.Length != 1 || !ValidExit(area, n))
                throw new ArgumentException("主线出口错误：" + n.NodeId);
        }

        private bool ValidExit(RegionLink area, NodeLink node)
        {
            if (node.Next == Trial) return area.Chapter == "C4" && node.EncounterKind == "boss";
            if (!nodes.TryGetValue(node.Next, out var target) || target.EncounterKind == "hidden" ||
                target.EncounterKind == "branch") return false;
            if (node.AreaId == target.AreaId) return node.EncounterKind != "boss";
            return node.EncounterKind == "boss" && areas[target.AreaId].EntryId == target.NodeId &&
                area.ExitLevel == target.RequiredLevel;
        }

        private bool IsClaim(string id) => triggers[id].StartsWith("claim:", StringComparison.Ordinal);

        public ChapterOptions Read(GameProfile p)
        {
            var options = new ChapterOptions();
            bool Has(string id) => p.claimedRewards.Contains(id);
            bool Flag(string id) => p.world.worldFlags.Contains(id);
            if (!Flag("clear:C1-04") || !Has(bossReward) || !Has(closeReward))
                return options.Lock("请先打败守门人并交付首章任务");
            if (!CharacterClassCatalog.JourneyClass(p.classId)) return options.Lock("当前角色无法出战");

            string cursor = entry, branch = "";
            var seen = new HashSet<string>();
            while (cursor != Trial)
            {
                if (!seen.Add(cursor)) throw new ArgumentException("主线循环：" + cursor);
                var node = nodes[cursor];
                if (node.RequiredLevel > p.level) return options.Lock($"需要 Lv.{node.RequiredLevel}");
                if (node.EncounterKind != "branch")
                {
                    var ids = node.RewardIds.Split('|');
                    bool cleared = Flag(triggers[ids[0]]);
                    if (cleared != Has(ids[0]) || (!cleared && Has(ids[1])))
                        return options.Lock("通关记录与委托不一致：" + node.NodeId);
                    if (!Has(ids[1]))
                    {
                        options.Main.Add(new ChapterStep(node, branch,
                            cleared ? ChapterAction.Deliver : ChapterAction.Fight, triggers[ids[cleared ? 1 : 0]]));
                        return options;
                    }
                }
                options.Changes.Add(node.NodeId, node.VisibleReturn);
                if (!string.IsNullOrEmpty(node.Side))
                {
                    var side = nodes[node.Side];
                    if (Has(side.RewardIds)) options.Changes.Add(side.NodeId, side.VisibleReturn);
                    else if (p.level >= side.RequiredLevel)
                        options.Side.Add(new ChapterStep(side, branch, ChapterAction.Resolve, triggers[side.RewardIds]));
                }

                var next = node.Next.Split('|');
                if (next.Length == 2)
                {
                    var selected = next.Where(id => Flag("choice:" + id)).ToArray();
                    var shared = nodes[next[0]].RewardIds;
                    if (selected.Length != (Has(shared) ? 1 : 0))
                        return options.Lock("机关选项与领取记录不一致：" + node.NodeId);
                    if (selected.Length == 0)
                    {
                        foreach (string id in next)
                            if (p.level >= nodes[id].RequiredLevel)
                                options.Main.Add(new ChapterStep(nodes[id], id, ChapterAction.Choose, triggers[shared]));
                        return options.Main.Count > 0 ? options : options.Lock("未达到机关开放等级");
                    }
                    branch = cursor = selected[0];
                    continue;
                }
                cursor = node.Next;
                if (cursor != Trial && nodes[cursor].AreaId == node.AreaId) continue;
                int level = areas[node.AreaId].ExitLevel;
                if (p.level < level) return options.Lock($"需要 Lv.{level}");
                branch = "";
                if (cursor == Trial)
                    options.Main.Add(new ChapterStep(new NodeLink { NodeId = Trial, Name = "单人终局试炼",
                        RequiredLevel = level }, "", ChapterAction.EnterTrial, ""));
            }
            return options;
        }
    }
}
