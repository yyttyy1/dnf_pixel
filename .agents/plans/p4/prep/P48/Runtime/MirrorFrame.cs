using System;
using System.Collections.Generic;

namespace DnfPixel.MirrorHall
{
    public enum MirrorMode { Full, Mark, Reflect, Break }
    public enum MirrorPhase { Mark, Reflect, Break, Failed, Cleared }
    public enum MirrorCue { Sample, Lock, Warning, Turn, Ray, Reflect, Break, Hit, Miss, Hurt, Clear, Defeat, Retry }
    public enum MirrorStop { None, WrongMark, WrongDirection, LeftCorner, RightCorner, OutOfTime }

    public readonly struct MirrorInput
    {
        public readonly int MoveX, MoveY;
        public readonly bool Interact, Attack;
        public MirrorInput(int moveX=0, int moveY=0, bool interact=false, bool attack=false)
        {
            MoveX = Math.Sign(moveX); MoveY = Math.Sign(moveY);
            Interact = interact; Attack = attack;
        }
    }

    public readonly struct MirrorPawn
    {
        public readonly int X, Y, Facing, Hp, Recovery;
        public bool CanMove => Hp > 0 && Recovery == 0;
        internal MirrorPawn(int x, int y, int facing, int hp, int recovery)
        { X=x; Y=y; Facing=facing; Hp=hp; Recovery=recovery; }
    }

    public readonly struct MirrorEvent
    {
        public readonly int Tick, Seat;
        public readonly MirrorCue Cue;
        internal MirrorEvent(int tick, int seat, MirrorCue cue)
        { Tick=tick; Seat=seat; Cue=cue; }
    }

    // A published frame never changes. A seat number always refers to the same actor.
    public readonly struct MirrorFrame
    {
        public readonly int Attempt, Tick, Round, RoundTick, Seats, ActiveMask, LeavingMask;
        public readonly int Owner, MarkX, MarkY, Direction, Screen, Operator, LitTick, BreakTicks;
        public readonly int BossHp, BossMaxHp, BrokenMask;
        public readonly bool Locked;
        public readonly MirrorMode Mode;
        public readonly MirrorPhase Phase;
        public readonly MirrorStop Stop;
        public readonly MirrorPawn First, Second;
        public readonly IReadOnlyList<MirrorEvent> Events;
        public bool Won => Phase == MirrorPhase.Cleared;
        public bool Ended => Won || Phase == MirrorPhase.Failed;
        public bool Eligible => Won && Mode == MirrorMode.Full;
        public int DialSeat => Seats == 2 ? 1-Owner : Owner;
        public int DialX => Screen < 0 ? MirrorHallMap.Right : MirrorHallMap.Left;
        public int MarkTargetX => 640-DialX;
        public bool Aimed => Math.Abs(MarkX-MarkTargetX) <= MirrorHallMap.RadiusX
            && Math.Abs(MarkY-MirrorHallMap.Lane) <= MirrorHallMap.RadiusY && Direction == -Screen;
        public MirrorPawn Pawn(int seat) => seat == 0 ? First : seat == 1 ? Second :
            throw new ArgumentOutOfRangeException(nameof(seat));

        internal MirrorFrame(MirrorState s, MirrorPawn a, MirrorPawn b, IReadOnlyList<MirrorEvent> events)
        {
            Attempt=s.Attempt; Tick=s.Tick; Round=s.Round; RoundTick=s.RoundTick; Seats=s.ActiveMask==3?2:1;
            ActiveMask=s.ActiveMask; LeavingMask=s.LeavingMask; Owner=s.Owner; MarkX=s.MarkX; MarkY=s.MarkY;
            Direction=s.Direction; Screen=s.Screen; Operator=s.Operator; LitTick=s.LitTick; BreakTicks=s.BreakTicks;
            BossHp=s.BossHp; BossMaxHp=s.BossMaxHp; BrokenMask=s.BrokenMask; Locked=s.Locked;
            Mode=s.Mode; Phase=s.Phase; Stop=s.Stop; First=a; Second=b; Events=events;
        }
    }

    internal sealed class MirrorState
    {
        internal int Attempt, Tick, Round, RoundTick, ActiveMask, LeavingMask;
        internal int Owner, MarkX, MarkY, Direction, Screen, Operator, LitTick, BreakTicks;
        internal int BossHp, BossMaxHp, BrokenMask;
        internal bool Locked;
        internal MirrorMode Mode;
        internal MirrorPhase Phase;
        internal MirrorStop Stop;
    }

    public static class MirrorHallMap
    {
        public const string Site = "mirror_hall";
        public const int Left=144, Right=496, LeftScreen=216, RightScreen=424, Lane=244;
        public const int BossX=320, BossY=184, RadiusX=24, RadiusY=16, SpawnY=280;
        public const int LockTick=60, RayTick=300, OpenTicks=180, Hz=120;
    }
}
