using System;
using DnfPixel.Combat;

namespace DnfPixel.LanternWalk
{
    public enum MaskPhase { Approach, Grab, Flee, Pounce, Stun, Arrive, Lure, Raise, Swing, Open, Finish, Fallen }

    // One visit owns one duel. The route is the only writer of stand and reward state.
    public sealed partial class LanternDuel
    {
        public const int GrabTicks = 96, EscapeTicks = 192, RaiseTicks = 108, SwingTicks = 28, OpenTicks = 186;
        const int PounceTicks = 72, StunTicks = 108;
        public LanternAid Aid { get; }
        public int Tick { get; private set; }
        public int PhaseTick { get; private set; }
        public MaskPhase Phase { get; private set; }
        public LanternEnding Ending { get; private set; }
        public bool Puppet { get; private set; }
        public bool Sealed { get; private set; }
        public bool Carrying => Phase == MaskPhase.Flee;
        public int EnemyX { get; private set; }
        public int EnemyY { get; private set; }
        public int EnemyFacing { get; private set; }
        public int EnemyHp { get; private set; }
        public int MaxEnemyHp => Puppet ? 60 : 36;
        public int StandX => Aid == LanternAid.SideLight ? LanternRoute.KiteX : LanternRoute.CopperX;
        public bool Done => Phase == MaskPhase.Finish || Phase == MaskPhase.Fallen;
        public bool HasDecoy => (Phase == MaskPhase.Approach || Phase == MaskPhase.Flee) && Math.Abs(EnemyY - DecoyY) >= 36;
        public int DecoyX => EnemyX;
        public int DecoyY => 2 * LanternRoute.StandY - EnemyY;
        public bool Warning => Phase == MaskPhase.Raise || Phase == MaskPhase.Pounce && locked;
        public int WarningHalfWidth => Puppet ? 64 : 48;
        public int WarningHalfDepth => Puppet ? 32 : 23;
        public int WarningX => EnemyX + EnemyFacing * WarningHalfWidth;
        public int WarningY => EnemyY;
        public bool SafeSide => Puppet && (Warning || Phase == MaskPhase.Swing || Phase == MaskPhase.Open);
        public int SafeX => EnemyX - EnemyFacing * 38;
        public int SafeY => EnemyY;

        readonly int towardStand, lane;
        LanternBeat events;
        LanternEnding outcome = LanternEnding.Guarded;
        bool locked;

        public LanternDuel(LanternAid aid, bool summoner, int x, int y, CombatConfig config)
        {
            if (aid != LanternAid.SideLight && aid != LanternAid.WindVane)
                throw new ArgumentOutOfRangeException(nameof(aid));
            Aid = aid;
            towardStand = aid == LanternAid.SideLight ? 1 : -1;
            lane = (x + y) % 2 == 0 ? -towardStand : towardStand;
            X = Math.Clamp(x, LanternRoute.West, LanternRoute.East);
            Y = Math.Clamp(y, LanternRoute.North, LanternRoute.South);
            Facing = -towardStand;
            Summoner = summoner;
            PrepareActions(config);
            EnemyFacing = towardStand;
            EnemyX = StandX - towardStand * 156;
            EnemyY = LanternRoute.StandY + lane * 44;
            EnemyHp = MaxEnemyHp;
            Enter(MaskPhase.Approach);
        }

        public LanternBeat Step(CombatCommand command)
        {
            if (Done) return LanternBeat.None;
            Tick++;
            PhaseTick++;
            events = LanternBeat.None;
            MoveEnemy();
            ReadOwner(command);
            // A strike on the bag-closing tick sees the stolen flame. Resolve the two
            // flags together; at the far end of the chase a hit also beats handoff.
            if (EnemyHp == 0) Defeated();
            else ResolvePhase();
            if (Hp == 0)
            {
                Enter(MaskPhase.Fallen);
                events = LanternBeat.Fallen;
            }
            if (Done) CloseActions();
            return events;
        }

        void Enter(MaskPhase phase)
        {
            Phase = phase;
            PhaseTick = 0;
            locked = false;
        }

        static int Toward(int from, int to, int speed) => from + Math.Clamp(to - from, -speed, speed);

        void MoveEnemy()
        {
            switch (Phase)
            {
                case MaskPhase.Approach:
                    EnemyX = Toward(EnemyX, StandX - towardStand * 16, 1);
                    if (PhaseTick > 102) EnemyY = Toward(EnemyY, LanternRoute.StandY, 2);
                    break;
                case MaskPhase.Grab:
                    if (PhaseTick == GrabTicks) events |= LanternBeat.Theft;
                    break;
                case MaskPhase.Flee:
                    EnemyX = Toward(EnemyX, 320, 1);
                    EnemyY = Toward(EnemyY, LanternRoute.StandY + lane * 44, 2);
                    break;
                case MaskPhase.Pounce:
                case MaskPhase.Lure:
                    if (locked) break;
                    if (X != EnemyX) EnemyFacing = Math.Sign(X - EnemyX);
                    bool near = Math.Abs(X - EnemyX) <= (Puppet ? 92 : 74);
                    if (!near) EnemyX = Toward(EnemyX, X, 2);
                    EnemyY = Toward(EnemyY, Y, 1);
                    if (near && Math.Abs(Y - EnemyY) <= 16)
                    {
                        if (Puppet) Enter(MaskPhase.Raise);
                        else { locked = true; PhaseTick = 0; }
                    }
                    break;
            }
        }

        void ResolvePhase()
        {
            switch (Phase)
            {
                case MaskPhase.Approach when EnemyX == StandX - towardStand * 16:
                    Enter(MaskPhase.Grab);
                    break;
                case MaskPhase.Grab when PhaseTick == GrabTicks:
                    EnemyFacing = -towardStand;
                    Enter(MaskPhase.Flee);
                    break;
                case MaskPhase.Flee when PhaseTick == EscapeTicks:
                    events |= LanternBeat.Sealed;
                    Sealed = true;
                    Enter(MaskPhase.Pounce);
                    break;
                case MaskPhase.Pounce when locked && PhaseTick == PounceTicks:
                    Sweep(18);
                    Enter(MaskPhase.Stun);
                    break;
                case MaskPhase.Stun when PhaseTick == StunTicks:
                    Enter(MaskPhase.Pounce);
                    break;
                case MaskPhase.Arrive when PhaseTick == 72:
                    Enter(MaskPhase.Lure);
                    break;
                case MaskPhase.Raise when PhaseTick == RaiseTicks:
                    Sweep(28);
                    Enter(MaskPhase.Swing);
                    break;
                case MaskPhase.Swing when PhaseTick == SwingTicks:
                    Enter(MaskPhase.Open);
                    break;
                case MaskPhase.Open when PhaseTick == OpenTicks:
                    Enter(MaskPhase.Lure);
                    break;
            }
        }

        bool Strike(int reach, int depth, int power, bool partner = false)
        {
            int forward = (EnemyX - X) * Facing;
            if (forward < -8 || forward > reach || Math.Abs(EnemyY - Y) > depth) return false;
            if (Puppet)
            {
                if (Phase != MaskPhase.Open) return false;
                if (Sealed)
                {
                    if ((X - EnemyX) * EnemyFacing > -8) return false;
                    events |= LanternBeat.Uncovered;
                    outcome = LanternEnding.Uncovered;
                    Sealed = false;
                }
            }
            else if (Phase == MaskPhase.Approach || Phase == MaskPhase.Grab || Carrying)
            {
                if (Carrying || (events & LanternBeat.Theft) != 0)
                {
                    events |= LanternBeat.Reclaim;
                    outcome = LanternEnding.Reclaimed;
                }
                Enter(MaskPhase.Stun);
            }
            EnemyHp = Math.Max(0, EnemyHp - power);
            if (partner) PartnerHits++;
            LastHitTick = Tick;
            return true;
        }

        void Defeated()
        {
            if (Puppet)
            {
                Ending = outcome;
                events |= LanternBeat.Cleared;
                Enter(MaskPhase.Finish);
                return;
            }
            Puppet = true;
            EnemyHp = MaxEnemyHp;
            EnemyX = 320;
            EnemyY = LanternRoute.StandY;
            EnemyFacing = X < EnemyX ? -1 : 1;
            Enter(MaskPhase.Arrive);
        }
    }
}
