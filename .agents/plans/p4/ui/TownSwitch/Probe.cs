using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;

class Probe
{
    static void Verify(bool ok) { if (!ok) throw new Exception("town style test failed"); }
    static void Main()
    {
        string folder = Directory.CreateDirectory("synthetic").FullName;
        string path = Path.Combine(folder, "town-style-v1.txt");
        string profile = Path.Combine(folder, "characters.json");
        File.WriteAllText(profile,"untouched");
        var store = new TownStyle(folder);
        Verify(store.Applied == 0 && !File.Exists(path));
        Verify(TownStyle.Next(0,-1) == 4 && TownStyle.Next(4,1) == 0);
        foreach (int i in new[] { 1, 2, 3, 4, 0, 4 })
        {
            Verify(store.Save(i) && new TownStyle(folder).Applied == i);
            Verify(File.Exists("Project/Assets/Resources/TownV02/" + TownStyle.Resource(i) + ".bytes"));
        }
        using (File.Open(path,FileMode.Open,FileAccess.Read,FileShare.None))
            Verify(!store.Save(2) && store.Applied == 4);
        Verify(new TownStyle(folder).Applied == 4 && !store.Save(5) && !store.Save(-1));
        File.WriteAllText(path,"unknown");
        Verify(new TownStyle(folder).Applied == 0 && File.ReadAllText(path) == "unknown");
        Verify(File.ReadAllText(profile)=="untouched" && Directory.GetFiles(folder).Length==2);
        Console.WriteLine("PASS 5 scene IDs, wrap, restore, restart, file lock, unknown, untouched profile");
    }
}
