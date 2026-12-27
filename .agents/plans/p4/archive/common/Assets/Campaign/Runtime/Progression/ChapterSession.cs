using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;

namespace DnfPixel.Progression
{
    // The combat adapter owns room construction and identity, never entitlement data.
    public interface IChapterRooms
    {
        bool CanEnter(ProgressionService service, string route, string nodeId, out string reason);
        string Area(CombatConfig config, string nodeId);
        void Start(BattleSimulation battle, string nodeId);
        bool IsCurrent(BattleSimulation battle, string nodeId);
    }

    public sealed partial class AdventureSession
    {
        private ChapterClaims chapter;
        private IChapterRooms chapterRooms;
        private string chapterRoute;
        private CombatEvent pendingEvent;
        public string ChapterNode { get; private set; }

        // Explicit switch at the town gate. No rewards, room entry or old fallback on failure.
        public bool OpenChapter(RewardRow[] ledger, RouteRow[] routes, IChapterRooms rooms,
            string[] mixedItems, out string message)
        {
            if (Active || rooms == null) { message = "请先回镇并加载章节房间"; return false; }
            lock (progression)
            {
                var rewards = ledger.Select(r => r.Copy()).ToArray();
                var candidate = new ChapterClaims(progression, rewards, routes.Select(r => r.Copy()).ToArray(), mixedItems);
                progression.RequireChapter();
                if (!LegacyBridge.Prepare(progression, rewards, out message)) return false;
                chapter = candidate;
                chapterRooms = rooms;
                message = "首章已开放";
                return true;
            }
        }

        public ProgressionResult ClaimChapter(string route, string trigger, string requestId)
        {
            if (Active || chapter == null)
                return new ProgressionResult { Code = ProgressionCode.Locked, Message = "请先在镇上进入章节" };
            return chapter.Claim(route, trigger, requestId);
        }

        public bool EnterChapter(string route, string nodeId, out string message)
        {
            if (Active || chapter == null) { message = "请先在镇上进入章节"; return false; }
            if (!chapter.CanEnter(route, nodeId, out message) ||
                !chapterRooms.CanEnter(progression, route, nodeId, out message)) return false;
            var build = progression.CreateBuild();
            var skills = progression.Profile.skillLoadout;
            var battle = new BattleSimulation(combatConfig, enableEnemyAi, build, skills.Snapshot(build));
            chapterRooms.Start(battle, nodeId);
            if (!chapterRooms.IsCurrent(battle, nodeId)) { message = "房间与节点不符"; return false; }
            if (progression.Profile.classId == CharacterClassCatalog.Summoner)
            {
                if (!build.HasUnlockedSkill("summoner_basic")) { message = "当前角色尚未学会手击"; return false; }
                SummonGear.Attach(battle);
            }
            entryBuild = build;
            entryLoadout = skills;
            Battle = battle;
            ChapterNode = nodeId;
            chapterRoute = route;
            Active = true;
            Completed = GateReached = roomRewardHandled = roomRewardBlocked = false;
            LastReward = null;
            UnlockedNextLayer = null;
            pendingRequestId = null;
            WorldRouteId = chapter.WorldRouteId(route);
            var town = new WorldService(progression);
            WorldAreaId = chapterRooms.Area(combatConfig, nodeId);
            WorldBoss = nodeId == "C1-04";
            BellAvailable = WorldBoss && route == "clock";
            HiddenEventResolved = town.HasEvent(WorldService.HiddenEventId);
            combatEvents.Clear();
            message = LastMessage = "进入 " + nodeId;
            return true;
        }

        private void TickChapter(CombatCommand command)
        {
            if (!chapterRooms.IsCurrent(Battle, ChapterNode))
            {
                GateReached = true;
                LastMessage = "房间已改变，请回镇重新进入";
                return;
            }
            Battle.Tick(Battle.Enemies.Any(e => e.IsAlive) ? command : default);
            while (Battle.TryDrainEvent(out var signal))
            {
                bool rescue = WorldBoss && !HiddenEventResolved && signal.Type == CombatEventType.WallStunned &&
                    signal.Detail == "gate_wall_charge";
                if (signal.Type == CombatEventType.RoomCleared || rescue)
                {
                    pendingEvent = signal;
                    pendingRequestId = "chapter:" + ChapterNode + ":" + Guid.NewGuid().ToString("N");
                    if (!SettleChapterEvent(out _) || GateReached || Completed) return;
                }
                else combatEvents.Enqueue(signal);
            }
        }

        private bool SettleChapterEvent(out string message)
        {
            roomRewardBlocked = true;
            if (!chapterRooms.IsCurrent(Battle, ChapterNode))
            {
                message = LastMessage = "房间与待结算记录不符";
                return false;
            }
            var result = chapter.OnCombat(chapterRoute, ChapterNode, pendingEvent, pendingRequestId);
            message = LastMessage = result.Message;
            if (!result.Ok && result.Code != ProgressionCode.AlreadyClaimed) return false;
            roomRewardBlocked = false;
            pendingRequestId = null;
            LastReward = result.Reward;
            combatEvents.Enqueue(pendingEvent);
            if (pendingEvent.Type == CombatEventType.WallStunned) HiddenEventResolved = true;
            else
            {
                // Freeze before BattleSimulation's old automatic transition can start another room.
                roomRewardHandled = true;
                Completed = WorldBoss;
                GateReached = !WorldBoss;
            }
            return true;
        }
    }
}
