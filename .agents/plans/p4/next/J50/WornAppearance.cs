using System;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // Value snapshot only: no mutable profile, preview, mirror clock or service in the renderer.
    internal readonly struct WornAppearance
    {
        internal readonly HandProjection.Look Hand;
        internal readonly WardrobeLook Look;
        internal readonly string SkinId;
        internal WornAppearance(HandProjection.Look hand, WardrobeLook look, string skinId)
        {
            if (look.SkinId != skinId) throw new ArgumentException(nameof(skinId));
            Hand = hand; Look = look; SkinId = skinId;
        }
    }

    internal sealed class AppearanceSession
    {
        readonly HandProjection hand = new HandProjection();
        bool locked;
        WornAppearance current;

        internal AppearanceSession()
        {
            // J46/visuals.csv
        }

        internal WornAppearance Read(string seat, ProgressionService service, WardrobeLook worn, string skinId, bool inRoom)
        {
            if (locked && inRoom && current.Hand.Seat == seat && current.Hand.Class == service.Profile.classId)
                return current;
            hand.Refresh(seat, service, worn.Bits);
            current = new WornAppearance(hand.Current, worn, skinId);
            locked = inRoom;
            return current;
        }

        // Never publish the candidate to hand.Current. A non-active seat has its own class catalog.
        internal WornAppearance Preview(string seat, GameProfile profile, ProgressionCatalog catalog,
            WardrobeLook look, ItemInstance candidate = null)
        {
            if (candidate != null)
            {
                profile = profile.Clone();
                CombatBuildFactory.ActivePreset(profile).Set("weapon",candidate.instanceId);
            }
            var projection = hand.Resolve(seat,profile,catalog,look.Bits);
            return new WornAppearance(projection,look,look.SkinId);
        }
    }
}
