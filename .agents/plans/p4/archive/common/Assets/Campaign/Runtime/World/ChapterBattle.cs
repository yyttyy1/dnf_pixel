using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.World
{
    // ChapterRoute checks eligibility. Snapshot the current profile at each admission, never on retry.
    public static class ChapterBattle
    {
        public static BattleSimulation Start(ProgressionService service, string nodeId, string branchId)
        {
            string profession = service.Profile.classId;
            if (!CharacterClassCatalog.JourneyClass(profession)) return null;
            var build = service.CreateBuild();
            bool summoner = profession == CharacterClassCatalog.Summoner;
            if (summoner && !build.HasUnlockedSkill("summoner_basic")) return null;
            var slots = service.Profile.skillLoadout.Snapshot(build);
            var room = new BattleSimulation(service.Catalog.Config, true, build, slots);
            room.StartEncounter(nodeId, branchId);
            if (!room.RoomActive || room.EncounterId != nodeId || room.EncounterBranch != (branchId ?? "")) return null;
            if (summoner) SummonGear.Attach(room);
            return room;
        }
    }
}
