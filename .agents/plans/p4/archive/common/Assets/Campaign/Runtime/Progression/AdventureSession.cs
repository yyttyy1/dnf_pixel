using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.World;

namespace DnfPixel.Progression
{
    // Unity 无关的地下城会话：只包装现有 BattleSimulation，在房间结算事件上推进长期档案。
    public sealed partial class AdventureSession
    {
        private readonly CombatConfig combatConfig;
        private readonly ProgressionService progression;
        private readonly bool enableEnemyAi;
        private readonly WorldService world;
        private readonly Queue<CombatEvent> combatEvents = new Queue<CombatEvent>();
        private long encounterSeed;
        private bool roomRewardHandled, roomRewardBlocked;
        private bool worldRouteCompleted;
        private string pendingRequestId;
        private int pendingRoom, observedRoom;

        public BattleSimulation Battle { get; private set; }
        private bool active;
        public bool Active
        {
            get => active;
            private set
            {
                if (active == value) return;
                progression.SetBattleActive(value);
                active = value;
            }
        }
        public bool Completed { get; private set; }
        public bool GateReached { get; private set; }
        public bool RewardBlocked => roomRewardBlocked;
        public string LastMessage { get; private set; } = "";
        public RewardSummary LastReward { get; private set; }
        public int? UnlockedNextLayer { get; private set; }
        public bool WorldBoss { get; private set; }
        public bool BellAvailable { get; private set; }
        public bool HiddenEventResolved { get; private set; }
        public string WorldRouteId { get; private set; } = "";
        public string WorldAreaId { get; private set; } = "";

        public AdventureSession(CombatConfig config, ProgressionService service, bool enableEnemyAi = true,
            WorldService world = null)
        {
            combatConfig = config ?? throw new ArgumentNullException(nameof(config));
            progression = service ?? throw new ArgumentNullException(nameof(service));
            this.enableEnemyAi = enableEnemyAi;
            this.world = world;
        }

        private CombatBuild entryBuild;
        private SkillLoadout entryLoadout;

        private void StartBattle(int room)
        {
            var build = progression.CreateBuild();
            var skills = progression.Profile.skillLoadout;
            var battle = new BattleSimulation(combatConfig, enableEnemyAi, build, skills.Snapshot(build));
            battle.StartRoom(room);
            entryBuild = build;
            entryLoadout = skills;
            Battle = battle;
        }

        // Pass pressed edges on the first fixed tick only; later ticks keep the movement axes.
        public CombatCommand BuildCommand(int x, int y, Func<InputActionId, bool> pressed = null)
        {
            if (!Active || pressed == null) return new CombatCommand(x, y);
            string Resolve(InputActionId action) => pressed(action) ? entryLoadout.Resolve(action, entryBuild) : null;
            return new CombatCommand(x, y, pressed(InputActionId.BasicAttack), pressed(InputActionId.Chase),
                pressed(InputActionId.Break), pressed(InputActionId.Guard), pressed(InputActionId.Jump),
                Resolve(InputActionId.SkillSlotF), Resolve(InputActionId.SkillSlotG), Resolve(InputActionId.SkillSlotH));
        }

        public bool Enter(int layer, out string message)
        {
            if (progression.ChapterActive || chapter != null) { message = "请从章节节点进入"; return false; }
            if (!progression.CanEnterLayer(layer, out message)) return false;
            encounterSeed = progression.NextEncounterSeed(layer);
            StartBattle(layer - 1);
            observedRoom = Battle.Room;
            Active = true;
            Completed = GateReached = roomRewardHandled = roomRewardBlocked = false;
            LastReward = null;
            UnlockedNextLayer = null;
            WorldBoss = false;
            BellAvailable = false;
            HiddenEventResolved = false;
            WorldRouteId = "";
            WorldAreaId = "";
            worldRouteCompleted = false;
            combatEvents.Clear();
            LastMessage = $"进入第 {layer} 层";
            message = LastMessage;
            return true;
        }

        public bool EnterWorldRoute(WorldRouteDefinition route, out string message)
        {
            if (progression.ChapterActive || chapter != null) { message = "请从章节节点进入"; return false; }
            if (world == null) { message = "世界规则未接入"; return false; }
            if (!world.CanUseRoute(route, out message)) return false;
            encounterSeed = progression.NextEncounterSeed(route.layer);
            StartBattle(route.layer - 1);
            observedRoom = Battle.Room;
            Active = true;
            Completed = GateReached = roomRewardHandled = roomRewardBlocked = false;
            LastReward = null;
            UnlockedNextLayer = null;
            combatEvents.Clear();
            WorldBoss = route.mode != "standard";
            BellAvailable = route.mode == "boss_bell";
            HiddenEventResolved = world.HasEvent(WorldService.HiddenEventId);
            WorldRouteId = route.id;
            WorldAreaId = route.area;
            worldRouteCompleted = false;
            LastMessage = route.description;
            message = LastMessage;
            return true;
        }

        public bool UseBell()
        {
            if (!Active || Completed || GateReached || RewardBlocked || !WorldBoss || !BellAvailable || Battle == null) return false;
            if (!Battle.RingBell()) return false;
            BellAvailable = false;
            LastMessage = "钟声穿过旧门：守门人的招式被打断并露出破绽";
            return true;
        }

        public void Tick(CombatCommand command)
        {
            if (!Active || Completed || GateReached || roomRewardBlocked || Battle == null) return;
            if (chapter != null) { TickChapter(command); return; }
            if (progression.ChapterActive) { GateReached = true; LastMessage = "已切换章节，请回镇"; return; }
            Battle.Tick(command);
            if (Battle.Room != observedRoom)
            {
                observedRoom = Battle.Room;
                roomRewardHandled = false;
                GateReached = false;
            }
            while (Battle.TryDrainEvent(out var item))
            {
                combatEvents.Enqueue(item);
                if (item.Type == CombatEventType.RoomCleared && !roomRewardHandled)
                    ResolveRoomClear(Battle.Room);
                if (item.Type == CombatEventType.WallStunned && WorldBoss &&
                    Battle.Room == BattleSimulation.RoomCount - 1 && !HiddenEventResolved && world != null)
                {
                    var hidden = world.DiscoverHiddenEvent($"hidden:{encounterSeed}:{Battle.Room}");
                    if (hidden.Ok || hidden.Code == WorldCode.AlreadyResolved)
                    {
                        HiddenEventResolved = true;
                        LastMessage = hidden.Message;
                    }
                }
                if (item.Type == CombatEventType.Victory)
                {
                    Completed = true;
                    LastMessage = "三层试炼完成，进度已保存";
                }
            }
            if (roomRewardHandled && Battle.Phase == BattlePhase.RoomCleared &&
                Battle.Room + 1 < BattleSimulation.RoomCount &&
                !progression.CanEnterLayer(Battle.Room + 2, out string reason))
            {
                GateReached = true;
                if (!string.IsNullOrEmpty(reason)) LastMessage = "下一层尚未开放：" + reason;
            }
        }

        public bool RetryReward(out string message)
        {
            if (!roomRewardBlocked)
            {
                message = "没有待重试的结算";
                return false;
            }
            if (!Active) { message = "已离开本场"; return false; }
            if (chapter != null) return SettleChapterEvent(out message);
            if (progression.ChapterActive) { message = "已切换章节，请回镇"; return false; }
            var result = progression.GrantRoomClear(pendingRoom + 1, RoomSeed(pendingRoom), pendingRequestId);
            if (result.Code == ProgressionCode.SaveFailed || result.Code == ProgressionCode.InventoryFull)
            {
                LastMessage = result.Message;
                message = result.Message;
                return false;
            }
            FinishReward(result);
            message = result.Message;
            return true;
        }

        public bool RetryRoom()
        {
            if (!Active || Battle == null || Completed) return false;
            if (chapter != null)
            {
                if (RewardBlocked || GateReached) return false;
                Battle.RetryRoom();
                BellAvailable = WorldBoss && chapterRoute == "clock";
                combatEvents.Clear();
                LastMessage = "重练 " + ChapterNode;
                return true;
            }
            Battle.RetryRoom();
            combatEvents.Clear();
            roomRewardHandled = roomRewardBlocked = false;
            observedRoom = Battle.Room;
            pendingRequestId = null;
            GateReached = false;
            if (WorldBoss)
                BellAvailable = WorldRouteId.Length > 0 && world != null &&
                    world.Route(WorldRouteId).mode == "boss_bell" &&
                    !world.State.claimedWorldRewards.Contains("route:" + WorldRouteId);
            LastMessage = $"只重练第 {Battle.Room + 1} 层；没有删除或改写角色进度";
            return true;
        }

        public bool LeaveDungeon(out string message)
        {
            if (!Active)
            {
                message = "当前不在战斗中";
                return false;
            }
            if (chapter != null)
            {
                // Every committed receipt was persisted before notification. Never rotate .bak on exit.
                if (RewardBlocked) { message = "请先重试结算"; return false; }
                message = "已返回暮铃镇，已提交的进度保留";
                Battle?.ClearPendingInput();
                Battle?.DismissSummons();
                Battle = null;
                combatEvents.Clear();
                BellAvailable = false;
                pendingRequestId = null;
            }
            else if (!progression.SaveNow(out message)) return false;
            Active = false;
            LastMessage = message;
            return true;
        }

        public bool TryDrainEvent(out CombatEvent item) => combatEvents.TryDequeue(out item);

        private void ResolveRoomClear(int room)
        {
            pendingRoom = room;
            pendingRequestId = $"clear:{encounterSeed}:{room + 1}";
            var result = progression.GrantRoomClear(room + 1, RoomSeed(room), pendingRequestId);
            if (result.Code == ProgressionCode.SaveFailed || result.Code == ProgressionCode.InventoryFull)
            {
                roomRewardBlocked = true;
                LastMessage = result.Message;
                return;
            }
            FinishReward(result);
        }

        private void FinishReward(ProgressionResult result)
        {
            roomRewardHandled = true;
            roomRewardBlocked = false;
            LastReward = result.Reward;
            LastMessage = result.Message;
            int nextLayer = pendingRoom + 2;
            if (nextLayer <= 3)
            {
                string ignored;
                if (progression.CanEnterLayer(nextLayer, out ignored)) UnlockedNextLayer = nextLayer;
            }
            if (WorldBoss && !worldRouteCompleted && world != null)
            {
                var route = world.CompleteRoute(WorldRouteId, $"route:{encounterSeed}:{pendingRoom + 1}",
                    HiddenEventResolved || world.HasEvent(WorldService.HiddenEventId));
                if (route.Ok || route.Code == WorldCode.AlreadyResolved)
                {
                    worldRouteCompleted = true;
                    LastMessage += "；" + route.Message;
                }
                else LastMessage += "；路线状态待重试：" + route.Message;
            }
        }

        private long RoomSeed(int room)
        {
            return unchecked(encounterSeed + (room + 1) * 7919L);
        }
    }
}
