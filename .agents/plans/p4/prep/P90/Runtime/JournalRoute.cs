namespace DnfPixel.Adventure
{
    internal sealed partial class QuayWalk
    {
        // The ferry is a sign, not a seventh indexed gate. Reuse the existing floor graph.
        internal bool FerryGuide { get; private set; }
        internal void PointToFerry()
        {
            if (FerryGuide || !FerryConnected) return;
            Guide = -1;
            Flood(new[] { FerryBoard.X, FerryBoard.Y });
            FerryGuide = true;
        }
    }

    internal sealed partial class WorldDriver
    {
        internal JournalTask QuayLead => AtQuay && FerrySolo && Destination < 0 ? game.OptionalLead : null;

        void CrossWithJournal()
        {
            if (game.OptionalLead == null) game.StopTracking();
            SyncJournalRoute();
        }

        // Only the selected optional target can own the path; never override five-door or party routing.
        internal void SyncJournalRoute()
        {
            if (!AtQuay || !FerrySolo || Destination >= 0) return;
            var lead = QuayLead;
            if (lead?.Site == "south_ring")
            {
                if (FerrySign) { Quay.PointToFerry(); return; }
                game.StopTracking();
                game.Message = "摆渡牌暂时无法抵达。可从南栈桥回镇。";
            }
            else if (lead != null)
            {
                if (Quay.Guide != QuayMap.Home) Quay.PointTo(QuayMap.Home);
                return;
            }
            if (Quay.FerryGuide || Quay.Guide == QuayMap.Home) Quay.PointTo(-1);
        }

        internal void CancelQuayLead()
        {
            if (QuayLead == null) return;
            game.StopTracking();
            SyncJournalRoute();
        }

        int JournalBoat()
        {
            var task = QuayLead;
            if (task?.Site == "south_ring")
                for (int i = 0; i < Ferries.Count; i++)
                    if (task.Id == "sail:" + Ferries[i].Id) return i;
            return 0;
        }
    }
}
