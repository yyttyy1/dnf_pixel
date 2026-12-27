using System;
using System.Collections.Generic;

namespace DnfPixel.Combat
{
    // Unity 无关的规则核心。所有坐标均为美术像素、左上原点、脚底锚点。
    public sealed partial class BattleSimulation
    {
        public const float TickMs = CombatFrameClock.TickMs;
        public const float Width = 1194, Height = 672;
        public const float Left = 68, Right = Width - 68, Back = 424, Front = 582;
        public const float PlayerMaxHp = 100, PlayerMaxMp = 100;
        public const int RoomCount = 3;
        public const float JumpDurationMs = 560f;
        public const float JumpPeakPixels = 48f;
        public const float WindJumpMs = 800, WindPeakPixels = 104;
        public const int WindLife = 960, WindRest = 1680, CrossingRest = 480, LinkTicks = 54;
        public int WindTicks { get; private set; }
        public int WindCooldown { get; private set; }
        public bool Windborne { get; private set; }
        public int Crossing { get; private set; }
        public int CrossingTick { get; private set; }
        public int CrossingCooldown { get; private set; }
        public int LinkRemaining { get; private set; }
        public int CrossingLength => Crossing == 3 ? 36 : 27;
        public bool Traversing => action == CombatAction.Traverse;
        private readonly HashSet<CombatEnemy> crossingHits = new HashSet<CombatEnemy>();
        private int crossingBuffer, crossingStop, pendingX, pendingY, stepX, stepY;

        partial void ResetBoss1();
        partial void StepBoss1(float ms);

        private readonly CombatConfig config;
        private readonly Queue<CombatEvent> events = new Queue<CombatEvent>();
        private readonly bool enemyAi;
        private readonly SkillTimeline basic, chase, @break, guard;
        private readonly SkillTimeline[] timelines;
        private readonly CombatBuild build;
        private readonly float[] actionBufferMs = new float[(int)CombatAction.Guard + 1];
        private const string ParryId = "swordsman_parry";
        private sealed class EquippedSkill
        {
            public readonly SkillDefinition Definition;
            public readonly SkillTimeline Timeline;
            public readonly float BufferMs;
            public float RemainingMs;

            public EquippedSkill(CombatConfig config, string id)
            {
                Definition = config.Skill(id);
                Timeline = new SkillTimeline(config, id);
                BufferMs = BufferDuration(id);
            }
        }
        private readonly List<EquippedSkill> equipped = new List<EquippedSkill>(3);
        private EquippedSkill casting;
        private bool perfectBlocked;
        private float parryWindowMs;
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
            (float)Math.Sin(Math.PI * (1 - jumpRemainingMs / (Windborne ? WindJumpMs : JumpDurationMs))) *
                (Windborne ? WindPeakPixels : JumpPeakPixels);
        public CombatAction Action => action;
        public string EquippedSkillId => casting?.Definition.id;
        public CombatEnemy[] Enemies => enemies;
        public bool Finished => Phase == BattlePhase.Completed || Phase == BattlePhase.Defeated;
        public bool RoomActive => Phase == BattlePhase.Fighting;
        public float BasicCooldownMs => basic.CooldownMs;
        public float ChaseCooldownMs => chase == null ? 0 : chase.CooldownMs;
        public bool CanChase => RoomActive && Hp > 0 && hurtMs <= 0 && !IsJumping &&
            (action == CombatAction.None || action == CombatAction.BasicAttack) &&
            chaseWindowMs > 0 && chase != null && Mp >= chase.MpCost &&
            chase.CooldownMs <= 0 && EnemiesRemaining() > 0;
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
        public string SegmentId => Traversing ? CrossingTick <= 5 ? "windup" : CrossingTick <= 19 ? "strike" : "recovery" : ActiveTimeline?.SegmentId;
        public float ActionProgress => Traversing ? CrossingTick <= 5 ? CrossingTick / 5f :
            CrossingTick <= 19 ? (CrossingTick - 5) / 14f : (CrossingTick - 19f) / (CrossingLength - 19) :
            ActiveTimeline == null ? 0 : ActiveTimeline.SegmentProgress;
        public bool GuardActive => action == CombatAction.Guard && guard != null && guard.IsCasting &&
            (guard.SegmentId == "perfect" || guard.SegmentId == "guard");
        public bool PerfectGuardActive => action == CombatAction.Guard && guard != null && guard.IsCasting &&
            guard.SegmentId == "perfect";
        public string CurrentRoomName => encounter != null ? encounter.name : Room == 0 ? "巡山偶教学" : Room == 1 ? "抛石偶组合" : "双阶段守门人";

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
                    case CombatAction.EquippedSkill: return casting.Timeline;
                    default: return null;
                }
            }
        }

        public BattleSimulation(CombatConfig configuration, bool enableEnemyAi = true, CombatBuild combatBuild = null,
            string[] equippedSkillIds = null)
        {
            config = configuration ?? throw new ArgumentNullException(nameof(configuration));
            enemyAi = enableEnemyAi;
            build = (combatBuild ?? new CombatBuild()).Clone();
            basic = new SkillTimeline(config, "swordsman_basic_attack");
            chase = FindTimeline("swordsman_chase");
            @break = FindTimeline("swordsman_break");
            guard = FindTimeline("swordsman_guard");
            // 只接受整备时锁定的有序快照；跳过空槽，不留外部数组引用。
            if (equippedSkillIds != null && equippedSkillIds.Length > 3)
                throw new ArgumentException("At most three extra slots", nameof(equippedSkillIds));
            for (int i = 0; i < (equippedSkillIds?.Length ?? 0); i++)
            {
                string id = equippedSkillIds[i];
                if (string.IsNullOrEmpty(id)) continue;
                if (GetSkillAvailability(id) != SkillAvailability.NotEquipped)
                    throw new ArgumentException($"Unknown, locked or duplicate skill: {id}", nameof(equippedSkillIds));
                if (SummonPact.ChoiceSlot(id) >= 0) summonSlots[i] = id;
                else equipped.Add(new EquippedSkill(config, id));
            }
            timelines = AllTimelines();
            ResetRun();
        }

        private static float BufferDuration(string id)
        {
            switch (id)
            {
                case ParryId: return 90;
                case "swordsman_skyfall": return 180;
                case SwordForms.Lift:
                case SwordForms.Arc:
                case "swordsman_whirlwind":
                case "swordsman_edge_storm": return 140;
                default: return 0;
            }
        }

        public SkillAvailability GetSkillAvailability(string id)
        {
            int choice = SummonPact.ChoiceSlot(id);
            if (choice >= 0) return SummonAvailability(choice);
            if (BufferDuration(id) == 0) return SkillAvailability.Unknown;
            if (build.HasUnlockedSkill("summoner_basic") || !build.HasUnlockedSkill(id)) return SkillAvailability.Locked;
            foreach (var slot in equipped)
                if (slot.Definition.id == id) return Availability(slot);
            return SkillAvailability.NotEquipped;
        }

        public float GetSkillCooldownMs(string id)
        {
            int choice = SummonPact.ChoiceSlot(id);
            if (choice >= 0) return Summon == null ? 0 : Summon.ChoiceTimers[choice] * TickMs;
            foreach (var slot in equipped)
                if (slot.Definition.id == id) return slot.Timeline.CooldownMs;
            return 0;
        }

        private SkillAvailability Availability(EquippedSkill slot)
        {
            if (!RoomActive || Hp <= 0) return SkillAvailability.Inactive;
            if (action != CombatAction.None || IsJumping || hurtMs > 0) return SkillAvailability.Busy;
            if (slot.Timeline.CooldownMs > 0) return SkillAvailability.Cooldown;
            if (Mp < slot.Definition.mp) return SkillAvailability.LowMp;
            if (slot.Definition.id == ParryId && parryWindowMs <= 0) return SkillAvailability.NeedsPerfectBlock;
            return SkillAvailability.Ready;
        }

        private void ClearParry()
        {
            perfectBlocked = false;
            parryWindowMs = 0;
        }

        public void ResetRun()
        {
            events.Clear();
            encounter = null;
            Room = 0;
            ElapsedMs = 0;
            Hp = MaxHp;
            Mp = MaxMp;
            ResetCooldowns();
            BeginRoom();
        }

        public void RetryRoom()
        {
            if (encounter != null) ElapsedMs = 0;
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
            encounter = null;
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
            Summon?.CancelHolds();
            ClearParry();
            foreach (var slot in equipped) slot.RemainingMs = 0;
            jumpRemainingMs = 0;
            jumpBufferMs = 0;
            Windborne = false;
            crossingBuffer = 0;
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
                    if (encounter != null || Room + 1 >= RoomCount)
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

            // 末敌倒地后继续推进顿帧和收招，但不能再消费短按或接下一段普攻。
            bool hasTargets = EnemiesRemaining() > 0;
            TickMobility();
            if (Summon != null && hasTargets) command = SummonInput(command);
            if (hasTargets)
            {
                // 当前版本只有左右朝向；方向一接触就转向，攻击与防守始终读取这个值。
                if (!Traversing && command.Horizontal != 0 && !SwordForms.Includes(EquippedSkillId)) Facing = command.Horizontal;
                QueueMobility(command);
                Buffer(command);
                if (!Traversing)
                {
                    TryStartBufferedJump();
                    TryCrossing();
                    if (!Traversing) TryStartBufferedAction();
                    if (!Traversing && (action != CombatAction.None || IsJumping)) CloseLink();
                }
            }
            float activeMs = AdvancePlayer(TickMs);
            bool crossed = Traversing;
            if (crossed && !AdvanceCrossing()) activeMs = 0;
            if (jumpRemainingMs > 0)
            {
                jumpRemainingMs = Math.Max(0, jumpRemainingMs - activeMs);
                if (!IsJumping) Windborne = false;
            }
            hurtMs = Math.Max(0, hurtMs - activeMs);
            chaseWindowMs = Math.Max(0, chaseWindowMs - activeMs);
            AgeBuffers(activeMs);
            if (hurtMs > 0)
            {
                Walking = false;
                UpdateEnemies(0);
                return;
            }

            bool canMove = !crossed && (action == CombatAction.None || ActiveTimeline.MoveAllowed);
            Walking = hasTargets && canMove && (command.Horizontal != 0 || command.Depth != 0);
            if (Walking)
            {
                if (command.Horizontal != 0) Facing = command.Horizontal;
                float dt = activeMs * (command.Horizontal != 0 && command.Depth != 0 ? .707107f : 1);
                CourtMove(Clamp(X + command.Horizontal * dt * .29f, Left, Right),
                    Clamp(Y + command.Depth * dt * .17f, Back, Front));
            }

            UpdateEnemies(activeMs);
            CheckRoom();
        }

        private void BeginRoom()
        {
            if (Summon != null)
            {
                DismissSummons();
                Summon = new SummonPact(summonGear);
            }
            Phase = BattlePhase.Fighting;
            X = 280;
            Y = 500;
            Facing = 1;
            action = CombatAction.None;
            Walking = false;
            hurtMs = chaseWindowMs = transitionMs = 0;
            casting = null;
            ClearPendingInput();
            chaseLunged = breakRefund = false;
            empoweredBreak = false;
            breakDamageScale = 1f;
            foreach (var timeline in timelines) timeline.CancelCurrent();
            if (encounter != null) enemies = SpawnEncounter();
            else if (Room == 0)
                enemies = new[] { Enemy("watcher_guard", 760, 500, "watcher-1") };
            else if (Room == 1)
                enemies = new[] {
                    Enemy("stone_thrower", 850, 448, "thrower-1"),
                    Enemy("stone_thrower", 760, 560, "thrower-2")
                };
            else enemies = new[] { Enemy("gatekeeper", 830, 500, "gatekeeper-1") };
            BeginMineRoom();
            InitializeRift();
            ResetCourt();
            WindTicks = WindCooldown = Crossing = CrossingTick = CrossingCooldown = LinkRemaining = crossingStop = 0;
            crossingHits.Clear();
            ResetBoss1();
        }

        private void TickMobility()
        {
            if (WindTicks > 0) WindTicks--;
            if (WindCooldown > 0) WindCooldown--;
            if (CrossingCooldown > 0) CrossingCooldown--;
            if (crossingBuffer > 0) crossingBuffer--;
            if (LinkRemaining > 0 && --LinkRemaining == 0) FinishCrossing();
        }

        private void QueueMobility(CombatCommand command)
        {
            if (command.Updraft && WindCooldown == 0 && hurtMs <= 0)
            {
                WindTicks = WindLife;
                WindCooldown = WindRest;
                Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, "updraft");
            }
            if (!command.Traverse || hurtMs > 0 || CrossingCooldown > 0 || Crossing == 3) return;
            if (Traversing && CrossingTick < 7) return;
            // 缓存按下瞬间的方向，允许先按再松开；不能把第一段的移动方向带到下一段。
            pendingX = command.TraverseX;
            pendingY = command.TraverseY;
            crossingBuffer = Traversing ? 32 : 13;
        }

        private void TryCrossing()
        {
            if (crossingBuffer == 0 || action != CombatAction.None || IsJumping || hurtMs > 0 || CrossingCooldown > 0) return;
            if (Crossing == 0)
            {
                if (Mp < 12) { crossingBuffer = 0; return; }
                Mp -= 12;
            }
            ClearParry();
            Crossing++;
            crossingBuffer = crossingStop = LinkRemaining = CrossingTick = 0;
            crossingHits.Clear();
            stepX = pendingX == 0 && pendingY == 0 ? Facing : pendingX;
            stepY = pendingY;
            if (stepX != 0) Facing = stepX;
            action = CombatAction.Traverse;
            Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, "crossing_" + Crossing);
        }

        private void CloseLink()
        {
            if (LinkRemaining > 0) FinishCrossing();
        }

        private void FinishCrossing()
        {
            if (Traversing) action = CombatAction.None;
            LinkRemaining = Crossing = CrossingTick = crossingStop = crossingBuffer = 0;
            CrossingCooldown = CrossingRest;
            crossingHits.Clear();
        }

        private bool AdvanceCrossing()
        {
            if (crossingStop > 0) { crossingStop--; return false; }
            CrossingTick++;
            if (CrossingTick > 5 && CrossingTick <= 19)
            {
                float speed = Crossing == 3 ? 12 : 10;
                if (stepX != 0 && stepY != 0) speed *= .707107f;
                float oldX = X;
                CourtMove(Clamp(X + speed * stepX, Left, Right), Clamp(Y + speed * .52f * stepY, Back, Front));
                float reach = Crossing == 3 ? 39 : 31;
                float center = (X + oldX) * .5f + Facing * (reach - 9);
                reach += Math.Abs(X - oldX) * .5f;
                if (inCourt) StrikeCourtProps(center, reach);
                float damage = (Crossing == 3 ? 14 : 8) * Math.Max(0, build.attackScale);
                bool hit = false, interrupted = false, blocked = false;
                foreach (var enemy in enemies)
                {
                    if (!enemy.IsAlive || crossingHits.Contains(enemy) || Math.Abs(Y - enemy.Y) > 32 ||
                        Math.Abs(center - enemy.X) > reach + enemy.Radius) continue;
                    crossingHits.Add(enemy);
                    if (MineBlocked(enemy)) continue;
                    if (inCourt) CourtPlayerHit(enemy, damage, ref hit, ref interrupted, ref blocked);
                    else { DamageEnemy(enemy, Math.Min(damage, enemy.Health), "crossing"); hit = true; }
                }
                if (hit)
                {
                    Emit(CombatEventType.Hit, "player", null, damage, X, Y, "crossing_" + Crossing);
                    crossingStop = Crossing == 3 ? 5 : 2;
                }
            }
            if (CrossingTick >= CrossingLength)
            {
                if (Crossing == 3) FinishCrossing();
                else { action = CombatAction.None; LinkRemaining = LinkTicks; }
            }
            return true;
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
            var result = new List<SkillTimeline>(4 + equipped.Count);
            if (basic != null) result.Add(basic);
            if (chase != null) result.Add(chase);
            if (@break != null) result.Add(@break);
            if (guard != null) result.Add(guard);
            foreach (var slot in equipped) result.Add(slot.Timeline);
            return result.ToArray();
        }

        private void ResetCooldowns()
        {
            foreach (var timeline in timelines) timeline.Reset();
        }

        private void Buffer(CombatCommand command)
        {
            foreach (var slot in equipped)
                if (command.Requests(slot.Definition.id)) slot.RemainingMs = slot.BufferMs;
            if (command.BasicAttack) actionBufferMs[(int)CombatAction.BasicAttack] = 140;
            if (command.Chase) actionBufferMs[(int)CombatAction.Chase] = 140;
            if (command.Break) actionBufferMs[(int)CombatAction.Break] = 180;
            if (command.Guard) actionBufferMs[(int)CombatAction.Guard] = 90;
            if (command.Jump && !IsJumping) jumpBufferMs = 120;
        }

        private void AgeBuffers(float ms)
        {
            foreach (var slot in equipped) slot.RemainingMs = Math.Max(0, slot.RemainingMs - ms);
            for (int i = 0; i < actionBufferMs.Length; i++)
                actionBufferMs[i] = Math.Max(0, actionBufferMs[i] - ms);
            jumpBufferMs = Math.Max(0, jumpBufferMs - ms);
        }

        private void TryStartBufferedJump()
        {
            if (hurtMs > 0 || IsJumping || action != CombatAction.None || jumpBufferMs <= 0) return;
            ClearParry();
            Windborne = WindTicks > 0;
            jumpRemainingMs = Windborne ? WindJumpMs : JumpDurationMs;
            jumpBufferMs = 0;
        }

        private void TryStartBufferedAction()
        {
            if (hurtMs > 0 || IsJumping) return;
            // 空闲和普攻衔接共用同一入口；确认启动成功后才能取消普攻和扣蓝。
            if (actionBufferMs[(int)CombatAction.Chase] > 0 && CanChase && TryStart(chase))
            {
                if (action == CombatAction.BasicAttack) basic.CancelCurrent();
                StartAction(CombatAction.Chase, chase.MpCost);
                chaseWindowMs = 0;
                return;
            }
            if (action == CombatAction.None)
            {
                if (actionBufferMs[(int)CombatAction.Break] > 0 && Mp >= 25 &&
                    @break != null && TryStart(@break))
                    StartAction(CombatAction.Break, 25);
                else if (actionBufferMs[(int)CombatAction.Guard] > 0 &&
                         guard != null && TryStart(guard))
                    StartAction(CombatAction.Guard, 0);
                else if (actionBufferMs[(int)CombatAction.BasicAttack] > 0 && TryStart(basic))
                    StartAction(CombatAction.BasicAttack, 0);
                if (action == CombatAction.None) TryStartEquippedSkill();
            }
            else if (action == CombatAction.BasicAttack && actionBufferMs[(int)CombatAction.BasicAttack] > 0 &&
                     basic.TryStart(build.cooldownScale))
            {
                actionBufferMs[(int)CombatAction.BasicAttack] = 0;
                Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, "basic");
            }
        }

        private void TryStartEquippedSkill()
        {
            foreach (var slot in equipped)
            {
                if (slot.RemainingMs <= 0 || Availability(slot) != SkillAvailability.Ready ||
                    !TryStart(slot.Timeline)) continue;
                slot.RemainingMs = 0;
                casting = slot;
                StartAction(CombatAction.EquippedSkill, slot.Definition.mp);
                return;
            }
        }

        private bool TryStart(SkillTimeline timeline) => timeline.TryStart(build.cooldownScale);

        private void StartAction(CombatAction next, float mpCost)
        {
            action = next;
            ClearParry();
            if (next != CombatAction.EquippedSkill) actionBufferMs[(int)next] = 0;
            if (next == CombatAction.Chase) chaseLunged = false;
            if (next == CombatAction.Break) breakRefund = false;
            if (next == CombatAction.Break)
            {
                breakDamageScale = 1f + (empoweredBreak
                    ? Math.Max(0, build.perfectBlockBreakBonusPercent) / 100f : 0);
                empoweredBreak = false;
            }
            Mp = Math.Max(0, Mp - mpCost);
            Emit(CombatEventType.ActionStarted, "player", null, 0, X, Y, EquippedSkillId ?? next.ToString());
            if (next == CombatAction.BasicAttack) Emit(CombatEventType.Swing, "player");
        }

        private float AdvancePlayer(float deltaMs)
        {
            var current = ActiveTimeline;
            float active = deltaMs;
            foreach (var timeline in timelines)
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
                    CourtMove(Clamp(X + Facing * 90, Left, Right), Y);
                }
                if (!current.IsCasting)
                {
                    if (action == CombatAction.Guard && perfectBlocked)
                    {
                        // 回风守完整结束后的下一次指令才有资格，不计收招 tick。
                        perfectBlocked = false;
                        parryWindowMs = 300;
                    }
                    casting = null;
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
            else if (parryWindowMs > 0)
            {
                // 成功起手和跳跃均已清窗；只在剩余空闲时间扣减。吸收 120 Hz 浮点尾差。
                parryWindowMs -= active;
                if (parryWindowMs < .001f) parryWindowMs = 0;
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
            if (inCourt) StrikeCourtProps(centerX, reach);
            foreach (var enemy in enemies)
            {
                if (!enemy.IsAlive) continue;
                bool form = SwordForms.Includes(EquippedSkillId);
                if (form ? !SwordForms.Reaches(hit, enemy.X - X, enemy.Y - Y, Facing) :
                    Math.Abs(Y - enemy.Y) > 32 || Math.Abs(centerX - enemy.X) > reach + enemy.Radius) continue;
                if (MineBlocked(enemy)) continue;
                if (inCourt)
                {
                    float before = enemy.Health;
                    CourtPlayerHit(enemy, damage, ref landed, ref interrupted, ref blockedBreak);
                    if (form && enemy.Health < before) SwordContact(enemy);
                    continue;
                }
                if (action == CombatAction.Break)
                {
                    if (enemy.Definition.kind == "boss" && !enemy.IsInterruptible)
                    {
                        blockedBreak = true;
                        continue;
                    }
                    string interruptedAttack = enemy.CurrentAttack == null ? null : enemy.CurrentAttack.id;
                    // Crossing half HP may clear CurrentAttack. Capture its opening first.
                    float openingMs = InMine ? enemy.Attacks[0].recoveryMs :
                        RiftOpenMs(enemy, enemy.Definition.kind == "watcher" ? 1100 : 900);
                    DamageEnemy(enemy, Math.Min(damage, enemy.Health), "break");
                    if (enemy.IsAlive)
                    {
                        EnemyBrain.Interrupt(enemy, openingMs);
                        Emit(CombatEventType.Interrupted, "player", enemy.InstanceId, damage,
                            enemy.X, enemy.Y, interruptedAttack);
                    }
                    interrupted = landed = true;
                }
                else
                {
                    DamageEnemy(enemy, Math.Min(damage, enemy.Health), null);
                    if (form && damage > 0) SwordContact(enemy);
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
                Emit(CombatEventType.Hit, "player", null, damage, X, Y, EquippedSkillId ?? action.ToString());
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
                // At the suspended bell, spend the phase opening on the lure itself.
                // An actual Break still applies its own full stagger after DamageEnemy.
                EnemyBrain.Interrupt(enemy, enemy == bellKeeper ? 240 : 900);
                Emit(CombatEventType.EnteredPhase, enemy.InstanceId, "player", 0, enemy.X, enemy.Y, "2");
            }
        }

        private void UpdateEnemies(float deltaMs)
        {
            foreach (var enemy in enemies)
                if (enemy.LiftMs > 0) enemy.LiftMs = Math.Max(0, enemy.LiftMs - deltaMs);
            if (enemyAi) StepBoss1(deltaMs);
            if (inCourt) { AdvanceCourt(deltaMs); return; }
            foreach (var enemy in enemies)
            {
                enemy.FlashMs = Math.Max(0, enemy.FlashMs - deltaMs);
                if (!enemyAi || TryUpdateMine(enemy, deltaMs) || TryUpdateRift(enemy, deltaMs)) continue;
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
            if (Summon != null && DefendSummon(enemy, attack, fromFront)) return;
            if (GuardActive && fromFront)
            {
                if (PerfectGuardActive)
                {
                    perfectBlocked = true;
                    Mp = Math.Min(MaxMp, Mp + 25);
                    if (build.perfectBlockBreakBonusPercent > 0) empoweredBreak = true;
                    Emit(CombatEventType.PerfectBlocked, "player", enemy.InstanceId, 0, X, Y, attack.id);
                }
                else
                {
                    ClearParry();
                    Mp = Math.Min(MaxMp, Mp + 10);
                    Emit(CombatEventType.Blocked, "player", enemy.InstanceId, 0, X, Y, attack.id);
                }
                return;
            }

            float taken = Math.Max(1, attack.damage *
                (1f + Math.Max(-50, build.damageTakenPercent) / 100f) *
                (1f - Math.Clamp(build.damageReductionPercent, 0, 90) / 100f));
            if (Summon != null && Summon.IsActive(2)) taken = Math.Max(1, taken - 8);
            if (Summon != null && Summon.Shelter > 0) taken = Math.Max(1, taken * .5f);
            Summon?.CancelFeather();
            Hp = Math.Max(0, Hp - taken);
            hurtMs = 360;
            if (Crossing > 0) FinishCrossing();
            ClearParry();
            if (casting != null && casting.Definition.interruptible)
            {
                Emit(CombatEventType.Interrupted, enemy.InstanceId, "player", 0, X, Y, EquippedSkillId);
                casting.Timeline.CancelCurrent(); // 不返还已消耗的 MP、冷却或招架资格。
                casting = null;
                action = CombatAction.None;
            }
            int away = Math.Sign(X - enemy.X);
            if (away == 0) away = -enemy.Facing;
            CourtMove(Clamp(X + away * 34, Left, Right), Y);
            Emit(CombatEventType.PlayerHurt, enemy.InstanceId, "player", attack.damage, X, Y, attack.id);
        }

        private void CheckRoom()
        {
            if (Hp <= 0 && Phase == BattlePhase.Fighting)
            {
                DismissSummons();
                Phase = BattlePhase.Defeated;
                Emit(CombatEventType.Defeated, "enemy", "player", 0, X, Y);
                return;
            }
            if (RoomActive && EnemiesRemaining() == 0 && action == CombatAction.None)
            {
                DismissSummons();
                Phase = BattlePhase.RoomCleared;
                transitionMs = 850;
                Emit(CombatEventType.RoomCleared, null, null, 0, X, Y, encounter?.nodeId ?? Room.ToString());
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
