namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // Derive the visible page from keyboard selection. Mouse page turns never enter a room.
        internal const int TownRows = 5;
        internal int TownPage => Selected / TownRows;
        internal int TownPages => (Options.Count + TownRows - 1) / TownRows;

        internal void TurnTownPage(int direction)
        {
            if (InRoom || Pending || TownPages < 2) return;
            Selected = ((TownPage + direction + TownPages) % TownPages) * TownRows;
        }

        string TowerRoute => P.world.landmarkChoice == "unselected" ? "standard" : P.world.landmarkChoice;

        internal bool CanRevisitTower => !InRoom && !Pending && !First.Active && route.Phase == ChapterPhase.Town &&
            P.world.worldFlags.Contains("clear:C1-04") && P.claimedRewards.Contains("c1_c04_boss") &&
            !P.claimedRewards.Contains("c1_h01_lamplighter") && !P.world.discoveredEvents.Contains(WorldService.HiddenEventId) &&
            ChapterGate.CanEnter(Service, TowerRoute, "C1-04", out _);

        void OfferTowerVisit()
        {
            if (!CanRevisitTower) return;
            string way = TowerRoute;
            string path = way == "clock" ? "钟楼旧门" : way == "bridge" ? "哨塔侧路" : "普通山道";
            Options.Add(("C1-04   回访 · 旧塔微光 · " + path, "墙缝里还有微光。等守门人发怒，借它的冲势试试。", () => {
                if (!CanRevisitTower || TowerRoute != way) return;
                if (First.EnterChapter(way, "C1-04", out Message)) Battle = First.Battle;
            }));
        }
    }
}
