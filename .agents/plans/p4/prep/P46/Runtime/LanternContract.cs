using System;

namespace DnfPixel.LanternWalk
{
    // The first stand supplies the cue. The second stand holds the contested flame.
    public enum LanternOrder { CopperFirst = 1, KiteFirst = 2 }
    public enum LanternAid { None = 0, SideLight = 1, WindVane = 2 }
    public enum LanternState { Unlit, Burning, Stolen, Recovered }
    public enum LanternEnding { None, Guarded, Reclaimed, Uncovered }

    // One authoritative 120 Hz combat tick. Combine simultaneous events before delivery.
    [Flags]
    public enum LanternBeat
    {
        None = 0, Theft = 1, Reclaim = 2, Sealed = 4, Uncovered = 8, Cleared = 16, Fallen = 32
    }
}
