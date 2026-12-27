using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.MistCrossing;
using DnfPixel.SideAdventures;

// Probe only. Reuse P56's real three-controller adapter; renderers are outside this boundary.
sealed class CumulativeProbe
{
    static void Need(bool ok, string what) { if (!ok) throw new Exception(what); }

    static void Navigation()
    {
        var spec = JsonSerializer.Deserialize<QuayMap>(File.ReadAllBytes("bell_quay_objects.bytes"),
            new JsonSerializerOptions { IncludeFields = true });
        byte[] floor = File.ReadAllBytes("bell_quay_walkmask.bytes");
        var q = new QuayWalk(spec, floor);
        for (int i = 0; i <= QuayMap.Home; ++i)
        {
            q.Land(i);
            Need(!q.CanTouchFerry(), "landing must not board");
            q.PointToFerry();
            foreach (int point in q.Route()) q.Move(point%640-q.X,point/640-q.Y);
            Need(q.FerryGuide && q.CanTouchFerry() && q.Nearby() == -1, "unreachable ferry from " + i);
            q.PointTo(i);
            foreach (int point in q.Route()) q.Move(point%640-q.X,point/640-q.Y);
            Need(!q.FerryGuide && !q.CanTouchFerry() && q.Nearby() == i, "lost existing gate " + i);
        }
        floor[FerryBoard.Y * 640 + FerryBoard.X] = 0;
        var cut = new QuayWalk(spec,floor);
        cut.PointToFerry();
        Need(!cut.FerryConnected && !cut.FerryGuide && !cut.Route().Any(), "unreachable sign still visible");
        cut.PointTo(QuayMap.Home);
        Need(cut.Route().Any(), "unreachable sign blocks return");
        Console.WriteLine("PASS actual quay mask: five gates + south ring to ferry and back, disconnected sign");
    }

    static void Board()
    {
        var list = new FerryRoutes();
        var ids = new[]{ FerryBoard.Mist, FerryBoard.Lantern, FerryBoard.Mirror };
        for (int i=0; i<ids.Length; ++i)
        {
            string id = ids[i];
            Need(list.Register(id,trip=>new Link(trip)), id);
            Need(!list.Register(id,trip=>new Link(trip)) && list.Count==i+1, "double registration");
            Need(!list.TryOpen(i+1,0) && !list.TryOpen(i,1<<i), "future map/invalid option");
            Need(!FerryBoard.CanBoard(new FerryTrip(id,paired:true),true,false), "unverified party");
            Need(FerryBoard.CanBoard(new FerryTrip(id,paired:true),true,true)==(i==2), "wrong party mode");
            for (int k=0;k<=i;++k)
            {
                Need(list.TryOpen(k,0) && list.Current == ids[k], "lost earlier route");
                Need(!list.TryOpen(0,0), "nested map");
                Need(list.Visit.Step(16) == FerryExit.Quay, "exit");
                list.Close(); list.Close();
                Need(list.Current == null && list.Visit == null, "stale map");
            }
        }
        var failed = new FerryRoutes();
        failed.Register(FerryBoard.Mist, trip => throw new IOException());
        failed.Register(FerryBoard.Mirror, trip => new Link(trip));
        Need(!failed.TryOpen(0,0) && failed.Current == null && failed.TryOpen(1,3), "failed trip leaked");
        failed.Close();
        var west = File.ReadAllBytes("mist-west.bytes"); west[0] ^= 1;
        using var bad = new MistVoyage(west,File.ReadAllBytes("mist-east.bytes"),true);
        Need(bad.Exit == Exit.Town, "bad mask did not trigger town fallback");
        Console.WriteLine("PASS 1/2/3 routes, failed boarding recovery, invalid party and damaged-mask return");
    }

    static void Seat()
    {
        for (int mask=0;mask<8;++mask)
        {
            var state = new SideState("A",(mask&1)>0,(mask&2)>0,(mask&4)>0,LanternScene.PaperKite,true);
            var first = KeepsakeReader.ForSeat(state,"A");
            var other = KeepsakeReader.ForSeat(state,"B");
            var book = new KeepsakeReader(); book.Toggle(first);
            Need(book.Reading(first) == first.FerryLamp && !book.Reading(other) && !book.Reading(first), "bookmark leaked");
            Need(first.QingTang06A == first.LanternUnlocked && !other.QingTang06A && !other.FerryLamp, "scene leak");
            Need(KeepsakeReader.ShowBadge(first,"A") == state.MirrorBadge && !KeepsakeReader.ShowBadge(first,"B"), "badge leaked");
        }
        Console.WriteLine("PASS eight independent keepsake combinations, seat change clears page, lamp, outfit and badge");
    }

    public static void Main() { Link.Main(); Board(); Navigation(); Seat(); }
}
