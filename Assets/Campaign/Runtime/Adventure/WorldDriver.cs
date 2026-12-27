using System;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    // Single owner of the router: all scenes, even the first and last frame of a dialog.
    internal sealed partial class WorldDriver
    {
        readonly Campaign game;
        readonly CampaignControls controls;
        readonly InputRouter keys;
        readonly TownInput input;
        internal readonly TownWalkV02 Nav;
        internal readonly TownMotion Motion = new TownMotion();
        internal TownVisualState Visual { get; private set; }
        internal bool Running;
        internal int Look;
        internal string Near => Nav.Nearby(Visual.ClueHidden);
        int shortcut;
        bool room;
        internal int Panel => shortcut != 0 ? shortcut : game.SiteTab;

        internal WorldDriver(Campaign game, CampaignControls controls, InputRouter keys, byte[] broken, byte[] repaired)
        {
            this.game = game; this.controls = controls; this.keys = keys;
            input = new TownInput(game, controls, keys);
            Nav = new TownWalkV02(broken, repaired);
            Sync();
        }

        internal void Sync()
        {
            bool away = game.InRoom || game.Trail.Active;
            if (room && !away) { Nav.Reset(); Motion.Reset(1); }
            if (!room && away) Motion.Reset(1);
            room = away;
            if (room) shortcut = 0;
            else Visual = game.TownVisualState;
            Nav.Move(0, 0, Visual.BridgeOpen, !input.CanWalk || shortcut != 0);
        }

        internal void Shortcut(int id)
        {
            if (game.Trail.Active || Panel != 0 || game.InRoom || game.Pending || controls.Paused) return;
            shortcut = id;
            Freeze();
        }

        internal void Close()
        {
            if (shortcut != 0) shortcut = 0;
            else game.CloseSite();
            controls.Flush();
            Sync();
        }

        internal void Freeze()
        {
            Motion.Reset();
            Nav.Move(0, 0, Visual.BridgeOpen, true);
            controls.Flush();
        }

        bool Step(double dx, double dy) => Nav.Move(dx,dy,Visual.BridgeOpen,false);

        internal void Frame(float ms, bool blocked)
        {
            if (blocked) { Freeze(); return; }
            if (shortcut != 0)
            {
                keys.Poll();
                if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                if (keys.IsPressed(Pause)) Close();
                keys.ClearUnconsumed();
                return;
            }
            Sync();
            if (game.Trail.Active) { TrailFrame(ms); return; }
            bool walking = input.Frame(ms, false, Near, out int x, out int y);
            Sync();
            if (walking) Motion.Advance(ms,x,y,Running,Step);
            else if (Motion.Frame.State != "idle") Motion.Reset();
        }
    }
}
