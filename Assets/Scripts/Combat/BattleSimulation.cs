using System;
using System.Collections.Generic;

namespace DnfPixel.Combat
{
    // Unity 无关的规则核心。所有坐标均为美术像素、左上原点、脚底锚点。
    public sealed class BattleSimulation
    {
        public const float TickMs = CombatFrameClock.TickMs;
        public const float Width = 1194, Height = 672;
        public const float Left = 68, Right = Width - 68, Back = 424, Front = 582;
        public const float PlayerMaxHp = 100, PlayerMaxMp = 100;
        public const int RoomCount = 3;
        public const float JumpDurationMs = 560f;
        public const float JumpPeakPixels = 48f;

        private readonly CombatConfig config;
        private readonly Queue<CombatEvent> events = new Queue<CombatEvent>();
        private readonly bool enemyAi;
        private readonly SkillTimeline basic, chase, @break, guard;
        private readonly CombatBuild build;
        private readonly float[] actionBufferMs = new float[5];
        private CombatEnemy[] enemies = Array.Empty<CombatEnemy>();
        private CombatAction action;
        private float chaseWindowMs, hurtMs, transitionMs, jumpRemainingMs, jumpBufferMs;
        private bool chaseLunged, breakRefund;
        private bool empoweredBreak;
        private float breakDamageScale = 1f;

        public BattlePhase Phase { get; private set; }
        public int Room { get; private set; }
        public float ElapsedMs { get; private set; }
        public float X { get; private set; }
        public float Y { get; private set; }
        public int Facing { get; private set; }
        public float Hp { get; private set; }
        public float Mp { get; private set; }
        public float HurtMs => hurtMs;
        public bool Walking { get; private set; }
        public bool IsJumping => jumpRemainingMs > 0;
        public float JumpHeight => !IsJumping ? 0 :
            (float)Math.Sin(Math.PI * (1 - jumpRemainingMs / JumpDurationMs)) * JumpPeakPixels;
        public CombatAction Action => action;
        public CombatEnemy[] Enemies => enemies;
        public bool Finished => Phase == BattlePhase.Completed || Phase == BattlePhase.Defeated;
        public bool RoomActive => Phase == BattlePhase.Fighting;
        public float BasicCooldownMs => basic.CooldownMs;
        public float ChaseCooldownMs => chase == null ? 0 : chase.CooldownMs;
        public float BreakCooldownMs => @break == null ? 0 : @break.CooldownMs;
        public float GuardCooldownMs => guard == null ? 0 : guard.CooldownMs;
        public float MaxHp => build.maxHp;
        public float MaxMp => build.maxMp;
        public float AttackScale => build.attackScale;
        public float DamageReductionPercent => build.damageReductionPercent;
        public float DamageTakenPercent => build.damageTakenPercent;
        public float CooldownScale => build.cooldownScale;
        public bool EmpoweredBreakReady => empoweredBreak;
        public CombatBuild Build => build.Clone();
        public string SegmentId => ActiveTimeline?.SegmentId;
        public float ActionProgress => ActiveTimeline == null ? 0 : ActiveTimeline.SegmentProgress;
        public bool GuardActive => action == CombatAction.Guard && guard != null && guard.IsCasting &&
            (guard.SegmentId == "perfect" || guard.SegmentId == "guard");
        public bool PerfectGuardActive => action == CombatAction.Guard && guard != null && guard.IsCasting &&
            guard.SegmentId == "perfect";
        public string CurrentRoomName => Room == 0 ? "巡山偶教学" : Room == 1 ? "抛石偶组合" : "双阶段守门人";

        private SkillTimeline ActiveTimeline
        {
            get
            {
                switch (action)
                {
                    case CombatAction.BasicAttack: return basic;
                    case CombatAction.Chase: return chase;
                    case CombatAction.Break: return @break;
                    case CombatAction.Guard: return guard;
                    default: return null;
                }
            }
        }

        public BattleSimulation(CombatConfig configuration, bool enableEnemyAi = true, CombatBuild combatBuild = null)
        {
            config = configuration ?? throw new ArgumentNullException(nameof(configuration));
            enemyAi = enableEnemyAi;
            build = (combatBuild ?? new CombatBuild()).Clone();
            basic = new SkillTimeline(config, "swordsman_basic_attack");
            chase = FindTimeline("swordsman_chase");
            @break = FindTimeline("swordsman_break");
            guard = FindTimeline("swordsman_guard");
            // 第二包会接上敌人 AI；此骨架先保持敌人不可行动，用于固定 tick 与状态重置回归。
            ResetRun();
        }

        public void ResetRun()
        {
            events.Clear();
            Room = 0;
            ElapsedMs = 0;
            Hp = MaxHp;
            Mp = MaxMp;
            ResetCooldowns();
            BeginRoom();
        }

        public void RetryRoom()
        {
            events.Clear();
            Hp = MaxHp;
            Mp = MaxMp;
            ResetCooldowns();
            BeginRoom();
        }

        public void StartRoom(int room)
        {
            if (room < 0 || room >= RoomCount) throw new ArgumentOutOfRangeException(nameof(room));
            events.Clear();
            Room = room;
            Hp = MaxHp;
            Mp = MaxMp;
            ResetCooldowns();
            BeginRoom();
        }

        public bool TryDrainEvent(out CombatEvent result) => events.TryDequeue(out result);

        // M3 钟楼旧门路线的一次性场景机关：只打断当前首领招式，不增加永久攻击或改变普通入口。
        public bool RingBell()
        {
            if (Room != RoomCount - 1 || Phase != BattlePhase.Fighting) return false;
            bool rang = false;
            foreach (var enemy in enemies)
            {
                if (!enemy.IsAlive || enemy.Definition.kind != "boss") continue;
                if (enemy.CurrentAttack == null ||
                    (enemy.State != EnemyState.Warning && enemy.State != EnemyState.Attacking)) continue;
                string interrupted = enemy.CurrentAttack == null ? null : enemy.CurrentAttack.id;
                EnemyBrain.Interrupt(enemy, 1800);
                Emit(CombatEventType.Interrupted, "world.bell", enemy.InstanceId, 0,
                    enemy.X, enemy.Y, interrupted ?? "bell");
                rang = true;
            }
            return rang;
        }

        // 打开设置或暂停时丢弃未消费短按和空中状态；不重置冷却、生命或敌人。
        public void ClearPendingInput()
        {
            jumpRemainingMs = 0;
            jumpBufferMs = 0;
            Array.Clear(actionBufferMs, 0, actionBufferMs.Length);
        }

        public void Tick(CombatCommand command)
        {
            if (Finished) return;
            ElapsedMs += TickMs;
            if (Phase == BattlePhase.RoomCleared)
            {
                transitionMs -= TickMs;
                if (transitionMs <= 0)
                {
                    if (Room + 1 >= RoomCount)
                    {
                        Phase = BattlePhase.Completed;
                        Emit(CombatEventType.Victory, "player", null, 0, X, Y);
                    }
                    else
                    {
                        Room++;
                        BeginRoom();
                    }
                }
                return;
            }
            if (Phase != BattlePhase.Fighting) return;

            // 当前版本只有左右朝向；方向一接触就转向，攻击与防守始终读取这个值。
            if (command.Horizontal != 0) Facing = command.Horizontal;
            Buffer(command);
            TryStartBufferedJump();
            TryStartBufferedAction(command);
            float activeMs = AdvancePlayer(TickMs);
            if (jumpRemainingMs > 0)
                jumpRemainingMs = Math.Max(0, jumpRemainingMs - activeMs);
            hurtMs = Math.Max(0, hurtMs - activeMs);
            chaseWindowMs = Math.Max(0, chaseWindowMs - activeMs);
            AgeBuffers(activeMs);
            if (hurtMs > 0)
            {
                Walking = false;
                UpdateEnemies(0);
                return;
            }

            bool canMove = action == CombatAction.None || ActiveTimeline.MoveAllowed;
            Walking = canMove && (command.Horizontal != 0 || command.Depth != 0);
            if (Walking)
            {
                if (command.Horizontal != 0) Facing = command.Horizontal;
                float dt = activeMs * (command.Horizontal != 0 && command.Depth != 0 ? .707107f : 1);
                X = Clamp(X + command.Horizontal * dt * .29f, Left, Right);
                Y = Clamp(Y + command.Depth * dt * .17f, Back, Front);
            }

            UpdateEnemies(activeMs);
            CheckRoom();
        }

        private void BeginRoom()
        {
            Phase = BattlePhase.Fighting;
            X = 280;
            Y = 500;
            Facing = 1;
            action = CombatAction.None;
            Walking = false;
            hurtMs = chaseWindowMs = transitionMs = 0;
            jumpRemainingMs = 0;
            jumpBufferMs = 0;
            chaseLunged = breakRefund = false;
            empoweredBreak = false;
            breakDamageScale = 1f;
            Array.Clear(actionBufferMs, 0, actionBufferMs.Length);
            foreach (var timeline in AllTimelines()) timeline.CancelCurrent();
            if (Room == 0)
                enemies = new[] { Enemy("watcher_guard", 760, 500, "watcher-1") };
            else if (Room == 1)
                enemies = new[] {
                    Enemy("stone_thrower", 850, 448, "thrower-1"),
                    Enemy("stone_thrower", 760, 560, "thrower-2")
                };
            else enemies = new[] { Enemy("gatekeeper", 830, 500, "gatekeeper-1") };
        }

        private CombatEnemy Enemy(string id, float x, float y, string instanceId)
        {
            var definition = config.Enemy(id);
            var attacks = new EnemyAttackDefinition[definition.attacks.Length];
            for (int i = 0; i < attacks.Length; i++)
                attacks[i] = config.EnemyAttack(definition.attacks[i]);
            return new CombatEnemy(definition, attacks, instanceId, x, y);
        }

        private SkillTimeline FindTimeline(string id)
        {
            foreach (var skill in config.skills ?? Array.Empty<SkillDefinition>())
                if (skill.id == id) return new SkillTimeline(config, id);
            return null;
        }

        private SkillTimeline[] AllTimelines()
        {
            var result = new List<SkillTimeline>(4);
            if (basic != null) result.Add(basic);
            if (chase != null) result.Add(chase);
            if (@break != null) result.Add(@break);
            if (guard != null) result.Add(guard);
            return result.ToArray();
        }

        private void ResetCooldowns()
        {
            action = CombatAction.None;
            Walking = false;
            hurtMs = chaseWindowMs = transitionMs = 0;
            jumpRemainingMs = 0;
            jumpBufferMs = 0;
            chaseLunged = breakRefund = false;
            empoweredBreak = false;
            breakDamageScale = 1f;
            Array.Clear(actionBufferMs, 0, actionBufferMs.Length);
            foreach (var timeline in AllTimelines()) timeline.Reset();
        }

        private void Buffer(CombatCommand command)
        {
            if (command.BasicAttack) actionBufferMs[(int)CombatAction.BasicAttack] = 140;
            if (command.Chase) actionBufferMs[(int)CombatAction.Chase] = 140;
            if (command.Break) actionBufferMs[(int)CombatAction.Break] = 180;
            if (command.Guard) actionBufferMs[(int)CombatAction.Guard] = 90;
            if (command.Jump && !IsJumping) jumpBufferMs = 120;
        }

        private void AgeBuffers(float ms)
        {
            for (int i = 0; i < actionBufferMs.Length; i++)
                actionBufferMs[i] = Math.Max(0, actionBufferMs[i] - ms);
            jumpBufferMs = Math.Max(0, jumpBufferMs - ms);
        }

        private void TryStartBufferedJump()
        {
            if (hurtMs > 0 || IsJumping || action != CombatAction.None || jumpBufferMs <= 0) return;
            jumpRemainingMs = JumpDurationMs;
            jumpBufferMs = 0;
        }

        private void TryStartBufferedAction(CombatCommand command)
        {
            if (hurtMs > 0 || IsJumping) return;
            if (action == CombatAction.None)
            {
                if (actionBufferMs[(int)CombatAction.Chase] > 0 && chaseWindowMs > 0 &&
                    chase != null) StartChase();
                else if (actionBufferMs[(int)CombatAction.Break] > 0 && Mp >= 25 &&
                         @break != null && TryStart(@break))
                    StartAction(CombatAction.Break, 25);
                else if (actionBufferMs[(int)CombatAction.Guard] > 0 &&
                         guard != null && TryStart(guard))
                    StartAction(CombatAction.Guard, 0);
                else if (actionBufferMs[(int)CombatAction.BasicAttack] > 0 && TryStart(basic))
                    StartAction(CombatAction.BasicAttack, 0);
            }
            else if (action == CombatAction.BasicAttack &&
                     actionBufferMs[(int)CombatAction.Chase] > 0 && chaseWindowMs > 0)
                StartChase();
            else if (action == CombatAction.BasicAttack && actionBufferMs[(int)CombatAction.BasicAttack] > 0 &&
                     basic.TryStart(build.cooldownScale))
            {
                actionBufferMs[(int)CombatAction.BasicAttack] = 0;
                Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, "basic");
            }
        }

        private bool TryStart(SkillTimeline timeline) => timeline.TryStart(build.cooldownScale);

        private void StartAction(CombatAction next, float mpCost)
        {
            action = next;
            actionBufferMs[(int)next] = 0;
            if (next == CombatAction.Chase) chaseLunged = false;
            if (next == CombatAction.Break) breakRefund = false;
            if (next == CombatAction.Break)
            {
                breakDamageScale = 1f + (empoweredBreak
                    ? Math.Max(0, build.perfectBlockBreakBonusPercent) / 100f : 0);
                empoweredBreak = false;
            }
            Mp = Math.Max(0, Mp - mpCost);
            Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, next.ToString());
            if (next == CombatAction.BasicAttack) Emit(CombatEventType.Swing, "player");
        }

        private void StartChase()
        {
            if (chase == null) return;
            if (action == CombatAction.BasicAttack) basic.CancelCurrent();
            if (!chase.TryStart(build.cooldownScale)) return;
            StartAction(CombatAction.Chase, 20);
            chaseWindowMs = 0;
        }

        private float AdvancePlayer(float deltaMs)
        {
            var current = ActiveTimeline;
            float active = deltaMs;
            foreach (var timeline in AllTimelines())
            {
                if (ReferenceEquals(timeline, current)) continue;
                timeline.Advance(deltaMs, null);
            }
            if (current != null)
            {
                string previousSegment = current.SegmentId;
                active = current.Advance(deltaMs, ResolvePlayerHit);
                if (ReferenceEquals(current, chase) && previousSegment != "strike" &&
                    current.SegmentId == "strike" && !chaseLunged)
                {
                    chaseLunged = true;
                    X = Clamp(X + Facing * 90, Left, Right);
                }
                if (!current.IsCasting)
                {
                    if (action == CombatAction.Break && breakRefund)
                    {
                        Mp = Math.Min(MaxMp, Mp + 25);
                        @break.ClearCooldown();
                        breakRefund = false;
                    }
                    action = CombatAction.None;
                    Walking = false;
                }
            }
            return active;
        }

        private bool ResolvePlayerHit(SkillEvent hit)
        {
            bool landed = false;
            float centerX = X + Facing * hit.offset[0];
            float reach = hit.size[0] * .5f;
            float damage = hit.damage * Math.Max(0, build.attackScale);
            if (action == CombatAction.Break) damage *= breakDamageScale;
            bool interrupted = false, blockedBreak = false;
            foreach (var enemy in enemies)
            {
                if (!enemy.IsAlive || Math.Abs(Y - enemy.Y) > 32) continue;
                if (Math.Abs(centerX - enemy.X) > reach + enemy.Radius) continue;
                if (action == CombatAction.Break)
                {
                    if (enemy.Definition.kind == "boss" && !enemy.IsInterruptible)
                    {
                        blockedBreak = true;
                        continue;
                    }
                    string interruptedAttack = enemy.CurrentAttack == null ? null : enemy.CurrentAttack.id;
                    DamageEnemy(enemy, Math.Min(damage, enemy.Health), "break");
                    if (enemy.IsAlive)
                    {
                        EnemyBrain.Interrupt(enemy, enemy.Definition.kind == "watcher" ? 1100 : 900);
                        Emit(CombatEventType.Interrupted, "player", enemy.InstanceId, damage,
                            enemy.X, enemy.Y, interruptedAttack);
                    }
                    interrupted = landed = true;
                }
                else
                {
                    DamageEnemy(enemy, Math.Min(damage, enemy.Health), null);
                    landed = true;
                }
            }
            if (action == CombatAction.Break && !interrupted)
            {
                if (blockedBreak)
                {
                    breakRefund = true;
                    Emit(CombatEventType.BreakFailed, "player", null, 0, X, Y, "armored");
                }
                return false;
            }
            if (landed)
            {
                Emit(CombatEventType.Hit, "player", null, damage, X, Y, action.ToString());
                if (action == CombatAction.BasicAttack)
                {
                    float restore = 8 + Math.Max(0, build.basicHitMpBonus);
                    if (MaxHp > 0 && Hp * 100f / MaxHp >= build.highHpThresholdPercent)
                        restore += Math.Max(0, build.basicHitHighHpBonus);
                    Mp = Math.Min(MaxMp, Mp + restore);
                    chaseWindowMs = 450;
                }
                else if (action == CombatAction.Chase)
                {
                    chase.RefundCooldown(build.chaseHitCooldownRefundMs);
                }
            }
            return landed;
        }

        private void DamageEnemy(CombatEnemy enemy, float damage, string detail)
        {
            if (!enemy.IsAlive || damage <= 0) return;
            enemy.Damage = damage;
            enemy.Health = Math.Max(0, enemy.Health - damage);
            enemy.FlashMs = 320;
            if (enemy.Health <= 0)
            {
                enemy.State = EnemyState.Dead;
                enemy.StateMs = enemy.StateDurationMs = 0;
                Emit(CombatEventType.EnemyDied, "player", enemy.InstanceId, damage, enemy.X, enemy.Y, detail);
                return;
            }
            if (enemy.Definition.kind == "boss" && !enemy.PhaseChanged &&
                enemy.Health <= enemy.MaxHealth * enemy.Definition.phaseThreshold)
            {
                enemy.PhaseChanged = true;
                enemy.Phase = 2;
                EnemyBrain.Interrupt(enemy, 900);
                Emit(CombatEventType.EnteredPhase, enemy.InstanceId, "player", 0, enemy.X, enemy.Y, "2");
            }
        }

        private void UpdateEnemies(float deltaMs)
        {
            foreach (var enemy in enemies)
            {
                enemy.FlashMs = Math.Max(0, enemy.FlashMs - deltaMs);
                if (!enemyAi) continue;
                EnemyBrain.Update(enemy, X, Y, deltaMs, ResolveCharge, ResolveArea,
                    (item, attack) => Emit(CombatEventType.EnemyWarning, item.InstanceId, null,
                        0, item.X, item.Y, attack.id),
                    (item, attack) => Emit(CombatEventType.EnemyAttack, item.InstanceId, null,
                        attack.damage, item.X, item.Y, attack.id),
                    (item, attack) => Emit(CombatEventType.WallStunned, item.InstanceId, null,
                        0, item.X, item.Y, attack.id));
            }
        }

        private bool ResolveCharge(CombatEnemy enemy, EnemyAttackDefinition attack, float fromX, float toX)
        {
            float low = Math.Min(fromX, toX) - enemy.Radius;
            float high = Math.Max(fromX, toX) + enemy.Radius;
            if (X < low || X > high) return false;
            if (Math.Abs(Y - enemy.ChargeAxisY) > attack.rangeDepth * .5f + 12) return false;
            bool fromFront = -enemy.ChargeDirection * Facing > 0;
            ReceiveEnemyHit(enemy, attack, fromFront);
            return true;
        }

        private bool ResolveArea(CombatEnemy enemy, EnemyAttackDefinition attack)
        {
            if (attack.id == "thrower_stone")
            {
                bool hit = Math.Abs(X - enemy.TargetX) <= attack.rangeX * .5f + 10 &&
                           Math.Abs(Y - enemy.TargetY) <= attack.rangeDepth * .5f + 8;
                if (hit) ReceiveEnemyHit(enemy, attack);
                return hit;
            }

            float dx = (X - enemy.TargetX) / (attack.rangeX * .5f + 12);
            float dy = (Y - enemy.TargetY) / (attack.rangeDepth * .5f + 10);
            bool inside = dx * dx + dy * dy <= 1;
            if (inside) ReceiveEnemyHit(enemy, attack);
            return inside;
        }

        private void ReceiveEnemyHit(CombatEnemy enemy, EnemyAttackDefinition attack, bool? frontOverride = null)
        {
            if (hurtMs > 0 || Hp <= 0) return;
            bool fromFront = frontOverride ?? (enemy.X - X) * Facing >= -8;
            if (GuardActive && fromFront)
            {
                if (PerfectGuardActive)
                {
                    Mp = Math.Min(MaxMp, Mp + 25);
                    if (build.perfectBlockBreakBonusPercent > 0) empoweredBreak = true;
                    Emit(CombatEventType.PerfectBlocked, "player", enemy.InstanceId, 0, X, Y, attack.id);
                }
                else
                {
                    Mp = Math.Min(MaxMp, Mp + 10);
                    Emit(CombatEventType.Blocked, "player", enemy.InstanceId, 0, X, Y, attack.id);
                }
                return;
            }

            float taken = Math.Max(1, attack.damage *
                (1f + Math.Max(-50, build.damageTakenPercent) / 100f) *
                (1f - Math.Clamp(build.damageReductionPercent, 0, 90) / 100f));
            Hp = Math.Max(0, Hp - taken);
            hurtMs = 360;
            int away = Math.Sign(X - enemy.X);
            if (away == 0) away = -enemy.Facing;
            X = Clamp(X + away * 34, Left, Right);
            Emit(CombatEventType.PlayerHurt, enemy.InstanceId, "player", attack.damage, X, Y, attack.id);
        }

        private void CheckRoom()
        {
            if (Hp <= 0 && Phase == BattlePhase.Fighting)
            {
                Phase = BattlePhase.Defeated;
                Emit(CombatEventType.Defeated, "enemy", "player", 0, X, Y);
                return;
            }
            if (RoomActive && EnemiesRemaining() == 0 && action == CombatAction.None)
            {
                Phase = BattlePhase.RoomCleared;
                transitionMs = 850;
                Emit(CombatEventType.RoomCleared, null, null, 0, X, Y, Room.ToString());
            }
        }

        private int EnemiesRemaining()
        {
            int remaining = 0;
            foreach (var enemy in enemies) if (enemy.IsAlive) remaining++;
            return remaining;
        }

        private void Emit(CombatEventType type, string source = null, string target = null, float damage = 0,
            float x = 0, float y = 0, string detail = null)
        {
            events.Enqueue(new CombatEvent(type, source, target, damage, x, y, detail));
        }

        private static float Clamp(float value, float min, float max) =>
            Math.Max(min, Math.Min(max, value));
    }
}
