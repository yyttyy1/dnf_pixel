using DnfPixel.SideAdventures;

namespace DnfPixel.Adventure
{
    // The selected roster entry can change one frame before the new campaign binds.
    // A bookmark is transient; no grant, profile or book index is stored here.
    internal sealed class KeepsakeReader
    {
        string bookmark;

        internal static SideState ForSeat(SideState committed, string rosterId) =>
            !string.IsNullOrWhiteSpace(rosterId) && committed.CharacterId == rosterId ? committed : default;

        internal static bool ShowBadge(SideState state, string target) =>
            state.MirrorBadge && state.CharacterId == target;

        internal bool Reading(SideState state)
        {
            if (!state.MistSail || bookmark != state.CharacterId) Close();
            return bookmark != null;
        }

        internal void Toggle(SideState state) =>
            bookmark = !Reading(state) && state.MistSail ? state.CharacterId : null;

        internal void Close() => bookmark = null;
    }
}
