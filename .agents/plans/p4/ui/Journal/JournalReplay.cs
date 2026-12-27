using System;
using System.Linq;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedJournal
    {
        internal void Browse(Action<bool,string> need)
        {
            world.Shortcut(4); OpenJournal();
            foreach (JournalGroup group in Enum.GetValues(typeof(JournalGroup)))
            {
                JournalFilter(group);
                for (int i=0; i<Math.Max(1,journalRows.Length); i++)
                {
                    journalIndex = i;
                    Draw();
                    if (journalRows.Length == 0) continue;
                    var task = journalRows[i];
                    need(text.Any(s=>s.Contains(task.Goal)) && text.Any(s=>s.Contains(task.Reward)),"task details missing");
                    need(text.Any(s=>s.Contains("追踪此项") || s.Contains("取消追踪")) == task.CanTrack,"locked pin "+task.Id);
                }
            }
            world.Close();
        }
        internal void Archive(Action<bool,string> need)
        {
            Browse(need);
            need(Draw(street:true) && text.Any(t=>t.Contains("主线已完成")),"no stale trial marker");
        }
        internal void Fork(Action<bool,string> need,string node)
        {
            world.Shortcut(4); OpenJournal(); Draw();
            need(journalRows[journalIndex].Id==node,"reopen lost branch pin");
            world.Close();
            var target = new StreetRoute(game,world);
            need(target.Site=="gate" && target.Arrival.Contains(node),"wrong fork direction");
            need(Draw(street:true) && text.Any(s=>s.Contains(node)),"branch absent at gate");
            world.Shortcut(4); OpenJournal(); Press(Interact);
            need(!game.HasJournalPin && new StreetRoute(game,world).Title.Contains("二选一"),"automatic branch choice");
            need(game.TrackJournal(node),"pin restored");
        }
    }
}
