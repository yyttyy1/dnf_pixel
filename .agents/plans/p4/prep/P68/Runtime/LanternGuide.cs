using System;

namespace DnfPixel.LanternWalk
{
    // Called at draw time, even with a muted or absent device. All directions are
    // screen-relative from the owner's feet, independent of facing and the decoy.
    internal static class LanternGuide
    {
        static string Direction(int dx, int dy)
        {
            string x = dx < -4 ? "左" : dx > 4 ? "右" : "";
            string y = dy < -4 ? "上" : dy > 4 ? "下" : "";
            return x.Length + y.Length == 0 ? "已到位" : x+y;
        }

        internal static string Hint(string text, LanternRoute route, LanternDuel duel)
        {
            if (route.Stage == LanternStage.Leading)
            {
                if (route.Docked && !route.CanLight)
                    return text+"　灯台："+Direction(route.TargetX-route.X,LanternRoute.StandY-route.Y);
                if (!route.Docked && !route.AtCart)
                    return text+"　灯车："+Direction(route.CartX-route.X,LanternRoute.RailY-route.Y);
                return text; // P46 already names the stand, rail direction and remapped key.
            }
            if (!route.InCombat || duel == null) return text;
            if (duel.SafeSide && (duel.Phase != MaskPhase.Open || duel.Sealed))
                return text+"　背侧："+Direction(duel.SafeX-duel.X,duel.SafeY-duel.Y);
            if (duel.Warning)
            {
                if (Math.Abs(duel.X-duel.WarningX) > duel.WarningHalfWidth ||
                    Math.Abs(duel.Y-duel.WarningY) > duel.WarningHalfDepth) return text+"　已离开";
                bool up = duel.WarningY-duel.WarningHalfDepth > LanternRoute.North;
                bool down = duel.WarningY+duel.WarningHalfDepth < LanternRoute.South;
                return text+(up && (!down || duel.Y <= duel.WarningY) ? "　向上避开" : "　向下避开");
            }
            return text+(duel.Puppet ? "　灯罩傀：" : "　真身：")+Direction(duel.EnemyX-duel.X,duel.EnemyY-duel.Y);
        }
    }
}
