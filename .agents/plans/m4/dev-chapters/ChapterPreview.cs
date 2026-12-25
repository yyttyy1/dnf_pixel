#if DEVELOPMENT_BUILD && !UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.World;
using M4.ClaimPrototype;

namespace DnfPixel.Progression
{
    public sealed partial class ProgressionService
    {
        internal sealed partial class DevSandbox
        {
            internal static bool ForkRequired(string id) => !string.IsNullOrEmpty(id) &&
                !id.StartsWith("C1-", StringComparison.Ordinal) && (id.EndsWith("-03") || id.EndsWith("-04"));

            internal bool JumpChapter(string id, string fork, out string reason) =>
                Session.StartDevPractice(this, id, fork, out reason);

            // A fresh isolated sample reconstructs only the required standard path. Its prior
            // claims, XP, encounter count and choice are independent of the playable session.
            private sealed class Sample
            {
                internal readonly ProgressionService Rules;
                private readonly Func<CombatEvent, string, ProgressionResult> submit;

                internal Sample(CombatConfig config, string id, string fork, long seed)
                {
                    Rules = new ProgressionService(config, new MemoryStore());
                    var p = Rules.Profile;
                    p.seed = seed;
                    p.world.worldFlags.Add(ChapterFlag);
                    var c1 = DevLedger.All.Where(r => r.RewardId.StartsWith("c1_", StringComparison.Ordinal)).ToArray();
                    void Prior(RewardRow row)
                    {
                        p.claimedRewards.Add(row.RewardId);
                        Rules.AddExperience(p, row.XP);
                        if (row.Kind == "encounter") { p.world.worldFlags.Add(row.Trigger); p.encounterCounter++; }
                    }
                    foreach (var step in DevLedger.C1.Where(s => s.Route == "standard").OrderBy(s => s.Step))
                    {
                        if (step.Trigger == "clear:" + id)
                        {
                            if (!string.IsNullOrEmpty(fork)) throw new ArgumentException("首章练习使用标准路线");
                            var claims = new ChapterClaims(Rules, c1, DevLedger.C1, null);
                            submit = (signal, request) => claims.OnCombat("standard", id, signal, request);
                            return;
                        }
                        Prior(c1.Single(r => r.RewardId == step.RewardId));
                    }
                    var graph = new ChapterGraph(DevLedger.Regions, DevLedger.Nodes,
                        DevLedger.All.Select(r => new RewardLink { RewardId = r.RewardId, Trigger = r.Trigger }).ToArray());
                    for (int i = 0; i < DevLedger.All.Length; i++)
                    {
                        var options = graph.Read(p);
                        if (options.Main.Count == 0) throw new ArgumentException(options.LockedReason);
                        var step = options.Main[0];
                        if (step.Action == ChapterAction.EnterTrial) break;
                        if (step.Action == ChapterAction.Choose)
                        {
                            if (options.Main.Any(s => s.NodeId == fork)) step = options.Main.Single(s => s.NodeId == fork);
                            p.world.worldFlags.Add("choice:" + step.NodeId);
                        }
                        if (step.Action == ChapterAction.Fight && step.NodeId == id)
                        {
                            if (step.Branch != (fork ?? "")) throw new ArgumentException("分支与节点不符");
                            var claims = new RegionalClaims(Rules, DevLedger.Regions, DevLedger.Nodes, DevLedger.All);
                            submit = (signal, _) => claims.Submit(new ChapterIntent(step, signal));
                            return;
                        }
                        Prior(DevLedger.All.Single(r => r.Trigger == step.Trigger));
                    }
                    throw new ArgumentException("不是战斗节点");
                }

                internal ProgressionResult Roll(CombatEvent signal, bool repeat)
                {
                    var result = submit(signal, "sample-first");
                    return !result.Ok || !repeat ? result : submit(signal, "sample-repeat");
                }
            }

            internal string PreviewChapter(string id, string fork, long seed, int count, bool repeat,
                CombatEvent? observed = null)
            {
                if (!Array.Exists(Config.chapterRooms, r => r.nodeId == id)) return "未知战斗节点";
                if (count < 1 || count > MaxSamples || seed > long.MaxValue - (count - 1)) return "次数或种子越界";
                // Synthetic signals stay inside a throwaway sample. Tests may supply actual cleared events.
                var signal = observed ?? new CombatEvent(CombatEventType.RoomCleared, detail: id);
                if (signal.Type != CombatEventType.RoomCleared || signal.Detail != id) return "通关凭据不匹配";
                var totals = new SortedDictionary<string, long>(StringComparer.Ordinal);
                void Add(string name, int value) { totals.TryGetValue(name, out var old); totals[name] = old + value; }
                try
                {
                    for (int n = 0; n < count; n++)
                    {
                        var sample = new Sample(Config, id, fork, seed + n);
                        int initial = sample.Rules.Profile.inventory.Count;
                        var result = sample.Roll(signal, repeat);
                        if (repeat && result.Code == ProgressionCode.AlreadyClaimed) { Add("已领无掉落", 1); continue; }
                        if (!result.Ok) return "模拟失败：" + result.Message;
                        Add("经验", result.Reward.experience);
                        foreach (var stack in sample.Rules.Profile.materials) Add(World.ItemName(stack.itemId), stack.quantity);
                        foreach (var item in sample.Rules.Profile.inventory.Skip(initial)) Add(World.ItemName(item.itemId), 1);
                        foreach (var item in result.Reward.items) if (item.StartsWith("图纸：", StringComparison.Ordinal)) Add(item, 1);
                    }
                }
                catch (ArgumentException e) { return "模拟失败：" + e.Message; }
                return $"{id} {fork} · {(repeat ? "重复" : "首胜")} {count} 次 · 种子 {seed}：" +
                    string.Join("，", totals.Select(kv => kv.Key + " ×" + kv.Value));
            }
        }
    }
}
#endif
