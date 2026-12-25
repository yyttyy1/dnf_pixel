using System;

namespace DnfPixel.Combat
{
    // Preview and live collision use the same world-space edges. Only the feet anchor matters.
    public sealed class CourtGate
    {
        public CombatEnemy Owner { get; internal set; }
        public float LeftX { get; internal set; }
        public float RightX { get; internal set; }
        public float GapTop { get; internal set; }
        public float GapBottom { get; internal set; }
        public bool Upper { get; internal set; } = true;
        public bool Lower { get; internal set; } = true;
        public float LifeMs { get; internal set; }
        public bool Active => LifeMs > 0;
        public bool SealedAt(float y) => (Upper && y < GapTop) || (Lower && y > GapBottom);
    }

    public sealed partial class BattleSimulation
    {
        private const string Mirror = "court_mirror", Scribe = "court_scribe", Keeper = "court_keeper";
        private const string Arc = "court_arc", Drain = "court_drain", Seal = "court_seal";
        private const float GateLifeMs = 2020, DrainMp = 40, CasingMultiplier = .45f;
        private bool inCourt, nextGapUpper;
        private string courtRoute;
        private CombatEnemy keeper;
        public CourtGate CourtWall { get; private set; }
        public bool CourtCoreOpen => keeper != null && keeper.IsAlive &&
            keeper.State == EnemyState.Recovering && keeper.AttackSequence % 3 == 0;

        // Never mutate a running room if the selection is invalid.
        private void SetCourtRoute(string nodeId, string branch)
        {
            if (nodeId == "C4-03" && branch != "C4-A" && branch != "C4-B")
                throw new ArgumentException("C4-03 needs C4-A or C4-B", nameof(branch));
            courtRoute = nodeId == "C4-03" ? branch : null;
        }

        private void ResetCourt()
        {
            inCourt = encounter?.areaId == "moon_court";
            if (!inCourt) courtRoute = null;
            nextGapUpper = courtRoute != "C4-B";
            keeper = inCourt ? Array.Find(enemies, e => e.Definition.id == Keeper) : null;
            CourtWall = null;
            // Stagger the two glints; each has exactly one decoy while warning.
            if (inCourt && EncounterId == "C4-03") enemies[2].NextDecisionMs = 1100;
        }

        // The illusory copy has no health, collision, MP yield, death event or room-clear vote.
        public bool CourtReflection(CombatEnemy mirror, out float x, out float y)
        {
            x = y = 0;
            if (!inCourt || mirror == null || mirror.Definition.id != Mirror || !mirror.IsWarning ||
                mirror.AttackResolved || Array.IndexOf(enemies, mirror) < 0) return false;
            x = mirror.X;
            y = mirror.Y < (Back + Front) / 2 ? mirror.Y + 72 : mirror.Y - 72;
            return true;
        }

        private void PreviewCourtGate(CombatEnemy owner, EnemyAttackDefinition a)
        {
            float x = Clamp((owner.X + X) * .5f, Left + 72, Right - 72);
            float top = nextGapUpper ? Back + 18 : Front - 18 - a.rangeDepth;
            CourtWall = new CourtGate { Owner = owner, LeftX = x - a.rangeX / 2,
                RightX = x + a.rangeX / 2, GapTop = top, GapBottom = top + a.rangeDepth };
            owner.TargetX = x;
            owner.TargetY = top + a.rangeDepth / 2;
        }

        // All position writes (walk, chase, knockback) finish here. Check the swept interval
        // so even the instant 90 px chase cannot tunnel through an intact 24 px wall.
        private void CourtMove(float x, float y)
        {
            var wall = CourtWall;
            if (wall != null && wall.Active && wall.SealedAt(y))
            {
                if (X <= wall.LeftX && x > wall.LeftX) x = wall.LeftX;
                else if (X >= wall.RightX && x < wall.RightX) x = wall.RightX;
                else if (X > wall.LeftX && X < wall.RightX)
                    y = Clamp(y, wall.Upper ? wall.GapTop : Back, wall.Lower ? wall.GapBottom : Front);
            }
            X = x;
            Y = y;
        }

        private void StrikeCourtProps(float center, float reach)
        {
            foreach (var e in enemies)
                if (CourtReflection(e, out float x, out float y) && Math.Abs(center - x) <= reach + e.Radius &&
                    Math.Abs(Y - y) <= 32) e.AttackResolved = true;
            var w = CourtWall;
            if (w == null || !w.Active || center + reach < w.LeftX || center - reach > w.RightX) return;
            if (Y - 32 <= w.GapTop) w.Upper = false;
            if (Y + 32 >= w.GapBottom) w.Lower = false;
            if (!w.Upper && !w.Lower) CourtWall = null;
        }

        private void CourtPlayerHit(CombatEnemy e, float raw, ref bool landed, ref bool interrupted, ref bool blocked)
        {
            bool smash = action == CombatAction.Break;
            bool mirrorBlocks = e.Definition.id == Mirror && e.State != EnemyState.Recovering &&
                e.State != EnemyState.Staggered && (X - e.X) * e.Facing >= 0;
            if (mirrorBlocks || (smash && e == keeper && !e.IsInterruptible && !CourtCoreOpen))
            {
                if (smash) blocked = true;
                return;
            }
            bool cut = smash && e.IsInterruptible;
            string attack = e.CurrentAttack?.id;
            int phase = e.Phase;
            float damage = Math.Min(e.Health, raw * (e == keeper && !CourtCoreOpen ? CasingMultiplier : 1));
            DamageEnemy(e, damage, smash ? "break" : null);
            landed = true;
            interrupted |= smash; // M1's break branch tests whether any target accepted a hit.
            if (!e.IsAlive)
            {
                if (CourtWall?.Owner == e) CourtWall = null;
                return;
            }
            if (e.Phase != phase)
            {
                // DamageEnemy already emitted EnteredPhase and applied the transition stagger.
                e.AttackSequence = 0;
                if (CourtWall != null && !CourtWall.Active && CourtWall.Owner != e)
                    EnemyBrain.Interrupt(CourtWall.Owner, 900);
                CourtWall = null;
                return;
            }
            if (!cut) return;
            float open = e.CurrentAttack.recoveryMs;
            if (CourtWall?.Owner == e) CourtWall = null;
            EnemyBrain.Interrupt(e, open);
            Emit(CombatEventType.Interrupted, "player", e.InstanceId, damage, e.X, e.Y, attack);
        }

        private void AdvanceCourt(float ms)
        {
            if (!enemyAi || ms <= 0) return;
            if (CourtWall != null && CourtWall.Active)
            {
                CourtWall.LifeMs -= ms;
                if (CourtWall.LifeMs <= 0) CourtWall = null;
            }
            foreach (var e in enemies)
            {
                e.FlashMs = Math.Max(0, e.FlashMs - ms);
                if (!e.IsAlive) continue;
                if (e.State == EnemyState.Approaching)
                {
                    ApproachCourt(e, ms);
                    continue;
                }
                e.StateMs += ms;
                if (e.StateMs < e.StateDurationMs) continue;
                e.StateMs = 0;
                var a = e.CurrentAttack;
                if (e.IsWarning)
                {
                    e.State = EnemyState.Attacking;
                    e.StateDurationMs = a.activeMs;
                    Emit(CombatEventType.EnemyAttack, e.InstanceId, null, a.damage, e.TargetX, e.TargetY, a.id);
                    ResolveCourt(e, a);
                    e.AttackResolved = true;
                }
                else if (e.IsAttacking)
                {
                    e.State = EnemyState.Recovering;
                    // Seal is the long slot in the table. Swap recovery slots along with the
                    // reversed order: in phase 2 the full opening follows the arc, not the gate.
                    e.StateDurationMs = e == keeper ? e.Attacks[(e.AttackSequence - 1) % 3].recoveryMs : a.recoveryMs;
                    e.CurrentAttack = null;
                }
                else
                {
                    e.State = EnemyState.Approaching;
                    e.StateDurationMs = 0;
                }
            }
        }

        private void ApproachCourt(CombatEnemy e, float ms)
        {
            int slot = e == keeper ? e.AttackSequence % 3 : 0;
            var a = e.Attacks[e.Phase == 2 ? 2 - slot : slot];
            if (a.shape == "court_wall" && CourtWall != null) return;
            if (e.Definition.id == Scribe && keeper != null && keeper.IsAlive)
            {
                // Reserve the last opening for free damage even if the scribe is still alive.
                if (!keeper.IsWarning || keeper.CurrentAttack.id != (keeper.Phase == 1 ? Arc : Drain)) return;
            }
            if (e.NextDecisionMs > 0) { e.NextDecisionMs -= ms; return; }
            float dx = X - e.X, dy = Y - e.Y;
            if (dx != 0) e.Facing = Math.Sign(dx);
            if (a.id == Arc || e.Definition.id == Mirror)
            {
                float distance = e.Definition.moveSpeed * ms / 1000;
                bool moveX = Math.Abs(dx) > (a.id == Arc ? 155 : 220);
                bool moveY = Math.Abs(dy) > 32;
                if (moveX) e.X = Clamp(e.X + Math.Sign(dx) * distance, Left + e.Radius, Right - e.Radius);
                if (moveY) e.Y = Clamp(e.Y + Math.Sign(dy) * distance * e.Definition.depthWeight,
                    Back + e.DepthRadius, Front - e.DepthRadius);
                if (moveX || moveY) return;
            }
            e.CurrentAttack = a;
            e.State = EnemyState.Warning;
            e.StateMs = 0;
            e.StateDurationMs = a.warningMs;
            e.AttackResolved = false;
            e.AttackSequence++;
            e.TargetX = a.id == Arc ? e.X : X;
            e.TargetY = a.id == Arc ? e.Y : Y;
            if (a.shape == "court_wall") PreviewCourtGate(e, a);
            Emit(CombatEventType.EnemyWarning, e.InstanceId, null, 0, e.TargetX, e.TargetY, a.id);
        }

        private void ResolveCourt(CombatEnemy e, EnemyAttackDefinition a)
        {
            if (a.shape == "court_wall")
            {
                var wall = CourtWall;
                wall.LifeMs = GateLifeMs;
                nextGapUpper = !nextGapUpper;
                if (!wall.SealedAt(Y) || X <= wall.LeftX || X >= wall.RightX) return;
                // On materialisation, place feet on the near edge even after a perfect block.
                X = X <= e.TargetX ? wall.LeftX : wall.RightX;
                ReceiveEnemyHit(e, a);
            }
            else if (a.id == Arc)
            {
                float dx = (X - e.TargetX) * e.Facing / a.rangeX;
                float dy = (Y - e.TargetY) * 2 / a.rangeDepth;
                if (dx >= 0 && dx * dx + dy * dy <= 1) ReceiveEnemyHit(e, a);
            }
            else
            {
                float before = Hp;
                ResolveArea(e, a);
                if (a.id == Drain && Hp < before) Mp = Math.Max(0, Mp - DrainMp);
            }
        }
    }
}
