using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // J21 emits accepted commands in strictly increasing order. Basic, pursuit and rally hits
    // resolve within that command; ward and feather can resolve after a different button press.
    public sealed class SummonGear
    {
        readonly long run;
        readonly int basicMp, highMp, refund, intercept;
        readonly Dictionary<long, long> strikes = new Dictionary<long, long>();
        long latest, basic, pursuit, fox, ward, rally;
        bool empowered;
        public int CommandCount { get; private set; }
        public int PetAttackCount { get; private set; }
        public int GuardCount { get; private set; }
        public int ComboCount { get; private set; }

        public SummonGear(long runId, CombatBuild build)
        {
            if (runId <= 0) throw new ArgumentOutOfRangeException(nameof(runId));
            if (build == null) throw new ArgumentNullException(nameof(build));
            run = runId;
            basicMp = Clamp(build.basicHitMpBonus, 8);
            highMp = Clamp(build.basicHitHighHpBonus, 12);
            refund = Clamp(build.chaseHitCooldownRefundMs, 1200);
            intercept = Clamp(build.perfectBlockBreakBonusPercent, 100);
        }

        static int Clamp(float value, int cap) => (int)Math.Max(0, Math.Min(cap, value));

        public static void Attach(BattleSimulation battle)
        {
            var snapshot = battle.Build;
            if (!snapshot.HasUnlockedSkill("summoner_basic"))
                throw new InvalidOperationException("当前角色尚未学会手击");
            battle.EnableSummoner(runId => new SummonGear(runId, snapshot).Accept);
        }

        public SummonBonus Accept(SummonEvent e, bool highHp)
        {
            long seq = e.CommandSequence;
            if (e.RunId != run || seq <= 0 || e.Kind == null || float.IsNaN(e.Amount) ||
                float.IsInfinity(e.Amount) || e.Amount < 0) return default;
            if (e.Kind.StartsWith("summon.command.", StringComparison.Ordinal))
            {
                if (seq <= latest || e.AttackSequence != 0) return default;
                switch (e.Kind)
                {
                    case "summon.command.basic":
                    case "summon.command.ward":
                    case "summon.command.rally":
                    case "summon.command.wind":
                    case "summon.command.blink":
                    case "summon.command.jump":
                    case "summon.command.recall":
                        if (e.Outcome != "cast" || e.PetInstanceId != 0) return default;
                        break;
                    case "summon.command.drive":
                    case "summon.command.feather":
                    case "summon.command.shelter":
                        if (e.Outcome != "cast" || e.PetInstanceId <= 0) return default;
                        break;
                    case "summon.command.ember":
                        if (e.PetInstanceId <= 0 || (e.Outcome != "summon" && e.Outcome != "renew" && e.Outcome != "pursuit")) return default;
                        break;
                    case "summon.command.mist":
                        if (e.PetInstanceId <= 0 || (e.Outcome != "cast_and_summon" && e.Outcome != "renew" && e.Outcome != "intercept")) return default;
                        break;
                    case "summon.command.stone":
                        if (e.PetInstanceId <= 0 || (e.Outcome != "summon" && e.Outcome != "renew" && e.Outcome != "bash")) return default;
                        break;
                    default: return default;
                }
                latest = seq;
                ++CommandCount;
                if (e.Kind == "summon.command.basic") basic = seq;
                if (e.Kind == "summon.command.ward") ward = seq;
                if (e.Kind == "summon.command.rally") rally = seq;
                if (e.Outcome == "pursuit") { pursuit = seq; fox = e.PetInstanceId; }
                if (empowered && (e.Outcome == "cast_and_summon" || e.Outcome == "intercept"))
                {
                    empowered = false;
                    return new SummonBonus(0, 0, intercept);
                }
                return default;
            }

            if (e.Amount <= 0 || seq > latest) return default;
            if (e.Kind == "summon.hit.ember" || e.Kind == "summon.hit.mist" || e.Kind == "summon.hit.stone")
            {
                if (e.PetInstanceId <= 0 || e.AttackSequence <= 0 ||
                    strikes.TryGetValue(e.PetInstanceId, out long last) && e.AttackSequence <= last) return default;
                strikes[e.PetInstanceId] = e.AttackSequence;
                ++PetAttackCount;
                if (seq == latest && seq == pursuit && e.Kind == "summon.hit.ember" &&
                    e.Outcome == "pursuit" && e.PetInstanceId == fox)
                {
                    pursuit = 0;
                    return new SummonBonus(0, refund, 0);
                }
                return default;
            }
            if (e.PetInstanceId != 0 || e.AttackSequence != 0) return default;
            if (e.Kind == "summon.guard.success" && seq == ward && (e.Outcome == "perfect" || e.Outcome == "success"))
            {
                ward = 0;
                ++GuardCount;
                if (e.Outcome == "perfect") empowered = true;
            }
            if (seq != latest || e.Outcome != "success") return default;
            if (e.Kind == "summon.hit.basic" && seq == basic)
            {
                basic = 0;
                return new SummonBonus(basicMp + (highHp ? highMp : 0), 0, 0);
            }
            if (e.Kind == "summon.combo.success" && seq == rally)
            {
                rally = 0;
                ++ComboCount;
            }
            return default;
        }
    }
}
