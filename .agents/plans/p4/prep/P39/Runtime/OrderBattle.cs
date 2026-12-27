using System;
using System.Collections.Generic;
using DnfPixel.SummonTactics;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        public event Action<OrderEvent> OrderSignal;

        void CloseOrder(OrderLeg leg) => OrderSignal?.Invoke(new OrderEvent(Summon.RunId, Summon.Age, leg, leg.Phase));

        // The stable equipped ID, not a physical key, identifies the second edge.
        void CastOrder(int choice, string id, int pet)
        {
            var s = Summon;
            if (id == OrderState.Arc && s.orders.Return(X, Y)) return;
            if (!s.orders.Start(id, s.Sequence + 1, s.Instance[pet], X, Y, Facing, Left, Right)) return;
            int cost = SummonPact.ChoiceCost(choice);
            s.ChoiceTimers[choice] = Math.Max(1, (int)Math.Round(SummonPact.ChoiceRest(choice) * build.cooldownScale));
            s.Cast = 60;
            Order(id.Substring("summoner_".Length), "cast", cost, pet);
            OrderSignal?.Invoke(new OrderEvent(s.RunId, s.Age, s.orders.Active(id), "cast", cost));
            s.Notice(id == OrderState.Arc ? "折返令 · 火狐抵达后再按一次收回" : "踏垒令 · 站在垒后挡一次飞石");
        }

        void ResolveOrder(OrderLeg leg)
        {
            var s = Summon;
            int pet = leg.SkillId == OrderState.Arc ? 0 : 2;
            if (!s.IsActive(pet) || s.Instance[pet] != leg.PetInstanceId) return;
            string kind = "summon.hit." + familiarKeys[pet];
            float total = 0, power = leg.Power * Math.Max(0, AttackScale);
            // The state consumes a leg before dispatch. A duplicate collider sharing the same
            // enemy instance cannot turn it into two hits. A later return gets a fresh set.
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var target in enemies)
            {
                if (!target.IsAlive || !leg.Contains(target.X, target.Y) || !seen.Add(target.InstanceId)) continue;
                float dealt = ApplySummonHit(target, power, kind);
                if (dealt <= 0) continue;
                total += dealt;
                OrderSignal?.Invoke(new OrderEvent(s.RunId, s.Age, leg, leg.Phase, dealt, s.Strike[pet] + 1,
                    target.InstanceId, target.X, target.Y, !target.IsAlive));
            }
            if (total > 0)
            {
                ReportSummon(kind, leg.Phase, total, leg.CommandSequence, pet, true);
                Emit(CombatEventType.Hit, "pet." + familiarKeys[pet] + "." + leg.PetInstanceId, null,
                    total, leg.ToX, leg.ToY, kind);
            }
            else OrderSignal?.Invoke(new OrderEvent(s.RunId, s.Age, leg, leg.Phase));
            s.Notice(leg.Phase == "out" ? "火狐待收 · 再按同槽折返" : leg.Phase == "step" ? "护垒已立" : "火狐已归队");
        }

        bool WallDefends(CombatEnemy enemy, EnemyAttackDefinition attack, bool front)
        {
            // J26's two ordinary thrown projectiles only. A boss circle, a charge and an
            // unrecognized projectile never qualify by shape, range or interruptibility.
            bool plain = front && (attack.id == "thrower_stone" || attack.id == "mine_ore");
            if (!Summon.orders.Block(X, Y, enemy.X, plain)) return false;
            Emit(CombatEventType.Blocked, "player", enemy.InstanceId, 0, X, Y, attack.id);
            Summon.Notice("护垒挡下飞石");
            return true;
        }
    }
}
