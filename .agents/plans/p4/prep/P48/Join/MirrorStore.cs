using DnfPixel.SideAdventures;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        partial void BindMirrorStore(ref ISideKeepsakes store) => store=game.Sides;
    }
}
