namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // The save already distinguishes paid XP, actual clears and a durable landmark choice.
        // Never keep a second chapter cursor, and never turn a survey into a clear event.
        bool OfferFirstChapter()
        {
            var choice = P.world.landmarkChoice;
            var next = Routes.Where(r => r.Route == "standard" && !P.claimedRewards.Contains(r.RewardId))
                .OrderBy(r => r.Step).FirstOrDefault();
            if (next == null) return false;
            var way = choice == "unselected" || next.Step < 3 ? "standard" : choice;
            var step = Routes.Single(r => r.Route == way && r.RewardId == next.RewardId);
            if (step.Trigger.StartsWith("clear:", StringComparison.Ordinal))
                OfferFirstRoom(way, step.Trigger.Substring(6), false);
            else
            {
                bool survey = step.GrantMode == "backfill";
                string title = step.Trigger switch {
                    "claim:patrol_report" => "交巡山记录",
                    "claim:slope_survey" => "回报碎石坡",
                    "claim:tower_route" => "提交哨塔勘察",
                    "claim:route_survey" => way == "bridge" ? "勘察哨塔侧路" : "勘察钟楼旧门",
                    "claim:tower_briefing" => "听取守门人简报",
                    "claim:chapter_close" => "交付首章委托",
                    _ => throw new InvalidOperationException("未知首章委托：" + step.Trigger)
                };
                int xp = Routes.Where(r => r.Route == way && r.Trigger == step.Trigger &&
                        !P.claimedRewards.Contains(r.RewardId))
                    .Sum(r => Ledger.Single(row => row.RewardId == r.RewardId).XP);
                string hint = survey ? $"补齐 {xp} 经验；跳过的房间可补打领物品" : $"交付后获得 {xp} 经验";
                string id = survey ? "town:survey:" + way : "town:" + step.RewardId;
                Options.Add(("公告栏 · " + title, hint, () => {
                    var result = First.ClaimChapter(way, step.Trigger, id);
                    Message = result.Ok ? $"{title}  +{result.Reward.experience} 经验" : result.Message;
                    Refresh();
                }));
            }
            if (choice == "unselected" && Routes.Any(r => r.RewardId == next.RewardId && r.GrantMode == "backfill"))
            {
                var town = new WorldService(Service);
                foreach (var row in town.Interactables.Where(r => r.kind == "repair"))
                {
                    var preview = town.PreviewRepair(row.id);
                    string effect = row.outcomeValue == "bridge" ? "哨塔侧路直达守门人" : "守门人战可敲钟一次";
                    Options.Add(("捷径 · 修复" + row.name + "  /  " + effect,
                        preview.CanConfirm ? row.confirmText : preview.Reason, () => ReviewFirstRepair(town, row)));
                }
            }
            OfferFirstBacktrack();
            return true;
        }

        void ReviewFirstRepair(WorldService town, WorldInteractableDefinition row)
        {
            var preview = town.PreviewRepair(row.id);
            if (!preview.CanConfirm) { Message = preview.Reason; Refresh(); return; }
            // Require a deliberate second action, including for a mouse click; cancel is the default.
            Message = row.confirmText;
            Selected = 0;
            Options.Clear();
            Options.Add(("返回选路", "保留材料，仍可走普通山道", () => { Message = "已取消修复"; Refresh(); }));
            Options.Add(("确认修复" + row.name + "   " + preview.Cost, "修复后自动保存，本局不能改选", () => {
                if (InRoom || Pending) return;
                Message = town.Repair(row.id, "town:repair:" + row.id).Message;
                Refresh();
            }));
        }

        void OfferFirstBacktrack()
        {
            // Only offer the first real gap. ChapterGate still checks prior clears AND claims.
            var gap = Routes.Where(r => r.Route == "standard" && r.Trigger.StartsWith("clear:", StringComparison.Ordinal)
                    && P.claimedRewards.Contains(r.RewardId) && !P.world.worldFlags.Contains(r.Trigger)
                    && Routes.Any(s => s.GrantMode == "backfill" && s.RewardId == r.RewardId))
                .OrderBy(r => r.Step).FirstOrDefault();
            if (gap == null) return;
            string node = gap.Trigger.Substring(6);
            if (ChapterGate.CanEnter(Service, "standard", node, out _)) OfferFirstRoom("standard", node, true);
        }

        void OfferFirstRoom(string way, string node, bool backtrack)
        {
            string title = config.chapterRooms.Single(r => r.nodeId == node).name;
            string verb = backtrack ? "补打" : "出发";
            string label = way == "clock" ? " · 钟楼旧门" : way == "bridge" ? " · 哨塔侧路" : "";
            string hint = backtrack ? "勘察已领经验，本次只发首胜物品" : way == "clock" ?
                "守门人预警或出招时按交互键敲钟，每场一次" : Hint(node);
            Options.Add(($"{node}   {verb} · {title}{label}", hint, () => {
                if (First.EnterChapter(way, node, out Message)) Battle = First.Battle;
            }));
        }

        internal bool ClockFight => First.Active && First.WorldBoss && P.world.landmarkChoice == "clock";
    }
}
