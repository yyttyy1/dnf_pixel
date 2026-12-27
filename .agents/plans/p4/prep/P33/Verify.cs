using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;

internal static class Verify
{
    const string Sword = "swordsman", Mage = "summoner", Red = "ember-maple", Purple = "lilac-orbit";
    static int checks;
    static void Assert(bool pass, string label)
    {
        if (!pass) throw new Exception("FAIL: " + label);
        checks++;
    }

    static void Broken()
    {
        var store = new SkinModStore("mixed");
        var good = store.ForActor(Sword);
        Assert(good.Count == 1 && good[0].Id == "good" && store.ForActor(Mage).Count == 0,
            "isolation: " + string.Join(",",good.Select(p => p.Id)) + " " + string.Join(";",store.Issues));
        Assert(good[0].Colors[0].From == 0xaabbcc && good[0].Colors[0].To == 0x00ff00, "RGB");
        Assert(store.Issues.Count == int.Parse(File.ReadAllText("mixed/expected.txt")), "individual failures");
        foreach (var issue in store.Issues) Console.WriteLine("skip " + issue);
        var linked = new SkinModStore("linkroot");
        Assert(linked.Issues.Count > 0 && linked.ForActor(Sword).Count == 0 && !linked.TryCreateModsFolder(out _), "ancestor link");
        var excessive = new SkinModStore("many");
        Assert(excessive.Issues.Count == 1 && excessive.ForActor(Sword).Count == 0, "directory budget");
        var pictures = new SkinModStore("manyimages");
        Assert(pictures.Issues.Count == 1 && pictures.ForActor(Sword).Count == 8, "256 pictures");
        var pixels = new SkinModStore("pixels");
        Assert(pixels.Issues.Count == 0, "pixels: " + string.Join(";",pixels.Issues));
        var patches = pixels.ForActor(Sword).Single().Patches;
        Assert(patches.Length == 2 && patches[1].Cell == 8192 && patches[0].Rgba.SequenceEqual(File.ReadAllBytes("expected.rgba")),
            "filters 0..4, row order and alpha");
        Assert(ReferenceEquals(patches[0].Rgba, patches[1].Rgba), "shared name, single decode");
        Console.WriteLine("Rejected " + store.Issues.Count + " invalid entries; good pack isolated. Budgets, links and PNG rows passed.");
    }

    static void Main()
    {
        Broken();
        var empty = new SkinModStore("empty");
        Assert(!Directory.Exists("empty") && !empty.Issues.Any(), "read only, absent root");
        Assert(empty.TryCreateModsFolder(out _) && Directory.Exists(empty.ModsPath), "create on click");
        Assert(empty.TryCreateModsFolder(out _) && !Directory.Exists("empty/settings"), "repeat open");
        var store = new SkinModStore("demo");
        Assert(!store.Issues.Any(), "examples: " + string.Join(";",store.Issues));
        var red = store.ForActor(Sword).Single();
        var purple = store.ForActor(Mage).Single();
        Assert(red.Id == Red && red.Patches.Length == 10 && purple.Id == Purple && purple.Colors.Length > 0, "P35 packs");
        Assert(!store.ForActor("enemy").Any() && !store.TrySelect("enemy",null,out _), "actor");
        Assert(!store.TrySelect(Mage,Red,out _) && !store.TrySelect(Sword,"absent",out _), "missing and cross class");
        const string pref = "demo/settings/skins.json";
        var stale = new SkinModStore("demo");
        Assert(store.TrySelect(Sword, Red, out string err), "first: " + err);
        Assert(!stale.TrySelect(Mage,Purple,out _) && stale.Selected(Mage) == null, "stale writer");
        Assert(store.TrySelect(Mage,Purple,out err), "second: " + err);
        var original = File.ReadAllBytes(pref);
        var restored = new SkinModStore("demo");
        Assert(restored.Selected(Sword).Id == Red && restored.Selected(Mage).Id == Purple, "both persisted");
        using (File.Create(pref+".writer"))
            Assert(!restored.TrySelect(Sword,"",out _) && restored.Selected(Sword).Id == Red, "busy writer");
        File.Delete(pref+".writer");
        var blocked = new SkinModStore("demo", p => p.Actor == Sword ? "old atlas" : null);
        Assert(blocked.Selected(Sword) == null && blocked.Selected(Mage).Id == Purple && !blocked.TrySelect(Sword,Red,out _), "P34 rejects");
        const string source = "demo/Mods/Skins/ember-maple";
        Directory.Move(source,"removed");
        restored.Reload();
        Assert(restored.Selected(Sword) == null && restored.Selected(Mage).Id == Purple && restored.Issues.Any(), "uninstalled");
        Assert(File.ReadAllBytes(pref).SequenceEqual(original), "no preference rewrite");
        Directory.Move("removed",source);
        restored.Reload();
        Assert(restored.Selected(Sword).Id == Red, "reinstalled");
        Assert(restored.TrySelect(Sword,null,out _) && new SkinModStore("demo").Selected(Sword) == null, "reset one");
        File.WriteAllText(pref,"broken");
        restored.Reload();
        Assert(restored.Selected(Sword).Id == Red && restored.Selected(Mage).Id == Purple, "backup");
        Assert(restored.TrySelect(Mage,"",out _) && File.ReadAllBytes(pref+".bak").SequenceEqual(original), "preserve good backup");
        File.WriteAllText(pref,"{\"schema\":2}");
        restored.Reload();
        Assert(!restored.TrySelect(Sword,Red,out _) && File.ReadAllText(pref) == "{\"schema\":2}", "newer record");
        Assert(!Directory.EnumerateFiles("demo/settings","*.tmp.*").Any(), "temp cleanup");
        Console.WriteLine("P35 both actors loaded; " + red.Patches.Length + " patches. Persistence and fallback passed. " + checks + " checks.");
    }
}
