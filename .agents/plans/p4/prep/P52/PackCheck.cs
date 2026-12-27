using System;
using System.IO;
using DnfPixel.Adventure;

static class PackCheck
{
    static int Main(string[] args)
    {
        var store = new TownModStore(File.ReadAllBytes(args[0]), args[1]);
        foreach (var issue in store.Issues) Console.Error.WriteLine(issue);
        foreach (var pack in store.Packs)
        {
            Console.Write("P52 " + pack.Id + ":");
            for (int i = 0; i < pack.Tiles.Length; ++i)
                if (pack.Tiles[i] != null) Console.Write(" " + TownModSlot.At(i).Key);
            Console.WriteLine();
        }
        if (store.Packs.Count == 0) Console.Error.WriteLine("Expected Mods/Towns/<id>/town.json");
        return store.Packs.Count > 0 && store.Issues.Count == 0 ? 0 : 1;
    }
}
