using System;
using System.IO;
using DnfPixel.Adventure;

static class WardrobeTests
{
    static void Require(bool value, string name)
    {
        if (!value) throw new Exception(name);
    }

    static void Main(string[] args)
    {
        var folder = Path.Combine(args[0],Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(folder);
        string profile = Path.Combine(folder,"save.json"), path = profile + ".wardrobe";
        File.WriteAllText(profile,"untouched");
        var a = new WardrobeStore(profile);
        var b = new WardrobeStore(Path.Combine(folder,"other","save.json"));
        Require(a.Load(out var status) == 0 && status == null && !File.Exists(path),"default");
        for (int i = 0; i < 4; i++)
        {
            a.Save(i);
            Require(new WardrobeStore(profile).Load(out status) == i && status == null,"restart");
        }
        b.Save(1);
        Require(b.Load(out _) == 1 && a.Load(out _) == 3,"separate roles");
        File.WriteAllText(path,"W1:9");
        Require(a.Load(out status) == 2 && status != null && File.ReadAllText(path) == "W1:9","recover backup");
        a.Save(1);
        Require(a.Load(out _) == 1 && Directory.GetFiles(folder,"*.invalid.*").Length == 1,"preserve malformed");
        try { a.Save(-1); throw new Exception("invalid accepted"); } catch (ArgumentOutOfRangeException) { }
        using (File.Open(path,FileMode.Open,FileAccess.Read,FileShare.None))
        {
            try { a.Save(0); throw new Exception("lock ignored"); } catch (IOException) { }
        }
        Require(a.Load(out _) == 1 && Directory.GetFiles(folder,"*.tmp.*").Length == 0,"failed write");
        File.WriteAllText(path,"broken");
        File.WriteAllText(path + ".bak","broken");
        Require(a.Load(out status) == 0 && status != null && b.Load(out _) == 1,"safe default");
        Require(File.ReadAllText(profile) == "untouched","profile unchanged");
        Console.WriteLine("PASS wardrobe persistence, isolation, backup, malformed, blocked writes, no saved-game mutation");
    }
}
