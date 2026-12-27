using System;
using DnfPixel.Combat;

namespace DnfPixel.Expedition
{
    // Bits 0..8 are held. Everything else is consumed on one simulation tick. The client can name
    // a slot, never the skill to execute; the host resolves that slot from its own P16 projection.
    public static class ExpeditionIntent
    {
        public const int Mask = (1 << 24) - 1;
        public const int Taps = Mask & ~511;

        static int Axes(int x, int y) => (x < 0 ? 1 : x > 0 ? 2 : 0) | (y < 0 ? 4 : y > 0 ? 8 : 0);
        static int Axis(int pair) => ((pair >> 1) & 1) - (pair & 1);

        public static int Encode(RaidPress input, string[] slots)
        {
            var c = input.Combat;
            int bits = Axes(c.Horizontal, c.Depth) | (((int)c.Held & 15) << 4) | (input.InteractHeld ? 256 : 0);
            if (c.BasicAttack) bits |= 1 << 9;
            if (c.Chase) bits |= 1 << 10;
            if (c.Break) bits |= 1 << 11;
            if (c.Guard) bits |= 1 << 12;
            if (c.Jump) bits |= 1 << 13;
            if (c.Updraft) bits |= 1 << 14;
            if (c.Ward) bits |= 1 << 15;
            if (c.Traverse) bits |= (1 << 16) | (Axes(c.TraverseX, c.TraverseY) << 17);
            for (int i = 0; i < Math.Min(3, slots.Length); i++)
                if (!string.IsNullOrEmpty(slots[i]) && c.Requests(slots[i])) bits |= 1 << (21 + i);
            return bits;
        }

        public static RaidPress Decode(int keys, string[] slots)
        {
            bool Has(int n) => (keys & (1 << n)) != 0;
            string Slot(int i) => i < slots.Length && Has(21 + i) ? slots[i] : null;
            int x = Axis(keys), y = Axis(keys >> 2);
            return new RaidPress(new CombatCommand(x, y, Has(9), Has(10), Has(11), Has(12), Has(13),
                Slot(0), Slot(1), Slot(2), Has(14), Has(16), Has(16) ? Axis(keys >> 17) : x,
                Has(16) ? Axis(keys >> 19) : y, Has(15), (SummonHold)((keys >> 4) & 15)), Has(8));
        }
    }
}
