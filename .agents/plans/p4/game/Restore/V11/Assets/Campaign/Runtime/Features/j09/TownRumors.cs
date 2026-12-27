using System;
using System.Linq;
using DnfPixel.Progression;
using DnfPixel.World;

namespace DnfPixel.Adventure
{
    internal readonly struct TownRumor
    {
        internal readonly string Name, Site, Directions;
        internal readonly bool Known, Available, Done;

        internal TownRumor(string name, string site, string directions, bool known, bool available, bool done)
        {
            Name = name;
            Site = site;
            Directions = directions;
            Known = known || available || done;
            Available = available && !done;
            Done = done;
        }
    }

    // A snapshot of the same graph used for settlement. No new quest flags, persistent cursor
    // or per-account progress: an atomic save/reload replaces the GameProfile reference.
    internal sealed class TownRumors
    {
        readonly TownRumor[] chapters;
        internal readonly int Count;
        internal readonly string EndingTitle, MissingHint;
        internal readonly bool FirstCopper, RiverOpen, MountainGate;

        internal TownRumor Chapter(int chapter) => chapters[chapter - 1];

        internal TownRumors(GameProfile profile, ChapterOptions graph, bool towerOffer)
        {
            bool Paid(string reward) => profile.claimedRewards.Contains(reward);
            bool Changed(string node) => graph.Changes.ContainsKey(node);
            bool Open(string node) => graph.Side.Any(s => s.NodeId == node && s.Action == ChapterAction.Resolve);
            FirstCopper = Changed("C2-04");
            RiverOpen = Changed("C3-04");
            MountainGate = Changed("C4-04");
            bool lamp = Paid("c1_h01_lamplighter") || profile.world.discoveredEvents.Contains(WorldService.HiddenEventId);
            chapters = new[] {
                new TownRumor("点灯人", "cracked_wall", lamp ? "东街尽头 · 回访点灯人旧址" : "东街尽头 · 裂墙，回旧塔引冲锋撞墙",
                    Paid("c1_q01_patrol_report"), towerOffer, lamp),
                new TownRumor("第七班", "shift_board", "北街 · 工坊西侧，循轨找铜牌",
                    Changed("C2-03"), Open("C2-H1"), Changed("C2-H1")),
                new TownRumor("迟归渡口", "ferry_pier", RiverOpen ? "西河 · 断桥以南，沿缆绳辨船号" : "先交付逆潮闸心，重开水路",
                    Changed("C3-03"), RiverOpen && Open("C3-H1"), Changed("C3-H1")),
                new TownRumor("无名星位", "star_well", "南街 · 果摊西侧，察看井中的倒影",
                    Changed("C4-03"), Open("C4-H1"), Changed("C4-H1"))
            };
            Count = chapters.Count(r => r.Done);
            EndingTitle = !lamp ? "留门" : Count == 4 ? "满座" : "灯下交班";
            var missing = Array.Find(chapters, r => !r.Done);
            MissingHint = Count == 4 ? "四盏灯已亮，可翻看镇志。" : missing.Name + " · " + missing.Directions;
        }
    }

    internal sealed partial class Campaign
    {
        GameProfile rumorSource;
        TownRumors rumors;
        internal TownRumors Rumors
        {
            get
            {
                if (rumorSource != P)
                {
                    // The preview must be valid even while viewing an ending in the trial room.
                    bool tower = P.claimedRewards.Contains("c1_q04_tower_briefing") &&
                        ChapterGate.CanEnter(Service, TowerRoute, "C1-04", out _);
                    rumors = new TownRumors(P, route.Options, tower);
                    rumorSource = P;
                }
                return rumors;
            }
        }

        internal int TrackedChapter { get; private set; }
        internal string TrackedSite => TrackedChapter == 0 ? null : Rumors.Chapter(TrackedChapter).Site;
        internal void ReleaseRumorLead() => TrackedChapter = 0;
        internal void StopTracking() { ReleaseRumorLead(); pinnedId = null; leadSource = null; }

        internal bool TrackRumor(int chapter)
        {
            if (!Walking || chapter < 1 || chapter > 4) return false;
            var rumor = Rumors.Chapter(chapter);
            if (!rumor.Available && !rumor.Done) return false;
            StopTracking();
            TrackedChapter = chapter;
            Message = rumor.Directions;
            Sound("UiConfirm");
            return true;
        }

        static int SiteChapter(string id) => id switch {
            "cracked_wall" => 1, "shift_board" => 2, "ferry_pier" => 3, "star_well" => 4, _ => 0
        };

        // Southern gate, guide and residents send the player to the actual object. No trigger
        // is issued here. Only the correct on-site response may enter the graph's Resolve step.
        void OfferRumorLead(ChapterStep step)
        {
            int chapter = step.NodeId[1] - '0';
            var rumor = Rumors.Chapter(chapter);
            if (!rumor.Available) return;
            MarkSiteOffer(rumor.Site);
            Options.Add((step.NodeId + "   引路 · " + step.Name, rumor.Directions, () => TrackRumor(chapter)));
        }

        internal bool LandmarkVisible(string id)
        {
            int chapter = SiteChapter(id);
            if (chapter == 0) return true;
            var rumor = Rumors.Chapter(chapter);
            return chapter == 1 || rumor.Known;
        }

        string LandmarkPrompt(int chapter)
        {
            var item = Rumors.Chapter(chapter);
            if (item.Done) return "回访与挑战 · " + item.Name;
            if (chapter == 3 && !item.Available) return "读舟册 · 水路未开";
            return chapter == 1 && !item.Available ? "查看裂墙" : "调查 · " + item.Name;
        }

        // Local to the currently open site; closing it forgets the puzzle, never the reward.
        bool inspectingRumor;
        internal int RumorPanel => SiteMenu ? SiteChapter(ActiveSite) : 0;
        internal bool RumorPuzzle => RumorPanel > 1 && inspectingRumor;

        void InspectLandmark(int chapter)
        {
            var item = Rumors.Chapter(chapter);
            dialogIndex = 0;
            dialog.Clear();
            inspectingRumor = false;
            if (item.Done)
            {
                Message = chapter switch {
                    1 => "裂墙旁亮着一盏新灯。点灯人回来后，每晚都来这里换灯芯。",
                    2 => "七面铜牌靠在一起，严砧把七个人的名字都刻在了背面。",
                    3 => "船头轻碰堤岸。栖笛笑了：原来这一拍，要等船回来才能唱。",
                    _ => "星图合拢。璃灯在图边添了一把小椅子，留给最晚回家的人。"
                };
                string lesson = chapter switch {
                    1 => "点灯人已平安回来，东街的灯一直亮着。",
                    2 => "引锤砸断铜栓，等炉门打开再进攻。过载时避开发亮的热轨。",
                    3 => "潮印锁红前靠近司闸，锁红后撤开。回流时退上干岸。",
                    _ => "先离开旧脚位，穿亮口上青盘。等倒影回刻，再打露出的核心。"
                };
                dialog.Add(("返回街上", lesson, -1, 0));
                OfferHunt(chapter);
                return;
            }
            if (!item.Available)
            {
                Message = item.Directions;
                dialog.Add(("返回街上", "舟册末行写着「苇七」；船边没有灯，缆绳仍没在水下。", -1, 0));
                return;
            }
            Message = chapter switch {
                2 => "轨枕底下压着一面铜牌。严砧敲了七下，架上只有六面牌。",
                3 => "舟册末行写着「苇七」。沿缆绳摸到水边，三只浮标中只有一只没挂灯。",
                _ => "星图的暗点在右上。井边刻着一句话：水面上下颠倒，左右却不换。"
            };
            dialog.Add(("稍后再来", "这条传闻可以留到旅程结束后再补。", -1, 0));
            dialog.Add((chapter == 2 ? "拾起轨边的铜牌" : chapter == 3 ? "沿缆绳找浮标" : "俯身对照星图", item.Directions, -1, 0));
        }

        void RespondAtLandmark(int chapter, int index)
        {
            var item = Rumors.Chapter(chapter);
            if (index == 0 || !item.Available) { EndSite(); return; }
            if (!inspectingRumor)
            {
                inspectingRumor = true;
                dialogIndex = 0;
                dialog.Clear();
                dialog.Add(("放回原处，先离开", "不会改变这处地标。", -1, 0));
                string[] choices = chapter switch {
                    2 => new[] { "挂回第六格", "补上第七格", "挂到炉门口" },
                    3 => new[] { "牵回苇七", "牵回苇三", "牵回苇九" },
                    _ => new[] { "点左下的星", "点右上的星", "点右下的星" }
                };
                foreach (var choice in choices) dialog.Add((choice, Message, -1, 0));
                Sound("UiConfirm");
                return;
            }
            if (index != (chapter == 2 ? 2 : chapter == 3 ? 1 : 3))
            {
                Message = chapter == 2 ? "这面牌背后有七道刻痕。" : chapter == 3 ? "没有应答。再对照舟册末行。" : "水纹散开，暗点还在。试试只把上下翻转。";
                Sound("UiCancel");
                return;
            }
            var step = route.Options.Side.SingleOrDefault(s => s.NodeId == "C" + chapter + "-H1");
            if (step == null || step.Action != ChapterAction.Resolve || !route.Enter(step.NodeId))
            {
                Message = "镇里的消息已更新，请重新调查。";
                Refresh();
                return;
            }
            EndSite();
            bool paid = route.OnInteraction(step.NodeId, step.Trigger);
            Message = route.Message;
            if (Pending) return; // Campaign.Confirm retries this exact intent on a write failure.
            route.ReturnToTown();
            Refresh();
            if (paid) Message = CampaignTables.Nodes.Single(n => n.NodeId == step.NodeId).VisibleReturn + "。可在此回看。";
        }
    }
}
