using System;

namespace DnfPixel.Combat
{
    // 敌人的移动、预警、判定和恢复全部推进同一份状态，表现层不另算碰撞。
    internal static class EnemyBrain
    {
        public delegate bool ChargeResolver(CombatEnemy enemy, EnemyAttackDefinition attack,
            float fromX, float toX);
        public delegate bool AreaResolver(CombatEnemy enemy, EnemyAttackDefinition attack);

        internal static void Update(CombatEnemy enemy, float playerX, float playerY, float deltaMs,
            ChargeResolver resolveCharge, AreaResolver resolveArea, Action<CombatEnemy, EnemyAttackDefinition> onWarning,
            Action<CombatEnemy, EnemyAttackDefinition> onAttack, Action<CombatEnemy, EnemyAttackDefinition> onWall)
        {
            if (!enemy.IsAlive || deltaMs <= 0) return;

            switch (enemy.State)
            {
                case EnemyState.Approaching:
                    Approach(enemy, playerX, playerY, deltaMs);
                    if (enemy.IsWarning) onWarning?.Invoke(enemy, enemy.CurrentAttack);
                    break;
                case EnemyState.Warning:
                    AdvanceWarning(enemy, deltaMs, onAttack);
                    break;
                case EnemyState.Attacking:
                    AdvanceAttack(enemy, deltaMs, resolveCharge, resolveArea, onWall);
                    break;
                case EnemyState.Recovering:
                    enemy.StateMs += deltaMs;
                    if (enemy.StateMs >= enemy.StateDurationMs)
                        EnterApproaching(enemy, enemy.Definition.kind == "boss" ? 260 : 180);
                    break;
                case EnemyState.Staggered:
                    enemy.StateMs += deltaMs;
                    if (enemy.StateMs >= enemy.StateDurationMs)
                        EnterApproaching(enemy, 120);
                    break;
            }
        }

        private static void Approach(CombatEnemy enemy, float playerX, float playerY, float deltaMs)
        {
            enemy.NextDecisionMs = Math.Max(0, enemy.NextDecisionMs - deltaMs);
            float dx = playerX - enemy.X;
            float dy = playerY - enemy.Y;

            switch (enemy.Definition.kind)
            {
                case "thrower":
                    ApproachThrower(enemy, dx, dy, deltaMs);
                    break;
                case "watcher":
                    ApproachWatcher(enemy, dx, dy, deltaMs);
                    break;
                default:
                    ApproachBoss(enemy, dx, dy, deltaMs);
                    break;
            }

            if (enemy.NextDecisionMs > 0) return;
            dx = playerX - enemy.X;
            dy = playerY - enemy.Y;
            var attack = ChooseAttack(enemy, dx, dy);
            if (attack != null) BeginWarning(enemy, attack, playerX, playerY);
        }

        private static void ApproachWatcher(CombatEnemy enemy, float dx, float dy, float deltaMs)
        {
            if (Math.Abs(dx) > 235)
                enemy.X = Move(enemy.X, dx, enemy.Definition.moveSpeed * deltaMs / 1000f,
                    BattleSimulation.Left + enemy.Radius, BattleSimulation.Right - enemy.Radius);
            if (Math.Abs(dy) > 30)
                enemy.Y = Move(enemy.Y, dy, enemy.Definition.moveSpeed * enemy.Definition.depthWeight * deltaMs / 1000f,
                    BattleSimulation.Back + 18, BattleSimulation.Front - 18);
            enemy.Facing = Math.Sign(dx) == 0 ? enemy.Facing : Math.Sign(dx);
        }

        private static void ApproachThrower(CombatEnemy enemy, float dx, float dy, float deltaMs)
        {
            float distance = Math.Abs(dx);
            if (distance < 255)
                enemy.X = Move(enemy.X, -dx, enemy.Definition.moveSpeed * deltaMs / 1000f,
                    BattleSimulation.Left + enemy.Radius, BattleSimulation.Right - enemy.Radius);
            else if (distance > 520)
                enemy.X = Move(enemy.X, dx, enemy.Definition.moveSpeed * deltaMs / 1000f,
                    BattleSimulation.Left + enemy.Radius, BattleSimulation.Right - enemy.Radius);

            float playerY = enemy.Y + dy;
            float preferredY = playerY < 503 ? playerY + 92 : playerY - 92;
            if (Math.Abs(preferredY - enemy.Y) > 12)
                enemy.Y = Move(enemy.Y, preferredY - enemy.Y,
                    enemy.Definition.moveSpeed * enemy.Definition.depthWeight * deltaMs / 1000f,
                    BattleSimulation.Back + 18, BattleSimulation.Front - 18);
            enemy.Facing = Math.Sign(dx) == 0 ? enemy.Facing : Math.Sign(dx);
        }

        private static void ApproachBoss(CombatEnemy enemy, float dx, float dy, float deltaMs)
        {
            if (Math.Abs(dx) > 205)
                enemy.X = Move(enemy.X, dx, enemy.Definition.moveSpeed * deltaMs / 1000f,
                    BattleSimulation.Left + enemy.Radius, BattleSimulation.Right - enemy.Radius);
            if (Math.Abs(dy) > 36)
                enemy.Y = Move(enemy.Y, dy, enemy.Definition.moveSpeed * enemy.Definition.depthWeight * deltaMs / 1000f,
                    BattleSimulation.Back + 18, BattleSimulation.Front - 18);
            enemy.Facing = Math.Sign(dx) == 0 ? enemy.Facing : Math.Sign(dx);
        }

        private static EnemyAttackDefinition ChooseAttack(CombatEnemy enemy, float dx, float dy)
        {
            EnemyAttackDefinition close = null, charge = null, wall = null;
            foreach (var attack in enemy.Attacks)
            {
                if (attack.phase > enemy.Phase) continue;
                if (attack.id == "gate_slam") close = attack;
                else if (attack.wallStun) wall = attack;
                else charge = attack;
            }

            if (enemy.Definition.kind == "thrower")
                return Math.Abs(dx) >= 255 && Math.Abs(dx) <= 520 && Math.Abs(dy) <= 125 ? charge : null;
            if (enemy.Definition.kind == "watcher")
                return Math.Abs(dx) <= 350 && Math.Abs(dy) <= 44 ? charge : null;

            if (Math.Abs(dy) > 58) return null;
            if (enemy.Phase >= 2 && wall != null)
            {
                int turn = enemy.AttackSequence % 3;
                if (turn == 0) return wall;
                if (turn == 2 && close != null && Math.Abs(dx) <= close.rangeX) return close;
                return charge ?? wall;
            }
            if (enemy.AttackSequence % 3 == 1 && close != null && Math.Abs(dx) <= close.rangeX)
                return close;
            return charge != null && Math.Abs(dx) <= charge.rangeX ? charge : null;
        }

        private static void BeginWarning(CombatEnemy enemy, EnemyAttackDefinition attack,
            float playerX, float playerY)
        {
            enemy.CurrentAttack = attack;
            enemy.State = EnemyState.Warning;
            enemy.StateMs = 0;
            enemy.StateDurationMs = attack.warningMs;
            enemy.AttackResolved = false;
            enemy.ChargeHitWall = false;
            enemy.ChargeDirection = Math.Sign(playerX - enemy.X);
            if (enemy.ChargeDirection == 0) enemy.ChargeDirection = enemy.Facing == 0 ? -1 : enemy.Facing;
            enemy.ChargeAxisY = enemy.Y;
            if (attack.shape == "circle")
            {
                enemy.TargetX = attack.id == "gate_slam" ? enemy.X : playerX;
                enemy.TargetY = attack.id == "gate_slam" ? enemy.Y : playerY;
            }
            enemy.Facing = enemy.ChargeDirection;
            // 锁定预警即占用本轮，破势、敲铃或转阶段打断时不回退。
            enemy.AttackSequence++;
        }

        private static void AdvanceWarning(CombatEnemy enemy, float deltaMs,
            Action<CombatEnemy, EnemyAttackDefinition> onAttack)
        {
            enemy.StateMs += deltaMs;
            if (enemy.StateMs < enemy.StateDurationMs) return;
            enemy.State = EnemyState.Attacking;
            enemy.StateMs = 0;
            enemy.StateDurationMs = enemy.CurrentAttack.activeMs;
            enemy.AttackResolved = false;
            onAttack?.Invoke(enemy, enemy.CurrentAttack);
        }

        private static void AdvanceAttack(CombatEnemy enemy, float deltaMs,
            ChargeResolver resolveCharge, AreaResolver resolveArea, Action<CombatEnemy, EnemyAttackDefinition> onWall)
        {
            float step = Math.Min(deltaMs, Math.Max(0, enemy.StateDurationMs - enemy.StateMs));
            var attack = enemy.CurrentAttack;
            if (attack.shape == "line")
            {
                float oldX = enemy.X;
                float direction = enemy.ChargeDirection == 0 ? -1 : enemy.ChargeDirection;
                float nextX = enemy.X + direction * attack.speed * step / 1000f;
                float minX = BattleSimulation.Left + enemy.Radius;
                float maxX = BattleSimulation.Right - enemy.Radius;
                bool hitWall = nextX <= minX || nextX >= maxX;
                nextX = Math.Max(minX, Math.Min(maxX, nextX));
                enemy.X = nextX;

                if (!enemy.AttackResolved && resolveCharge != null &&
                    resolveCharge(enemy, attack, oldX, nextX))
                    enemy.AttackResolved = true;

                if (hitWall && attack.wallStun && !enemy.ChargeHitWall)
                {
                    enemy.ChargeHitWall = true;
                    enemy.State = EnemyState.Staggered;
                    enemy.StateMs = 0;
                    enemy.StateDurationMs = 1400;
                    enemy.AttackResolved = true;
                    enemy.CurrentAttack = null;
                    onWall?.Invoke(enemy, attack);
                    return;
                }
            }
            else if (!enemy.AttackResolved)
            {
                enemy.AttackResolved = true;
                resolveArea?.Invoke(enemy, attack);
            }

            enemy.StateMs += deltaMs;
            if (enemy.StateMs >= enemy.StateDurationMs)
            {
                enemy.State = EnemyState.Recovering;
                enemy.StateMs = 0;
                enemy.StateDurationMs = attack.recoveryMs;
                enemy.CurrentAttack = null;
            }
        }

        internal static void Interrupt(CombatEnemy enemy, float staggerMs)
        {
            enemy.State = EnemyState.Staggered;
            enemy.StateMs = 0;
            enemy.StateDurationMs = Math.Max(1, staggerMs);
            enemy.AttackResolved = true;
            enemy.CurrentAttack = null;
            enemy.ChargeHitWall = false;
        }

        private static void EnterApproaching(CombatEnemy enemy, float delayMs)
        {
            enemy.State = EnemyState.Approaching;
            enemy.StateMs = enemy.StateDurationMs = 0;
            enemy.CurrentAttack = null;
            enemy.NextDecisionMs = delayMs;
        }

        private static float Move(float value, float toward, float maxStep, float min, float max)
        {
            if (Math.Abs(toward) <= maxStep) return Math.Max(min, Math.Min(max, value + toward));
            return Math.Max(min, Math.Min(max, value + Math.Sign(toward) * maxStep));
        }
    }
}
