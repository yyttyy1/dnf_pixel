using System;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.World
{
    // 山门只查询可达性；战斗和结算由 AdventureSession / ChapterClaims 持有。
    public static class ChapterGate
    {
        public static bool CanEnter(ProgressionService p, string route, string nodeId, out string reason)
        {
            var rooms = p.Catalog.Config.chapterRooms ?? Array.Empty<ChapterRoomDefinition>();
            var room = Array.Find(rooms, r => r.nodeId == nodeId);
            var entrance = room == null ? null : Array.Find(room.entrances, e => e.route == route);
            if (entrance == null) { reason = "该路线没有此战斗节点"; return false; }
            var world = new WorldService(p);
            var path = world.Route(entrance.worldRouteId);
            if (!world.CanUseRoute(path, out reason)) return false;
            if (path.mode != "standard" && !world.State.openedRoutes.Contains(path.id))
            { reason = "需要先修通路线"; return false; }
            foreach (var flag in entrance.priorClears)
                if (!world.HasFlag(flag)) { reason = "需要先实际通关前面的战斗"; return false; }
            foreach (var claim in entrance.priorClaims)
                if (!p.Profile.claimedRewards.Contains(claim)) { reason = "前面的战斗或委托尚未结算"; return false; }
            reason = "";
            return true;
        }
    }
}
