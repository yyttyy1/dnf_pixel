using System;
using System.Collections.Generic;
using static DnfPixel.MirrorHall.MirrorHallMap;

namespace DnfPixel.MirrorHall
{
    // Deterministic 120 Hz host rule. It observes only feet, facing and intentional actions.
    public sealed class MirrorRun
    {
        sealed class Actor
        {
            // One second = 120 ticks. Keep ordinary 290/170 px/s walking speeds without drift.
            int x, y;
            public int Facing, Hp, Recovery;
            public bool Held;
            public int X => (x+60)/120;
            public int Y => (y+60)/120;
            public MirrorPawn View => new MirrorPawn(X,Y,Facing,Hp,Recovery);
            public void Place(int footX, int footY, int facing)
            {
                x=footX*120; y=footY*120; Facing=facing; Recovery=0;
            }
            public bool Move(MirrorInput input)
            {
                bool edge=input.Interact && !Held;
                Held=input.Interact;
                if (Recovery>0) Recovery--;
                if (Recovery>0 || Hp<=0) return false;
                if (input.MoveX!=0) Facing=input.MoveX;
                bool diagonal=input.MoveX!=0 && input.MoveY!=0;
                x=Math.Max(56*120,Math.Min(584*120,x+input.MoveX*(diagonal?205:290)));
                y=Math.Max(184*120,Math.Min(312*120,y+input.MoveY*(diagonal?120:170)));
                return edge;
            }
        }

        readonly Actor[] actors={new Actor(),new Actor()};
        readonly List<MirrorEvent> cues=new List<MirrorEvent>(6);
        MirrorState s;
        int damageThisWindow;
        public MirrorFrame Frame { get; private set; }
        public MirrorRun(int seats=1, MirrorMode mode=MirrorMode.Full)
        {
            if (seats!=1 && seats!=2) throw new ArgumentOutOfRangeException(nameof(seats));
            if (!Enum.IsDefined(typeof(MirrorMode),mode)) throw new ArgumentOutOfRangeException(nameof(mode));
            Reset(seats==1?1:3,mode,1);
        }

        public MirrorFrame Retry()
        {
            Reset(s.ActiveMask & ~s.LeavingMask,s.Mode,checked(s.Attempt+1));
            return Frame;
        }

        public bool Leave(int seat)
        {
            if ((uint)seat>1 || Frame.Ended || s.ActiveMask!=3 || s.LeavingMask!=0) return false;
            s.LeavingMask=1<<seat;
            cues.Clear(); Publish();
            return true;
        }

        void Reset(int mask, MirrorMode mode, int attempt)
        {
            cues.Clear();
            int hp=mode==MirrorMode.Break ? 2 : 4;
            s=new MirrorState { Attempt=attempt, ActiveMask=mask, Mode=mode, BossHp=hp, BossMaxHp=hp };
            for (int i=0;i<2;i++) { actors[i].Hp=3; actors[i].Held=false; }
            if (attempt>1) Cue(MirrorCue.Retry);
            BeginRound(); Publish();
        }

        void BeginRound()
        {
            s.ActiveMask &= ~s.LeavingMask; s.LeavingMask=0;
            s.Round++; s.RoundTick=0; s.Screen=s.Round%2==1 ? -1 : 1;
            s.Owner=s.ActiveMask==3 ? (s.Round-1)%2 : s.ActiveMask-1;
            s.Stop=MirrorStop.None; s.Locked=false; s.Operator=s.LitTick=-1;
            s.BreakTicks=damageThisWindow=0; s.Phase=MirrorPhase.Mark;
            for (int i=0;i<2;i++)
            {
                int side=i==s.Owner ? s.Screen : -s.Screen;
                actors[i].Place(side<0?Left:Right,s.Mode==MirrorMode.Reflect ? Lane : SpawnY,-side);
            }
            Sample(); Cue(MirrorCue.Sample,s.Owner);
            if (s.Mode==MirrorMode.Reflect)
            {
                s.RoundTick=LockTick; Lock();
            }
            if (s.Mode==MirrorMode.Break)
            {
                for (int i=0;i<2;i++) actors[i].Place(i==0?256:384,208,i==0?1:-1);
                s.RoundTick=RayTick; Open();
            }
        }

        void Sample()
        {
            Actor owner=actors[s.Owner];
            s.MarkX=owner.X; s.MarkY=owner.Y; s.Direction=owner.Facing;
        }

        void Lock() { s.Locked=true; Cue(MirrorCue.Lock,s.Owner); }
        void Cue(MirrorCue cue,int seat=-1) => cues.Add(new MirrorEvent(s.Tick,seat,cue));
        bool Present(int i) => (s.ActiveMask & ~s.LeavingMask & (1<<i))!=0;
        void Publish()
        {
            IReadOnlyList<MirrorEvent> events=cues.Count==0 ? Array.Empty<MirrorEvent>() : Array.AsReadOnly(cues.ToArray());
            Frame=new MirrorFrame(s,Present(0)?actors[0].View:default,Present(1)?actors[1].View:default,events);
        }

        public MirrorFrame Step(MirrorInput first, MirrorInput second=default)
        {
            if (Frame.Ended) return Frame;
            cues.Clear(); s.Tick=checked(s.Tick+1);
            if (s.RoundTick==RayTick+OpenTicks || (s.Stop!=MirrorStop.None && s.RoundTick==RayTick+90))
                BeginRound();
            s.RoundTick++;
            bool turn0=Present(0) && actors[0].Move(first);
            bool turn1=Present(1) && actors[1].Move(second);
            if (s.RoundTick<=LockTick)
            {
                Sample();
                if (s.RoundTick==LockTick) Lock();
            }
            else if (s.RoundTick<=RayTick)
            {
                if (s.RoundTick==LockTick+1) { s.Phase=MirrorPhase.Reflect; Cue(MirrorCue.Warning,s.Owner); }
                int dial=s.ActiveMask==3?1-s.Owner:s.Owner;
                if (s.RoundTick==RayTick) Fire();
                else if (s.Mode!=MirrorMode.Mark && s.Operator<0 && (dial==0?turn0:turn1) && AtDial(actors[dial]))
                {
                    s.Operator=dial; s.LitTick=s.Tick; Cue(MirrorCue.Turn,dial);
                }
            }
            else if (s.Phase==MirrorPhase.Break)
            {
                if (first.Attack) Strike(0);
                if (second.Attack) Strike(1);
                s.BreakTicks--;
                if (s.BossHp==0) Clear();
                else if (s.BreakTicks==0 && damageThisWindow==0)
                {
                    s.Stop=MirrorStop.OutOfTime; Cue(MirrorCue.Miss);
                    if (s.Mode==MirrorMode.Break) Fail();
                }
            }
            Publish(); return Frame;
        }

        bool AtDial(Actor a) => Math.Abs(a.X-(s.Screen<0?Right:Left))<=RadiusX && Math.Abs(a.Y-Lane)<=RadiusY;

        void Fire()
        {
            Cue(MirrorCue.Ray,s.Owner);
            bool direction=s.Direction==-s.Screen;
            bool aligned=Math.Abs(s.MarkX-(s.Screen<0?Left:Right))<=RadiusX && Math.Abs(s.MarkY-Lane)<=RadiusY;
            bool through=direction && aligned;
            bool reflected=through && s.Operator>=0;
            if (reflected) Cue(MirrorCue.Reflect,s.Operator);
            int corner=s.Screen<0?Right:Left;
            for (int i=0;i<2;i++)
            {
                if (!Present(i)) continue;
                Actor a=actors[i];
                bool onRay=(a.X-s.MarkX)*s.Direction>=-8 && Math.Abs(a.Y-s.MarkY)<=10 &&
                    (!through || (a.X-corner)*s.Direction<=8);
                // Distance to the diagonal return, expressed in unnormalised pixel units.
                int u=(corner-a.X)*s.Direction;
                bool onReturn=reflected && u>=0 && u<=176 &&
                    Math.Abs(176*(a.Y-s.MarkY)+u*(s.MarkY-BossY))<=176*10;
                if (!onRay && !onReturn) continue;
                a.Hp--; a.Recovery=24; Cue(MirrorCue.Hurt,i);
            }
            for (int i=0;i<2;i++) if (Present(i) && actors[i].Hp==0) { Fail(); return; }
            if (!aligned) s.Stop=MirrorStop.WrongMark;
            else if (!direction) s.Stop=MirrorStop.WrongDirection;
            else if (s.Mode==MirrorMode.Mark)
            {
                if (actors[s.Owner].Recovery==0) Clear();
                else Fail();
                return;
            }
            else if (!reflected) s.Stop=corner==Left?MirrorStop.LeftCorner:MirrorStop.RightCorner;
            else
            {
                Open();
                if (s.Mode==MirrorMode.Reflect) Clear();
                return;
            }
            Cue(MirrorCue.Miss);
            if (s.Mode!=MirrorMode.Full) Fail();
        }

        void Open()
        {
            s.BrokenMask |= s.Screen<0?1:2;
            s.Phase=MirrorPhase.Break; s.BreakTicks=OpenTicks; Cue(MirrorCue.Break,s.Operator);
        }

        void Strike(int seat)
        {
            Actor a=actors[seat];
            if (!Present(seat) || a.Recovery>0 || damageThisWindow>=2 || s.BossHp==0) return;
            // Each illuminated side protects the final seal until both have been broken.
            if (s.Mode==MirrorMode.Full && s.BossHp==1 && s.BrokenMask!=3) return;
            a.Recovery=36;
            int reach=(BossX-a.X)*a.Facing;
            if (reach < -8 || reach>86 || Math.Abs(a.Y-BossY)>32) return;
            s.BossHp--; damageThisWindow++; Cue(MirrorCue.Hit,seat);
        }

        void Clear() { s.Phase=MirrorPhase.Cleared; Cue(MirrorCue.Clear); }
        void Fail() { s.Phase=MirrorPhase.Failed; Cue(MirrorCue.Defeat); }
    }
}
