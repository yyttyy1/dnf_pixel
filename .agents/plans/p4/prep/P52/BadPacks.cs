using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;

static class BadPacks
{
    static void Check(bool condition, string label)
    {
        if (!condition) throw new Exception(label);
    }

    static void Main(string[] args)
    {
        var map = File.ReadAllBytes(args[0]);
        var store = new TownModStore(map, "mixed");
        Check(store.Packs.Count == 1 && store.Packs[0].Id == "jade-koi" && store.Issues.Count == int.Parse(args[1]), "isolate failures: "+string.Join(";",store.Issues));
        var invalid = new TownModStore(new byte[8], "mixed");
        Check(invalid.Packs.Count == 0 && !invalid.Select(null,out _), "map mismatch");
        var many = new TownModStore(map,"many");
        Check(many.Packs.Count == 0 && many.Issues.Count==1, "catalog limit");
        var empty = new TownModStore(map,"empty");
        Check(empty.Active==null && !Directory.Exists("empty"),"no directory creation");
        var shared = new TownModStore(map, "mixed");
        var pack = store.Packs[0];
        Check(store.Select(pack,out _) && !shared.Select(null,out _) && shared.Active==null, "parallel edit");
        string path="mixed/settings/town.txt";
        var before=File.ReadAllBytes(path);
        using(var l = new FileStream(path+".writer",FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose))
            Check(!store.Select(null,out _) && store.Active==pack && before.SequenceEqual(File.ReadAllBytes(path)), "writer lock");
        Check(store.Select(null,out _) && store.Active==null, "vanilla");
        File.WriteAllText(path,"bad"); store.Reload();
        Check(store.Active?.Id=="jade-koi" && !store.Select(pack,out _) && store.Select(null,out _) && Directory.GetFiles("mixed/settings","*.invalid.*").Length==1,"recover, reject stale selection, archive");
        string newer="2\ntown\njade-koi\n";
        File.WriteAllText(path,newer); store.Reload();
        Check(store.Active==null && !store.Select(store.Packs[0],out _) && File.ReadAllText(path)==newer,"future version");
        string png="mixed/Mods/Towns/jade-koi/sign.png";
        File.WriteAllBytes(path,before); var image=File.ReadAllBytes(png);
        File.WriteAllBytes(png,new byte[8]); store.Reload();
        Check(store.Active==null && store.Packs.Count==0 && before.SequenceEqual(File.ReadAllBytes(path)),"incomplete reinstallation");
        File.WriteAllBytes(png,image); store.Reload();
        Check(store.Active?.Id=="jade-koi", "reinstalled");
        Console.WriteLine("PASS "+args[1]+" invalid packs isolated; back up, restore, disable, repair, concurrent writer, no overwrite of newer settings");
    }
}
