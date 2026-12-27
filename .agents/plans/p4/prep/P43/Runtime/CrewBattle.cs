using System;
using DnfPixel.Combat;

namespace DnfPixel.MistCrossing
{
    [Flags] public enum CrewCue { None=0, Raise=1, Lock=2, Strike=4, Cut=8, Light=16, Miss=32, Hit=64, Win=128, Loss=256 }

    public sealed class CrewBattle
    {
        public const int West=486, Center=597, East=708, Lane=500, Period=360, LockAt=144, StrikeAt=240;
        public Route Route { get; }
        public bool Crab => Route == Route.Cable;
        public string Name => Crab ? "缆爪蟹" : "罩灯蛾";
        public string Guide => Crab ? "双钳横举时引它锁身。面朝蟹打断绷索，趁它翻倒追击。" :
            "靠近任一苇灯点亮它。等扑点锁定后闪开，趁蛾落地追击。";
        public BattleSimulation Battle { get; }
        public CombatEnemy Foe { get; }
        public CombatEnemy Knot { get; private set; }
        public int Tick { get; private set; }
        public int Cycle => (Tick-1)/Period+1;
        public int Beat => (Tick-1)%Period+1;
        public bool Won { get; private set; }
        public bool Lost { get; private set; }
        public bool Retreated { get; private set; }
        public bool Finished => Won || Lost || Retreated;
        public Signal Signal => !Won ? Signal.None : Crab ? Signal.ShortFlash : Signal.LongLight;
        public CrewCue Cues { get; private set; }
        public int Lamp { get; private set; }
        public bool Exposed { get; private set; }
        public float AimX { get; private set; }
        public float AimY { get; private set; }
        public int HalfWidth => Crab ? 64 : 76;
        public int HalfDepth => Crab ? 24 : 32;
        public bool Warning => !Finished && !Exposed && Beat >= 73 && Beat <= StrikeAt;
        public bool Locked => Warning && Beat >= LockAt;
        public bool Danger => Math.Abs(Battle.X-AimX) <= HalfWidth && Math.Abs(Battle.Y-AimY) <= HalfDepth;
        public int NearLamp => Math.Abs(Battle.Y-Lane) > 24 ? 0 : Math.Abs(Battle.X-West) <= 28 ? West :
            Math.Abs(Battle.X-East) <= 28 ? East : 0;
        bool held;
        int opened, approach;
        float originX, originY;

        public CrewBattle(Route route, bool summoner, CombatConfig config, CombatBuild build = null,
            string[] slots = null, Action<BattleSimulation> attach = null)
        {
            if (route != Route.Cable && route != Route.Reed) throw new ArgumentOutOfRangeException(nameof(route));
            Route = route;
            var sync = build?.Clone() ?? new CombatBuild();
            sync.maxHp = sync.maxMp = 100;
            sync.attackScale = 1;
            sync.damageReductionPercent = 0;
            Battle = new BattleSimulation(config, false, sync, slots);
            if (summoner)
            {
                if (attach == null) Battle.EnableSummoner(); else attach(Battle);
                if (Battle.Summon == null) throw new InvalidOperationException("召唤契约未接入");
            }
            Foe = Battle.StartCrew(this);
        }

        public void Step(CombatCommand command, bool interactPressed = false, Action<CombatEvent> observe = null)
        {
            Cues = CrewCue.None;
            if (Finished) return;
            ++Tick;
            int b = Beat;
            if (b == 1) { Lamp = 0; Exposed = false; }
            bool press = interactPressed && !held;
            held = interactPressed;
            Battle.StepCrewInput(command, Exposed);
            void Drain() { while (Battle.TryDrainEvent(out var e)) observe?.Invoke(e); }
            Drain();
            if (!Foe.IsAlive) { Won = true; Cues |= CrewCue.Win; Close(); return; }
            if (Knot != null && !Knot.IsAlive)
            {
                Cues |= CrewCue.Cut;
                Expose();
                Untie();
            }
            if (b <= LockAt)
            {
                if (!Crab && press && NearLamp != 0 && Lamp != NearLamp && Battle.HurtMs <= 0 &&
                    !Battle.IsJumping && Battle.Summon?.Phased != true)
                {
                    Lamp = NearLamp;
                    Cues |= CrewCue.Light;
                }
                AimX = Lamp == 0 ? Battle.X : Lamp;
                AimY = Lamp == 0 ? Battle.Y : Lane;
                Foe.Facing = AimX <= Foe.X ? -1 : 1;
                if (b == 73) Cues |= CrewCue.Raise;
                if (b == LockAt)
                {
                    Cues |= CrewCue.Lock;
                    approach = Foe.Facing;
                    originX = Foe.X; originY = Foe.Y;
                    if (Crab) Knot = Battle.TieCrewKnot(AimX + Math.Clamp(originX-AimX,-60,60), AimY);
                }
            }
            // The moth actually crosses the floor during the last 24 ticks. Only touchdown hurts.
            if (!Crab && b > StrikeAt-24 && b <= StrikeAt)
            {
                float u = (b-StrikeAt+24)/24f;
                Foe.X = originX+(AimX-originX)*u;
                Foe.Y = originY+(AimY-originY)*u;
            }
            if (b != StrikeAt || Exposed) return;
            Cues |= CrewCue.Strike;
            Untie();
            if (Danger)
            {
                float hp = Battle.Hp;
                Battle.CrewImpact(approach != Battle.Facing);
                Drain();
                if (Battle.Hp < hp) Cues |= CrewCue.Hit;
                if (Battle.Hp <= 0) { Lost = true; Cues |= CrewCue.Loss; Close(); }
            }
            else if (Lamp != 0) { Cues |= CrewCue.Miss; Expose(); }
        }

        void Untie() { Battle.ReleaseCrewKnot(); Knot = null; }
        void Expose() { Exposed = true; opened = Tick; }
        void Close()
        {
            Untie();
            Lamp = 0;
            Exposed = false;
            Battle.ClearPendingInput();
            Battle.DismissSummons();
        }
        public bool Retreat()
        {
            if (Finished) return false;
            Retreated = true;
            Cues = CrewCue.None;
            Close();
            return true;
        }

        public int Pose => Exposed ? 32 + Math.Min(7,(Tick-opened)/9) :
            Beat <= 72 ? Math.Max(0,Beat-1)/9 : Beat < LockAt ? 8+(Beat-73)/9 :
            Beat <= 216 ? 16+Math.Min(7,(Beat-LockAt)/9) : Beat <= StrikeAt ? 24+(Beat-217)/3 :
            40+(Beat-241)/15;
    }
}
