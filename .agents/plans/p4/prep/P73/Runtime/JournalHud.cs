using System;
using System.Linq;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] journalGroups = { "主线", "委托", "传闻与补遗", "已完成" };
        const int JournalPageSize = 5;
        JournalGroup journalGroup;
        JournalTask[] journalRows;
        int journalIndex;

        void JournalFilter(JournalGroup group, JournalTask focus = null)
        {
            journalGroup = group;
            journalRows = journal.Tasks.Where(t => t.In(group))
                .OrderByDescending(t => t.Primary).ThenByDescending(t => t.CanTrack)
                .ThenByDescending(t => t.Chapter).ToArray();
            journalIndex = Math.Max(0, Array.IndexOf(journalRows, focus));
        }

        void JournalKeys()
        {
            if (keys.IsPressed(Interact)) { PinJournal(); return; }
            int group = keys.IsPressed(MoveRight) ? 1 : keys.IsPressed(MoveLeft) ? -1 : 0;
            if (group != 0) JournalFilter((JournalGroup)(((int)journalGroup + group + 4) % 4));
            else if (journalRows.Length > 0)
            {
                int row = keys.IsPressed(MoveDown) ? 1 : keys.IsPressed(MoveUp) ? -1 : 0;
                journalIndex = (journalIndex + row + journalRows.Length) % journalRows.Length;
            }
        }

        void PinJournal()
        {
            if (journalRows.Length == 0) return;
            var row = journalRows[journalIndex];
            if (!row.CanTrack) return;
            if (game.JournalPinned(row)) game.StopTracking();
            else if (!game.TrackJournal(row.Id)) { OpenJournal(); return; }
            world.UnmarkDoor();
            game.Sound("UiConfirm");
            world.Close();
            game.CloseSite(); // a shortcut can sit over a gate or notice-board dialog
            SyncPanel();
        }

        string JournalInteract => keys.Profile.GetKey(Interact) == InputKey.None ? "点击互动提示" : "按 " + Key(Interact) + " 互动";

        void JournalPanel()
        {
            Panel(48,120,1180,82);
            if (Button(72,136,116,"返回")) { tab = page = 0; return; }
            Label(205,138,155,"冒险手记",title);
            for (int g = 0; g < 4; ++g)
                if (Button(368+211*g,136,201,journalGroups[g],(int)journalGroup == g))
                { JournalFilter((JournalGroup)g); return; }

            Panel(48,213,468,387);
            Panel(528,213,700,387);
            int count = journalRows.Length;
            int first = journalIndex / JournalPageSize * JournalPageSize;
            for (int i = first; i < Math.Min(first+JournalPageSize,count); ++i)
            {
                var entry = journalRows[i];
                string marker = game.JournalPinned(entry) ? "追踪 · " : "";
                if (Button(65,229+(i-first)*58,434,marker+"一二三四"[entry.Chapter-1]+"章   "+entry.Title, i == journalIndex))
                { journalIndex = i; return; }
            }
            if (count > JournalPageSize)
            {
                int pages = (count + JournalPageSize - 1) / JournalPageSize;
                int current = first / JournalPageSize;
                if (Button(65,532,135,"上一页")) { journalIndex = (current+pages-1)%pages*JournalPageSize; return; }
                Label(245,536,95,$"{current+1} / {pages}",small);
                if (Button(364,532,135,"下一页")) { journalIndex = (current+1)%pages*JournalPageSize; return; }
            }
            if (count == 0)
            {
                Label(75,230,420,"暂无" + journalGroups[(int)journalGroup] + "条目",body);
                Label(554,235,640,game.Ended ? "旅程已完成，可回看已完成的手记。" : "随旅程推进，新的记录会出现在这里。",body,76);
                return;
            }
            var row = journalRows[journalIndex];
            var chapter = journal.Chapters[row.Chapter-1];
            Label(550,222,648,chapter.Summary,small,36);
            Label(550,260,648,row.Title + "   /   " + row.Progress,body,50);
            Label(550,310,648,"目标   " + row.Goal,body,58);
            Label(550,369,648,"地点   " + row.Place,small,37);
            Label(550,407,648,"交付   " + row.Contact,small,37);
            Label(550,446,648,"奖励   " + row.Reward,small,78);
            if (row.CanTrack)
            {
                Label(550,525,340,row.Site == "atlas" ? "回街上打开冒险册" : "到达后" + JournalInteract,small,59);
                string action = game.JournalPinned(row) ? "取消追踪" : "追踪此项";
                if (keys.Profile.GetKey(Interact) != InputKey.None) action = Key(Interact) + "  " + action;
                if (Button(905,532,295,action,true)) PinJournal();
            }
            else Label(550,522,645,row.Done ? "记录已归档" : "条件未满足，暂不能追踪。",small,60);
        }

        string journalNotice;
        double journalUntil;
        void JournalStreet(int y)
        {
            var task = game.JournalLead;
            if (task == null)
            {
                Label(40,y+3,692,game.Ended ? "主线已完成 · 可在手记查看补遗" : game.Objective,body,36);
                Label(40,y+37,702,GateAdvice(),small,44);
                return;
            }
            string notice = GateAdvice();
            if (notice != journalNotice)
            {
                journalNotice = notice;
                journalUntil = Now + 5;
            }
            if (!string.IsNullOrWhiteSpace(notice) && Now < journalUntil)
            {
                int top = y < 300 ? y + 88 : y - 70;
                Panel(18,top,704,66);
                Label(40,top,660,notice,small,66);
            }
            int width = game.HasJournalPin ? 518 : 685;
            Label(40,y+1,width,(game.HasJournalPin ? "追踪 · " : "主线 · ") + task.Title,body,32);
            if (task.Site == "atlas")
            {
                if (Button(40,y+33,450,"打开冒险册 · 委托册领章"))
                { bountyRegion = task.Chapter - 1; SetAtlas(AtlasPage.Bounty); }
            }
            else
            {
                Label(40,y+37,width,task.Place + "  ·  " + JournalInteract,small,44);
            }
            if (game.HasJournalPin && Button(571,y+17,148,"取消追踪")) game.StopTracking();
        }
    }
}
