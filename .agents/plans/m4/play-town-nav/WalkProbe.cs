using System;
using System.Globalization;
using System.IO;
using DnfPixel.Adventure;

public static class WalkProbe
{
    static void Check(bool condition, string label)
    {
        if (!condition) throw new Exception(label);
    }

    static double Number(string s) => double.Parse(s, CultureInfo.InvariantCulture);

    public static void Run(string dir)
    {
        var broken = File.ReadAllBytes(Path.Combine(dir, "broken.bytes"));
        var repaired = File.ReadAllBytes(Path.Combine(dir, "repaired.bytes"));
        var nav = new TownWalkV02(broken, repaired);
        Check(nav.X == 720 && nav.Y == 728 && nav.Nearby(false) == "gate", "spawn");
        Check(nav.Lens.X == 400 && nav.Lens.Y == 504 && nav.Lens.FootY == 224, "spawn lens");
        Check(!nav.Move(100, -100, false, true) && nav.Nearby(false) == null &&
            nav.X == 720 && nav.Y == 728 && nav.Lens.X == 400 && nav.Lens.Y == 504, "menu freeze");
        Check(!nav.Move(0, 0, false, false) && nav.Nearby(false) == "gate", "idle unfreeze");
        nav.Move(0, -4, false, false);
        Check(nav.Y == 724 && nav.Nearby(false) == null, "exact radius excluded");
        nav.Move(.5, .5, false, false);
        Check(nav.Nearby(false) == "gate" && nav.Lens.X == 401 && nav.Lens.FootY == 221, "inside, round halves up");
        var a = new TownWalkV02.Window(0, 0);
        var b = new TownWalkV02.Window(1535, 863);
        Check(a.X == 0 && a.Y == 0 && a.FootX == 0 && a.FootY == 0 &&
            b.X == 896 && b.Y == 504 && b.FootX == 639 && b.FootY == 359, "lens limits");
        nav.Reset();
        nav.Move(0, -262, false, false);
        nav.Move(-1200, 0, false, false);
        Check(nav.X == 244 && nav.Y == 466 && !nav.Move(-.01, 0, false, false), "broken, floor, no tunneling");
        Check(nav.Move(-126, 0, true, false) && nav.X == 118 && nav.Lens.X == 0, "repair on same foot");

        int approaches = 0;
        foreach (string line in File.ReadLines(Path.Combine(dir, "routes.txt")))
        {
            var row = line.Split(' ');
            bool bridge = row[0] == "repaired";
            nav.Reset();
            for (int i = 2; i < row.Length; i += 2)
            {
                int x = int.Parse(row[i]), y = int.Parse(row[i+1]);
                nav.Move(x - nav.X, y - nav.Y, bridge, false);
                Check(nav.X == x && nav.Y == y, $"{row[0]} {row[1]} at {x},{y}");
            }
            if (row[1] == "west") continue;
            Check(nav.Nearby(false) == row[1] && nav.Nearby(true) == (row[1] == "cracked_wall" ? null : row[1]), row[1]);
            Check(!nav.Move(5, 3, bridge, true) && nav.Nearby(false) == null, "blocked " + row[1]);
            ++approaches;
        }
        Check(approaches == 18, "two sets of nine approaches");

        int steps = 0;
        foreach (string line in File.ReadLines(Path.Combine(dir, "trace.txt")))
        {
            if (line == "reset") { nav.Reset(); continue; }
            var r = line.Split(' ');
            bool moved = nav.Move(Number(r[0]), Number(r[1]), r[2] == "1", false);
            var lens = nav.Lens;
            Check(moved == (r[3] == "1") && nav.X == Number(r[4]) && nav.Y == Number(r[5]) &&
                lens.X == int.Parse(r[6]) && lens.Y == int.Parse(r[7]) && lens.FootX == int.Parse(r[8]) &&
                lens.FootY == int.Parse(r[9]) && (nav.Nearby(false) ?? "-") == r[10], $"trace {steps}: {line}");
            ++steps;
        }
        Check(steps > 250, "empty Edge movement trace");
        Console.WriteLine($"PASS: {steps - 250} stroll displacements + 250 diagonal probes, {approaches} approaches, bridge, radius, lens, menu");
    }
}
