using System;
using System.IO;
using System.Linq;
using UnityEngine;
using DnfPixel.Adventure;

static class Probe
{
    static int checks;
    static void Check(bool ok, string step)
    {
        if (!ok) throw new Exception(step);
        ++checks;
    }

    static ResidentModStore Load(string name) => new ResidentModStore(Path.GetFullPath(name));
    static void Main(string[] args)
    {
        bool festival = args.Length > 0;
        int total = festival ? 7 : 6;
        var data = Load("data");
        var slots = ResidentModAtlas.Slots;
        Check(slots.Length == total && data.Packs.Count == total && data.Issues.Count == 0, "checked atlas");
        Check(!File.Exists("data/settings/residents/guard-06B-idle.txt"), "no writes on scan");
        foreach (var pack in data.Packs)
        {
            Check(File.ReadAllBytes(pack.Slot.Skin + ".raw").SequenceEqual(pack.Pixels), "all native rows " + pack.Id);
            File.WriteAllBytes(pack.Slot.Skin + ".display", pack.Pixels);
            Check(data.Selected(pack.Slot) == null && !data.TrySelect(slots[(Array.IndexOf(slots, pack.Slot) + 1) % total],
                pack.Id, out _), "wrong owner rejected");
        }
        string[] before = Compare(data, false, null);
        var stale = Load("data");
        foreach (var p in data.Packs) Check(data.TrySelect(p.Slot, p.Id, out _), "enable " + p.Id);
        Check(!stale.TrySelect(slots[0], "", out _) && stale.Selected(slots[0]) == null, "write conflict");
        var current = Load("data");
        Compare(current, true, before);
        var original = ResidentStreet.Art(5, false);
        Check(ResidentModView.Resolve("smith", "06B", original, true) == original &&
              ResidentModView.Resolve("guard", null, original, true) == original &&
              ResidentModView.Resolve("guard", "06B", original, false) == original, "wrong identity / unavailable source");
        var face = ResidentStreet.Art(5, true);
        Check(ResidentModView.Resolve("guard", "06B", face, true) == face, "fallback source dimensions");
        var a = ResidentModView.Resolve("guard", "06A", original, true);
        var b = ResidentModView.Resolve("guard", "06B", original, true);
        Check(a != b && b != original && (festival ? a != original : a == original), "06A independent key");
        if (festival)
        {
            Check(!current.TrySelect(slots[6], current.Selected(slots[5]).Id, out _), "guard outfit mismatch");
            Check(a.bytes.SequenceEqual(current.Selected(slots[6]).Pixels), "06A actual atlas");
        }
        Check(ResidentModView.Choose(slots[5], null, out _) && !b && original &&
              ResidentModView.Resolve("guard", "06B", original, true) == original &&
              ResidentModView.Resolve("guard", "06A", original, true) == a, "disable one key");
        ResidentModView.Release();
        Check(Texture2D.alive == 0, "release all generated resources");
        TestPanel();
        TestBackup();
        TestRescan();
        var rejected = Load("invalid");
        int bad = int.Parse(File.ReadAllText("invalid/count.txt"));
        Check(rejected.Packs.Count == 1 && rejected.Packs[0].Id == "ginkgo-tea" && rejected.Issues.Count == bad,
            "invalid groups isolated: " + rejected.Packs.Count + " / " + rejected.Issues.Count);
        var overflow = Load("overflow");
        Check(overflow.Packs.Count == 0 && overflow.Issues.Count == 1, "directory limit");
        Console.WriteLine("PASS " + total + " slots, " + bad + " bad packs isolated, " + checks + " checks");
    }

    static string[] Compare(ResidentModStore data, bool enabled, string[] before)
    {
        M4Game.Bind(data);
        var ui = new M4Game();
        var rows = new string[24];
        for (int i = 0; i < 6; ++i)
        for (int variant = 0; variant < 4; ++variant)
        for (int frame = 0; frame < 24; ++frame)
        {
            string transcript = ui.Record(i, frame, variant >= 2, variant % 2 != 0, out var tile);
            Check(tile.builtin != enabled, "visual source");
            if (frame == 0)
            {
                rows[4 * i + variant] = transcript;
                if (enabled) Check(transcript == before[4 * i + variant], "unchanged story and name");
            }
        }
        return rows;
    }

    static void TestPanel()
    {
        var store = Load("data");
        M4Game.Bind(store);
        var slot = ResidentModSlot.Find("guard", "06B");
        var ui = new M4Game();
        ui.Open(5);
        Check(Texture2D.alive == 1 && store.Selected(slot) == null, "preview isolated");
        ui.Page("回到交谈");
        Check(Texture2D.alive == 0 && store.Selected(slot) == null, "cancel preview");
        ui.Open(5);
        const string writer = "data/settings/residents/guard-06B-idle.txt.writer";
        File.WriteAllText(writer, "occupied");
        ui.Page("启用");
        Check(store.Selected(slot) == null && Load("data").Selected(slot) == null, "lock held");
        File.Delete(writer);
        ui.Page("启用");
        Check(store.Selected(slot) != null && Load("data").Selected(slot) != null, "panel confirm");
        ui.Page("恢复原版");
        ui.Close();
        Check(store.Selected(slot) == null && Load("data").Selected(slot) == null && Texture2D.alive == 0, "panel disable");
        Texture2D.fail = true;
        var art = ResidentStreet.Art(0, false);
        Check(ResidentModView.Resolve("smith", "01A", art, true) == art && Texture2D.alive == 0, "upload failure");
        Texture2D.fail = false;
        ResidentModView.Release();
    }

    static void TestBackup()
    {
        const string file = "data/settings/residents/guard-06B-idle.txt";
        var slot = ResidentModSlot.Find("guard", "06B");
        File.WriteAllBytes(file, new byte[] { 0xff });
        var fallback = Load("data");
        Check(fallback.Selected(slot) != null && fallback.Issues.Count == 1, "restore last known selection");
        Check(fallback.TrySelect(slot, "", out _) && Directory.GetFiles("data/settings/residents", "*.invalid.*").Length == 1,
              "preserve broken record");
        File.WriteAllText(file, "2\nfuture");
        var future = Load("data");
        Check(!future.TrySelect(slot, "", out _) && File.ReadAllText(file) == "2\nfuture", "newer schema untouched");
    }

    static void TestRescan()
    {
        var slot = ResidentModSlot.Find("granny", "03B");
        string path = "data/Mods/Residents/ginkgo-tea";
        var ui = new M4Game();
        var original = ResidentStreet.Art(2, false);
        Texture2D Resolve() => ResidentModView.Resolve("granny", "03B", original, true);
        M4Game.Bind(Load("data"));
        var active = Resolve();
        Check(active != original, "P65 live");
        ui.Open(2);
        File.Move(path + "/f23.png", "held.png");
        ui.Page("刷新");
        Check(!active && Resolve() == original, "missing final frame: full strip fallback");
        File.Move("held.png", path + "/f23.png");
        ui.Page("刷新");
        Check(Resolve() != original, "restore final frame");
        Directory.Move(path, "held-pack");
        ui.Page("刷新");
        Check(Resolve() == original, "uninstall");
        Directory.Move("held-pack", path);
        ui.Page("刷新");
        Check(Resolve() != original, "reinstall");
        ui.Close();
        ResidentModView.Release();
        Check(Texture2D.alive == 0, "final resource balance");
    }
}
