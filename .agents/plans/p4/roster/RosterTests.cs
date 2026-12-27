using System;
using System.IO;
using System.Web.Script.Serialization;
using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game { void ReloadRoster() { } }

    class RosterTests
    {
        static int cases;
        static void Check(bool ok, string label)
        {
            if (!ok) throw new Exception(label);
            cases++;
        }
        static void Reject<T>(Action call) where T : Exception
        {
            try { call(); }
            catch (T) { cases++; return; }
            throw new Exception("Expected: " + typeof(T));
        }
        static void Main(string[] args)
        {
            var config = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            string root = args[1];
            string db = Path.Combine(root, "characters.json");
            Action<string> initialize = file => { new Campaign(config, file); };
            var roster = new CharacterRoster(root);
            var stale = new CharacterRoster(root);
            string main = roster.SavePath(roster.Selected);
            Check(main == Path.Combine(root, "save.json"), "legacy path");
            initialize(main);
            string original = File.ReadAllText(main);
            foreach (string raw in new[] { "", "    ", "---", "/\\", "初行剑士", " 小 王", "甲\n", "abcdefghijklmn", "\ud800" })
                Reject<ArgumentException>(() => roster.CheckName(raw));
            Reject<ArgumentException>(() => roster.SavePath(".."));
            Reject<IOException>(() => roster.Create("初霜", _ => { throw new IOException(); }));
            Check(!File.Exists(db) && roster.Count == 1, "failure rollback");
            roster.Create("　初霜·A　", initialize);
            string second = roster.Selected;
            string slot = roster.SavePath(second);
            Check(File.Exists(slot) && slot != main, "distinct save");
            Check(roster.Get(second).Name == "初霜·A", "trim");
            Reject<ArgumentException>(() => roster.Create("初霜·ａ", initialize));
            Reject<InvalidOperationException>(() => stale.Rename(stale.Selected, "春风"));
            var campaign = new Campaign(config, slot);
            Check(campaign.Service.TryCommitAtomic(p => { p.gold += 123; return null; }, out _), "award");
            long gold = campaign.P.gold;
            roster = new CharacterRoster(root);
            Check(roster.Selected == second, "persist selection");
            roster.Rename(second, "秋风01");
            Check(roster.SavePath(second) == slot && new CharacterRoster(root).Get(second).Name == "秋风01", "rename identity");
            Reject<ArgumentException>(() => roster.Archive(second, true));
            roster.Select(CharacterRoster.Original);
            roster.Archive(second, true);
            Reject<ArgumentException>(() => roster.Select(second));
            roster.Archive(second, false);
            roster.Select(second);
            Check(new Campaign(config, roster.SavePath(roster.Selected)).P.gold == gold, "progress preserved");
            Check(File.ReadAllText(main) == original, "legacy unchanged");
            for (int i=2; i<CharacterRoster.Capacity; i++) roster.Create("苇" + i, initialize);
            Reject<ArgumentException>(() => roster.Create("多余", initialize));
            File.WriteAllText(db, "broken");
            var backup = new CharacterRoster(root);
            Check(backup.Count == CharacterRoster.Capacity-1 && backup.Notice != null, "fallback");
            backup.Rename(second, "春江");
            Check(new CharacterRoster(root).Get(second).Name == "春江", "repair");
            File.WriteAllText(db + ".bak", "broken");
            File.WriteAllText(db, "broken");
            var bad = new CharacterRoster(root);
            Reject<InvalidOperationException>(() => bad.Rename(bad.Selected, "春江"));
            Check(File.ReadAllText(db) == "broken", "bad original protected");
            Console.WriteLine("PASS: " + cases + " roster checks + M4 HUD compile");
        }
    }
}
