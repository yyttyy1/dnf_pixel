using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.World
{
    public enum ChapterPhase { Town, Map, Fighting, Defeated, Interaction, Pending, Trial }

    // The receiver resolves reward keys from the ledger and checks its transaction's profile again.
    public sealed class ChapterIntent
    {
        public readonly string Route, NodeId, Trigger, RequestId;
        public readonly CombatEvent? Victory;

        internal ChapterIntent(ChapterStep step, CombatEvent? signal)
        {
            Route = step.Branch.Length > 0 ? step.Branch : step.AreaId;
            NodeId = step.NodeId;
            Trigger = step.Trigger;
            RequestId = "chapter:" + Guid.NewGuid().ToString("N");
            Victory = signal;
        }
    }

    // Session owner drives one room at a time. No GrantRoomClear/CompleteRoute or save writes here.
    public sealed class ChapterRoute
    {
        private readonly WorldService world;
        private readonly ChapterGraph graph;
        private readonly Func<string, string, BattleSimulation> startRoom;
        private readonly Func<ChapterIntent, ProgressionResult> submit;
        private ChapterIntent pending;
        private ChapterPhase returnTo;
        private BattleSimulation battle;

        private ChapterPhase phase = ChapterPhase.Town;
        private static bool InBattle(ChapterPhase state) => state == ChapterPhase.Fighting ||
            state == ChapterPhase.Defeated || state == ChapterPhase.Trial;
        public ChapterPhase Phase
        {
            get => phase;
            private set
            {
                if (InBattle(phase) != InBattle(value)) world.Progression.SetBattleActive(InBattle(value));
                phase = value;
            }
        }
        public ChapterStep Current { get; private set; }
        public ChapterOptions Options => graph.Read(world.Profile);
        internal ProgressionService TrialProgression => world.Progression;
        public string PendingNode => pending?.NodeId;
        public string Message { get; private set; } = "";

        public ChapterRoute(WorldService world, ChapterGraph graph,
            Func<string, string, BattleSimulation> startRoom, Func<ChapterIntent, ProgressionResult> submit)
        {
            this.world = world ?? throw new ArgumentNullException(nameof(world));
            this.graph = graph ?? throw new ArgumentNullException(nameof(graph));
            this.startRoom = startRoom ?? throw new ArgumentNullException(nameof(startRoom));
            this.submit = submit ?? throw new ArgumentNullException(nameof(submit));
        }

        private ChapterStep Find(string nodeId)
        {
            var options = Options;
            return options.Main.Concat(options.Side).SingleOrDefault(s => s.NodeId == nodeId);
        }

        public bool Enter(string nodeId)
        {
            if ((Phase != ChapterPhase.Town && Phase != ChapterPhase.Map) || pending != null) return false;
            var step = Find(nodeId);
            if (step == null) return false;
            returnTo = step.Action == ChapterAction.Resolve ? Phase : ChapterPhase.Map;
            if (step.Action == ChapterAction.Fight)
            {
                var room = startRoom(nodeId, step.Branch);
                if (room == null || room.EncounterId != nodeId || room.EncounterBranch != step.Branch || !room.RoomActive) return false;
                battle = room;
                Phase = ChapterPhase.Fighting;
            }
            else Phase = step.Action == ChapterAction.EnterTrial ? ChapterPhase.Trial : ChapterPhase.Interaction;
            Current = step;
            Message = step.Name;
            return true;
        }

        public void ReturnToTown()
        {
            battle?.ClearPendingInput();
            battle?.DismissSummons();
            battle = null;
            Current = null;
            Phase = returnTo = ChapterPhase.Town;
            Message = pending == null ? "已回镇" : "请先处理待结算记录";
        }

        public bool RetryRoom()
        {
            if (Phase != ChapterPhase.Defeated || !StillOpen()) return false;
            battle.RetryRoom();
            Phase = ChapterPhase.Fighting;
            Message = Current.Name;
            return true;
        }

        public void Tick(CombatCommand command, Action<CombatEvent> observe = null)
        {
            if (Phase != ChapterPhase.Fighting) return;
            var room = battle;
            room.Tick(command);
            while (room.TryDrainEvent(out var signal))
            {
                if (signal.Type == CombatEventType.Defeated && room.Phase == BattlePhase.Defeated)
                    Phase = ChapterPhase.Defeated;
                else if (signal.Type == CombatEventType.RoomCleared)
                {
                    if (room.Phase == BattlePhase.RoomCleared && signal.Detail == Current.NodeId &&
                        room.EncounterId == Current.NodeId && room.EncounterBranch == Current.Branch && StillOpen()) Dispatch(signal);
                    else
                    {
                        ReturnToTown();
                        Message = "房间或进度已变更，请重新选择路线";
                    }
                }
                observe?.Invoke(signal);
                if (Phase != ChapterPhase.Fighting || room != battle) break;
            }
        }

        // Called only by the world interaction handler after confirming the corresponding action.
        internal bool OnInteraction(string nodeId, string trigger)
        {
            if (Phase != ChapterPhase.Interaction || Current.NodeId != nodeId ||
                Current.Trigger != trigger || !StillOpen()) return false;
            return Dispatch(null);
        }

        private bool StillOpen()
        {
            var step = Find(Current.NodeId);
            return step != null && step.Trigger == Current.Trigger && step.Branch == Current.Branch;
        }

        private bool Dispatch(CombatEvent? signal)
        {
            pending = new ChapterIntent(Current, signal);
            Phase = ChapterPhase.Pending;
            battle = null;
            return RetrySettlement();
        }

        internal Action<ChapterAction,string,string,bool> Settled;
        internal Action SettlementError;
        public bool RetrySettlement()
        {
            if (pending == null) return false;
            var step = Find(pending.NodeId);
            if (step == null || step.Trigger != pending.Trigger)
            {
                pending = null;
                ReturnToTown();
                Message = "进度已更新，请重新选择路线";
                return false;
            }
            string request=pending.RequestId;
            bool alreadyCleared=world.Profile.world.worldFlags.Contains("clear:"+step.NodeId);
            var result = submit(pending);
            if (!result.Ok) SettlementError?.Invoke();
            Message = result.Message;
            if (result.Code == ProgressionCode.SaveFailed || result.Code == ProgressionCode.InventoryFull)
                return false; // Keep the exact request and evidence, including across a visit to town.

            pending = null;
            Current = null;
            Phase = returnTo;
            if (!result.Ok) return false;
            var next = Find(step.NodeId);
            if (next != null && next.Trigger == step.Trigger)
            {
                Message = "未找到已提交的结果，请核对存档";
                return false;
            }
            if (Phase == ChapterPhase.Map && next?.Action == ChapterAction.Deliver)
            {
                Phase = ChapterPhase.Interaction;
                Current = next;
            }
            Settled?.Invoke(step.Action,step.NodeId,request,alreadyCleared);
            return true;
        }
    }
}
