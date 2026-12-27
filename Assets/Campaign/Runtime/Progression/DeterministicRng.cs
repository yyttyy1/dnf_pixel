using System;

namespace DnfPixel.Progression
{
    // SplitMix64：跨平台、无系统随机、测试种子可完全复现。
    public static class DeterministicRng
    {
        public static ulong Next(ref ulong state)
        {
            ulong value = (state += 0x9E3779B97F4A7C15UL);
            value = (value ^ (value >> 30)) * 0xBF58476D1CE4E5B9UL;
            value = (value ^ (value >> 27)) * 0x94D049BB133111EBUL;
            return value ^ (value >> 31);
        }

        public static int Range(ref ulong state, int maxExclusive)
        {
            if (maxExclusive <= 0) throw new ArgumentOutOfRangeException(nameof(maxExclusive));
            return (int)(Next(ref state) % (ulong)maxExclusive);
        }

        public static bool Chance(long seed, float probability)
        {
            probability = Math.Max(0, Math.Min(1, probability));
            ulong state = unchecked((ulong)seed);
            return (Next(ref state) & 0xFFFFFFUL) / 16777216d < probability;
        }
    }
}
