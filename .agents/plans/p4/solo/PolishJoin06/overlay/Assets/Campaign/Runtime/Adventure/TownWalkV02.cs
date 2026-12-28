using System;

namespace DnfPixel.Adventure
{
    // Positions are world pixels from the upper left. The masks already include foot clearance.
    internal sealed class TownWalkV02
    {
        internal const int Width = 1536, Height = 864, ViewWidth = 640, ViewHeight = 360;
        internal const int GateX = 720, GateY = 764, GateRadiusX = 46, GateRadiusY = 18;
        // Leave a short walk to the floor seal, clear of the returning hero's feet.
        const int SpawnX = GateX, SpawnY = 716;
        readonly byte[] broken, repaired;
        bool frozen;

        // The gate remains a map landmark, but its floor ellipse replaces the 40 px interaction radius.
        internal static readonly (string id, string name, int x, int y)[] Sites = {
            ("dojo", "道场", 408, 207), ("notice_board", "公告栏", 635, 351), ("workshop", "工坊", 850, 195),
            ("storage", "仓库", 1052, 213), ("inn", "旅馆", 1100, 586), ("gate", "南门", GateX, GateY),
            ("bridge", "断桥", 228, 466), ("clock", "钟楼", 1304, 303), ("cracked_wall", "裂墙", 1385, 567),
            ("shift_board", "班次牌", 724, 168), ("ferry_pier", "西河渡口", 203, 584), ("star_well", "星井", 552, 539)
        };

        internal double X { get; private set; }
        internal double Y { get; private set; }
        internal bool OnGate => InGate(X, Y);

        internal static bool InGate(double x, double y)
        {
            double dx = (x - GateX) / GateRadiusX, dy = (y - GateY) / GateRadiusY;
            return dx * dx + dy * dy <= 1;
        }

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

        internal void ValidateRing()
        {
            // Both bridge states must preserve the entire gate -> spawn -> return -> ring corridor.
            foreach (var m in new[] { broken, repaired })
            {
                for (int y=602; y<=GateY; ++y)
                    if (!Open(m,SpawnX,y)) throw new ArgumentException("南街通道中断");
                for (int x=SpawnX; x<=846; ++x)
                    if (!Open(m,x,602)) throw new ArgumentException("南街阵心不可达");
            }
        }
        internal void LandWest() { ValidateRing(); X = 782; Y = 602; frozen = false; }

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
                if (site.id == "gate" || (hidden && site.id == "cracked_wall")) continue;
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
