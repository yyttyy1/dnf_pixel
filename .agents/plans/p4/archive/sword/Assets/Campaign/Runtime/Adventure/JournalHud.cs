using System;
using System.Linq;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] journalGroups = { "主线", "委托", "支线", "已完成" };
        const int JournalPageSize = 5;
        JournalGroup journalGroup;
        JournalTask[] journalRows;
        int journalIndex;

        void JournalFilter(JournalGroup group, JournalTask focus = null)
        {
            journalFeedback = null;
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
                if (row != 0) journalFeedback = null;
                journalIndex = (journalIndex + row + journalRows.Length) % journalRows.Length;
            }
        }

        void PinJournal()
        {
            if (journalRows.Length == 0) return;
            var row = journalRows[journalIndex];
            if (!row.CanTrack) return;
            if (game.JournalPinned(row)) game.StopTracking();
            else if (!game.TrackJournal(row.Id))
            {
                OpenJournal();
                journalFeedback = game.Pending ? "请先保存结算，再追踪任务。" : "任务已变动，请重新选择。";
                return;
            }
            world.UnmarkDoor();
            game.Sound("UiConfirm");
            world.Close();
            game.CloseSite(); // a shortcut can sit over a gate or notice-board dialog
            SyncPanel();
        }

        string JournalInteract => keys.Profile.GetKey(Interact) == InputKey.None ? "点击互动提示" : "按 " + Key(Interact) + " 互动";

        void JournalPanel() => DrawJournalBoard();

        string journalNotice;
        double journalUntil;
        void JournalStreet(int y) => RouteStreet(y);
    }
}
