using System;
using System.Collections.Generic;
using System.Globalization;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // 一份进房投影，附各触发类的截断量。面板与战斗共用同一轮求值。
    public sealed class BuildPreview
    {
        public CombatBuild Build { get; }
        public string Overflow { get; }

        struct Pool
        {
            float total, limit;
            public Pool(float maximum) { total = 0; limit = maximum; }
            public void Add(ModifierDefinition m)
            {
                total += Math.Max(0, m.value);
                limit = Math.Min(limit, Math.Max(0, m.cap));
            }
            public float Finish(List<string> notes, string name, string unit = "")
            {
                if (total > limit) notes.Add($"{name} {total-limit:0.##}{unit}");
                return Math.Min(total, limit);
            }
        }

        internal BuildPreview(CombatBuild build, List<ModifierDefinition> effects, float baseAttack)
        {
            var taken = new Pool(35);
            var cooldown = new Pool(40);
            var basic = new Pool(8);
            var high = new Pool(12);
            var chase = new Pool(1200);
            var guard = new Pool(100);
            foreach (var m in effects)
            {
                if (m.trigger == "Build")
                {
                    switch (m.operation)
                    {
                        case "AddMaxHp": build.maxHp = Math.Max(1, build.maxHp + m.value); break;
                        case "AddMaxMp": build.maxMp = Math.Max(1, build.maxMp + m.value); break;
                        case "AddAttack": build.attackScale += m.value / baseAttack; break;
                        case "DamageReduction":
                            build.damageReductionPercent = Math.Min(75, build.damageReductionPercent +
                                Math.Max(0, Math.Min(m.value, m.cap)));
                            break;
                        case "DamageTakenPercent": taken.Add(m); break;
                        case "CooldownReductionPercent": cooldown.Add(m); break;
                    }
                }
                else if (m.trigger == "BasicHit" && m.operation == "RestoreMp")
                {
                    if (string.IsNullOrEmpty(m.condition)) basic.Add(m);
                    else if (m.condition.StartsWith("HpAbove:", StringComparison.Ordinal))
                    {
                        float threshold = float.Parse(m.condition.Substring("HpAbove:".Length), CultureInfo.InvariantCulture);
                        if (build.highHpThresholdPercent != 0 && build.highHpThresholdPercent != threshold)
                            throw new ArgumentException("高血回蓝词条的生命门槛不一致");
                        build.highHpThresholdPercent = threshold;
                        high.Add(m);
                    }
                }
                else if (m.trigger == "ChaseHit" && m.operation == "RefundCooldownMs") chase.Add(m);
                else if (m.trigger == "PerfectBlock" && m.operation == "EmpowerNextBreakPercent") guard.Add(m);
            }

            var notes = new List<string>();
            build.chaseHitCooldownRefundMs = chase.Finish(notes, "追斩", "ms");
            build.perfectBlockBreakBonusPercent = guard.Finish(notes, "精挡破势", "%");
            build.basicHitMpBonus = basic.Finish(notes, "普攻回蓝");
            build.basicHitHighHpBonus = high.Finish(notes, "高血回蓝");
            build.cooldownScale = 1f - cooldown.Finish(notes, "冷却", "%") / 100f;
            build.damageTakenPercent = taken.Finish(notes, "承伤", "%");
            Build = build;
            Overflow = string.Join("、", notes);
        }
    }
}
