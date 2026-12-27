using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // Discovery is local to this character session; confirmed souvenirs survive reload.
        readonly HashSet<string> seenSailings = new HashSet<string>(StringComparer.Ordinal);
        FerryRoutes journalRoutes;
        SideStore journalOwner;

        internal void AttachJournalRoutes(FerryRoutes routes)
        {
            journalRoutes = routes;
            leadSource = null;
        }

        bool ReadSailings(out SideState state)
        {
            if (Sides != journalOwner)
            {
                seenSailings.Clear();
                journalOwner = Sides;
            }
            state = default;
            if (Sides == null) return false;
            var dir = Directory.GetParent(Service.StorageDescription);
            string owner = dir?.Parent?.Name == "Characters" ? dir.Name : "default";
            state = Sides.State;
            return state.CharacterId == owner;
        }

        internal void DiscoverSailings(bool lanternOnly)
        {
            if (journalRoutes == null || !EchoLedger.Open(P) || !ReadSailings(out _)) return;
            for (int i = 0; i < journalRoutes.Count; i++)
            {
                string id = journalRoutes[i].Id;
                if (!lanternOnly || id == FerryBoard.Lantern) seenSailings.Add(id);
            }
        }

        internal JournalTask OptionalLead
        {
            get
            {
                if (pinnedId == null || !(pinnedId.StartsWith("hunt:", StringComparison.Ordinal) ||
                    pinnedId.StartsWith("sail:", StringComparison.Ordinal))) return null;
                var current = JournalLead;
                return pinnedId == current?.Id ? current : null;
            }
        }

        // No call to a challenge factory, an award handler or a transaction from the journal.
        void AddOptionalTasks(List<JournalTask> rows)
        {
            for (int chapter = 1; chapter <= 4; chapter++)
            {
                var rumor = Rumors.Chapter(chapter);
                if (!rumor.Done) continue;
                bool done = HasSeal(chapter);
                string name = chapter switch { 1 => "引灯匠", 2 => "脱钩车", 3 => "引潮贝", _ => "校时官" };
                string place = chapter switch { 1 => "东街 · 裂墙旧址", 2 => "北街 · 班次牌", 3 => "西河 · 渡口", _ => "南街 · 星井" };
                rows.Add(new JournalTask(chapter, JournalGroup.Rumor, "hunt:" + chapter, "挑战 · " + name,
                    done ? "原址可回看或再战，纪念只领一次" : "回访原址，选择挑战并击败" + name,
                    place, rumor.Name + "原址 · 获胜自动收录", done ? "首胜 1/1 · 已收录" : "首胜 0/1 · 可选",
                    SealLabel(chapter), done ? null : rumor.Site, done));
            }

            if (!ReadSailings(out var state)) return;
            void Sailing(string map, bool done, string title, string goal, string contact, string reward)
            {
                if (!done && (!EchoLedger.Open(P) || !seenSailings.Contains(map))) return;
                bool available = false;
                for (int i = 0; i < (journalRoutes?.Count ?? 0); i++)
                    if (journalRoutes[i].Id == map) available = true;
                if (!done && !available) return;
                var group = map == FerryBoard.Lantern ? JournalGroup.Commission : JournalGroup.Rumor;
                rows.Add(new JournalTask(4, group, "sail:" + map, title, goal,
                    "南街阵 → 候钟埠 · 摆渡牌", contact, done ? "首胜 1/1 · 已收录" : "首胜 0/1 · 可选",
                    reward, done ? null : "south_ring", done));
            }
            Sailing(FerryBoard.Mist, state.MistSail, "雾渡夜航", "到雾渡选一路，试灯后完成夜航",
                "雾渡 · 首航胜利后收录", "镇志「雾帆」插页、暮铃镇渡口航灯");
            Sailing(FerryBoard.Lantern, state.LanternUnlocked, "百工灯会", "到巡灯街引车点亮两台，清场后举灯返镇",
                "严砧和青棠 · 返镇后可在公告栏换景", "铜叶、纸鸢两景和青棠节装");
            Sailing(FerryBoard.Mirror, state.MirrorBadge, "双影演武", "在双影馆完成整场演武，练一段不计",
                "双影馆 · 单人也能完成", "「双影」名牌 · 单双人共用一次");
        }
    }
}
