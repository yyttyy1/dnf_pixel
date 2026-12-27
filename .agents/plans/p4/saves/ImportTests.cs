using System;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game { void ReloadRoster() { } }

    static class ImportTests
    {
        static int count;
        static void Check(bool ok, string title)
        {
            if (!ok) throw new Exception(title);
            count++;
        }
        static void Reject<T>(Action action) where T : Exception
        {
            try { action(); }
            catch (T) { count++; return; }
            throw new Exception("Expected rejection: " + typeof(T));
        }
        static void Main(string[] args)
        {
            var config = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            var catalog = new ProgressionCatalog(config);
            var home = Path.Combine(args[1], "CampaignProfile");
            string source = Path.Combine(args[1], "旧存档.json");
            var current = new CharacterRoster(home);
            string main = current.SavePath(current.Selected);
            new Campaign(config, main);
            string oldMain = File.ReadAllText(main);
            string db = Path.Combine(home, "characters.json");
            var legacy = new ProgressionService(config, new ProfileStorage(Path.Combine(args[1], "fixture.json"))).Profile;
            legacy.level = 5;
            legacy.gold = 7812;
            legacy.world.landmarkChoice = "bridge";
            legacy.claimedRewards.AddRange(new[] { "floor:1", "floor:2", "floor:3" });
            legacy.materials.Add(new MaterialStack { itemId = "iron_ore", quantity = 1 });
            string envelope = SaveEnvelope.Create(ProfileCodec.EncodeLegacyV2(legacy), 2);
            File.WriteAllText(source, envelope);
            var draft = new LegacyImport('"' + source + '"', catalog);
            Check(draft.After.presets.Count == 3 && draft.Before.presets.Count == 2, "new slot");
            Check(draft.After.claimedRewards.Contains("c1_c04_boss") && draft.After.world.worldFlags.Contains("clear:C1-04"), "claims");
            Check(!File.Exists(db) && !Directory.Exists(Path.Combine(home, "Characters")), "disk-free preview");
            // Original clear: 3 ore; new clear: 6. Old balance 1 + the difference, never the spent 2.
            Check(draft.After.materials.Single(m => m.itemId == "iron_ore").quantity == 4, "only credit the first-clear delta");
            Reject<ArgumentException>(() => draft.Publish(current, "初行剑士"));
            Reject<InvalidOperationException>(() => new LegacyImport("save.json", catalog));
            Reject<InvalidOperationException>(() => new LegacyImport(@"\\server\share\save.json", catalog));
            Reject<InvalidOperationException>(() => new LegacyImport(main, catalog));
            File.WriteAllText(source + ".bak", envelope);
            File.WriteAllText(source, envelope.Replace("7812", "7813"));
            Reject<ArgumentException>(() => new LegacyImport(source, catalog));
            Reject<InvalidOperationException>(() => draft.Publish(current, "旧剑"));
            Check(!File.Exists(db) && current.Count == 1, "changed file not accepted");
            File.WriteAllText(source, SaveEnvelope.Create(new string('[', 15000), 2));
            Reject<InvalidDataException>(() => new LegacyImport(source, catalog));
            File.WriteAllText(source, new string('[', 15000));
            Reject<InvalidDataException>(() => new LegacyImport(source, catalog));
            File.WriteAllText(source, envelope);
            using (var writer = new FileStream(db + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
                Reject<IOException>(() => draft.Publish(current, "旧剑"));
            Check(!File.Exists(db) && current.Count == 1, "busy transaction not committed");
            var stale = new CharacterRoster(home);
            new LegacyImport(source + ".bak", catalog).Publish(current, "旧剑");
            string imported = current.Selected;
            string file = current.SavePath(imported);
            string first = File.ReadAllText(file);
            SaveEnvelope.Decode(first, out int v, out _);
            Check(v == 3 && file != source && file != main, "independent v3");
            Check(new CharacterRoster(home).Selected == imported, "reload selection");
            var reopened = new Campaign(config, file);
            Check(reopened.P.gold == 7812 && reopened.P.world.landmarkChoice == "bridge", "legacy data");
            Check(ProfileCodec.Encode(reopened.P) == ProfileCodec.Encode(draft.After) && File.ReadAllText(file) == first, "claims only once");
            Reject<InvalidOperationException>(() => draft.Publish(stale, "并发"));
            current.Select(CharacterRoster.Original);
            current.Archive(imported, true);
            var rolledBack = new CharacterRoster(home);
            Check(rolledBack.Selected == CharacterRoster.Original && rolledBack.Count == 1, "rollback via archive");
            Check(File.ReadAllText(main) == oldMain && File.ReadAllText(file) == first, "both intact");
            Check(File.ReadAllText(source) == envelope && File.ReadAllText(source + ".bak") == envelope, "sources intact");
            rolledBack.Archive(imported, false);
            rolledBack.Select(imported);
            for (int i = rolledBack.Count; i < CharacterRoster.Capacity; i++)
                rolledBack.Create("新剑" + i, destination => { new Campaign(config, destination); });
            Reject<ArgumentException>(() => draft.Publish(rolledBack, "无空席"));
            Check(new CharacterRoster(home).Count == CharacterRoster.Capacity && File.ReadAllText(main) == oldMain, "full roster intact");
            Console.WriteLine("PASS: " + count + " import checks + campaign and roster HUD compile");
        }
    }
}
