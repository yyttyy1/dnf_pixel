using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace DnfPixel.Adventure
{
    // One view per committed profile revision. A pin is a planning hint, never a reservation.
    internal sealed class ForgeTrail
    {
        internal sealed class Goal
        {
            internal int Index, Level;
            internal string Name, Blueprint, Blocked, Wear;
            internal ForgeBook.Entry Row;
            internal AscensionDefinition Step;
            internal MaterialCostData[] Costs, Pay;
            internal bool Done, Owned;
            internal bool PinAllowed => !Done && !Owned && !Costs.Any(c => c.itemId == Cord);
            internal string Key => Step == null ? "make:" + Row.Recipe.id : "up:" + Step.id;
        }

        internal sealed class Line
        {
            internal string Id, Name;
            internal int Stock, ThisCost, Pay, Others;
            internal int Total => checked(ThisCost + Others);
            internal int Credit => ThisCost - Pay;
            internal int Remaining => Math.Max(0, Stock - Pay);
            internal int Missing => Math.Max(0, checked(Pay + Others) - Stock);
        }

        internal sealed class Source
        {
            internal string Node, Region, Room, Gate;
            internal bool Spent, Inconsistent, Backfill;
            internal int Fixed;
            internal string Random;
            internal bool CanStillEarn => !Spent && !Inconsistent;
            internal string State => Inconsistent ? "记录异常 · 不可再领" : Spent ? "已领 · 不重发" :
                (Backfill ? "补打 · 经验已领" : "首胜未领") + " · " + Gate;
        }

        internal const string Cord = WorldService.KeyMaterial;
        internal readonly ForgeBook Book;
        internal readonly Goal[] Goals;
        internal readonly ProgressionService Service;
        readonly CombatConfig config;
        readonly ChapterOptions regions;
        readonly Dictionary<string, Source[]> sources = new Dictionary<string, Source[]>();

        internal ForgeTrail(ProgressionService service, ForgeBook book)
        {
            Book = book;
            Service = service;
            config = service.Catalog.Config;
            Goals = config.recipes.Select((recipe, index) => Describe(recipe.outputItem, index, null))
                .Concat(config.ascensions.Select((step, i) => Describe(step.item, config.recipes.Length + i, step))).ToArray();
            regions = new ChapterGraph(CampaignTables.Regions, CampaignTables.Nodes, CampaignTables.Ledger
                .Select(r => new RewardLink { RewardId = r.RewardId, Trigger = r.Trigger }).ToArray()).Read(Book.Profile);
        }

        internal static MaterialCostData[] Quote(ProgressionService service, RecipeDefinition recipe)
        {
            if (!service.ChapterActive) return recipe.materialCosts;
            return LegacyForge.TryQuote(service.Profile, service.Catalog, recipe.id, out var pay) ? pay : null;
        }

        Goal Describe(string item, int index, AscensionDefinition step)
        {
            var row = Book.Rows.Single(r => r.Def.id == item);
            var recipe = row.Recipe;
            var target = step == null ? null : row.Bag.FirstOrDefault(b => b.rank == step.fromRank);
            var goal = new Goal {
                Row = row, Step = step, Index = index,
                Name = step == null ? row.Def.name : step.name + " · " + row.Def.name,
                Level = step?.requiredLevel ?? row.Def.requiredLevel,
                Blueprint = step == null ? recipe.unlockFlag : step.unlockFlag,
                Costs = step?.materialCosts ?? recipe.materialCosts,
                Owned = step == null && row.Bag.Length != 0,
                Done = step == null ? !recipe.repeatable && Book.Profile.recipes.Exists(m => m.recipeId == recipe.id)
                    : target == null && row.Bag.Any(b => b.rank >= step.toRank),
                Wear = Wear(row)
            };
            goal.Blocked = goal.Done ? "已完成" : step != null && target == null ? $"需 {step.fromRank} 阶原件" :
                Book.Gate(row, target, step);
            goal.Pay = step == null && !goal.Done ? Quote(Service, recipe) ?? goal.Costs : goal.Costs;
            return goal;
        }

        internal static string Wear(ForgeBook.Entry row)
        {
            string state = row.Blocked != "" ? row.Blocked : row.Bag.Length == 0 ? "达标 · 未持有" :
                row.Worn?.itemId == row.Def.id ? "穿戴中" : "可穿戴";
            return $"{row.Slot.name} Lv.{Math.Max(row.Slot.level, row.Def.requiredLevel)} · {state}";
        }

        internal Line[] Plan(Goal active, ISet<string> pins)
        {
            var lines = new List<Line>();
            void Add(Goal goal, bool current)
            {
                if (goal.Done || goal.Costs.Any(c => c.itemId == Cord)) return;
                foreach (var cost in goal.Costs)
                {
                    var line = lines.Find(l => l.Id == cost.itemId);
                    if (line == null)
                    {
                        line = new Line { Id = cost.itemId, Name = Service.Catalog.Item(cost.itemId).name,
                            Stock = Service.MaterialCount(cost.itemId) };
                        lines.Add(line);
                    }
                    if (current)
                    {
                        line.ThisCost = cost.quantity;
                        line.Pay = Array.Find(goal.Pay, c => c.itemId == cost.itemId)?.quantity ?? 0;
                    }
                    else line.Others = checked(line.Others + cost.quantity);
                }
            }
            Add(active, true);
            foreach (var g in Goals)
                if (g.Key != active.Key && g.PinAllowed && pins.Contains(g.Key)) Add(g, false);
            return lines.ToArray();
        }

        internal string CordNote()
        {
            string choice = Book.Profile.world.landmarkChoice;
            string use = choice == "bridge" ? "已修桥" : choice == "clock" ? "已修钟" : "只供修桥或修钟，二选一";
            return $"{Service.Catalog.Item(Cord).name} ×{Service.MaterialCount(Cord)} · {use} · 工坊不取用";
        }

        internal Source[] Sources(string id)
        {
            if (sources.TryGetValue(id, out var cached)) return cached;
            var result = new List<Source>();
            foreach (var win in config.firstClears)
            {
                int fixedCount = win.grants.Where(g => g.itemId == id).Sum(g => g.quantity);
                var pool = win.optionalPool == 0 ? Array.Empty<DropTableEntry>() : config.dropTable
                    .Where(d => d.room == win.optionalPool && !d.guarantee).ToArray();
                var draws = pool.Where(d => d.entryKind == "item" && d.entry == id).GroupBy(d => d.quantity).ToArray();
                if (fixedCount == 0 && draws.Length == 0) continue;
                float total = pool.Sum(d => d.weight);
                var room = config.chapterRooms.Single(r => r.nodeId == win.nodeId);
                bool cleared = Book.Profile.world.worldFlags.Contains("clear:" + win.nodeId);
                bool claimed = Book.Profile.claimedRewards.Contains(win.rewardId);
                bool backfill = claimed && !cleared && CampaignTables.Routes.Any(r =>
                    r.RewardId == win.rewardId && r.GrantMode == "backfill");
                var row = new Source {
                    Node = room.nodeId, Region = Region(room.areaId), Room = room.name, Fixed = fixedCount,
                    Spent = cleared, Backfill = backfill, Inconsistent = claimed != cleared && !backfill,
                    Random = string.Join(" / ", draws.Select(g => $"×{g.Key}  {100*g.Sum(d => d.weight)/total:0.#}%"))
                };
                if (row.CanStillEarn) row.Gate = Gate(room, backfill);
                result.Add(row);
            }
            return sources[id] = result.OrderByDescending(r => r.CanStillEarn).ToArray();
        }

        // Later regions expose area IDs but no localized labels in the runtime tables.
        string Region(string area) => config.worldAreas.FirstOrDefault(a => a.id == area)?.name ?? (area switch {
            "echo_mine" => "回声铜矿", "rift_vale" => "逆潮裂谷", "moon_court" => "月痕深庭", _ => area
        });

        string Gate(ChapterRoomDefinition room, bool backfill)
        {
            if (room.entrances.Length > 0)
            {
                string choice = Book.Profile.world.landmarkChoice;
                string route = room.entrances.Any(e => e.route == choice) ? choice : "standard";
                if (!backfill && (choice == "bridge" || choice == "clock") && CampaignTables.Routes.Any(r =>
                        r.Trigger == "clear:" + room.nodeId && CampaignTables.Routes.Any(q => q.Route == choice &&
                            q.RewardId == r.RewardId && q.GrantMode == "backfill"))) return "勘察后可补打";
                if (ChapterGate.CanEnter(Service, route, room.nodeId, out var reason)) return "南门可出发";
                return reason;
            }
            var node = CampaignTables.Nodes.Single(n => n.NodeId == room.nodeId);
            if (regions.Main.Any(n => n.NodeId == node.NodeId && n.Action == ChapterAction.Fight)) return "南门可出发";
            if (!string.IsNullOrEmpty(regions.LockedReason))
            {
                if (!Book.Profile.claimedRewards.Contains(CampaignTables.Ledger.Single(l => l.Trigger == "claim:chapter_close").RewardId))
                    return $"Lv.{node.RequiredLevel} · 先交付首章";
                return regions.LockedReason;
            }
            var next = regions.Main.First();
            string action = next.Action == ChapterAction.Choose ? "先选路线" :
                (next.Action == ChapterAction.Deliver ? "先交付" : "先过") + next.Name;
            return $"Lv.{node.RequiredLevel} · {action}";
        }

        // ChapterClaims writes fixed grants before the single draw; the saved clear flag
        // is never used to guess what the draw yielded. Only the live receipt can show it.
        internal static (string fixedText, string drawnText) FirstReceipt(ProgressionService service, RewardSummary reward)
        {
            var win = service.Catalog.Config.firstClears.Single(w => w.nodeId == "C1-01");
            int items = 0, materials = 0;
            var labels = new List<string>();
            foreach (var grant in win.grants)
            {
                var item = service.Catalog.Item(grant.itemId);
                if (item.kind == "equipment") items += grant.quantity;
                else materials++;
                labels.Add($"{item.name} ×{grant.quantity}");
            }
            int draws = Math.Max(0, reward.items.Count - items - (win.blueprints?.Length ?? 0));
            var extra = reward.materials.Skip(materials).Concat(reward.items.Skip(items).Take(draws));
            return (string.Join("   ", labels), string.Join("、", extra.DefaultIfEmpty("无")));
        }
    }
}
