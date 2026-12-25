#if DEVELOPMENT_BUILD && !UNITY_EDITOR
using System;
using DnfPixel.Combat;
using DnfPixel.World;

namespace DnfPixel.Progression
{
    public sealed partial class AdventureSession
    {
        internal bool DevPracticing { get; private set; }

        // A private sandbox, never a player session, must own this battle and build snapshot.
        internal bool StartDevPractice(ProgressionService.DevSandbox owner, string node, string fork, out string reason)
        {
            if (owner == null || owner.Session != this || owner.Service != progression ||
                Active || progression.ActiveAdventures != 0 || chapter != null)
            { reason = "请从开发角色的城镇进入练习"; return false; }
            BattleSimulation next;
            try { next = ChapterBattle.Start(progression, node, fork); }
            catch (ArgumentException e) { reason = e.Message; return false; }
            entryBuild = next.Build;
            entryLoadout = progression.Profile.skillLoadout;
            Battle = next;
            Active = DevPracticing = true;
            Completed = GateReached = roomRewardHandled = roomRewardBlocked = false;
            WorldBoss = BellAvailable = HiddenEventResolved = false;
            WorldRouteId = "";
            WorldAreaId = Array.Find(combatConfig.chapterRooms, r => r.nodeId == node).areaId;
            LastReward = null;
            UnlockedNextLayer = null;
            combatEvents.Clear();
            reason = LastMessage = "节点练习 · " + node + " " + fork + " · 不结算";
            return true;
        }

        // Never let a chapter clear reach the legacy floor grant handler.
        private void TickDevPractice(CombatCommand command)
        {
            Battle.Tick(command);
            while (Battle.TryDrainEvent(out var signal))
            {
                combatEvents.Enqueue(signal);
                if (signal.Type == CombatEventType.RoomCleared && signal.Detail == Battle.EncounterId)
                {
                    GateReached = true;
                    LastMessage = Battle.EncounterId + " 练习完成 · 未领取奖励";
                }
            }
        }
    }
}
#endif
