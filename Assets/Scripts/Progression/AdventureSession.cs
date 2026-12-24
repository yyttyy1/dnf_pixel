using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // Unity 无关的地下城会话：只包装现有 BattleSimulation，在房间结算事件上推进长期档案。
    public sealed class AdventureSession
    {
        private readonly CombatConfig combatConfig;
        private readonly ProgressionService progression;
        private readonly bool enableEnemyAi;
        private readonly Queue<CombatEvent> combatEvents = new Queue<CombatEvent>();
        private long encounterSeed;
        private bool roomRewardHandled, roomRewardBlocked;
        private string pendingRequestId;
        private int pendingRoom, observedRoom;

        public BattleSimulation Battle { get; private set; }
        public bool Active { get; private set; }
        public bool Completed { get; private set; }
        public bool GateReached { get; private set; }
        public bool RewardBlocked => roomRewardBlocked;
        public string LastMessage { get; private set; } = "";
        public RewardSummary LastReward { get; private set; }
        public int? UnlockedNextLayer { get; private set; }

        public AdventureSession(CombatConfig config, ProgressionService service, bool enableEnemyAi = true)
        {
            combatConfig = config ?? throw new ArgumentNullException(nameof(config));
            progression = service ?? throw new ArgumentNullException(nameof(service));
            this.enableEnemyAi = enableEnemyAi;
        }

        public bool Enter(int layer, out string message)
        {
            if (!progression.CanEnterLayer(layer, out message)) return false;
            encounterSeed = progression.NextEncounterSeed(layer);
            Battle = new BattleSimulation(combatConfig, enableEnemyAi, progression.CreateBuild());
            Battle.StartRoom(layer - 1);
            observedRoom = Battle.Room;
            Active = true;
            Completed = GateReached = roomRewardHandled = roomRewardBlocked = false;
            LastReward = null;
            UnlockedNextLayer = null;
            combatEvents.Clear();
            LastMessage = $"进入第 {layer} 层";
            message = LastMessage;
            return true;
        }

        public void Tick(CombatCommand command)
        {
            if (!Active || Completed || GateReached || roomRewardBlocked || Battle == null) return;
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
            Battle.RetryRoom();
            roomRewardHandled = roomRewardBlocked = false;
            observedRoom = Battle.Room;
            pendingRequestId = null;
            GateReached = false;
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
            if (!progression.SaveNow(out message)) return false;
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
        }

        private long RoomSeed(int room)
        {
            return unchecked(encounterSeed + (room + 1) * 7919L);
        }
    }
}
