using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using DnfPixel.Adventure;

public static class HeroProbe
{
    static double Number(string s) => double.Parse(s, CultureInfo.InvariantCulture);

    public static void Run(string root)
    {
        var actors = new Dictionary<string, TownMotion>();
        var seen = new SortedSet<string>(StringComparer.Ordinal);
        int line = 0, steps = 0, town = 0, moves = 0, walls = 0;
        foreach (string row in File.ReadLines(Path.Combine(root, "reference.tsv")))
        {
            line++;
            string[] v = row.Split('\t');
            double ms = Number(v[2]);
            int x = int.Parse(v[3]), y = int.Parse(v[4]);
            bool run = v[5] == "1";
            if (v[1] == "reset") actors.Add(v[0], new TownMotion(x));
            var actor = actors[v[0]];
            int call = 13;
            bool Move(double dx, double dy)
            {
                string[] delta = v[call++].Split(',');
                if (Math.Abs(Number(delta[0]) - dx) > 1e-12 || Math.Abs(Number(delta[1]) - dy) > 1e-12)
                    throw new Exception("Stride mismatch at " + line);
                moves++;
                if (delta[2] == "0") walls++;
                return delta[2] == "1";
            }
            if (v[1] == "step") { actor.Step(ms, x, run); steps++; }
            if (v[1] == "town") { actor.Advance(ms, x, y, run, Move); town++; }
            var f = actor.Frame;
            if (call != v.Length || f.FrameId != v[6] || f.State != v[7] || f.Face != int.Parse(v[8]) ||
                f.X != Number(v[9]) || f.Dx != Number(v[10]) || f.Ms != Number(v[11]) || f.Remaining != Number(v[12]))
                throw new Exception("Frame mismatch at " + line + ": " + row + " actual: " + f.FrameId + "/" + f.State);
            seen.Add(f.FrameId);
            TownMotion.Look(f.FrameId, line % 4);
            if (!actor.Frame.Equals(f)) throw new Exception("Changed playback on outfit switch");
        }
        var names = new[] { "base", "sleeve", "sword", "both" };
        using (var output = new StreamWriter(Path.Combine(root, "regions.tsv")))
            foreach (string id in seen)
                for (int i = 0; i < 4; i++)
                {
                    var r = TownMotion.Look(id, i);
                    if (!r.Equals(TownMotion.Look(id, names[i]))) throw new Exception("Look name mismatch");
                    output.WriteLine(string.Join("\t", id, names[i], r.Path, r.Slot, r.Page, r.X, r.Y,
                        r.Width, r.Height, r.PageWidth, r.PageHeight, r.BottomY));
                }
        Console.WriteLine($"steps={steps} town={town} moves={moves} walls={walls} frames={seen.Count}");
    }
}
