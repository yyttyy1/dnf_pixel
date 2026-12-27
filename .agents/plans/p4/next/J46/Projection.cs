// Reference contract, not a Unity component. Compile in the campaign assembly.
using System;
using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // The J20/G08 rules own compatibility. This table only names available artwork.
    internal sealed class HandProjection
    {
        internal readonly struct Look
        {
            internal readonly string Seat, Class, Preset, Instance, Item, Visual, Sleeve, State;
            internal readonly int Forge, Rank;
            internal Look(string seat, GameProfile p, string sleeve, string state,
                string instance = null, string item = null, string visual = "none", int forge = 0, int rank = 0)
            {
                Seat = seat; Class = p.classId; Preset = p.activePresetId; Sleeve = sleeve;
                Instance = instance; Item = item; Visual = visual; Forge = forge; Rank = rank; State = state;
            }
        }

        internal readonly struct Skin
        {
            internal readonly string Seat, Instance, Id;
            internal Skin(string seat, string instance, string id) { Seat = seat; Instance = instance; Id = id; }
        }

        readonly Dictionary<(string actor, string item), (string visual, string rig)> art =
            new Dictionary<(string, string), (string, string)>();
        internal void Register(string actor, string item, string visual, string rig) =>
            art.Add((actor, item), (visual, rig));

        // Caller passes a validated profile. A preview may use a separate, validated copy.
        internal Look Resolve(string seat, GameProfile p, ProgressionCatalog catalog,
            int wardrobe, Skin skin = default)
        {
            string sleeve = p.classId == "swordsman" && (wardrobe & 1) != 0 ? "sleeve" : "base";
            string instance;
            try { instance = CombatBuildFactory.ActivePreset(p).weapon; }
            catch (InvalidOperationException) { return new Look(seat, p, sleeve, "invalidPreset"); }
            if (string.IsNullOrEmpty(instance)) return new Look(seat, p, sleeve, "empty");
            var item = CombatBuildFactory.Find(p, instance);
            if (item == null) return new Look(seat, p, sleeve, "missingInstance", instance);
            try
            {
                var def = catalog.Item(item.itemId);
                if (catalog.CheckEquipment(p, def, "weapon", out _) != ProgressionCode.Ok)
                    return new Look(seat, p, sleeve, "invalidWeapon", instance, def.id);
                if (!art.TryGetValue((p.classId, def.id), out var row))
                    return new Look(seat, p, sleeve, "missingVisual", instance, def.id);
                bool overrideOn = skin.Seat == seat && skin.Instance == instance &&
                    skin.Id == "h11_wide" && row.rig == "blade_b1";
                return new Look(seat, p, sleeve, overrideOn ? "skin" : "item", instance, def.id,
                    overrideOn ? skin.Id : row.visual, CombatBuildFactory.WeaponLevel(p, item), item.rank);
            }
            catch (ArgumentException) { return new Look(seat, p, sleeve, "unknownItem", instance, item.itemId); }
        }

        // One per local view. A Profile reference changes only after a successful publish.
        GameProfile observed;
        int lastLook;
        Skin lastSkin;
        internal Look Current { get; private set; }
        internal bool Refresh(string seat, ProgressionService service, int wardrobe, Skin skin = default)
        {
            var p = service.Profile;
            if (ReferenceEquals(observed, p) && seat == Current.Seat && lastLook == wardrobe &&
                skin.Seat == lastSkin.Seat && skin.Instance == lastSkin.Instance && skin.Id == lastSkin.Id)
                return false;
            var next = Resolve(seat, p, service.Catalog, wardrobe, skin);
            observed = p; lastLook = wardrobe; lastSkin = skin;
            if (next.Equals(Current)) return false;
            Current = next;
            return true;
        }
    }
}
