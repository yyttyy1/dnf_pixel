using System;

namespace DnfPixel.Combat
{
    [Serializable]
    public sealed class ChapterRoomDefinition
    {
        public string nodeId, name, areaId, legacyDungeonId;
        public int roomIndex;
        public ChapterSpawn[] spawns;
        public ChapterEntrance[] entrances;
    }

    [Serializable]
    public sealed class ChapterSpawn
    {
        public string enemyId, instanceId;
        public float x, y;
    }

    [Serializable]
    public sealed class ChapterEntrance
    {
        public string route, worldRouteId;
        public string[] priorClaims, priorClears;
    }

    public sealed partial class BattleSimulation
    {
        private ChapterRoomDefinition encounter;
        private string branch;
        public string EncounterId => encounter?.nodeId ?? "";
        public string EncounterBranch => encounter == null ? "" : branch;

        // 入场检查由世界/会话层完成。本入口只启动单个节点，绝不推进到下一层。
        public void StartEncounter(string nodeId, string branchId = null)
        {
            var room = Array.Find(config.chapterRooms ?? Array.Empty<ChapterRoomDefinition>(),
                candidate => candidate.nodeId == nodeId);
            if (room == null || room.spawns == null || room.spawns.Length == 0)
                throw new ArgumentException("Unknown or empty chapter room: " + nodeId, nameof(nodeId));
            string chapter = nodeId.Substring(0, 2);
            bool needsFork = chapter != "C1" && (nodeId == chapter + "-03" || nodeId == chapter + "-04");
            if (needsFork ? branchId != chapter + "-A" && branchId != chapter + "-B" : !string.IsNullOrEmpty(branchId))
                throw new ArgumentException("Invalid branch for " + nodeId, nameof(branchId));
            BindRiftBranch(nodeId, branchId);
            SetCourtRoute(nodeId, branchId);
            branch = branchId ?? "";
            encounter = room;
            Room = room.roomIndex;
            RetryRoom();
        }

        private CombatEnemy[] SpawnEncounter()
        {
            return Array.ConvertAll(encounter.spawns, s => Enemy(s.enemyId, s.x, s.y, s.instanceId));
        }
    }
}
