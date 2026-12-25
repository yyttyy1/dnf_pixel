using System;

namespace DnfPixel.Adventure
{
    // Positions are world pixels from the upper left. The masks already include foot clearance.
    internal sealed class TownWalkV02
    {
        internal const int Width = 1536, Height = 864, ViewWidth = 640, ViewHeight = 360;
        const int SpawnX = 720, SpawnY = 728;
        readonly byte[] broken, repaired;
        bool frozen;

        // nav-v02/nav.json in interaction order. These are centers, not walkable approach points.
        static readonly (string id, int x, int y)[] Sites = {
            ("dojo", 408, 207), ("notice_board", 635, 351), ("workshop", 850, 195),
            ("storage", 1052, 213), ("inn", 1100, 586), ("gate", 720, 764),
            ("bridge", 228, 466), ("clock", 1304, 303), ("cracked_wall", 1385, 567)
        };

        internal double X { get; private set; }
        internal double Y { get; private set; }

        // Both buffers are borrowed, read-only, one red byte per pixel, top row first.
        internal TownWalkV02(byte[] brokenRed, byte[] repairedRed)
        {
            if (brokenRed?.Length != Width * Height || repairedRed?.Length != Width * Height ||
                !Open(brokenRed, SpawnX, SpawnY) || !Open(repairedRed, SpawnX, SpawnY) ||
                Open(brokenRed, 190, 466) || !Open(repairedRed, 190, 466))
                throw new ArgumentException("Expected town v02 broken / repaired red masks (1536x864, top down).");
            broken = brokenRed;
            repaired = repairedRed;
            Reset();
        }

        internal void Reset()
        {
            X = SpawnX;
            Y = SpawnY;
            frozen = false;
        }

        static bool Open(byte[] mask, double x, double y) =>
            x >= 0 && y >= 0 && x < Width && y < Height &&
            mask[(int)Math.Floor(y) * Width + (int)Math.Floor(x)] == 255;

        // Input is a displacement, not an axis or a velocity. A zero step updates the menu latch.
        internal bool Move(double dx, double dy, bool bridgeOpen, bool blocked)
        {
            frozen = blocked;
            if (blocked || (dx == 0 && dy == 0)) return false;
            double steps = Math.Ceiling(Math.Sqrt(dx * dx + dy * dy));
            if (!(steps > 0 && steps <= int.MaxValue)) return false;
            double oldX = X, oldY = Y, sx = dx / steps, sy = dy / steps;
            var mask = bridgeOpen ? repaired : broken;
            for (int i = 0; i < (int)steps; ++i)
            {
                double x = X, y = Y;
                if (Open(mask, X + sx, Y)) X += sx;
                if (Open(mask, X, Y + sy)) Y += sy;
                if (X == x && Y == y) break;
            }
            return X != oldX || Y != oldY;
        }

        internal string Nearby(bool hidden)
        {
            if (frozen) return null;
            string id = null;
            double best = 1600;
            foreach (var site in Sites)
            {
                if (hidden && site.id == "cracked_wall") continue;
                double dx = site.x - X, dy = site.y - Y;
                double distance = dx * dx + dy * dy;
                if (distance >= best) continue;
                best = distance;
                id = site.id;
            }
            return id;
        }

        internal readonly struct Window
        {
            internal readonly int X, Y, FootX, FootY;

            internal Window(double x, double y)
            {
                // The browser rounds positive half-pixels upward, unlike default Math.Round.
                int px = (int)Math.Floor(x + .5), py = (int)Math.Floor(y + .5);
                X = Math.Max(0, Math.Min(Width - ViewWidth, px - ViewWidth / 2));
                Y = Math.Max(0, Math.Min(Height - ViewHeight, py - ViewHeight / 2));
                FootX = px - X;
                FootY = py - Y;
            }
        }

        internal Window Lens => new Window(X, Y);
    }
}
