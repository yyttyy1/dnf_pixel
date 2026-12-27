using System;

namespace DnfPixel.LanternWalk
{
    // A presentation cursor, owned by the local UI. Read only after Step + Resolve.
    internal sealed class LanternCues
    {
        internal const string Stop = "StopLantern";
        LanternRoute current;
        LanternState copper, kite;
        int attempt, cart, wheelAt, lastTick;

        internal bool Leave(LanternRoute route)
        {
            if (current != route) return false;
            current = null;
            return true;
        }

        internal (string id,int ms) Observe(LanternRoute route, LanternDuel duel, LanternBeat beat)
        {
            if (route.Left) return Leave(route) ? (Stop,0) : default;
            if (route != current || attempt != route.Attempt)
            {
                bool retry = current != null;
                current = route;
                attempt = route.Attempt;
                cart = 320;
                wheelAt = lastTick = -1;
                copper = kite = LanternState.Unlit;
                if (retry) return (Stop,0);
            }

            if (duel == null || duel.Tick == 0)
            {
                bool moved = cart != route.CartX;
                bool litCopper = copper == LanternState.Unlit && route.Copper == LanternState.Burning;
                bool litKite = kite == LanternState.Unlit && route.Kite == LanternState.Burning;
                cart = route.CartX;
                copper = route.Copper;
                kite = route.Kite;
                if (litCopper || litKite)
                {
                    wheelAt = -1;
                    return (litCopper ? "LanternCopper" : "LanternKite",0);
                }
                if (!moved) return default;
                if (route.Docked) return ("LanternDock",0);
                // Count distance, not callbacks. Leave the final stretch clear for the brake.
                if (Math.Abs(cart-wheelAt) >= 36 && Math.Abs(cart-route.TargetX) >= 22)
                {
                    wheelAt = cart;
                    return ("LanternWheel",0);
                }
                return default;
            }

            if (duel.Tick != route.Tick || duel.Tick <= lastTick) return default;
            lastTick = duel.Tick;
            if ((beat & LanternBeat.Fallen) != 0) return (Stop,0);
            // A hit can close the bag AND take the flame in one tick. Play only its result.
            if ((beat & LanternBeat.Reclaim) != 0) return ("LanternReclaim",0);
            if ((beat & LanternBeat.Uncovered) != 0) return ("LanternFree",0);
            if ((beat & LanternBeat.Sealed) != 0) return ("LanternSeal",0);
            if ((beat & LanternBeat.Theft) != 0) return ("LanternTheft",0);
            if (!route.InCombat || duel.PhaseTick != 0) return default;
            return duel.Phase switch {
                MaskPhase.Grab => ("LanternGrab", LanternDuel.GrabTicks * 1000 / 120),
                MaskPhase.Pounce when duel.Warning => ("LanternPounce",600),
                MaskPhase.Raise => ("LanternRaise", LanternDuel.RaiseTicks * 1000 / 120),
                MaskPhase.Open => ("LanternOpen",0),
                _ => default
            };
        }
    }
}
