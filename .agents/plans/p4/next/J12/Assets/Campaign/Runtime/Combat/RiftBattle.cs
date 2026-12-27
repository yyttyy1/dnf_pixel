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

        // C3-04 has only one lockmaster. Keep its telegraph and result in the simulation,
        // never in the view: inputs, hit stop, replays and paused frames see the same seal.
        public const float RiftStampX = 104, RiftStampY = 49, RiftOpenDuration = 2350;
        public const float RiftCrossMin = 24, RiftCrossMax = 132, RiftCrossDepth = 38;
        private int riftPhase, riftSurges;
        private float riftFromX, riftFromY, riftToX, riftToY;
        public bool RiftStamp { get; private set; }
        public bool RiftSealed { get; private set; }
        public bool RiftLinked { get; private set; }
        public bool RiftRebounded { get; private set; }
        public float RiftRestored { get; private set; }
        public float RiftAimX { get; private set; }
        public float RiftAimY { get; private set; }
        public float RiftSealAt => RiftStamp ? 760 : 990;
        public int RiftApproachSide { get; private set; }
        // Safety and a successful counter are independent. A foot on a dry strip can
        // still be inside the seal; returning to the pool before the pulse cancels it.
        public bool RiftEscaped => RiftStamp && RiftSealed && !InsideRiftStamp(X, Y);
        public bool RiftCounterReady => RiftSealed && RiftLinked && (!RiftStamp || RiftEscaped) &&
            enemies[0].CurrentAttack?.id == "rift_reflux" && !enemies[0].AttackResolved;
        public bool RiftStampHit { get; private set; }

        // Give a reachable, short escape even when the mark is pinned against an edge.
        public int RiftExitDepth
        {
            get
            {
                // A sliver under the foot marker is a poor visual exit at low frame rates.
                const float clearance = 8;
                if (RiftAimY - RiftStampY <= Back + clearance) return 1;
                if (RiftAimY + RiftStampY >= Front - clearance) return -1;
                if (Y == RiftAimY) return RiftBranch == "C3-A" ? -1 : 1;
                return Math.Sign(Y - RiftAimY);
            }
        }

        public bool InsideRiftStamp(float x, float y)
        {
            float dx = (x - RiftAimX) / RiftStampX, dy = (y - RiftAimY) / RiftStampY;
            return dx * dx + dy * dy <= 1;
        }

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
            riftPhase = 1;
            riftSurges = 0;
            ClearRiftSeal();
            RiftStampHit = false;
            RiftApproachSide = 0;
            foreach (var item in enemies)
                if (IsRiftEnemy(item)) item.NextDecisionMs = RiftPlan(item).openingMs;
        }

        private void ClearRiftSeal()
        {
            RiftStamp = RiftSealed = RiftLinked = RiftRebounded = false;
            RiftRestored = RiftAimX = RiftAimY = 0;
        }

        private void AimRift(CombatEnemy boss, float ms)
        {
            if (RiftSealed) return;
            RiftAimX = X;
            RiftAimY = Y;
            if (RiftStamp)
            {
                // Inverted seal: bait the echo over the lockmaster, then leave its locked pool.
                RiftLinked = InsideRiftStamp(boss.X, boss.Y);
                boss.TargetX = X;
                boss.TargetY = Y;
            }
            else
            {
                // The shore never changes sides. It is a fallback, independent of the lure.
                float behind = (boss.X - X) * RiftApproachSide;
                RiftLinked = behind >= RiftCrossMin && behind <= RiftCrossMax && Math.Abs(Y - boss.Y) <= RiftCrossDepth;
            }
            RiftSealed = boss.StateMs + ms >= RiftSealAt;
        }

        private bool AdvanceLockmaster(CombatEnemy boss, float ms)
        {
            if (riftPhase != boss.Phase)
            {
                riftPhase = boss.Phase;
                boss.AttackSequence = riftSurges = 0;
                ClearRiftSeal();
            }
            if (boss.State == EnemyState.Staggered && !RiftRebounded) ClearRiftSeal();
            if (ms <= 0) return false;
            if (boss.CurrentAttack?.id == "rift_flash" && boss.IsWarning && boss.Phase == 2)
            {
                // The leap commits at warning start. Its landing, not a moving player, is hit.
                float t = Clamp(((boss.StateMs + ms) / boss.StateDurationMs - .60f) * 2.5f, 0, 1);
                boss.X = riftFromX + t * (riftToX - riftFromX);
                boss.Y = riftFromY + t * (riftToY - riftFromY);
            }
            if (boss.CurrentAttack?.id != "rift_reflux") return false;
            if (boss.IsWarning) AimRift(boss, ms);
            if (!boss.IsAttacking || !RiftCounterReady) return false;

            // Consume the attack instead of applying both water damage and the counter.
            RiftRebounded = true;
            RiftRestored = Math.Max(0, Math.Min(24, MaxMp - Mp));
            Mp += RiftRestored;
            EnemyBrain.Interrupt(boss, RiftOpenDuration);
            Emit(CombatEventType.Interrupted, "player", boss.InstanceId, 0, boss.X, boss.Y, "rift_rebound");
            return true;
        }

        private static float RiftOpenMs(CombatEnemy item, float fallback) =>
            IsRiftEnemy(item) && item.IsInterruptible ? item.CurrentAttack.recoveryMs : fallback;

        private bool TryUpdateRift(CombatEnemy item, float ms)
        {
            if (!IsRiftEnemy(item)) return false;
            bool boss = item.Definition.id == "rift_lockmaster";
            if (!item.IsAlive) { if (boss) ClearRiftSeal(); return true; }
            if (boss && AdvanceLockmaster(item, ms)) return true;
            if (ms <= 0) return true;
            if (item.State != EnemyState.Approaching)
            {
                // Reuse locked-axis sweep, one-shot area resolution and normal recovery.
                EnemyBrain.Update(item, X, Y, ms, ResolveCharge, ResolveRiftArea, null,
                    (e, a) => Emit(CombatEventType.EnemyAttack, e.InstanceId, null, a.damage, e.X, e.Y, a.id), null);
                return true;
            }

            item.NextDecisionMs = Math.Max(0, item.NextDecisionMs - ms);
            if (item.NextDecisionMs > 0) return true;
            bool hammer = item.Definition.id == "rift_warden";
            bool feint = boss && item.AttackSequence % 2 == 0;
            bool leap = feint && item.Phase == 2;
            var attack = config.EnemyAttack(feint ? "rift_flash" : RiftPlan(item).mainAttackId);
            float dx = X - item.X, dy = Y - item.Y;
            if (hammer || (feint && !leap))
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
            if (boss)
            {
                ClearRiftSeal();
                if (feint)
                {
                    RiftApproachSide = item.Facing;
                    if (leap)
                    {
                        riftFromX = item.X;
                        riftFromY = item.Y;
                        item.TargetX = X;
                        item.TargetY = Y;
                        // Stop just outside the body. Even two knockbacks leave a basic
                        // counter in reach for a swordsman who did not have MP to break.
                        riftToX = Clamp(X - item.Facing * (item.Radius + 6), Left + item.Radius, Right - item.Radius);
                        riftToY = Clamp(Y, Back + item.DepthRadius, Front - item.DepthRadius);
                        item.StateDurationMs = 680;
                    }
                }
                else
                {
                    // Alternate in phase two. At the edge there may be no room behind the
                    // boss: turn the full flood into a baitable stamp instead of a dead lure.
                    float space = RiftApproachSide > 0 ? item.X - Left : Right - item.X;
                    RiftStamp = item.Phase == 2 && (riftSurges++ % 2 == 0 || space < 68);
                    // Crossing early must not flip the lockmaster and move its back out
                    // from under the hero when the long cast starts.
                    if (!RiftStamp) item.Facing = RiftApproachSide;
                    AimRift(item, 0);
                }
            }
            Emit(CombatEventType.EnemyWarning, item.InstanceId, null, 0, item.X, item.Y, attack.id);
            return true;
        }

        private bool ResolveRiftArea(CombatEnemy enemy, EnemyAttackDefinition attack)
        {
            var plan = RiftPlan(enemy);
            if (attack.id != plan.mainAttackId) return ResolveArea(enemy, attack);
            if (OnDryBank(Y) || Hp <= 0 || hurtMs > 0) return false;
            if (attack.id == "rift_reflux")
            {
                if (RiftStamp && !InsideRiftStamp(X, Y)) return false;
                RiftStampHit = RiftStamp;
            }
            else
            {
                float dx = (X - enemy.TargetX) / (attack.rangeX * .5f);
                float dy = (Y - enemy.TargetY) / (attack.rangeDepth * .5f);
                if (dx * dx + dy * dy > 1) return false;
            }
            // Flood comes from below; unlike a hammer it has no blockable front.
            ReceiveEnemyHit(enemy, attack, false);
            float drained = Math.Min(Mp, plan.drainMp);
            Mp -= drained;
            Emit(CombatEventType.MpDrained, enemy.InstanceId, "player", drained, X, Y, attack.id);
            return true;
        }
    }
}
