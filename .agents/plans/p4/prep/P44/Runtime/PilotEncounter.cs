using System;

namespace DnfPixel.MistCrossing
{
    public enum PilotResult { Fighting, Victory, Defeat }
    public enum PilotStage { Tilt, Lock, Out, Turn, Back, Open, Change, End }

    [Flags]
    public enum PilotCue
    {
        None = 0, Tilt = 1, Lock = 2, Flash = 4, Light = 8, WaveOut = 16,
        Reveal = 32, WaveBack = 64, Hit = 128, Open = 256, Change = 512,
        Victory = 1024, Defeat = 2048, Spent = 4096
    }

    // All times are combat ticks at 120 Hz, all positions are J26 foot pixels.
    // The HUD reads the very same band and wave coordinates as Contains().
    public sealed class PilotEncounter
    {
        public const int LockAt = 72, OutAt = 144, Flight = 84, TurnAt = OutAt + Flight,
            BackAt = TurnAt + 120, LandAt = BackAt + Flight, Opening = 252, Shift = 96;
        public const int Left = 68, Right = 1126, North = 424, South = 582;
        public const int BossX = 576, BossY = 503, BossHp = 540;
        public const int LaneHalf = 30, GapHalf = 21, CrestHalf = 21;
        public const string Name = "逆桨艄公";
        public const string Guide = "看桨尖压向哪舷。实线锁桨后上下走，半血后走进双箭头缺口避开返浪。趁艄公喘息绕背攻击。";
        public Route Route { get; }
        public Signal Signal { get; }
        public PilotResult Result { get; private set; }
        public PilotStage Stage { get; private set; }
        public PilotCue Cues { get; private set; }
        public int Tick { get; private set; }
        public int Phase { get; private set; } = 1;
        public int Round { get; private set; } = 1;
        public int Age { get; private set; } = -1;
        public int Pose { get; private set; }
        public int Facing { get; private set; } = -1;
        public int LaneY { get; private set; } = BossY;
        public int CrestX { get; private set; }
        public int GapY => GapVisible ? gap : 0;
        public bool GapVisible { get; private set; }
        public bool Used { get; private set; }
        public bool Cancelled { get; private set; }
        public bool Lit { get; private set; }
        public bool HasCrest => Stage == PilotStage.Back || Stage == PilotStage.Out && !Cancelled;
        public bool ShowLane => !Cancelled && (Stage == PilotStage.Tilt || Stage == PilotStage.Lock || Stage == PilotStage.Out);
        public bool Reflecting => Stage == PilotStage.Back;
        public int Direction => Reflecting ? -Facing : Facing;
        public int OpenAt => Phase == 1 ? TurnAt : LandAt;
        public bool Exposed(float x) => Stage == PilotStage.Open && (x - BossX) * Facing < 0;
        public string Hint => Stage switch {
            PilotStage.Change => "逆桨换舷 · 浪会折返，看双箭头入缺口",
            PilotStage.Tilt => "压舷 · 虚线跟脚，等实线再上下闪身",
            PilotStage.Lock when Cancelled => "短闪截住首浪" + (Phase == 2 ? " · 还有返浪" : " · 准备绕背"),
            PilotStage.Lock => "桨已锁 · 离开实线浪道",
            PilotStage.Out when Cancelled => Phase == 2 ? "首浪已断 · 等返浪缺口" : "首浪已断 · 准备绕背",
            PilotStage.Out => "首浪过舷 · 避开浪脊",
            PilotStage.Turn or PilotStage.Back => GapY < BossY ? "返浪 · 向上走进双箭头" : "返浪 · 向下走进双箭头",
            PilotStage.Open => Facing < 0 ? "喘息 · 从右侧打背，伤害增加一半" : "喘息 · 从左侧打背，伤害增加一半",
            _ => Result == PilotResult.Victory ? "风平浪静" : "落水 · 可原路再战"
        };
        public string SignalHint => Used ? (Cancelled ? "短闪已截浪" : Lit ? "长照已照出缺口" : "本轮信号已错过") :
            Signal == Signal.ShortFlash ? "短闪 · 锁桨后、首浪前使用" : "长照 · 二相锁桨后照出缺口";

        int gap;
        bool held, contacted;

        public PilotEncounter(Route route, Signal signal)
        {
            if (!(route == Route.Cable && signal == Signal.ShortFlash || route == Route.Reed && signal == Signal.LongLight))
                throw new ArgumentException("尚未取得本航线的引航信号");
            Route = route;
            Signal = signal;
        }

        void ClearWater()
        {
            GapVisible = Used = Cancelled = Lit = contacted = false;
            LaneY = BossY;
            CrestX = gap = 0;
        }

        internal void Finish(PilotResult result)
        {
            Result = result;
            Stage = PilotStage.End;
            ClearWater();
            Cues |= result == PilotResult.Victory ? PilotCue.Victory : PilotCue.Defeat;
        }

        // Edge detection belongs to the visit, not to the wave: a carried key cannot
        // recast on lock, on a new round, or when crossing the half-health threshold.
        internal void Advance(float x, float y, float hp, bool interactDown)
        {
            Cues = PilotCue.None;
            if (Result != PilotResult.Fighting) return;
            Tick++;
            bool edge = interactDown && !held;
            held = interactDown;
            if (hp <= 0) { Finish(PilotResult.Victory); return; }
            if (Phase == 1 && hp <= BossHp / 2)
            {
                Phase = 2;
                Age = -Shift - 1;
                Cues = PilotCue.Change;
                ClearWater();
            }
            ++Age;
            if (Age < 0)
            {
                Stage = PilotStage.Change;
                Pose = 48 + (Shift + Age) * 8 / Shift;
                return;
            }
            if (Age == OpenAt + Opening) Age = 0;
            if (Age == 0)
            {
                if (Tick > 1) Round++;
                ClearWater();
                Cues |= PilotCue.Tilt;
            }
            if (Age <= LockAt)
            {
                if (x != BossX) Facing = x < BossX ? -1 : 1;
                LaneY = Math.Clamp((int)Math.Round(y), North + LaneHalf, South - LaneHalf);
                // Even at the centreline the lit return gap must not overlap the first wave.
                gap = LaneY < BossY ? BossY + 52 : BossY - 52;
            }
            if (Age == LockAt) Cues |= PilotCue.Lock;
            if (edge && !Used && Age < OpenAt)
            {
                Used = true;
                if (Signal == Signal.ShortFlash && Age >= LockAt && Age < OutAt)
                {
                    Cancelled = true;
                    Cues |= PilotCue.Flash;
                }
                else if (Signal == Signal.LongLight && Phase == 2 && Age >= LockAt && Age < TurnAt)
                {
                    Lit = GapVisible = true;
                    Cues |= PilotCue.Light;
                }
                else Cues |= PilotCue.Spent;
            }

            if (Age < LockAt) SetPose(PilotStage.Tilt, 0, 0, LockAt);
            else if (Age < OutAt) SetPose(PilotStage.Lock, 1, LockAt, OutAt - LockAt);
            else if (Age >= OpenAt)
            {
                if (Age == OpenAt) Cues |= PilotCue.Open;
                GapVisible = false;
                SetPose(PilotStage.Open, 5, OpenAt, Opening);
            }
            else if (Age < TurnAt)
            {
                if (Age == OutAt && !Cancelled) Cues |= PilotCue.WaveOut;
                SetPose(PilotStage.Out, Cancelled ? 7 : 2, OutAt, Flight);
            }
            else if (Age < BackAt)
            {
                if (!GapVisible) Cues |= PilotCue.Reveal;
                GapVisible = true;
                SetPose(PilotStage.Turn, 3, TurnAt, BackAt - TurnAt);
            }
            else
            {
                if (Age == BackAt)
                {
                    contacted = false;
                    Cues |= PilotCue.WaveBack;
                }
                SetPose(PilotStage.Back, 4, BackAt, Flight);
            }
            int offset = (Age - (Reflecting ? BackAt : OutAt)) * (Right - Left) / (Flight - 1);
            CrestX = !HasCrest ? 0 : Direction > 0 ? Left + offset : Right - offset;
        }

        void SetPose(PilotStage stage, int row, int start, int span)
        {
            Stage = stage;
            Pose = row * 8 + (Age - start) * 8 / span;
        }

        public bool Contains(float x, float y) => HasCrest && x >= Left && x <= Right && y >= North && y <= South &&
            Math.Abs(x - CrestX) <= CrestHalf && (Reflecting ? Math.Abs(y - gap) > GapHalf : Math.Abs(y - LaneY) <= LaneHalf);

        internal bool Contact(float x, float y)
        {
            if (contacted || !Contains(x, y)) return false;
            return contacted = true;
        }

        internal void Hurt() => Cues |= PilotCue.Hit;
    }
}
