using System;

namespace DnfPixel.Combat
{
    // Single-node adapter over ChapterRoom.cs. No player input, HUD or save dependencies.
    public sealed partial class BattleSimulation
    {
        private const string MineArea = "echo_mine";
        private const string Rail = "mine_shield", Ore = "mine_slinger", Foreman = "mine_overseer";
        private string mineFork;
        private CombatEnemy mineBoss, mineRear;

        public void StartMineEncounter(string nodeId, string selectedFork = null)
        {
            if (nodeId != "C2-01" && nodeId != "C2-02" && nodeId != "C2-03" && nodeId != "C2-04")
                throw new ArgumentException("Expected a mine combat node", nameof(nodeId));
            if (nodeId == "C2-03" && selectedFork != "C2-A" && selectedFork != "C2-B")
                throw new ArgumentException("Select the upper or lower switch first", nameof(selectedFork));
            mineFork = nodeId == "C2-03" ? selectedFork : null;
            StartEncounter(nodeId);
        }

        private bool InMine => encounter?.areaId == MineArea;

        private void BeginMineRoom()
        {
            mineBoss = mineRear = null;
            if (!InMine) { mineFork = null; return; }
            if (EncounterId == "C2-03") Y = mineFork == "C2-B" ? 544 : 458;
            foreach (var e in enemies)
            {
                switch (e.Definition.id)
                {
                    case Foreman: mineBoss = e; e.NextDecisionMs = 500; break;
                    case Ore: mineRear = e; e.NextDecisionMs = 540; break;
                    case Rail: break;
                    default: throw new InvalidOperationException("Unknown mine enemy: " + e.Definition.id);
                }
            }
        }

        // Read by both the indication layer and the actual hit filter. A stopped cart has no guard.
        public bool MineShieldRaised(CombatEnemy e) => InMine && e.Definition.id == Rail && e.IsAlive &&
            (e.State == EnemyState.Approaching || e.IsWarning || e.IsAttacking);

        public bool MineLinkActive => InMine && mineBoss != null && mineRear != null &&
            mineBoss.IsAlive && mineRear.IsAlive &&
            (mineBoss.State == EnemyState.Approaching || (mineBoss.IsWarning && mineBoss.WarningProgress < 2f / 3f)) &&
            Math.Abs(mineBoss.X - mineRear.X) <= 260 && Math.Abs(mineBoss.Y - mineRear.Y) <= 34;

        private bool MineBlocked(CombatEnemy e)
        {
            if (!InMine) return false;
            bool covered = e == mineRear && MineLinkActive;
            bool guarded = MineShieldRaised(e) && action != CombatAction.Break && (X - e.X) * e.Facing >= 0;
            if (!covered && !guarded) return false;
            Emit(CombatEventType.Blocked, covered ? mineBoss.InstanceId : e.InstanceId, e.InstanceId,
                0, e.X, e.Y, covered ? "mine.link" : "mine.guard");
            return true;
        }

        // Reuse the core warning -> active -> recovery, collision and guard machinery unchanged.
        private bool TryUpdateMine(CombatEnemy e, float deltaMs)
        {
            if (!InMine || e.State != EnemyState.Approaching) return false;
            if (!e.IsAlive || deltaMs <= 0) return true;
            var a = e.Attacks[0];
            bool cart = e.Definition.id == Rail;
            float dx = X - e.X, dy = Y - e.Y;
            if (dx != 0) e.Facing = Math.Sign(dx);
            e.NextDecisionMs = Math.Max(0, e.NextDecisionMs - deltaMs);
            if (e != mineRear)
            {
                float step = e.Definition.moveSpeed * deltaMs / 1000;
                float trigger = cart ? a.rangeX - 16 : a.rangeX - e.Radius;
                if (Math.Abs(dx) > trigger)
                    e.X = Clamp(e.X + Clamp(dx, -step, step), Left + e.Radius, Right - e.Radius);
                float lateral = step * e.Definition.depthWeight;
                e.Y = Clamp(e.Y + Clamp(dy, -lateral, lateral), Back + e.DepthRadius, Front - e.DepthRadius);
                if (Math.Abs(X - e.X) > trigger || Math.Abs(Y - e.Y) > e.DepthRadius) return true;
            }
            if (e.NextDecisionMs > 0) return true;
            // Only one cart may paint or sweep a rail, even after an interruption or a delayed rejoin.
            if (cart)
                foreach (var other in enemies)
                    if (other != e && other.Definition.id == Rail && (other.IsWarning || other.IsAttacking))
                        return true;

            e.CurrentAttack = a;
            e.State = EnemyState.Warning;
            e.StateMs = 0;
            e.StateDurationMs = a.warningMs;
            e.ChargeDirection = e.Facing;
            e.ChargeAxisY = e.Y;
            e.AttackResolved = e.ChargeHitWall = false;
            // Cart target is the end of the sweep; circles use the exact ResolveArea center.
            e.TargetX = cart ? Clamp(e.X + e.Facing * a.rangeX, Left + e.Radius, Right - e.Radius)
                : e == mineRear ? X : e.X + e.Facing * (a.rangeX / 2 - e.Radius);
            e.TargetY = e == mineRear ? Y : e.Y;
            Emit(CombatEventType.EnemyWarning, e.InstanceId, null, 0, e.TargetX, e.TargetY, a.id);
            return true;
        }
    }
}
