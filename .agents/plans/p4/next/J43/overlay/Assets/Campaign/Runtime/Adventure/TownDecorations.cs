using UnityEngine;

namespace DnfPixel.Adventure
{
    // The order is the row-major order of the 4 x 4 atlas. The last cell is empty.
    internal enum TownDecor
    {
        Hidden = -1,
        Standard, Bridge, Clock, Wind, Pump, East, West, Morning, Evening,
        Keep, Shift, Full, Stone, Copper, Joined
    }

    internal readonly struct TownDecorations
    {
        internal readonly TownDecor Route, Awning, Sail, Ruler, Table, Ring;

        internal TownDecorations(Campaign game, bool southRingOpen)
        {
            var profile = game.P;
            var rumors = game.Rumors;
            var paid = profile.claimedRewards;
            var flags = profile.world.worldFlags;
            TownDecor Choice(string a, string b, TownDecor first, TownDecor second)
            {
                bool left = flags.Contains(a), right = flags.Contains(b);
                return left == right ? TownDecor.Hidden : left ? first : second;
            }

            Route = !paid.Contains("c1_q05_chapter_close") ? TownDecor.Hidden : profile.world.landmarkChoice switch {
                "unselected" => TownDecor.Standard, "bridge" => TownDecor.Bridge,
                "clock" => TownDecor.Clock, _ => TownDecor.Hidden
            };
            Awning = rumors.FirstCopper && paid.Contains("c2_q05_close")
                ? Choice("choice:C2-A", "choice:C2-B", TownDecor.Wind, TownDecor.Pump) : TownDecor.Hidden;
            bool river = rumors.RiverOpen && paid.Contains("c3_q05_close");
            Sail = river ? Choice("choice:C3-A", "choice:C3-B", TownDecor.East, TownDecor.West) : TownDecor.Hidden;
            Ruler = rumors.MountainGate && paid.Contains("c4_q05_close")
                ? Choice("choice:C4-A", "choice:C4-B", TownDecor.Morning, TownDecor.Evening) : TownDecor.Hidden;
            Table = !game.Ended ? TownDecor.Hidden : rumors.EndingTitle switch {
                "留门" => TownDecor.Keep, "灯下交班" => TownDecor.Shift,
                "满座" => TownDecor.Full, _ => TownDecor.Hidden
            };
            Ring = southRingOpen ? TownDecor.Joined : river ? TownDecor.Copper : TownDecor.Stone;
        }
    }

    internal sealed partial class WorldDriver
    {
        // The same J42 gate drives both the static floor and the active signs. No separate level check.
        internal TownDecorations Decorations => new TownDecorations(game, SouthRingOpen);
    }

    internal sealed partial class TownCanvas
    {
        Texture2D chapterDecor;
        bool decorUnavailable;
        void DrawChapterDecorations(WorldDriver world, int left, int top, float scale)
        {
            if (decorUnavailable) return;
            if (!chapterDecor)
            {
                try { chapterDecor = Load("chapter_decor", 384, 384); }
                catch (System.InvalidOperationException e)
                {
                    decorUnavailable = true;
                    Debug.LogWarning(e.Message);
                    return;
                }
            }
            var state = world.Decorations;
            void Layer(TownDecor frame, int x, int y)
            {
                if (frame == TownDecor.Hidden) return;
                var target = new Rect(left + x*scale, top + y*scale, 96*scale, 96*scale);
                if (target.x >= 1280 || target.y >= 720 || target.xMax <= 0 || target.yMax <= 0) return;
                int id = (int)frame;
                var uv = new Rect((id%4)*.25f, (3-id/4)*.25f, .25f, .25f);
                GUI.DrawTextureWithTexCoords(target, chapterDecor, uv, true);
            }
            Layer(state.Route, 560, 680);
            Layer(state.Awning, 816, 74);
            Layer(state.Sail, 76, 458);
            Layer(state.Ruler, 808, 498);
            Layer(state.Table, 444, 516);
            Layer(state.Ring, 798, 554);
        }
    }
}
