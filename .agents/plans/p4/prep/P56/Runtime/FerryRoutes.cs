using System;
using System.Collections.Generic;

namespace DnfPixel.Adventure
{
    // Local visits never own a network ticket. A mirror room must go through the paired handshake.
    internal sealed class FerryRoutes
    {
        internal sealed class Route
        {
            internal readonly string Id, Label, Hint;
            internal readonly string[] Options;
            internal Func<FerryTrip, IFerryVisit> Open;
            internal Route(string id, string label, string hint, params string[] options)
            { Id = id; Label = label; Hint = hint; Options = options; }
        }

        readonly Route[] routes = {
            new Route(FerryBoard.Mist, "雾渡 · 夜航", "在缆桥和苇滩之间选路，取得信号后去北栈桥试灯。返埠后可另选一条路。", "登船去雾渡"),
            new Route(FerryBoard.Lantern, "巡灯街 · 百工灯会", "引车到两座灯台，亲手点灯守火。失火可追回，也可等傀儡开罩。先点哪盏？", "先点铜叶", "先点纸鸢"),
            new Route(FerryBoard.Mirror, "双影馆 · 演武", "留位引光，拨镜破屏后反击。完整演武可留纪念，单段练习不结算。", "完整演武", "练一段 · 留位", "练一段 · 折返", "练一段 · 破屏")
        };
        readonly List<Route> visible = new List<Route>();
        internal int Count => visible.Count;
        internal Route this[int i] => visible[i];
        internal bool Register(string id, Func<FerryTrip, IFerryVisit> open)
        {
            var route = Array.Find(routes, r => r.Id == id);
            if (route == null || open == null || route.Open != null) return false;
            route.Open = open;
            visible.Clear();
            foreach (var row in routes) if (row.Open != null) visible.Add(row);
            return true;
        }

        internal IFerryVisit Visit { get; private set; }
        internal string Current { get; private set; }
        internal bool TryOpen(int row, int option)
        {
            if (Visit != null || (uint)row >= Count || (uint)option >= visible[row].Options.Length) return false;
            Route route = visible[row];
            bool practice = route.Id == FerryBoard.Mirror && option > 0;
            var trip = new FerryTrip(route.Id, practice ? FerryMode.Practice : FerryMode.Full,
                kiteFirst: route.Id == FerryBoard.Lantern && option == 1, practicePart: practice ? option - 1 : 0);
            if (!FerryBoard.CanBoard(trip, false, false)) return false;
            try
            {
                Visit = route.Open(trip);
                if (Visit?.MapId == route.Id) { Current = route.Id; return true; }
            }
            catch (Exception) { /* Failed staging leaves the existing quay intact. */ }
            Close();
            return false;
        }

        internal void Close()
        {
            var prior = Visit;
            Visit = null;
            Current = null;
            try { prior?.Dispose(); }
            catch (Exception) { /* A visit cannot hold the player on a failed map. */ }
        }
    }
}
