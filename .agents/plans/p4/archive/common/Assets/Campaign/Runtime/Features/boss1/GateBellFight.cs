using System;

namespace DnfPixel.Combat
{
    public enum GateBellStep { None, Lure, Locked, Quake, Exposed }

    public sealed partial class BattleSimulation
    {
        // Only the chapter fight has a suspended bell. The legacy training room
        // uses exactly the same actor but must retain its original move order.
        private CombatEnemy bellKeeper;
        private int bellNextTurn;
        private float bellAimMs;
        private const float BellTrackMs = 820, BellOpeningMs = 2100;
        public const float BellLaneHalf = 24, BellFissureHalf = 72;
        public GateBellStep BellStep { get; private set; }
        public float BellX { get; private set; }
        public float BellY { get; private set; }
        public bool BellPreview => bellKeeper != null && bellKeeper.Phase == 1 && BellY > 0;
        public bool BellAligned => bellKeeper != null && Math.Abs(bellKeeper.Y - BellY) <= BellLaneHalf;
        public float BellFissureX { get; private set; }
        public float BellTimerMs
        {
            get
            {
                if (bellKeeper == null || BellStep == GateBellStep.None) return 0;
                float remaining = Math.Max(0, bellKeeper.StateDurationMs - bellKeeper.StateMs);
                if (BellStep == GateBellStep.Lure)
                    return bellAimMs + (bellKeeper.State == EnemyState.Staggered ? remaining : 0);
                return remaining;
            }
        }

        partial void ResetBoss1()
        {
            BellStep = GateBellStep.None;
            bellKeeper = enemyAi && EncounterId == "C1-04" ?
                Array.Find(enemies, e => e.Definition.id == "gatekeeper") : null;
            bellNextTurn = 0;
            BellX = BellY = BellFissureX = bellAimMs = 0;
        }

        partial void StepBoss1(float ms)
        {
            var e = bellKeeper;
            if (e == null) return;
            if (!e.IsAlive || Hp <= 0) { BellStep = GateBellStep.None; return; }
            if (ms <= 0) return; // Same clock as enemy movement, including hitstop.
            // Show a stable gold lane before half HP. No turn, collision or
            // interruption until phase two. A burst past both thresholds works too.
            if (e.Phase < 2 && e.Health > e.MaxHealth * .75f) return;
            if (BellY == 0)
                BellY = Y >= (Back + Front) * .5f ? Y - 46 : Y + 46;
            if (e.Phase < 2)
            {
                PlaceBell(e, X < e.X ? -1 : 1, config.EnemyAttack("gate_wall_charge"));
                return;
            }
            switch (BellStep)
            {
                case GateBellStep.None:
                    // Half HP announces the first bell while the phase stagger is
                    // still visible. Leave at least two ordinary moves between bells.
                    if (e.AttackSequence < bellNextTurn ||
                        (e.State != EnemyState.Approaching && !(bellNextTurn == 0 && e.State == EnemyState.Staggered))) return;
                    if (bellNextTurn != 0)
                        BellY = Y >= (Back + Front) * .5f ? Back + 36 : Front - 36;
                    // First lure: 240 ms brace + 480 ms tracking, then the full red tell.
                    bellAimMs = bellNextTurn == 0 ? 480 : BellTrackMs;
                    BellStep = GateBellStep.Lure;
                    goto case GateBellStep.Lure;
                case GateBellStep.Lure:
                    // Approach normally, but shadow the player's depth at a faster
                    // pace. There is no moving damage zone after the warning locks.
                    int dir = X < e.X ? -1 : 1;
                    var charge = config.EnemyAttack("gate_wall_charge");
                    PlaceBell(e, dir, charge);
                    if (e.State == EnemyState.Staggered) return;
                    e.NextDecisionMs = ms + 1;
                    e.Y += Clamp(Y - e.Y, -ms * .25f, ms * .25f);
                    bellAimMs -= ms;
                    if (bellAimMs > 0) return;
                    e.Facing = e.ChargeDirection = dir;
                    e.ChargeAxisY = e.Y;
                    BellWarn(e, charge, charge.warningMs);
                    BellStep = GateBellStep.Locked;
                    break;
                case GateBellStep.Locked:
                    // A real wall hit still goes through EnemyBrain's original
                    // WallStunned receipt. Never mint one for a free-standing bell.
                    if (e.IsAttacking && BellAligned &&
                        (e.X - BellX) * e.ChargeDirection >= 0)
                    {
                        EnemyBrain.Interrupt(e, BellOpeningMs);
                        Mp = Math.Min(MaxMp, Mp + 25);
                        chase?.ClearCooldown();
                        Emit(CombatEventType.Interrupted, "world.gate_chime", e.InstanceId,
                            0, e.X, e.Y, "gate_wall_charge");
                        BellStep = GateBellStep.Exposed;
                    }
                    else if (e.State == EnemyState.Recovering)
                    {
                        // A clean miss stamps a second, vertical fault into the
                        // ground. Its position is sampled once, never re-targeted.
                        BellFissureX = X;
                        e.TargetX = e.X;
                        e.TargetY = e.Y;
                        e.Facing = X < e.X ? -1 : 1;
                        BellWarn(e, config.EnemyAttack("gate_slam"), 960);
                        BellStep = GateBellStep.Quake;
                    }
                    else if (e.State == EnemyState.Staggered) EndBell(e); // Break, tower bell or actual wall.
                    break;
                case GateBellStep.Quake:
                    if (e.IsAttacking && !e.AttackResolved)
                    {
                        // The two silhouettes form one attack, even in the overlap.
                        // Consume its slot before EnemyBrain processes the same tick.
                        e.AttackResolved = true;
                        if (JumpHeight < 8)
                        {
                            if (Math.Abs(X - BellFissureX) <= BellFissureHalf) ReceiveEnemyHit(e, e.CurrentAttack);
                            else ResolveArea(e, e.CurrentAttack);
                        }
                    }
                    if (!e.IsAttacking && !e.IsWarning) EndBell(e);
                    break;
                case GateBellStep.Exposed:
                    if (e.State != EnemyState.Staggered) EndBell(e);
                    break;
            }
        }

        private void PlaceBell(CombatEnemy e, int dir, EnemyAttackDefinition charge)
        {
            float edge = dir < 0 ? Left + e.Radius : Right - e.Radius;
            float distance = Math.Abs(edge - e.X);
            // StepBoss1 runs before the sweep. Reserve more than one tick (5.17 px)
            // ahead of the wall, so an aligned bell always intercepts first.
            BellX = distance <= charge.speed * charge.activeMs / 1000f
                ? e.X + dir * Math.Max(0, distance - 16) : e.X + dir * 196;
        }

        private void BellWarn(CombatEnemy e, EnemyAttackDefinition attack, float durationMs)
        {
            e.CurrentAttack = attack;
            e.State = EnemyState.Warning;
            e.StateMs = 0;
            e.StateDurationMs = durationMs;
            e.AttackResolved = e.ChargeHitWall = false;
            e.AttackSequence++;
            Emit(CombatEventType.EnemyWarning, e.InstanceId, null, 0, e.X, e.Y, attack.id);
        }

        private void EndBell(CombatEnemy e)
        {
            BellStep = GateBellStep.None;
            bellNextTurn = e.AttackSequence + 2;
        }
    }
}
