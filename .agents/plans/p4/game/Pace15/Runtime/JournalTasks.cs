using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Progression;
using DnfPixel.World;
using static DnfPixel.Adventure.CampaignTables;

namespace DnfPixel.Adventure
{
    internal enum JournalGroup { Main, Commission, Rumor, Completed, Challenge, Leisure }

    // Extra destinations live only in the two outing filters. Never add them to Tasks,
    // where they would affect main objectives, chapter totals and the completed archive.
    internal enum JournalVisit { None, Wardrobe, Codex, Story }
    internal sealed class JournalOuting
    {
        internal readonly JournalTask Task;
        internal readonly int Door;
        internal readonly JournalVisit Visit;
        internal readonly string Title, Goal, Place, State;
        internal bool Revisit => Task?.Done == true;

        internal JournalOuting(string title, string goal, string place, string state,
            JournalTask task = null, int door = -1, JournalVisit visit = JournalVisit.None)
        {
            Title = title; Goal = goal; Place = place; State = state;
            Task = task; Door = door; Visit = visit;
        }
    }

    // No option indices, actions or save references cross the boundary into the book.
    internal sealed class JournalTask
    {
        internal readonly int Chapter;
        internal readonly JournalGroup Category;
        internal readonly string Id, Title, Goal, Place, Contact, Progress, Reward, Site;
        internal readonly bool Done, Primary;
        internal bool CanTrack => !Done && Site != null;
        internal bool In(JournalGroup group) => Done ? group == JournalGroup.Completed :
            Category == group || (group == JournalGroup.Main && Primary);

        internal JournalTask(int chapter, JournalGroup category, string id, string title, string goal,
            string place, string contact, string progress, string reward, string site, bool done, bool primary = false)
        {
            Chapter = chapter; Category = category; Id = id; Title = title; Goal = goal;
            Place = place; Contact = contact; Progress = progress; Reward = reward;
            Site = site; Done = done; Primary = primary && !done;
        }
    }

    internal sealed partial class Campaign
    {
        internal JournalOuting[] Outings(JournalBook book, JournalGroup group)
        {
            var rows = new List<JournalOuting>();
            bool challenge = group == JournalGroup.Challenge;
            var chapters = new HashSet<int>();
            var summit = ReadSummit();
            foreach (var task in book.Tasks.Where(t => t.CanTrack).OrderByDescending(t => t.Primary))
            {
                // A bounty in progress points back to a main route. Once earned, offer
                // its actual collection page once per chapter, even with several medals.
                if (task.Id.StartsWith("medal:", StringComparison.Ordinal))
                {
                    if (!challenge && task.Site == "atlas" && chapters.Add(task.Chapter))
                        rows.Add(new JournalOuting("领章 · 第" + "一二三四"[task.Chapter-1] + "章", task.Goal,
                            task.Place, "有奖章待领 · 到委托册自行选择", task));
                    continue;
                }
                bool trial = task.Id == ChapterGraph.Trial;
                if (trial && !summit.Ready) continue;
                bool battle = trial || task.Id == "rumor:1" || task.Id.StartsWith("hunt:", StringComparison.Ordinal) ||
                    task.Id.StartsWith("sail:", StringComparison.Ordinal) || config.chapterRooms.Any(r => r.nodeId == task.Id);
                if (battle == challenge)
                    rows.Add(new JournalOuting(task.Title, task.Goal, task.Place, task.Progress, task));
            }
            if (challenge)
            {
                if (Ended && summit.Ready)
                    rows.Add(new JournalOuting("再战 · 抹平者", summit.Hint, "南街阵 → 候钟埠 · " + QuayMap.Names[QuayMap.Summit],
                        "已通关 · 可再战", door: QuayMap.Summit));
                // The notice-board dialog temporarily blocks Walking. CanEcho is checked
                // again after leaving the dialog, before a door is marked.
                if (EchoLedger.Open(P) && Service.ActiveAdventures == 0 && !Pending)
                    for (int i = 0; i < EchoEncounter.Choices.Length; i++)
                    {
                        var choice = EchoEncounter.Choices[i];
                        bool counter = P.echo.Counters.Contains(EchoLedger.Rooms[i]);
                        rows.Add(new JournalOuting("回响 · " + choice.title, SummonGrowth.Caption(P,choice.challenge),
                            "南街阵 → 候钟埠 · " + QuayMap.Names[i], counter ? "反制已记录 · 可再战" : "可反复挑战 · 尚无反制记录",door:i));
                    }
            }
            else
            {
                foreach (var task in book.Tasks.Where(t => t.Done && t.Id.StartsWith("rumor:", StringComparison.Ordinal)))
                    rows.Add(new JournalOuting("回访 · " + task.Title, "听听旧址的新消息。看完选「返回街上」即可。",
                        task.Place, "调查已完成 · 无需参战", task));
                rows.Add(new JournalOuting("试试新装", "在镜前转身，挑选喜欢的装束和肤色。", "冒险册 → 衣橱", "随时可去", visit:JournalVisit.Wardrobe));
                rows.Add(new JournalOuting("翻看怪物图鉴", "查看已知招式，为下次出发做准备。", "冒险册 → 怪物图鉴", "随时可去", visit:JournalVisit.Codex));
                rows.Add(new JournalOuting("翻阅暮铃镇志", "回看旅途中的故事。", "冒险册 → 暮铃镇志", "随时可去", visit:JournalVisit.Story));
            }
            return rows.ToArray();
        }

        // One cached book of medals for the existing award UI and the journal, scoped to this seat.
        readonly string journalPath;
        BountyBook marks;
        internal BountyBook Marks => marks ??= new BountyBook(config, journalPath, P);

        string pinnedId;
        GameProfile leadSource;
        JournalTask lead;
        int leadMedal = -1;
        internal bool HasJournalPin => pinnedId != null;
        internal JournalTask JournalLead
        {
            get
            {
                if (!Walking || TrackedChapter != 0) return null;
                // A medal claim can change the sidecar without replacing the main profile.
                if (P != leadSource || (leadMedal >= 0 && Marks.Claimed(leadMedal)))
                    SelectLead(ReadJournal());
                return lead;
            }
        }

        void SelectLead(JournalBook book)
        {
            lead = book.Tasks.Find(t => t.Id == pinnedId && t.CanTrack);
            if (lead == null)
            {
                pinnedId = null;
                lead = book.Tasks.Find(t => t.Primary && t.CanTrack);
            }
            leadSource = P;
            leadMedal = lead != null && lead.Id.StartsWith("medal:", StringComparison.Ordinal)
                ? Array.FindIndex(BountyBook.Jobs, j => "medal:" + j.id == lead.Id) : -1;
        }

        internal bool JournalPinned(JournalTask task) => pinnedId == task.Id ||
            (TrackedChapter > 0 && task.Id == "rumor:" + TrackedChapter);

        internal bool TrackJournal(string id)
        {
            if (InRoom || Pending || Trail.Active || string.IsNullOrEmpty(id)) return false;
            var book = ReadJournal();
            var row = book.Tasks.Find(t => t.Id == id && t.CanTrack);
            if (row == null) return false; // no stale button or hidden/finished target
            StopTracking();
            pinnedId = id;
            SelectLead(book);
            return true;
        }

        static string FirstReport(string trigger, string way) => trigger switch {
            "claim:patrol_report" => "交巡山记录",
            "claim:slope_survey" => "回报碎石坡",
            "claim:tower_route" => "提交哨塔勘察",
            "claim:route_survey" => way == "bridge" ? "勘察哨塔侧路" : "勘察钟楼旧门",
            "claim:tower_briefing" => "听取守门人简报",
            "claim:chapter_close" => "交付首章委托",
            _ => throw new InvalidOperationException("未知首章委托：" + trigger)
        };

        string JournalXp(int amount, bool paid)
        {
            if (paid) return $"基础 {amount} 经验（满级封顶）";
            int room = -P.experience;
            for (int i = P.level; i < ProgressionCatalog.MaxLevel; ++i) room += Service.Catalog.Level(i).expToNext;
            return room <= 0 ? "满级 · 不再增加经验" : $"{Math.Min(room, amount)} 经验";
        }

        string JournalLoot(string node)
        {
            var pack = config.firstClears.Single(c => c.nodeId == node);
            var items = pack.grants.Select(g => Service.Catalog.Item(g.itemId).name + "×" + g.quantity);
            var seal = Refining.Plans.FirstOrDefault(p => p.Node == node);
            return string.Join("、", items) + (pack.blueprints?.Length > 0 ? $"、图纸×{pack.blueprints.Length}" : "") +
                (seal == null ? "" : "、" + seal.Name + "炉印") + (pack.optionalPool > 0 ? "、随机一份" : "");
        }

        void ListJournalTasks(JournalBook book, ChapterOptions graph)
        {
            bool Paid(string id) => P.claimedRewards.Contains(id);
            bool Won(string node) => P.world.worldFlags.Contains("clear:" + node);
            int Xp(string id) => Ledger.Single(r => r.RewardId == id).XP;
            string Report(string id, bool paid) => JournalXp(Xp(id), paid);
            var rows = book.Tasks;
            const string board = "公告栏 · 庄伯代收";
            const string gate = "南门 · 青棠值守";
            void Fight(int chapter, string node, string reward, bool open, bool gap = false)
            {
                bool won = Won(node);
                string name = config.chapterRooms.Single(c => c.nodeId == node).name;
                string state = won ? "实战 1/1 · 首胜已结算" : gap ? "实战 0/1 · 勘察经验已领" : "实战 0/1 · 待出发";
                string goal = gap ? (open ? "补打此战，只领首胜物品" : "先补打前一战") :
                    node == "C1-01" ? "从山道前场东侧白石接战，击败巡山偶" : "从南门选「" + name + "」，实战通关";
                bool shared = won && Routes.Any(r => r.Route == TowerRoute && r.RewardId == reward && r.GrantMode == "backfill");
                string xp = gap ? "" : shared ? "经验与勘察共用一次；" : Report(reward, won) + "；";
                rows.Add(new JournalTask(chapter, gap ? JournalGroup.Rumor : JournalGroup.Main, node,
                    (gap ? "补打 · " : "") + name, goal, "南门 → " + name, gate + "，胜利自动结算", state,
                    xp + JournalLoot(node), open ? "gate" : null, won, !gap));
            }
            void Delivery(int chapter, string id, string name, bool paid, string goal, int amount)
            {
                rows.Add(new JournalTask(chapter, JournalGroup.Commission, id, name, goal,
                    "铃庭 · 公告栏", board, paid ? "交付 1/1 · 已结算" : "交付 0/1 · 待交付",
                    JournalXp(amount, paid), "notice_board", paid, true));
            }

            var first = Routes.Where(r => r.Route == "standard").OrderBy(r => r.Step).ToArray();
            var current = first.FirstOrDefault(r => !Paid(r.RewardId));
            string way = TowerRoute;
            var chosen = Routes.Where(r => r.Route == way).ToArray();
            foreach (var row in first)
            {
                bool paid = Paid(row.RewardId);
                if (!paid && current != row) break;
                var step = chosen.Single(r => r.RewardId == row.RewardId);
                if (!paid && step.GrantMode == "backfill")
                {
                    int xp = chosen.Where(r => r.Trigger == step.Trigger && !Paid(r.RewardId)).Sum(r => Xp(r.RewardId));
                    Delivery(1, step.Trigger, FirstReport(step.Trigger, way), false, "只补未领经验，跳过的战斗仍需补打", xp);
                    break;
                }
                if (row.Trigger.StartsWith("clear:", StringComparison.Ordinal))
                {
                    string node = row.Trigger.Substring(6);
                    bool gap = paid && !Won(node) && step.GrantMode == "backfill";
                    bool open = gap ? PatrolOffer >= 0 && ChapterGate.CanEnter(Service, "standard", node, out _) :
                        !paid && ChapterGate.CanEnter(Service, way, node, out _);
                    if (!paid || Won(node) || gap) Fight(1, node, row.RewardId, open, gap);
                }
                else
                {
                    string name = FirstReport(row.Trigger, way);
                    Delivery(1, row.RewardId, name, paid, paid && step.GrantMode == "backfill" ?
                        "委托权益已结算，勘察不计实战" : "在公告栏选择「" + name + "」", Xp(row.RewardId));
                }
            }

            foreach (var site in TownWorld.Interactables.Where(r => r.kind == "repair"))
            {
                bool done = way == site.outcomeValue;
                if (!done && (way != "standard" || !siteOffers.Any(o => o.site == site.id))) continue;
                var preview = TownWorld.PreviewRepair(site.id);
                rows.Add(new JournalTask(1, JournalGroup.Main, "repair:" + site.id, "修复" + site.name,
                    "可选捷径 · 修桥与修钟只能选一处", site.name, "地标现场确认 · 线索来自庄伯",
                    done ? "已修复" : preview.CanConfirm ? "待确认 · " + preview.Cost : preview.Reason,
                    site.id == "bridge" ? "通往哨塔侧路" : "旧门战可敲钟一次", preview.CanConfirm ? site.id : null, done));
            }
            ListRegionalTasks(graph, rows, Fight, Delivery);
            AddRumors(rows);
            AddBounties(rows);
            AddOptionalTasks(rows);
        }

        void ListRegionalTasks(ChapterOptions graph, List<JournalTask> rows,
            Action<int,string,string,bool,bool> fight, Action<int,string,string,bool,string,int> deliver)
        {
            foreach (var node in Nodes)
            {
                if (node.EncounterKind == "hidden") continue;
                var step = graph.Main.Find(s => s.NodeId == node.NodeId);
                bool past = graph.Changes.ContainsKey(node.NodeId);
                if (!past && step == null) continue;
                int chapter = node.NodeId[1] - '0';
                if (node.EncounterKind == "branch")
                {
                    rows.Add(new JournalTask(chapter, JournalGroup.Main, node.NodeId, "选路 · " + node.Name,
                        past ? graph.Changes[node.NodeId] : "在南门选择「" + node.Name + "」，两路共领一次",
                        "南门 → " + node.Name, "南门路牌 · 选择后结算", past ? "已选路 · 已结算" : "待选路",
                        JournalXp(Ledger.Single(r => r.RewardId == node.RewardIds).XP, past), "gate", past, true));
                    continue;
                }
                var ids = node.RewardIds.Split('|');
                fight(chapter, node.NodeId, ids[0], step?.Action == ChapterAction.Fight, false);
                if (past || step?.Action == ChapterAction.Deliver)
                    deliver(chapter, ids[1], "交付 · " + node.Name, past,
                        past ? graph.Changes[node.NodeId] : "向公告栏回报「" + node.Name + "」的战况",
                        Ledger.Single(r => r.RewardId == ids[1]).XP);
            }
            if (graph.Main.Any(s => s.Action == ChapterAction.EnterTrial))
                rows.Add(new JournalTask(4, JournalGroup.Main, ChapterGraph.Trial, "终局试炼 · 抹平者",
                    "南门选山门标路，经南街阵到候钟埠双钟院", "南门 → 双钟院", "胜利后确认 · 南门青棠交班",
                    Ended ? "首胜已记录 · 可再战" : "首胜 0/1", "首胜纪念 · 镇志尾页", "gate", Ended, true));
        }

        void AddRumors(List<JournalTask> rows)
        {
            for (int c = 1; c <= 4; ++c)
            {
                var rumor = Rumors.Chapter(c);
                if (!rumor.Known) continue;
                bool clueOnly = !rumor.Done && !rumor.Available;
                var payment = Ledger.Single(r => r.Trigger == $"resolve:C{c}-H1");
                bool paid = P.claimedRewards.Contains(payment.RewardId);
                string place = c switch { 1 => "东街 · 裂墙", 2 => "北街 · 班次牌", 3 => "西河 · 渡口", _ => "南街 · 星井" };
                string source = c switch { 1 => "桂婆婆", 2 => "严砧", 3 => "栖笛", _ => "璃灯" };
                string title = clueOnly ? (c == 1 ? "巡山图的空格" : "舟册的末行") : rumor.Name;
                string goal = clueOnly ? (c == 1 ? "先推进山道委托，再听取简报" : "先完成本章主线，等水路重开") :
                    rumor.Done ? (c == 1 ? "点灯人已回镇" : Nodes.Single(n => n.RewardIds == payment.RewardId).VisibleReturn) :
                    c == 1 ? "从裂墙前往旧塔，留意墙缝的微光" : rumor.Directions;
                rows.Add(new JournalTask(c, JournalGroup.Rumor, "rumor:" + c, title, goal,
                    clueOnly ? "暮铃镇 · 先听消息" : place, "线索：" + source + " · 现场结算",
                    clueOnly ? "尚待线索" : rumor.Done ? (paid ? "完成 1/1 · 已结算" : "已发现 · 无领奖记录") :
                    (P.world.worldFlags.Contains($"clear:C{c}-04") ? "补遗 0/1 · 可回访" : "调查 0/1"),
                    clueOnly ? "待查明" : JournalXp(payment.XP, paid), rumor.Available ? rumor.Site : null, rumor.Done));
            }
        }

        void AddBounties(List<JournalTask> rows)
        {
            Marks.Reconcile(P);
            var main = rows.Find(t => t.Primary && t.CanTrack);
            for (int i = 0; i < BountyBook.Jobs.Length; ++i)
            {
                var job = BountyBook.Jobs[i];
                var rooms = rows.Where(t => config.chapterRooms.Any(r => r.nodeId == t.Id &&
                    r.spawns.Any(s => s.enemyId == job.id))).ToArray();
                if (rooms.Length == 0) continue; // only an offered or already visited room can reveal its enemies
                bool ready = Marks.Ready(i), claimed = Marks.Claimed(i);
                var room = Array.Find(rooms, t => t.CanTrack);
                string title = config.Enemy(job.id).name;
                string hint = ready ? "冒险册 → 委托册" : room?.Place ?? main?.Place;
                string goal = claimed ? "可在委托册更换称号" : ready ? "选择「领章并佩戴」" :
                    room == null ? "先推进主线，再完成余下讨伐" : "通关并击败「" + title + "」，勘察不计";
                rows.Add(new JournalTask(i / 3 + 1, JournalGroup.Commission, "medal:" + job.id,
                    "讨伐 · " + title, goal, hint ?? "待开放", "委托册 · 自行领章",
                    $"击败 {Math.Min(job.goal, Marks.Kills(i))}/{job.goal} · " + (claimed ? "已领章" : ready ? "待领章" : "进行中"),
                    "纪念奖章与称号「" + job.title + "」", ready ? "atlas" : (room ?? main)?.Site, claimed));
            }
        }
    }
}
