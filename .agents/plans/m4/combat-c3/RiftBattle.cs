using System;

namespace DnfPixel.Combat
{
    [Serializable]
    public sealed class RiftRule
    {
        public string nodeId, instanceId, mainAttackId;
        public float openingMs, drainMp;
    }

    public sealed partial class BattleSimulation
    {
        // Foot coordinates, +Y toward the camera. Only water is stopped by the bank.
        public const float RiftBankDepth = 34;
        private string riftBranch;
        public string RiftBranch => EncounterId == "C3-03" || EncounterId == "C3-04" ? riftBranch : null;

        public bool OnDryBank(float footY) => RiftBranch == "C3-A" ? footY <= Back + RiftBankDepth :
            RiftBranch == "C3-B" && footY >= Front - RiftBankDepth;

        private void BindRiftBranch(string nodeId, string branch)
        {
            if ((nodeId == "C3-03" || nodeId == "C3-04") && branch != "C3-A" && branch != "C3-B")
                throw new ArgumentException("Expected C3-A or C3-B", nameof(branch));
            riftBranch = branch;
        }

        private static bool IsRiftEnemy(CombatEnemy item) => item.Definition.id == "rift_siphon" ||
            item.Definition.id == "rift_warden" || item.Definition.id == "rift_lockmaster";

        private RiftRule RiftPlan(CombatEnemy item)
        {
            foreach (var plan in config.riftRules)
                if (plan.nodeId == EncounterId && plan.instanceId == item.InstanceId) return plan;
            throw new InvalidOperationException("Missing RiftRule: " + item.InstanceId);
        }

        private void InitializeRift()
        {
            foreach (var item in enemies)
                if (IsRiftEnemy(item)) item.NextDecisionMs = RiftPlan(item).openingMs;
        }

        private static float RiftOpenMs(CombatEnemy item, float fallback) =>
            IsRiftEnemy(item) && item.IsInterruptible ? item.CurrentAttack.recoveryMs : fallback;

        private bool TryUpdateRift(CombatEnemy item, float ms)
        {
            if (!IsRiftEnemy(item)) return false;
            if (!item.IsAlive || ms <= 0) return true;
            if (item.State != EnemyState.Approaching)
            {
                // Reuse locked-axis sweep, one-shot area resolution and normal recovery.
                EnemyBrain.Update(item, X, Y, ms, ResolveCharge, ResolveRiftArea, null,
                    (e, a) => Emit(CombatEventType.EnemyAttack, e.InstanceId, null, a.damage, e.X, e.Y, a.id), null);
                return true;
            }

            item.NextDecisionMs = Math.Max(0, item.NextDecisionMs - ms);
            if (item.NextDecisionMs > 0) return true;
            bool boss = item.Definition.id == "rift_lockmaster";
            bool hammer = item.Definition.id == "rift_warden";
            bool feint = boss && item.AttackSequence % 2 == 0;
            var attack = config.EnemyAttack(feint ? "rift_flash" : RiftPlan(item).mainAttackId);
            float dx = X - item.X, dy = Y - item.Y;
            if (hammer || feint)
            {
                float step = item.Definition.moveSpeed * ms / 1000f;
                float stopX = hammer ? attack.rangeX - item.Radius : attack.rangeX * .45f;
                if (Math.Abs(dx) > stopX || Math.Abs(dy) > 20)
                {
                    if (Math.Abs(dx) > stopX) item.X += Math.Sign(dx) * Math.Min(step, Math.Abs(dx));
                    if (Math.Abs(dy) > 20) item.Y += Math.Sign(dy) * Math.Min(step * item.Definition.depthWeight, Math.Abs(dy));
                    item.X = Clamp(item.X, Left + item.Radius, Right - item.Radius);
                    item.Y = Clamp(item.Y, Back + item.DepthRadius, Front - item.DepthRadius);
                    // The player's feet can reach the very edge where a boss's feet cannot.
                    if (Math.Abs(X - item.X) > stopX || Math.Abs(Y - item.Y) > item.DepthRadius) return true;
                }
            }
            if (boss) item.AttackSequence++;
            item.CurrentAttack = attack;
            item.State = EnemyState.Warning;
            item.StateMs = 0;
            item.StateDurationMs = attack.warningMs;
            item.AttackResolved = false;
            item.TargetX = item.X;
            item.TargetY = item.ChargeAxisY = item.Y;
            item.ChargeDirection = item.Facing = dx == 0 ? item.Facing : Math.Sign(dx);
            Emit(CombatEventType.EnemyWarning, item.InstanceId, null, 0, item.X, item.Y, attack.id);
            return true;
        }

        private bool ResolveRiftArea(CombatEnemy enemy, EnemyAttackDefinition attack)
        {
            var plan = RiftPlan(enemy);
            if (attack.id != plan.mainAttackId) return ResolveArea(enemy, attack);
            float dx = (X - enemy.TargetX) / (attack.rangeX * .5f);
            float dy = (Y - enemy.TargetY) / (attack.rangeDepth * .5f);
            if (dx * dx + dy * dy > 1 || OnDryBank(Y) || Hp <= 0 || hurtMs > 0) return false;
            // Flood comes from below; unlike a hammer it has no blockable front.
            ReceiveEnemyHit(enemy, attack, false);
            float drained = Math.Min(Mp, plan.drainMp);
            Mp -= drained;
            Emit(CombatEventType.MpDrained, enemy.InstanceId, "player", drained, X, Y, attack.id);
            return true;
        }
    }
}
