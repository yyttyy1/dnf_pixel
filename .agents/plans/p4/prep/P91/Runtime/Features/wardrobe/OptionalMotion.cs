using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    // Only the three append-only P80 sheets are eligible. A lost new effect page
    // must not disable X, A/S/D, old summons, or the original stride cycle.
    internal sealed partial class WornBook
    {
        internal static bool IsExtension(string path, int page) => path switch
        {
            "P4/j50/swordsman/" => page == 1,
            "P4/j51/battle/" => page == 6,
            "P4/j52/summoner/" => page == 6,
            _ => false
        };

        // Reject the entire new action, even the frames which reuse old layers.
        // Prepare() then resolves the same hand and tone in the equipped idle.
        static bool RequiresExtension(string clip, int slot) => clip switch
        {
            SwordForms.Arc or SwordForms.Lift => true,
            "action" => slot >= 376,
            "stride" => slot >= 2048,
            _ => false
        };
    }
}
