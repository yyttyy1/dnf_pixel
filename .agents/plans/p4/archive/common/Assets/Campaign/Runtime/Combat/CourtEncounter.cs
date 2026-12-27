using System;

namespace DnfPixel.Combat
{
    public enum CourtEchoResult { None, Struck, Guarded, Escaped, Reversed }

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
        public bool Crossed { get; private set; }
        private int entry;

        // Entry and exit must both pass through the original slit. Starting in the
        // middle on materialisation or walking through a chopped panel is not a pass.
        internal bool Pass(float fromX, float fromY, float x, float y)
        {
            if (Crossed || fromX == x && fromY == y) return false;
            if (fromX <= LeftX) entry = 1;
            else if (fromX >= RightX) entry = -1;
            if (fromY < GapTop || fromY > GapBottom || y < GapTop || y > GapBottom) entry = 0;
            if (entry == 1 && x >= RightX || entry == -1 && x <= LeftX) Crossed = true;
            return Crossed;
        }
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
        public CombatEnemy CourtKeeper => keeper;
        public const float CourtShatterDuration = 1250, CourtResultDuration = 900;
        public float CourtShatterMs { get; private set; }
        private float courtResultUntil;
        private CourtEchoResult courtResult;
        public CourtEchoResult CourtResult => CourtResultMs > 0 ? courtResult : CourtEchoResult.None;
        public float CourtResultMs => Math.Max(0, courtResultUntil - ElapsedMs);
        public bool CourtMirrorGuarded(CombatEnemy e) => e.IsAlive && e.Definition.id == Mirror &&
            CourtShatterMs <= 0 && e.State != EnemyState.Recovering && e.State != EnemyState.Staggered;
        public bool CourtCoreOpen => keeper != null && keeper.IsAlive &&
            ((keeper.State == EnemyState.Recovering && (keeper.AttackSequence % 3 == 0 || courtCounter != null)) ||
             (keeper.State == EnemyState.Staggered && courtCounter != null));
        private string courtCounter;
        public string CourtCounter => CourtCoreOpen ? courtCounter : null;
        // The two clock faces are independent of the destructible sections of the gate.
        // One is the player's recorded footprint; the other is across its *original* gap.
        private const float EchoDelay = 1200;
        public const int CourtEchoRx = 80, CourtEchoRy = 39, CourtDialRx = 43, CourtDialRy = 24;
        private static readonly EnemyAttackDefinition Echo = new EnemyAttackDefinition {
            id = "court_echo", enemyId = Keeper, name = "逆时回刻", shape = "circle", damage = 86,
            rangeX = 2 * CourtEchoRx, rangeDepth = 2 * CourtEchoRy, phase = 2, warningMs = EchoDelay
        };
        public bool CourtEchoPending { get; private set; }
        public float CourtEchoX { get; private set; }
        public float CourtEchoY { get; private set; }
        public float CourtDialX { get; private set; }
        public float CourtDialY { get; private set; }
        public float CourtEchoMs => !CourtEchoPending ? 0 : Math.Max(0, keeper.StateDurationMs - keeper.StateMs +
            (keeper.IsWarning ? EchoDelay : keeper.IsAttacking ? EchoDelay - keeper.StateDurationMs : 0));
        public bool CourtOnDial => CourtEchoPending && CourtContains(X - CourtDialX, Y - CourtDialY, CourtDialRx, CourtDialRy);
        public static bool CourtContains(float x, float y, float rx, float ry) => x*x/(rx*rx) + y*y/(ry*ry) <= 1;

        private void ResetCourtCounter()
        {
            CourtEchoPending = false;
            courtResult = CourtEchoResult.None;
            courtResultUntil = CourtShatterMs = 0;
            CourtEchoX = CourtEchoY = CourtDialX = CourtDialY = 0;
            courtCounter = null;
        }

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
            ResetCourtCounter();
            // Stagger the two glints; each has exactly one decoy while warning.
            if (inCourt && EncounterId == "C4-03")
                foreach (var enemy in enemies)
                    if (enemy.InstanceId == "mirror-2") enemy.NextDecisionMs = 1100;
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
            if (owner == keeper && owner.Phase == 2)
            {
                // Leave space for a full dial even when the player hugs a screen edge.
                int side = owner.X >= X ? 1 : -1;
                if (X + side*196 > Right || X + side*196 < Left) side = -side;
                x = X + side * 80;
                CourtEchoX = X;
                CourtEchoY = Y;
                CourtDialX = X + side * 150;
                CourtEchoPending = true;
            }
            float top = nextGapUpper ? Back + 18 : Front - 18 - a.rangeDepth;
            CourtWall = new CourtGate { Owner = owner, LeftX = x - a.rangeX / 2,
                RightX = x + a.rangeX / 2, GapTop = top, GapBottom = top + a.rangeDepth };
            owner.TargetX = x;
            owner.TargetY = top + a.rangeDepth / 2;
            if (owner == keeper && CourtEchoPending) CourtDialY = owner.TargetY;
        }

        private void ResolveCourtEcho()
        {
            // Resolve from a single pre-knockback snapshot. A normal block still
            // defends the old circle but never grants the dial's counterattack.
            if (!CourtEchoPending) return;
            bool reverse = CourtOnDial;
            CourtEchoPending = false;
            courtResultUntil = ElapsedMs + CourtResultDuration;
            Emit(CombatEventType.EnemyAttack, keeper.InstanceId, null, Echo.damage, CourtEchoX, CourtEchoY, Echo.id);
            if (CourtContains(X - CourtEchoX, Y - CourtEchoY, CourtEchoRx, CourtEchoRy))
            {
                float before = Hp;
                ReceiveEnemyHit(keeper, Echo);
                courtResult = Hp < before ? CourtEchoResult.Struck : CourtEchoResult.Guarded;
                return;
            }
            courtResult = reverse ? CourtEchoResult.Reversed : CourtEchoResult.Escaped;
            if (!reverse) return;
            // The keeper is pulled back to the recorded footprint. Bring the follow-up
            // to the player rather than spending the entire opening running across the room.
            CourtWall = null;
            keeper.X = Clamp(CourtEchoX, Left + keeper.Radius, Right - keeper.Radius);
            keeper.Y = Clamp(CourtEchoY, Back + keeper.DepthRadius, Front - keeper.DepthRadius);
            keeper.Facing = CourtDialX > keeper.X ? 1 : -1;
            courtCounter = "逆转归位";
            EnemyBrain.Interrupt(keeper, 2650);
            Emit(CombatEventType.Interrupted, "player", keeper.InstanceId, 0, keeper.X, keeper.Y, Echo.id);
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
            if (wall != null && wall.Active && wall.Owner.Definition.id == Scribe && hurtMs <= 0 &&
                wall.Pass(X, Y, x, y) && Array.Exists(enemies, e => e.IsAlive && e.Definition.id == Mirror))
                CourtShatterMs = CourtShatterDuration;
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

        private void CourtPlayerHit(CombatEnemy e, float raw, ref bool landed, ref bool interrupted, ref bool blocked,
            bool intercept = false, string detail = null)
        {
            bool smash = action == CombatAction.Break || intercept;
            bool mirrorBlocks = CourtMirrorGuarded(e) && (X - e.X) * e.Facing >= 0;
            if (mirrorBlocks || (smash && e == keeper && !e.IsInterruptible && !CourtCoreOpen))
            {
                if (smash) blocked = true;
                return;
            }
            bool cut = smash && e.IsInterruptible;
            string attack = e.CurrentAttack?.id;
            int phase = e.Phase;
            float damage = Math.Min(e.Health, raw * (e == keeper && !CourtCoreOpen ? CasingMultiplier : 1));
            DamageEnemy(e, damage, detail ?? (smash ? "break" : null));
            landed = true;
            interrupted |= smash; // M1's break branch tests whether any target accepted a hit.
            if (!e.IsAlive)
            {
                if (e == keeper) ResetCourtCounter();
                if (CourtWall?.Owner == e) CourtWall = null;
                return;
            }
            if (e.Phase != phase)
            {
                // DamageEnemy already emitted EnteredPhase and applied the transition stagger.
                e.AttackSequence = 0;
                ResetCourtCounter();
                if (CourtWall != null && !CourtWall.Active && CourtWall.Owner != e)
                    EnemyBrain.Interrupt(CourtWall.Owner, 900);
                CourtWall = null;
                return;
            }
            if (!cut) return;
            float open = e.CurrentAttack.recoveryMs;
            if (e == keeper && attack == Drain) { courtCounter = "汲能中断"; open = 1550; }
            if (CourtWall?.Owner == e) CourtWall = null;
            EnemyBrain.Interrupt(e, open);
            Emit(CombatEventType.Interrupted, "player", e.InstanceId, damage, e.X, e.Y, attack);
        }

        private void AdvanceCourt(float ms)
        {
            if (!enemyAi || ms <= 0) return;
            CourtShatterMs = Math.Max(0, CourtShatterMs - ms);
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
                    if (e == keeper && CourtEchoPending) e.StateDurationMs = EchoDelay - a.activeMs;
                    if (e == keeper && courtCounter != null) e.StateDurationMs += 850;
                    e.CurrentAttack = null;
                }
                else
                {
                    if (e == keeper)
                    {
                        courtCounter = null;
                        if (CourtEchoPending)
                        {
                            ResolveCourtEcho();
                            if (e.State == EnemyState.Staggered) continue;
                        }
                    }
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
                // Close empty space decisively; still lock direction at the start of the tell.
                float pace = a.id == Arc && Math.Abs(dx) > 270 ? 3.05f : 1;
                float distance = e.Definition.moveSpeed * pace * ms / 1000;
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
                if (e == keeper && CourtEchoPending)
                    Emit(CombatEventType.EnemyWarning, e.InstanceId, null, 0, CourtEchoX, CourtEchoY, Echo.id);
                if (!wall.SealedAt(Y) || X <= wall.LeftX || X >= wall.RightX) return;
                // On materialisation, place feet on the near edge even after a perfect block.
                X = X <= e.TargetX ? wall.LeftX : wall.RightX;
                ReceiveEnemyHit(e, a);
            }
            else if (a.id == Arc)
            {
                float dx = (X - e.TargetX) * e.Facing / a.rangeX;
                float dy = (Y - e.TargetY) * 2 / a.rangeDepth;
                if (dx >= 0 && dx * dx + dy * dy <= 1)
                {
                    bool countered = (PerfectGuardActive || PerfectWard) && (e.X - X) * Facing >= -8 && hurtMs <= 0;
                    ReceiveEnemyHit(e, a);
                    if (countered) courtCounter = "弹反断针";
                }
                else if (dx < 0 && Math.Abs(X-e.X) <= 96 && Math.Abs(Y-e.Y) <= 38)
                    courtCounter = "绕背断针";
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
