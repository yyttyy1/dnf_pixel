using System;

namespace DnfPixel.Combat
{
    public enum CombatEventType
    {
        ActionStarted,
        Swing,
        Hit,
        PlayerHurt,
        Blocked,
        PerfectBlocked,
        BreakFailed,
        EnemyWarning,
        EnemyAttack,
        Interrupted,
        WallStunned,
        EnemyDied,
        EnteredPhase,
        RoomCleared,
        Defeated,
        Victory,
        MpDrained
    }

    // 表现层只消费离散事件；所有战斗结果已在同一固定 tick 内结算。
    [Serializable]
    public readonly struct CombatEvent
    {
        public readonly CombatEventType Type;
        public readonly string SourceId, TargetId, Detail;
        public readonly float Damage, X, Y;

        public CombatEvent(CombatEventType type, string sourceId = null, string targetId = null,
            float damage = 0, float x = 0, float y = 0, string detail = null)
        {
            Type = type;
            SourceId = sourceId;
            TargetId = targetId;
            Detail = detail;
            Damage = damage;
            X = x;
            Y = y;
        }
    }
}
