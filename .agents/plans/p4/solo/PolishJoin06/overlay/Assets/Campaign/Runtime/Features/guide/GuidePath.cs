using System;
using System.Collections.Generic;

namespace DnfPixel.Adventure
{
    // The interaction centers can sit inside buildings. Search for a walkable point within
    // TownWalkV02.Nearby's open radius instead, keeping the player's subpixel offset.
    internal sealed class GuidePath
    {
        const int W = TownWalkV02.Width, H = TownWalkV02.Height;
        static readonly int[] Steps = { 0, -W, W, -1, 1 };
        readonly byte[] previous = new byte[W * H];
        readonly Queue<int> frontier = new Queue<int>();
        internal readonly List<int> Points = new List<int>();

        internal bool Find(byte[] mask, double fromX, double fromY, int targetX, int targetY, bool gate = false)
        {
            Points.Clear();
            int start = (int)fromY * W + (int)fromX;
            if (fromX < 0 || fromX >= W || fromY < 0 || fromY >= H || mask[start] != 255) return false;
            double aimX = targetX - (fromX - (int)fromX), aimY = targetY - (fromY - (int)fromY);
            // Four-pixel strides for open roads; sample every intermediate footfall. At a narrow
            // doorway or a concave corner retry at 1 px so every legal origin can escape.
            return Search(4) || Search(1);

            bool Search(int stride)
            {
                Array.Clear(previous, 0, previous.Length);
                frontier.Clear();
                frontier.Enqueue(start);
                previous[start] = 255;
                while (frontier.Count > 0)
                {
                    int pos = frontier.Dequeue();
                    int x = pos % W, y = pos / W;
                    double dx = x - aimX, dy = y - aimY;
                    if (gate ? TownWalkV02.InGate(targetX + dx, targetY + dy) : dx * dx + dy * dy < 1600)
                    {
                        for (;;)
                        {
                            Points.Add(pos);
                            if (pos == start) break;
                            pos -= stride * Steps[previous[pos]];
                        }
                        Points.Reverse();
                        return true;
                    }
                    if (y >= stride) Visit(pos, 1, stride);
                    if (y + stride < H) Visit(pos, 2, stride);
                    if (x >= stride) Visit(pos, 3, stride);
                    if (x + stride < W) Visit(pos, 4, stride);
                }
                return false;
            }
            void Visit(int origin, byte dir, int stride)
            {
                int step = Steps[dir], dest = origin + step * stride;
                if (previous[dest] != 0) return;
                for (int i = 1; i <= stride; ++i) if (mask[origin + step * i] != 255) return;
                previous[dest] = dir;
                frontier.Enqueue(dest);
            }
        }
    }

    internal sealed partial class Campaign
    {
        // Keep the dispatcher's real option -> facility mapping. This also covers hidden
        // revisits, both repair previews and the temporary C3 practice drills.
        internal string GuideDestination(int option)
        {
            foreach (var offer in siteOffers)
                if (offer.index == option) return offer.site;
            if (ActiveSite == "bridge" || ActiveSite == "clock") return ActiveSite;
            return "gate";
        }
    }
}
