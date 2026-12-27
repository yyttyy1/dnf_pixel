namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        partial void TryRailCopperMap(ref bool opened) => opened = OpenForgeMaterialMap("rail_copper");
    }
}
