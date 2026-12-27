using System;

namespace DnfPixel.Combat
{
    public enum MineResponse { None, Escaped, Jumped, Parried, Blocked, BackTurned, Scalded }

    // Single-node adapter over ChapterRoom.cs. No player input, HUD or save dependencies.
    public sealed partial class BattleSimulation
    {
        private const string MineArea = "echo_mine";
        private const string Rail = "mine_shield", Ore = "mine_slinger", Foreman = "mine_overseer";
        private CombatEnemy mineBoss, mineRear, mineLead, mineReserve;
        private int mineHammerPhase, mineOpeningPhase;
        // Only an intact chain can transmit the first shock. The two switches feed opposite rails.
        private bool mineChainCut, mineValveUsed, mineHammerLanded;
        public CombatEnemy MineForeman => mineBoss;
        public CombatEnemy MineSlinger => mineRear != null && mineRear.IsAlive ? mineRear : null;
        public MineResponse MineVentResponse { get; private set; }
        public bool MineHammerStopped => mineBoss != null && mineBoss.State == EnemyState.Staggered &&
            mineHammerPhase == mineBoss.Phase;
        private bool MineHeatCounter => MineVentResponse == MineResponse.Jumped || MineVentResponse == MineResponse.Parried;
        public const float MinePinX = 404, MineCoolRadius = 36, MineJumpClearance = 12;
        public float MinePinY => EncounterBranch == "C2-B" ? 556 : 450;
        public bool MinePinPresent => mineBoss != null && mineBoss.IsAlive && mineBoss.Phase == 1 && !mineChainCut;
        public bool MinePinLocked => MinePinPresent && (mineBoss.IsWarning || mineBoss.IsAttacking) && MineHammerCoversPin();
        public bool MineExposed => mineBoss != null && mineBoss.State == EnemyState.Staggered &&
            mineOpeningPhase == mineBoss.Phase;
        public bool MineCounterExposure => MineExposed && MineHeatCounter;
        public bool MineChainCut => mineChainCut;
        public bool MineVenting => mineBoss != null && mineBoss.IsAlive && mineBoss.CurrentAttack == mineVent;
        public bool MineInnerVent { get; private set; }
        public bool MineVentHits(float y) => MineVenting &&
            (Math.Abs(y - mineBoss.TargetY) <= MineCoolRadius) == MineInnerVent;

        // Exactly 36 px belongs to the inner rail. Don't point into a wall at the end rails.
        public int MineExitDirection
        {
            get
            {
                if (!MineVentHits(Y)) return 0;
                float aim = mineBoss.TargetY;
                if (!MineInnerVent) return Math.Sign(aim - Y);
                if (aim - MineCoolRadius <= Back) return 1;
                if (aim + MineCoolRadius >= Front) return -1;
                return Y < aim ? -1 : 1;
            }
        }

        // The original hammer still locks an ellipse. The second-phase blow reuses its locked
        // depth. The first exhaust tests the lane occupied at the start of its tell. No tracking
        // during the tell; subsequent blows alternate the valves so the pattern is learnable.
        private readonly EnemyAttackDefinition mineVent = new EnemyAttackDefinition {
            id = "mine_vent", enemyId = Foreman, name = "铜轨泄压", shape = "mine_rails", phase = 2,
            warningMs = 960, activeMs = 175, recoveryMs = 1110, damage = 45, interruptible = false
        };

        private bool InMine => encounter?.areaId == MineArea;

        private void BeginMineRoom()
        {
            mineBoss = mineRear = mineLead = mineReserve = null;
            mineHammerPhase = mineOpeningPhase = 0;
            MineVentResponse = MineResponse.None;
            mineChainCut = mineValveUsed = MineInnerVent = mineHammerLanded = false;
            if (!InMine) return;
            if (EncounterId == "C2-03") Y = EncounterBranch == "C2-B" ? 544 : 458;
            foreach (var e in enemies)
            {
                switch (e.Definition.id)
                {
                    case Foreman: mineBoss = e; e.NextDecisionMs = 500; break;
                    case Ore: mineRear = e; e.NextDecisionMs = 540; break;
                    case Rail:
                        if (mineLead == null || Math.Abs(e.Y - Y) < Math.Abs(mineLead.Y - Y))
                        { mineReserve = mineLead; mineLead = e; }
                        else mineReserve = e;
                        break;
                    default: throw new InvalidOperationException("Unknown mine enemy: " + e.Definition.id);
                }
            }
        }

        // Read by both the indication layer and the actual hit filter. A stopped cart has no guard.
        public bool MineShieldRaised(CombatEnemy e) => InMine && e.Definition.id == Rail && e.IsAlive &&
            (e.State == EnemyState.Approaching || e.IsWarning || e.IsAttacking);

        public bool MineShieldFacingPlayer(CombatEnemy e) => MineShieldRaised(e) && (X - e.X) * e.Facing >= 0;

        // The rear worker is first. Once he falls, point to an opening rather than the next shield face.
        public CombatEnemy MinePriority
        {
            get
            {
                if (MineSlinger != null) return MineLinkActive ? null : mineRear;
                if (mineReserve != null && mineReserve.IsAlive && !MineShieldFacingPlayer(mineReserve)) return mineReserve;
                if (mineLead != null && mineLead.IsAlive && !MineShieldFacingPlayer(mineLead)) return mineLead;
                return null;
            }
        }

        public bool MineLinkActive => MinePinPresent && mineRear != null &&
            mineBoss.IsAlive && mineRear.IsAlive &&
            (mineBoss.State == EnemyState.Approaching || (mineBoss.IsWarning && mineBoss.WarningProgress < 2f / 3f)) &&
            Math.Abs(mineBoss.X - mineRear.X) <= 260 && Math.Abs(mineBoss.Y - mineRear.Y) <= 34;

        private bool MineBlocked(CombatEnemy e, bool intercept = false, bool preview = false)
        {
            if (!InMine) return false;
            bool covered = e == mineRear && MineLinkActive;
            bool guarded = MineShieldFacingPlayer(e) && action != CombatAction.Break && !intercept;
            if (!covered && !guarded) return false;
            if (preview) return true;
            Emit(CombatEventType.Blocked, covered ? mineBoss.InstanceId : e.InstanceId, e.InstanceId,
                0, e.X, e.Y, covered ? "mine.link" : "mine.guard");
            return true;
        }

        private bool MineHammerCoversPin()
        {
            // Same foot-space ellipse as ResolveArea. No aiming after the warning starts.
            var hammer = mineBoss.Attacks[0];
            float dx = (MinePinX - mineBoss.TargetX) / (hammer.rangeX * .5f + 12);
            float dy = (MinePinY - mineBoss.TargetY) / (hammer.rangeDepth * .5f + 10);
            return dx * dx + dy * dy <= 1;
        }

        private void OpenMineFurnace(bool fromPin)
        {
            if (fromPin)
            {
                mineChainCut = true;
                if (mineRear != null && mineRear.IsAlive) EnemyBrain.Interrupt(mineRear, 1840);
            }
            float recoil = Math.Min(mineBoss.Health, mineBoss.MaxHealth * (fromPin ? .06f : .08f));
            string detail = fromPin ? "mine.pin" : "mine.recoil";
            DamageEnemy(mineBoss, recoil, detail);
            Emit(CombatEventType.WallStunned, mineBoss.InstanceId, null, recoil, mineBoss.X, mineBoss.Y, detail);
            if (!mineBoss.IsAlive) return;
            mineOpeningPhase = mineBoss.Phase;
            EnemyBrain.Interrupt(mineBoss, fromPin ? 2500 : 2220);
        }

        // Called before EnemyBrain.Update. The first recovery tick follows the complete hammer
        // impact. A break, phase transition or death cancels the combo before it can start.
        private bool AdvanceForeman(CombatEnemy e, float ms)
        {
            if (e.State != EnemyState.Staggered) mineOpeningPhase = 0;
            if (!e.IsWarning && e.State != EnemyState.Staggered) mineHammerPhase = 0;
            bool afterHammer = mineHammerLanded && e.State == EnemyState.Recovering;
            mineHammerLanded = e.IsAttacking && e.CurrentAttack == e.Attacks[0];
            if (afterHammer)
            {
                if (MinePinPresent && MineHammerCoversPin())
                {
                    OpenMineFurnace(true);
                    return true;
                }
                if (e.Phase == 2)
                {
                    MineInnerVent = mineValveUsed ? !MineInnerVent : Math.Abs(Y - e.TargetY) <= MineCoolRadius;
                    mineValveUsed = true;
                    e.State = EnemyState.Warning;
                    e.CurrentAttack = mineVent;
                    e.StateDurationMs = mineVent.warningMs;
                    MineVentResponse = MineResponse.None;
                    e.StateMs = 0;
                    e.AttackResolved = false;
                    Emit(CombatEventType.EnemyWarning, e.InstanceId, null, 0, e.TargetX, e.TargetY, mineVent.id);
                    return true;
                }
            }
            if (!MineVenting || !e.IsAttacking) return false;
            // Let the standard warning clock emit EnemyAttack. Resolve this lane pattern once,
            // respecting the player's existing facing, guard, iframes, armour and jump arc.
            if (!e.AttackResolved)
            {
                e.AttackResolved = true;
                // Latch the one actual response. Walking or turning during the steam tail
                // must never change a miss into a counter or a parry into a miss.
                if (!MineVentHits(Y)) MineVentResponse = MineResponse.Escaped;
                else if (JumpHeight >= MineJumpClearance) MineVentResponse = MineResponse.Jumped;
                else
                {
                    bool facing = (e.X - X) * Facing >= -8;
                    MineVentResponse = Summon?.Phased == true ? MineResponse.Escaped :
                        Summon?.Ward > 0 ? (facing && PerfectWard ? MineResponse.Parried : MineResponse.Blocked) :
                        !GuardActive ? MineResponse.Scalded : !facing ? MineResponse.BackTurned :
                        PerfectGuardActive ? MineResponse.Parried : MineResponse.Blocked;
                    ReceiveEnemyHit(e, mineVent, facing);
                }
            }
            e.StateMs += ms;
            if (e.StateMs >= e.StateDurationMs)
            {
                e.CurrentAttack = null;
                if (MineHeatCounter) OpenMineFurnace(false);
                else
                {
                    e.State = EnemyState.Recovering;
                    e.StateMs = 0;
                    e.StateDurationMs = mineVent.recoveryMs;
                }
            }
            return true;
        }

        // Reuse the core warning -> active -> recovery, collision and guard machinery unchanged.
        private bool TryUpdateMine(CombatEnemy e, float deltaMs)
        {
            if (!InMine) return false;
            if (!e.IsAlive || deltaMs <= 0) return true;
            if (e == mineBoss && AdvanceForeman(e, deltaMs)) return true;
            if (e.State != EnemyState.Approaching) return false;
            var a = e.Attacks[0];
            bool cart = e.Definition.id == Rail;
            // Entering from the low switch makes the lower cart lead. The reserve holds
            // a different track until the lead sweeps through or the player breaks it.
            bool paired = cart && mineReserve != null && mineLead.IsAlive && mineReserve.IsAlive;
            if (paired && e == mineReserve && !MineShieldRaised(mineLead))
                (mineLead, mineReserve) = (mineReserve, mineLead);
            bool hold = paired && e == mineReserve;
            float dx = X - e.X, dy = Y - e.Y;
            if (hold)
            {
                float track = mineLead.IsWarning || mineLead.IsAttacking ? mineLead.TargetY : Y;
                dy = (track < (Back + Front) / 2 ? Front - e.DepthRadius : Back + e.DepthRadius) - e.Y;
            }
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
                if (hold || Math.Abs(X - e.X) > trigger || Math.Abs(Y - e.Y) > e.DepthRadius) return true;
            }
            if (e.NextDecisionMs > 0) return true;
            // Only one cart may paint or sweep a rail, even after an interruption or a delayed rejoin.
            if (cart)
                foreach (var other in enemies)
                    if (other != e && other.Definition.id == Rail && (other.IsWarning || other.IsAttacking))
                        return true;

            e.CurrentAttack = a;
            if (e == mineBoss)
            {
                mineHammerPhase = e.Phase;
                MineVentResponse = MineResponse.None;
            }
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
