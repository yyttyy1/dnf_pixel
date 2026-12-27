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

        // 战斗只读进房时的已学技能，不持有角色档或可变技能列表。
        private readonly string[] unlockedSkills;
        public CombatBuild() : this(Array.Empty<string>()) { }
        internal CombatBuild(string[] learned) { unlockedSkills = (string[])learned.Clone(); }
        public bool HasUnlockedSkill(string skillId) => Array.IndexOf(unlockedSkills, skillId) >= 0;

        public CombatBuild Clone()
        {
            return new CombatBuild(unlockedSkills) {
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
