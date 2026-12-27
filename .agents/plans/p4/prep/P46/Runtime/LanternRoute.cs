using System;

namespace DnfPixel.LanternWalk
{
    public enum LanternStage { Leading, Defending, Defeated, Raising, Returned, Aborted }

    // Owner input and encounter ticks only. No profile, wall clock or companion movement.
    public sealed class LanternRoute
    {
        public const string Map = "lantern_walk";
        public const int CopperX = 144, KiteX = 496, StandY = 204, RailY = 224;
        public const int West = 48, East = 592, North = 152, South = 284;
        public const int GuideRadius = 40, TouchRadius = 32;
        public LanternOrder Order { get; }
        public LanternStage Stage { get; private set; }
        public int Attempt { get; private set; }
        public int Tick { get; private set; }
        public int X { get; private set; }
        public int Y { get; private set; }
        public int CartX { get; private set; }
        public int Facing { get; private set; }
        public bool Sealed { get; private set; }
        public LanternEnding Ending { get; private set; }
        public LanternAid Aid { get; private set; }
        public LanternState Copper { get; private set; }
        public LanternState Kite { get; private set; }
        public bool InCombat => Stage == LanternStage.Defending;
        public bool Left => Stage == LanternStage.Aborted || Stage == LanternStage.Returned;
        public bool FirstCopper => Order == LanternOrder.CopperFirst;
        public int TargetX => (Aid == LanternAid.None) == FirstCopper ? CopperX : KiteX;
        public bool Docked => CartX == TargetX;
        public bool AtCart => Near(CartX, RailY, GuideRadius);
        public bool CanLight => Stage == LanternStage.Leading && Docked && Near(TargetX, StandY, TouchRadius);
        public LanternState Flame => FirstCopper ? Kite : Copper;
        bool heldLast;

        public LanternRoute(LanternOrder order)
        {
            if (order != LanternOrder.CopperFirst && order != LanternOrder.KiteFirst)
                throw new ArgumentOutOfRangeException(nameof(order));
            Order = order;
            Start();
        }

        void Start()
        {
            Attempt++;
            Tick = 0;
            Stage = LanternStage.Leading;
            Copper = Kite = LanternState.Unlit;
            Sealed = false;
            Ending = LanternEnding.None;
            Aid = LanternAid.None;
            X = CartX = 320;
            Y = RailY;
            Facing = FirstCopper ? -1 : 1;
            heldLast = true; // The ferry / retry key cannot light a stand.
        }

        bool Near(int x, int y, int radius) => (X-x)*(X-x) + (Y-y)*(Y-y) < radius*radius;

        // Called at 120 Hz, using the owner's current axes and remapped interaction edge.
        // The cart stays put when the owner moves away, stops, or goes against the route.
        public void Step(int dx, int dy, bool pressed, bool held)
        {
            bool edge = pressed && !heldLast;
            heldLast = held;
            if (Stage != LanternStage.Leading) return;
            bool guiding = AtCart;
            int old = X;
            X = Math.Max(West, Math.Min(East, X + Math.Sign(dx)));
            Y = Math.Max(North, Math.Min(South, Y + Math.Sign(dy)));
            if (dx != 0) Facing = Math.Sign(dx);
            int travel = Math.Sign(TargetX - CartX);
            if (guiding && AtCart && X - old == travel && (X - CartX) * travel > 0)
                CartX += travel;
            if (!edge || !CanLight) return;
            if (TargetX == CopperX) Copper = LanternState.Burning;
            else Kite = LanternState.Burning;
            if (Aid == LanternAid.None) Aid = FirstCopper ? LanternAid.SideLight : LanternAid.WindVane;
            else Stage = LanternStage.Defending;
        }

        // Resolve each combat tick exactly once. Do not carry an old duel into a new attempt.
        public bool Resolve(int attempt, int tick, LanternBeat beat)
        {
            const LanternBeat allowed = LanternBeat.Theft | LanternBeat.Reclaim | LanternBeat.Sealed |
                                        LanternBeat.Uncovered | LanternBeat.Cleared | LanternBeat.Fallen;
            if (!InCombat || attempt != Attempt || tick != Tick + 1 || (beat & ~allowed) != 0) return false;
            Tick = tick;
            if ((beat & LanternBeat.Fallen) != 0)
            {
                Stage = LanternStage.Defeated;
                return true;
            }

            var flame = Flame;
            if (flame == LanternState.Burning && (beat & LanternBeat.Theft) != 0)
                flame = LanternState.Stolen;
            if (flame == LanternState.Stolen && !Sealed && (beat & LanternBeat.Reclaim) != 0)
                flame = LanternState.Recovered;
            if (flame == LanternState.Stolen && (beat & LanternBeat.Sealed) != 0) Sealed = true;
            if (flame == LanternState.Stolen && Sealed && (beat & LanternBeat.Uncovered) != 0)
                flame = LanternState.Recovered;
            if (FirstCopper) Kite = flame;
            else Copper = flame;

            if ((beat & LanternBeat.Cleared) != 0 && flame != LanternState.Stolen)
            {
                Ending = flame == LanternState.Burning ? LanternEnding.Guarded :
                    Sealed ? LanternEnding.Uncovered : LanternEnding.Reclaimed;
                Stage = LanternStage.Raising;
            }
            return true;
        }

        public bool Retry()
        {
            if (Stage != LanternStage.Defeated) return false;
            Start();
            return true;
        }

        // Victory is only consumed if the external per-character transaction succeeds.
        public bool Raise(bool pressed, bool held, Func<LanternEnding,bool> commit)
        {
            bool edge = pressed && !heldLast;
            heldLast = held;
            if (!edge || Stage != LanternStage.Raising || commit == null || !commit(Ending)) return false;
            Stage = LanternStage.Returned;
            return true;
        }

        public void Abort()
        {
            if (Left) return;
            Ending = LanternEnding.None;
            Stage = LanternStage.Aborted;
        }
    }
}
