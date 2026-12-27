using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.World
{
    // ChapterRoute checks eligibility. Snapshot the current profile at each admission, never on retry.
    public static class ChapterBattle
    {
        public static BattleSimulation Start(ProgressionService service, string nodeId, string branchId)
        {
            var build = service.CreateBuild();
            var slots = service.Profile.skillLoadout.Snapshot(build);
            var room = new BattleSimulation(service.Catalog.Config, true, build, slots);
            room.StartEncounter(nodeId, branchId);
            return room;
        }
    }
}
