using System;

namespace DnfPixel.Adventure
{
    // Physical order in P4/forge/items.png. Never use a row number from the mutable item table.
    internal static class ItemIcons
    {
        static readonly string[] Ids = {
            "worn_sword", "watchman_blade", "tempered_blade", "gatebreaker_edge",
            "scout_jacket", "ashguard_mail", "windstep_boots", "reckless_boots",
            "watch_charm", "echo_charm", "duelist_charm", "iron_ore",
            "ash_wood", "gate_shard", "bell_cord", "pit_shoulders",
            "rail_shoulders", "rail_trousers", "signal_belt", "pulley_bracelet",
            "tide_ring", "dial_compass", "reflection_stone", "moon_earring",
            "tower_seal", "rail_copper", "rail_core", "rift_salt",
            "tide_core", "moon_quartz", "dial_core"
        };
        internal static int Tile(string itemId) => Array.IndexOf(Ids, itemId);
    }
}
