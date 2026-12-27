using System;

namespace DnfPixel.Combat
{
    public enum CombatAction { None, BasicAttack, Chase, Break, Guard, EquippedSkill, Traverse }
    public enum SkillAvailability { Unknown, Locked, NotEquipped, Inactive, Busy, Cooldown, LowMp, NeedsPerfectBlock, Ready, NeedsPartner, NeedsTarget }
    public enum BattlePhase { Fighting, RoomCleared, Completed, Defeated }
    public enum EnemyState { Approaching, Warning, Attacking, Recovering, Staggered, Dead }

    public sealed class CombatEnemy
    {
        public readonly EnemyDefinition Definition;
        public readonly EnemyAttackDefinition[] Attacks;
        public readonly string InstanceId;

        public float X { get; internal set; }
        public float Y { get; internal set; }
        public int Facing { get; internal set; } = -1;
        public float Health { get; internal set; }
        public float MaxHealth => Definition.maxHp;
        public float Radius => Definition.radius;
        public float DepthRadius => Definition.depthRadius;
        public int Phase { get; internal set; } = 1;
        public EnemyState State { get; internal set; } = EnemyState.Approaching;
        public float StateMs { get; internal set; }
        public float StateDurationMs { get; internal set; }
        internal float LiftMs;
        public float LiftHeight => SwordForms.LiftHeight(LiftMs);
        public float FlashMs { get; internal set; }
        public float Damage { get; internal set; }
        public EnemyAttackDefinition CurrentAttack { get; internal set; }
        public float TargetX { get; internal set; }
        public float TargetY { get; internal set; }
        public bool AttackResolved { get; internal set; }

        internal float NextDecisionMs = 0;
        internal int AttackSequence = 0;
        internal bool PhaseChanged = false;
        internal bool ChargeHitWall = false;
        internal int ChargeDirection = 1;
        internal float ChargeAxisY = 0;

        internal CombatEnemy(EnemyDefinition definition, EnemyAttackDefinition[] attacks, string instanceId, float x, float y)
        {
            Definition = definition;
            Attacks = attacks;
            InstanceId = instanceId;
            X = x;
            Y = y;
            Health = MaxHealth;
        }

        public bool IsAlive => State != EnemyState.Dead && Health > 0;
        public bool IsWarning => State == EnemyState.Warning;
        public bool IsAttacking => State == EnemyState.Attacking;
        public bool IsInterruptible => State == EnemyState.Warning &&
            CurrentAttack != null && CurrentAttack.interruptible;
        public float WarningProgress => State != EnemyState.Warning || StateDurationMs <= 0
            ? 0 : Math.Max(0, Math.Min(1, StateMs / StateDurationMs));
        public float StateProgress => StateDurationMs <= 0 ? 0
            : Math.Max(0, Math.Min(1, StateMs / StateDurationMs));
    }

    public readonly struct CombatCommand
    {
        public readonly int Horizontal, Depth, TraverseX, TraverseY;
        public readonly SummonHold Held;
        public readonly bool Ward;
        public readonly bool BasicAttack, Chase, Break, Guard, Jump, Updraft, Traverse;
        // 同一 tick 的多个短按只带技能 ID，优先级由入场装配顺序决定。
        public readonly string EquippedSkillId, SecondSkillId, ThirdSkillId;

        public CombatCommand(int horizontal = 0, int depth = 0, bool basicAttack = false,
            bool chase = false, bool @break = false, bool guard = false, bool jump = false,
            string equippedSkillId = null, string secondSkillId = null, string thirdSkillId = null,
            bool updraft = false, bool traverse = false, int? traverseX = null, int? traverseY = null,
            bool ward = false, SummonHold held = SummonHold.None)
        {
            Horizontal = Math.Sign(horizontal);
            Depth = Math.Sign(depth);
            Ward = ward; Held = held;
            BasicAttack = basicAttack;
            Chase = chase;
            Break = @break;
            Guard = guard;
            Jump = jump;
            Updraft = updraft;
            Traverse = traverse;
            TraverseX = Math.Sign(traverseX ?? Horizontal);
            TraverseY = Math.Sign(traverseY ?? Depth);
            EquippedSkillId = equippedSkillId;
            SecondSkillId = secondSkillId;
            ThirdSkillId = thirdSkillId;
        }

        internal bool Requests(string id) =>
            id == EquippedSkillId || id == SecondSkillId || id == ThirdSkillId;
    }

    // 输入层只提交原始时长；封顶后转成固定 tick，防止切回窗口时一次追完。
    public sealed class CombatFrameClock
    {
        public const float TickMs = 1000f / 120f;
        public const float MaxFrameMs = 100f;
        private float pendingMs;

        public int AccumulateMs(float unscaledDeltaMs)
        {
            if (!(unscaledDeltaMs > 0) || float.IsInfinity(unscaledDeltaMs)) return 0;
            pendingMs += Math.Min(unscaledDeltaMs, MaxFrameMs);
            int ticks = (int)(pendingMs / TickMs);
            pendingMs -= ticks * TickMs;
            return ticks;
        }

        public void Clear() => pendingMs = 0;
    }
}
