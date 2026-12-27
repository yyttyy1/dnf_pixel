using System;

namespace DnfPixel.Progression
{
    public static partial class ProfileCodec
    {
        // Frozen cumulative XP thresholds, not a second live leveling curve. A bare envelope
        // must migrate identically before the catalog is built, including a backup or v3 copy.
        static readonly int[] LegacyXP = {
            0, 60, 150, 270, 420, 610, 840, 1120, 1460, 1880,
            2380, 2888, 3404, 3928, 4460, 5001, 5551, 6109, 6676, 7252,
            7837, 8431, 9035, 9648, 10270, 10902, 11544, 12196, 12858, 13530,
            14212, 14904, 15606, 16319, 17043, 17777, 18522, 19278, 20045, 20823,
            21613, 22414, 23226, 24050, 24886, 25734, 26594, 27466, 28350, 29246,
            30154, 31075, 32009, 32955, 33914, 34886, 35871, 36869, 37881, 38906,
            39944, 40996, 42062, 43142, 44236, 45344, 46466, 47602, 48752, 49917,
            51097, 52291, 53500, 54724, 55963, 57217, 58487, 59772, 61072, 62388,
            63720, 65068, 66432, 67812, 69208, 70620, 72048, 73493, 74955, 76433,
        };
        static readonly int[] VersionSixXP = {
            0, 60, 150, 270, 420, 610, 840, 1120, 1460, 1880,
            3404, 4460, 5551, 7252, 9035, 10902, 12196, 13530, 15606, 17043,
            19278, 20823, 22414, 23226, 25734, 27466, 29246, 30154, 32955, 34886,
            36869, 38906, 39944, 42062, 44236, 46466, 48752, 49917, 52291, 54724,
            57217, 59772, 61072, 62388, 65068, 67812, 69208, 72048, 73493, 76433,
        };

        internal static void MigrateLevels(GameProfile profile)
        {
            int level = profile.level, xp = profile.experience;
            if (level < 1 || level > LegacyXP.Length || xp < 0 ||
                (level == LegacyXP.Length ? xp != 0 : xp >= LegacyXP[level] - LegacyXP[level - 1]))
                throw new ArgumentException("旧档等级或经验异常");
            int total = LegacyXP[level - 1] + xp;
            int at = System.Array.BinarySearch(VersionSixXP, total);
            if (at < 0) at = ~at - 1;
            profile.level = at + 1;
            profile.experience = total - VersionSixXP[at];
        }
    }
}
