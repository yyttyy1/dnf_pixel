using System;

namespace DnfPixel.Combat
{
    // 战斗只消费已经由成长/装备规则聚合好的参数；不直接读取存档或物品表。
    [Serializable]
    public sealed class CombatBuild
    {
        public float maxHp = BattleSimulation.PlayerMaxHp;
        public float maxMp = BattleSimulation.PlayerMaxMp;
        public float attackScale = 1f;
        public float damageReductionPercent;
        public float damageTakenPercent;
        public float cooldownScale = 1f;
        public float basicHitMpBonus;
        public float basicHitHighHpBonus;
        public float highHpThresholdPercent;
        public float chaseHitCooldownRefundMs;
        public float perfectBlockBreakBonusPercent;

        public CombatBuild Clone()
        {
            return new CombatBuild {
                maxHp = maxHp,
                maxMp = maxMp,
                attackScale = attackScale,
                damageReductionPercent = damageReductionPercent,
                damageTakenPercent = damageTakenPercent,
                cooldownScale = cooldownScale,
                basicHitMpBonus = basicHitMpBonus,
                basicHitHighHpBonus = basicHitHighHpBonus,
                highHpThresholdPercent = highHpThresholdPercent,
                chaseHitCooldownRefundMs = chaseHitCooldownRefundMs,
                perfectBlockBreakBonusPercent = perfectBlockBreakBonusPercent,
            };
        }
    }
}
