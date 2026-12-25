namespace DnfPixel.Adventure
{
    // The journal is a view of one visit to town. No callbacks, profile or service references
    // are kept: a delivery, repair, battle or reload is reflected on the next open.
    internal sealed class JournalBook
    {
        internal readonly JournalChapter[] Chapters = { new JournalChapter(), new JournalChapter(),
            new JournalChapter(), new JournalChapter() };
        internal readonly string[] Actions;
        internal readonly int Selected;
        internal int Current => Array.FindLastIndex(Chapters, c => c.Known);

        internal JournalBook(string[] actions, int selected) { Actions = actions; Selected = selected; }
    }

    internal sealed class JournalChapter
    {
        internal readonly List<(string title, string state, bool todo)> Rows = new List<(string,string,bool)>();
        internal string Summary, Note = "", Side = "";
        internal bool Known => Rows.Count != 0;
    }

    internal sealed partial class Campaign
    {
        internal JournalBook ReadJournal()
        {
            var book = new JournalBook(Options.Select(o => o.name).ToArray(), Selected);
            var progress = route.Options;
            bool Paid(string id) => P.claimedRewards.Contains(id);
            bool Flag(string id) => P.world.worldFlags.Contains(id);
            bool Offered(string id) => book.Actions.Any(a => a.StartsWith(id + " ", StringComparison.Ordinal));
            string Summary(string prefix)
            {
                var required = Ledger.Where(r => r.Required == 1 && r.RewardId.StartsWith(prefix, StringComparison.Ordinal));
                var fights = required.Where(r => r.Kind == "encounter");
                var tasks = required.Where(r => r.Kind == "story");
                return $"实战首胜  {fights.Count(r => Flag(r.Trigger))}/{fights.Count()}     委托完成  {tasks.Count(r => Paid(r.RewardId))}/{tasks.Count()}";
            }

            var first = book.Chapters[0];
            first.Summary = Summary("c1_");
            var path = Routes.Where(r => r.Route == "standard").OrderBy(r => r.Step).ToArray();
            var next = path.FirstOrDefault(r => !Paid(r.RewardId));
            var choice = P.world.landmarkChoice;
            bool repairing = book.Actions.Any(a => a.StartsWith("确认修复", StringComparison.Ordinal));
            bool surveying = book.Actions.Any(a => a.StartsWith("公告栏", StringComparison.Ordinal) && a.Contains("勘察"))
                && choice != "unselected";
            bool gap = false;
            for (int i = 0; i < path.Length; ++i)
            {
                var row = path[i];
                if (row.Trigger == "claim:tower_briefing" && (row == next || Paid(row.RewardId)))
                    first.Rows.Add(("守门人简报", Paid(row.RewardId) ? "已听取 · 已领" : "待听取", !Paid(row.RewardId)));
                if (!row.Trigger.StartsWith("clear:", StringComparison.Ordinal)) continue;
                string id = row.Trigger.Substring(6);
                bool won = Flag(row.Trigger), paid = Paid(row.RewardId), done = Paid(path[i + 1].RewardId);
                if (!won && !paid && !Offered(id) && !(row == next && repairing)) continue;
                string state;
                if (won)
                    state = done ? "实战已通关 · 委托已领" : surveying ? "实战已通关 · 待勘察交付" : "实战已通关 · 待交付";
                else if (paid && Routes.Any(r => r.RewardId == row.RewardId && r.GrantMode == "backfill"))
                {
                    gap = true;
                    state = Offered(id) ? "勘察已领经验 · 可补打" : "勘察已领经验 · 待补前一战";
                }
                else state = repairing ? "待选路" : "待出发";
                first.Rows.Add((id + "  " + config.chapterRooms.Single(r => r.nodeId == id).name, state, !done || !won));
            }
            if (choice == "bridge") first.Note = "断桥已修 · 本局不能修钟楼。";
            else if (choice == "clock") first.Note = "钟楼已修 · 本局不能修桥。";
            else if (book.Actions.Any(a => a.Contains("修复"))) first.Note = "修桥、修钟楼只能选其一，确认后不能改选。";
            else if (Paid("c1_q04_tower_briefing")) first.Note = "普通山道 · 未修复地标。";
            if (gap) first.Note += " 补打只领首胜物品。";
            if (Paid("c1_h01_lamplighter")) first.Side = "点灯人 · 已救出，奖励已领。整条街的灯都亮了。";
            else if (Flag("clear:C1-04"))
                first.Side = book.Actions.Any(a => a.StartsWith("C1-04 ") && a.Contains("回访"))
                    ? "传闻 · 旧塔的墙缝里还有微光，可以回访。" : "镇口的灯已亮起。";

            for (int i = 1; i < book.Chapters.Length; ++i)
            {
                var chapter = book.Chapters[i];
                var region = Regions.Single(r => r.Chapter == "C" + (i + 1));
                var nodes = Nodes.Where(n => n.AreaId == region.AreaId).ToArray();
                bool resolved = nodes.Any(n => n.EncounterKind == "hidden" && Paid(n.RewardIds));
                string rumor = "";
                chapter.Summary = Summary("c" + (i + 1) + "_");
                foreach (var node in nodes)
                {
                    string id = node.NodeId;
                    if (node.EncounterKind == "hidden")
                    {
                        if (Paid(node.RewardIds)) chapter.Side = node.Name + " · 已领。" + node.VisibleReturn;
                        else if (Offered(id) && progress.Side.Any(step => step.NodeId == id))
                        {
                            bool pastBoss = nodes.Any(n => n.EncounterKind == "boss" && progress.Changes.ContainsKey(n.NodeId));
                            chapter.Side = "支线 · " + node.Name + (pastBoss ? "    可补做" : "    可调查");
                        }
                        continue;
                    }
                    if (node.EncounterKind == "branch")
                    {
                        if (Flag("choice:" + id) && Paid(node.RewardIds)) chapter.Rows.Add((node.Name, "已选路 · 已领", false));
                        else if (Offered(id))
                        {
                            var available = nodes.Where(n => n.EncounterKind == "branch" && Offered(n.NodeId)).ToArray();
                            if (node == available[0])
                                chapter.Rows.Add((string.Join(" / ", available.Select(n => n.Name)), "待选路", true));
                        }
                        continue;
                    }
                    bool won = Flag("clear:" + id);
                    if (!won && !Offered(id)) continue;
                    bool delivered = progress.Changes.TryGetValue(id, out var change);
                    chapter.Rows.Add((id + "  " + node.Name, delivered ? "实战已通关 · 已交付" :
                        won ? "实战已通关 · 待交付" : "待出发", !delivered));
                    // Never use an uncommitted VisibleReturn or a hidden node's teaching hint as a clue.
                    if (!delivered) continue;
                    chapter.Note = "回报 · " + change;
                    if (node.EncounterKind == "elite") rumor = change;
                }
                if (!resolved && rumor.Length > 0) chapter.Note = "传闻 · " + rumor;
                if (region.Chapter == "C4" && progress.Main.Any(s => s.Action == ChapterAction.EnterTrial))
                    chapter.Rows.Add(("终局试炼", Ended ? "已通关 · 可再战" : "可挑战", !Ended));
            }
            return book;
        }
    }
}
