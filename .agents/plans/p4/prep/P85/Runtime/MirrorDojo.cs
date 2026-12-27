using System;

namespace DnfPixel.Adventure
{
    // The town drill borrows only the practice screen. It never travels to the quay
    // or satisfies the full encounter's advancement gate.
    internal sealed partial class Campaign
    {
        const int MirrorLesson = -85;
        internal Func<int, bool> TryLesson;

        void OfferMirrorLesson()
        {
            if (TryLesson != null)
                dialog.Add(("双影馆  ·  分段练习", "练留位、折返或破屏。不消耗道具，不结算纪念。", MirrorLesson, 0));
        }

        bool PickMirrorLesson(int option)
        {
            if (ActiveSite != "dojo" || TryLesson == null || First.Active || Pending) return false;
            int part = MirrorLesson - option;
            if (part == 0)
            {
                dialog.Clear(); dialogIndex = 0;
                dialog.Add(("留位", "走进影屏前的脚印，向场心转身。白框锁定后走出光路。", MirrorLesson - 1, 0));
                dialog.Add(("折返", "走到另一侧拨镜，让射线沿斜线返回。", MirrorLesson - 2, 0));
                dialog.Add(("破屏", "照壁已破。靠近摹影匠，用普通攻击反击。", MirrorLesson - 3, 0));
                dialog.Add(("返回道场", "查看技能与其他练习。", MirrorLesson - 4, 0));
                return true;
            }
            if (part < 1 || part > 4) return false;
            EndSite();
            if (part == 4) OpenSite("dojo");
            else if (!TryLesson(part))
            {
                Message = "暂时无法开始这段练习，请稍后再试。";
                OpenSite("dojo");
            }
            return true;
        }
    }

    internal sealed partial class WorldDriver
    {
        internal bool TryMirrorLesson(int part)
        {
            if (part < 1 || part > 3 || !Free || Quay != null || Party != null || TravelOpen ||
                game.First.Active) return false;
            // Site menus freeze movement, so Nearby() is intentionally null until the next frame.
            var dojo = Array.Find(TownWalkV02.Sites, s => s.id == "dojo");
            double dx = Nav.X - dojo.x, dy = Nav.Y - dojo.y;
            if (dojo.id == null || dx * dx + dy * dy >= 1600) return false;
            for (int i = 0; i < Ferries.Count; ++i)
            {
                if (Ferries[i].Id != FerryBoard.Mirror) continue;
                if (!Ferries.TryOpen(i, part)) return false;
                BlockTravelInput();
                return true;
            }
            return false;
        }

        void ReturnFromLesson(bool failed)
        {
            BlockTravelInput();
            game.Message = failed ? "练习中断，已回到道场。" : "已结束练习，未结算纪念。";
            if (!failed && game.Walking) game.OpenSite("dojo");
        }
    }
}
