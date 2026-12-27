using DnfPixel.Combat;
using DnfPixel.World;
using System.Linq;

namespace DnfPixel.Progression
{
    // Requires c1-room. No floor number is used to identify a chapter encounter.
    public sealed class ChapterRoomAdapter : IChapterRooms
    {
        public bool CanEnter(ProgressionService service, string route, string nodeId, out string reason) =>
            ChapterGate.CanEnter(service, route, nodeId, out reason);
        public string Area(CombatConfig config, string nodeId) => config.chapterRooms.Single(r => r.nodeId == nodeId).areaId;
        public void Start(BattleSimulation battle, string nodeId) => battle.StartEncounter(nodeId);
        public bool IsCurrent(BattleSimulation battle, string nodeId) => battle.EncounterId == nodeId;
    }
}
