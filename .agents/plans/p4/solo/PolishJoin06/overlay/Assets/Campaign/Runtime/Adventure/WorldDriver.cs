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
        internal TownWalkV02 Nav { get; private set; }
        internal readonly TownMotion Motion = new TownMotion();
        internal readonly SummonTownMotion SummonMotion;
        internal TownVisualState Visual { get; private set; }
        internal bool Running;
        internal int Look;
        internal string Near
        {
            get
            {
                int gate = NearDoor();
                if (gate >= 0) return QuayMap.Ids[gate];
                if (AtQuay) return null;
                var site = Nav.Nearby(Visual.ClueHidden);
                return site != null && game.LandmarkVisible(site) ? site : null;
            }
        }
        internal TownRumors Rumors => game.Rumors;
        int shortcut;
        bool room;
        internal int Panel => shortcut != 0 ? shortcut : game.SiteTab;

        internal WorldDriver(Campaign game, CampaignControls controls, InputRouter keys, byte[] broken, byte[] repaired)
        {
            this.game = game; this.controls = controls; this.keys = keys;
            if (game.P.classId == Progression.CharacterClassCatalog.Summoner) SummonMotion = new SummonTownMotion();
            input = new TownInput(game, controls, keys) { Touch = Touch };
            Nav = new TownWalkV02(broken, repaired);
            Sync();
        }

        internal void Sync()
        {
            bool away = game.InRoom || game.Trail.Active;
            if (room != away) { Motion.Reset(1); SummonMotion?.Reset(); }
            if (room && !away) AfterRoom();
            room = away;
            if (room) { shortcut = 0; game.ReleaseRumorLead(); }
            else Visual = game.TownVisualState;
            Nav.Move(0, 0, Visual.BridgeOpen, !input.CanWalk || shortcut != 0);
        }

        internal void Shortcut(int id)
        {
            if (Party != null || AtQuay || TravelOpen || game.Trail.Active || Panel != 0 || game.InRoom || game.Pending || controls.Paused) return;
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
            SummonMotion?.Reset(SummonMotion.Face);
            Nav.Move(0, 0, Visual.BridgeOpen, true);
            controls.Flush();
        }

        bool Step(double dx, double dy) => AtQuay ? Quay.Move(dx,dy) : Nav.Move(dx,dy,Visual.BridgeOpen,false);

        void MoveWalker(float ms, int x, int y, Func<double,double,bool> move)
        {
            if (SummonMotion != null) SummonMotion.Advance(ms, x, y, Running, move);
            else Motion.Advance(ms, x, y, Running, move);
        }

        internal Action JournalInput;
        internal void Frame(float ms, bool blocked)
        {
            if (blocked || Party != null && !Party.MayWalk) { Freeze(); return; }
            if (shortcut != 0 || Panel == 4)
            {
                keys.Poll();
                if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                if (keys.IsPressed(Pause)) Close();
                else if (Panel == 4) JournalInput?.Invoke();
                keys.ClearUnconsumed();
                return;
            }
            Sync();
            if (TravelFrame(ms)) return;
            if (game.Trail.Active) { TrailFrame(ms); return; }
            bool walking = input.Frame(ms, false, Near, out int x, out int y);
            Sync();
            if (walking)
            {
                // Only a walking step can cross the seal. Closing a menu or restoring a
                // character already inside it must never reopen the destination list.
                bool approaching = !AtQuay && Party == null && !Nav.OnGate;
                MoveWalker(ms,x,y,Step);
                if (approaching && Nav.OnGate && game.OpenSite("gate")) Freeze();
            }
            else if (SummonMotion != null) SummonMotion.Reset(SummonMotion.Face);
            else if (Motion.Frame.State != "idle") Motion.Reset();
            Party?.Track();
        }
    }
}
