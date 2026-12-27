using System;
using System.Linq;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string journalFeedback;

        void JournalFirstPage()
        {
            var focus = journal.Tasks.Find(t => t.CanTrack && game.JournalPinned(t));
            // The terminal may still have medals to claim even after all rumors are archived.
            if (focus == null && game.Ended) focus = journal.Tasks.Find(t => t.CanTrack);
            JournalFilter(focus?.Category ?? (game.Ended ? JournalGroup.Completed : JournalGroup.Main), focus);
        }

        void DrawJournalBoard()
        {
            Panel(48,120,1180,82);
            if (Button(65,136,116,"返回")) { tab = page = 0; return; }
            Label(204,139,152,"任务手记",title);
            for (int g = 0; g < journalGroups.Length; ++g)
            {
                int n = journal.Tasks.Count(t => t.In((JournalGroup)g));
                bool active = (int)journalGroup == g;
                string caption = (active ? "›  " : "") + journalGroups[g] + "  " + n;
                if (Button(368+211*g,136,201,caption,active)) { JournalFilter((JournalGroup)g); return; }
            }

            Panel(48,213,468,387);
            Panel(528,213,700,387);
            int count = journalRows.Length, first = journalIndex / JournalPageSize * JournalPageSize;
            for (int i = first; i < Math.Min(first+JournalPageSize,count); ++i)
            {
                var entry = journalRows[i];
                bool selected = i == journalIndex;
                string marker = game.JournalPinned(entry) ? "追踪" : entry.Done ? "归档" :
                    !entry.CanTrack ? "待解锁" : entry.Primary ? "主线" : entry.Site == "atlas" ? "领章" : "可追踪";
                string label = (selected ? "› " : "") + "一二三四"[entry.Chapter-1] + "章 " + marker + "  " + entry.Title;
                if (label.Length > 19) label = label.Substring(0,18) + "…";
                if (Button(63,228+(i-first)*58,438,label,selected)) { journalFeedback = null; journalIndex = i; return; }
            }
            if (count > JournalPageSize)
            {
                int pages = (count+JournalPageSize-1)/JournalPageSize, current = first/JournalPageSize;
                int change = Button(65,532,135,"上一页") ? -1 : Button(364,532,135,"下一页") ? 1 : 0;
                Label(245,536,95,$"{current+1} / {pages}",small);
                if (change != 0) { journalIndex = (current+pages+change)%pages*JournalPageSize; journalFeedback = null; return; }
            }
            else if (count != 0) Label(76,532,410,$"第 {journalIndex+1} 项  /  共 {count} 项",small);
            if (count == 0)
            {
                Label(76,230,417,"暂无" + journalGroups[(int)journalGroup] + "条目",body);
                Label(550,234,645,journalFeedback ?? (game.Ended ? "旅程已完成，可在已完成页回顾各章。" :
                    journalGroup == JournalGroup.Rumor ? "在镇里打听消息，或推进主线寻找线索。" : "随着旅程推进，新的记录会出现在这里。"),body,80);
                return;
            }

            var row = journalRows[journalIndex];
            Label(550,220,650,journal.Chapters[row.Chapter-1].Summary,small,35);
            Label(550,256,650,row.Title + "   /   " + row.Progress,body,52);
            Label(550,309,650,"目标   " + row.Goal,body,59);
            Label(550,369,650,"地点   " + row.Place,small,37);
            Label(550,407,650,"交付   " + row.Contact,small,37);
            Label(550,446,650,"奖励   " + row.Reward,small,78);
            if (!row.CanTrack)
            {
                Label(550,525,650,journalFeedback ?? (row.Done ? "已归档 · 不重复结算" : "暂未解锁 · 请先按目标补齐条件。"),small,59);
                return;
            }
            bool pinned = game.JournalPinned(row);
            string hint = pinned ? "取消后恢复主线指引" : row.Site == "atlas" ? "回街上打开冒险册" : "到达后" + JournalInteract;
            Label(550,525,333,journalFeedback ?? hint,small,59);
            string action = pinned ? "取消追踪" : "追踪此项";
            if (keys.Profile.GetKey(Interact) != InputKey.None) action = Key(Interact) + "  " + action;
            if (Button(890,532,310,action,true)) PinJournal();
        }
    }
}
