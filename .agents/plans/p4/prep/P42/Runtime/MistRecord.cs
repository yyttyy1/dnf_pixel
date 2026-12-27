using System;
using DnfPixel.SideAdventures;

namespace DnfPixel.MistCrossing
{
    // The receipt belongs to the original seat and survives retries of this trip.
    internal sealed class MistRecord
    {
        readonly ISideKeepsakes store;
        readonly string character;
        internal readonly string RunId = Guid.NewGuid().ToString("N");
        bool submitted;

        internal MistRecord(ISideKeepsakes store)
        {
            this.store = store;
            character = store.State.CharacterId;
            if (string.IsNullOrEmpty(character) || store.Pending) throw new InvalidOperationException();
        }

        internal void Save(MistVoyage voyage)
        {
            if (voyage.Phase != MistPhase.Record || store.State.CharacterId != character) return;
            if (!submitted && store.Pending) return;
            var result = submitted && store.Pending ? store.Retry() :
                store.FinishSolo(SideActivity.MistCrossing, RunId, true, false);
            submitted = true;
            if ((result == SideResult.Applied || result == SideResult.AlreadyApplied) &&
                !store.Pending && store.State.CharacterId == character && store.State.MistSail)
                voyage.Recorded();
        }
    }
}
