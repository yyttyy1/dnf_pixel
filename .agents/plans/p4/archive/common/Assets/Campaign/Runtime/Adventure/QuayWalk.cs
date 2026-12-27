using System;
using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // J41's exported coordinates are top-down, in native pixels. Solo never consumes duo slots.
    [Serializable] internal sealed class QuayMap
    {
        [Serializable] internal sealed class Landing { public string mapId, facing; public int[] solo; }
        [Serializable] internal sealed class Gate
        {
            public string id, label, destination;
            public int[] center, marker, solo;
        }
        public string mapId, origin;
        public int[] size;
        public int interactionRadius;
        public bool radiusExclusive;
        public Landing arrival, returnToTown;
        public Gate[] sites;
        internal const int Summit = 4, Home = 5, South = 6;
        internal static readonly string[] Ids = { "echo_road", "echo_mine", "echo_rift", "echo_court", "summit", "home_ring", "south_ring" };
        internal static readonly string[] Names = { "西北 · 悬铃棚", "西南 · 吊斗房", "东南 · 潮尺亭", "东北 · 月镜窗", "正北 · 双钟院", "南栈桥 · 回暮铃镇", "南街 · 去候钟埠" };
        internal static bool At(int[] pt, int x, int y) => pt?.Length == 2 && pt[0] == x && pt[1] == y;
        internal bool Valid()
        {
            if (mapId != "bell_quay" || origin != "top-left" || !At(size,640,360) || interactionRadius != 32 || !radiusExclusive ||
                !At(arrival?.solo,320,224) || arrival.facing != "north" || returnToTown?.mapId != "dusk_town" ||
                !At(returnToTown.solo,782,602) || returnToTown.facing != "west" || sites?.Length != 6) return false;
            for (int i = 0; i <= Home; ++i)
            {
                var g = sites[i];
                string target = i < Summit ? EchoLedger.Rooms[i] : i == Summit ? "ENDGAME_TRIAL" : "dusk_town";
                if (g?.id != Ids[i] || string.IsNullOrWhiteSpace(g.label) || g.destination != target || g.marker?.Length != 2 ||
                    g.marker[0] < 12 || g.marker[0] > 628 || g.marker[1] < 12 || g.marker[1] > 348) return false;
                int x = i < 2 ? 116 : i < Summit ? 524 : 320;
                int y = i == Summit ? 92 : i == Home ? 280 : i == 0 || i == 3 ? 112 : 220;
                if (!At(g.center,x,y) || !At(g.solo,i < 2 ? 160 : i < Summit ? 480 : 320,
                    i == Summit ? 140 : i == Home ? 224 : y)) return false;
            }
            return true;
        }
    }

    internal sealed partial class QuayWalk
    {
        internal readonly QuayMap Map;
        readonly byte[] mask;
        readonly int[] parent = new int[640 * 360];
        internal double X { get; private set; }
        internal double Y { get; private set; }
        internal string Heading { get; private set; }
        internal QuayWalk(QuayMap map, byte[] floor)
        {
            if (map?.Valid() != true || floor?.Length != parent.Length || Array.Exists(floor, p => p != 0 && p != 255))
                throw new ArgumentException("候钟埠门牌或通行图不完整");
            Map = map; mask = floor;
            // All door centres, post-fight positions and the return ring must share the spawn component.
            Flood(map.arrival.solo);
            foreach (var g in map.sites)
                if (parent[Index(g.center)] == 0 || parent[Index(g.solo)] == 0)
                    throw new ArgumentException("候钟埠栈道不通：" + g.label);
            Land(QuayMap.Home);
        }
        static int Index(int[] xy) => xy[0] + 640*xy[1];
        bool Open(double x, double y) => x >= 0 && x < 640 && y >= 0 && y < 360 && mask[(int)y * 640 + (int)x] == 255;
        void Flood(int[] to)
        {
            if (!Open(to[0],to[1])) throw new ArgumentException("落点不可通行");
            int start = Index(to);
            var queue = new Queue<int>();
            Array.Clear(parent,0,parent.Length);
            parent[start] = -1; queue.Enqueue(start);
            while (queue.Count > 0)
            {
                int at = queue.Dequeue();
                void Try(int next)
                {
                    if (parent[next] != 0 || mask[next] != 255) return;
                    parent[next] = at + 1; queue.Enqueue(next);
                }
                if (at%640 > 0) Try(at-1);
                if (at%640 < 639) Try(at+1);
                if (at >= 640) Try(at-640);
                if (at < mask.Length-640) Try(at+640);
            }
        }
        internal void Land(int gate)
        {
            var pos = Map.sites[gate].solo;
            X = pos[0]; Y = pos[1];
            Heading = gate == QuayMap.Home ? Map.arrival.facing : gate < 2 ? "west" : gate < 4 ? "east" : "north";
        }
        internal int Guide { get; private set; } = -1;
        internal void PointTo(int gate)
        {
            Guide = gate;
            if (gate >= 0) Flood(Map.sites[gate].center);
        }
        internal IEnumerable<int> Route()
        {
            if (Guide < 0) yield break;
            int p = (int)X + 640*(int)Y;
            while (p >= 0) { yield return p; p = parent[p] - 1; }
        }
        internal bool Move(double dx, double dy)
        {
            int n = (int)Math.Ceiling(Math.Sqrt(dx*dx + dy*dy));
            double ox = X, oy = Y;
            for (int i = 0; i < n; i++)
            {
                if (Open(X + dx/n,Y)) X += dx/n;
                if (Open(X,Y + dy/n)) Y += dy/n;
            }
            if (ox != X) Heading = X < ox ? "west" : "east";
            else if (oy != Y) Heading = Y < oy ? "north" : "south";
            return ox != X || oy != Y;
        }
        internal int Nearby()
        {
            for (int i = 0; i < Map.sites.Length; ++i)
            {
                var c = Map.sites[i].center;
                double dx = c[0]-X, dy = c[1]-Y;
                if (dx*dx + dy*dy >= 32*32) continue;
                // Supercover the ray: a closed pixel or a corner between walls blocks a click.
                int x = (int)X, y = (int)Y, sx = Math.Sign(dx), sy = Math.Sign(dy);
                while (x != c[0] || y != c[1])
                {
                    double tx = x == c[0] ? double.PositiveInfinity : (x + (sx > 0 ? 1 : 0) - X) / dx;
                    double ty = y == c[1] ? double.PositiveInfinity : (y + (sy > 0 ? 1 : 0) - Y) / dy;
                    if (tx <= ty && !Open(x+sx,y) || ty <= tx && !Open(x,y+sy)) return -1;
                    if (tx <= ty) x += sx;
                    if (ty <= tx) y += sy;
                    if (!Open(x,y)) return -1;
                }
                return i;
            }
            return -1;
        }
    }
}
