using System;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal enum TrailStop { None, Sign, Lamp, Stone }

    // Foot coordinates in the 640 x 360 field. The northern bend ends at the lamp;
    // the sentry beyond the white stone is scenery, never a combat entity.
    internal sealed class WhiteStoneTrail
    {
        internal const int SignX = 154, SignY = 299, LampX = 309, LampY = 186,
            StoneX = 456, StoneY = 259;
        internal bool Active { get; private set; }
        internal bool Inspected { get; private set; }
        internal double X { get; private set; }
        internal double Y { get; private set; }
        internal double PatrolMs { get; private set; }

        internal void Begin()
        {
            X = 192; Y = 254; PatrolMs = 0;
            Inspected = false;
            Active = true;
        }

        internal void End() { Active = Inspected = false; }
        internal void Inspect() => Inspected = true;
        internal void Advance(float ms) => PatrolMs = (PatrolMs + Math.Min(ms, 50)) % 3840;

        internal TrailStop Near => !Active ? TrailStop.None :
            Y < 213 && Within(LampX, LampY, 48) ? TrailStop.Lamp :
            Within(SignX, SignY, 37) ? TrailStop.Sign :
            Within(StoneX, StoneY, 40) ? TrailStop.Stone : TrailStop.None;

        bool Within(int x, int y, int r) => (X-x)*(X-x) + (Y-y)*(Y-y) < r*r;

        static bool Open(double x, double y)
        {
            if (y >= 222 && y <= 301)
                return x >= 50 && x <= 438 && (x < SignX-11 || x > SignX+11 || y < SignY-6);
            if (y < 185 || y >= 222) return false;
            // The head of the path narrows at the break in the hedgerow.
            double width = 17 + (y - 185) * .55;
            return Math.Abs(x - 279) <= width;
        }

        internal bool Move(double dx, double dy)
        {
            if (!Active) return false;
            double startX = X, startY = Y;
            int count = Math.Max(1, (int)Math.Ceiling(Math.Max(Math.Abs(dx), Math.Abs(dy))));
            double sx = dx / count, sy = dy / count;
            for (int i = 0; i < count; ++i)
            {
                if (Open(X + sx, Y)) X += sx;
                if (Open(X, Y + sy)) Y += sy;
            }
            return X != startX || Y != startY;
        }

        internal string Prompt(InputRouter keys)
        {
            string action = Near switch {
                TrailStop.Sign => "返回南门",
                TrailStop.Lamp => Inspected ? "再看裂口" : "调查残灯",
                TrailStop.Stone => "接战",
                _ => null
            };
            if (action == null) return null;
            string key = keys.Profile.GetKey(Interact) == InputKey.None ? "点击" : keys.KeyLabel(Interact);
            return key + "   " + action;
        }
    }

    internal sealed partial class Campaign
    {
        internal readonly WhiteStoneTrail Trail = new WhiteStoneTrail();
        int trailOffer = -1;
        internal bool GateLead => trailOffer >= 0 && Walking;

        // Capture the real option index while offers are built, never match translated titles.
        bool EnterTrail(int index)
        {
            if (ActiveSite != "gate" || index != trailOffer) return false;
            EndSite();
            Trail.Begin();
            Sound("UiConfirm");
            return true;
        }

        internal void UseTrailStop()
        {
            if (!Trail.Active || InRoom || Pending) return;
            switch (Trail.Near)
            {
                case TrailStop.Lamp:
                    Trail.Inspect();
                    Sound("UiConfirm");
                    return;
                case TrailStop.Sign:
                    Trail.End();
                    Message = "已回到南门。准备好后，随时可以再上山。";
                    Sound("UiCancel");
                    Refresh();
                    return;
                case TrailStop.Stone:
                    Trail.End();
                    // Re-project from committed progress. The normal option still performs
                    // both ChapterClaims and ChapterRoomAdapter checks and starts NewRound.
                    Refresh();
                    if (trailOffer >= 0) { Selected = trailOffer; Confirm(); }
                    else Message = "路线有变，请在南门重新查看路牌。";
                    return;
            }
        }
    }

    internal sealed partial class WorldDriver
    {
        // Also used by the prompt button. Recheck proximity on activation, not on draw.
        internal void TouchTrail()
        {
            if (controls.Paused || game.Trail.Near == TrailStop.None) return;
            game.UseTrailStop();
            Freeze();
            Sync();
        }

        void TrailFrame(float ms)
        {
            if (controls.Paused || game.Pending) { Freeze(); return; }
            keys.Poll();
            try
            {
                if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                if (keys.IsPressed(Pause)) { controls.SetPaused(true); Freeze(); return; }
                if (keys.IsPressed(Interact) && game.Trail.Near != TrailStop.None) { TouchTrail(); return; }
                game.Trail.Advance(ms);
                int x = keys.Axis(MoveLeft, MoveRight), y = keys.Axis(MoveUp, MoveDown);
                Motion.Advance(ms, x, y, Running, game.Trail.Move);
            }
            finally { keys.ClearUnconsumed(); }
        }
    }
}
