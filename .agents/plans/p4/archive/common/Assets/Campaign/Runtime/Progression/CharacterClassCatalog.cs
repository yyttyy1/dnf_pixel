using System;

namespace DnfPixel.Progression
{
    public static class CharacterClassCatalog
    {
        public const string Swordsman = "swordsman", Summoner = "summoner";
        internal static bool JourneyClass(string classId) => classId == Swordsman || classId == Summoner;

        static readonly (string sword, string staff)[] Pairs = {
            ("worn_sword", "worn_staff"), ("watchman_blade", "watchman_staff"),
            ("tempered_blade", "tempered_staff"), ("gatebreaker_edge", "gatebreaker_staff")
        };

        public static string Require(string classId) => JourneyClass(classId)
            ? classId : throw new ArgumentException("未知职业：" + classId);
        public static string Name(string classId) => Require(classId) == Summoner ? "召唤师" : "剑士";
        public static string WeaponItemId(string classId) => ForClass(classId, "worn_sword");

        // Shared items are not remapped. Never use this to repair an existing inventory.
        public static string ForClass(string classId, string itemId)
        {
            Require(classId);
            foreach (var pair in Pairs)
                if (itemId == pair.sword || itemId == pair.staff)
                    return classId == Summoner ? pair.staff : pair.sword;
            return itemId;
        }

        public static bool CanUseWeapon(string classId, string itemId)
        {
            Require(classId);
            foreach (var pair in Pairs)
                if (itemId == (classId == Summoner ? pair.staff : pair.sword)) return true;
            return false;
        }
    }
}
