using System;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // Offline only. Run in a fresh, empty directory, never against a campaign folder.
    public static class RecoveryCheck
    {
        const string Original = CharacterRoster.Original;
        const string Sword = "swordsman", Summon = "summoner";
        static readonly byte[] BadMain = { 0xff, 0xfe, 0x00, 0x7b, 0x0d };
        static readonly byte[] BadBackup = { 0x7b, 0x22, 0x63, 0x3a, 0x80, 0x00 };

        static void Check(bool condition, string step)
        {
            if (!condition) throw new InvalidDataException("J20 recovery: " + step);
        }

        static void Refused<T>(Action attempt, string step) where T : Exception
        {
            try { attempt(); }
            catch (Exception e) when (e is T) { return; }
            throw new InvalidDataException("J20 recovery accepted " + step);
        }

        static void Bytes(string file, byte[] expected)
        {
            Check(expected == null ? !File.Exists(file) : File.ReadAllBytes(file).SequenceEqual(expected), file);
        }

        static void Pair(string dir, byte[] main, byte[] backup)
        {
            Bytes(Path.Combine(dir, "save.json"), main);
            Bytes(Path.Combine(dir, "save.json.bak"), backup);
        }

        static ProfileRecovery Offer(string main, ProgressionCatalog catalog)
        {
            var offer = ProfileRecovery.Capture(main, catalog);
            Check(offer != null && offer.ArchiveDirectory == null, "missing offer or premature archive");
            return offer;
        }

        public static string Run(string folder, CombatConfig config)
        {
            if (string.IsNullOrWhiteSpace(folder) || !Directory.Exists(folder) ||
                Directory.EnumerateFileSystemEntries(folder).Any())
                throw new ArgumentException("Expected an existing empty test folder", nameof(folder));
            folder = Path.GetFullPath(folder);
            string Case(string name) => Directory.CreateDirectory(Path.Combine(folder, name)).FullName;
            var root = Case("dual");
            var roster = new CharacterRoster(root);
            string path = roster.SavePath(Original), bak = path + ".bak";
            string index = Path.Combine(root, "characters.json");
            var catalog = roster.CatalogFor(Original, config);
            var keys = InputProfile.CreateDefault();
            Check(keys.Assign(InputActionId.BasicAttack, InputKey.C, BindingConflictResolution.Swap).Changed,
                "swap attack and jump");
            var input = new InputSettingsStore(Path.Combine(root, "input.json"));
            Check(input.Save(keys), "write input fixture");
            var preferences = Preferences.Default(new ScreenMode(1536, 864, true));
            preferences.Sound.Master = 37;
            preferences.Sound.MusicMuted = true;
            var settings = new PreferenceStore(root);
            Check(settings.Save(preferences, out var note), "write preferences: " + note);
            string prefsPath = Path.Combine(root, "preferences.json");
            var inputBytes = File.ReadAllBytes(input.FilePath);
            var prefsBytes = File.ReadAllBytes(prefsPath);

            // A usable backup must go through regular recovery, not new-character creation.
            var healthy = Case("backup");
            string original = Path.Combine(healthy, "save.json");
            Check(ProfileRecovery.Capture(original, catalog) == null, "empty folder");
            string deep = Path.Combine(Case("nesting"), "save.json");
            File.WriteAllText(deep, new string('[', 6000) + new string(']', 6000));
            Offer(deep, catalog);
            var seed = new Campaign(config, original, Sword);
            byte[] good = File.ReadAllBytes(original);
            Check(ProfileRecovery.Capture(original, catalog) == null, "good main");
            File.WriteAllBytes(original + ".bak", good);
            File.WriteAllBytes(original, BadMain);
            var fallback = new ProfileStorage(original).WithCatalog(catalog).Load();
            Check(fallback.Status == ProfileLoadStatus.RecoveredBackup &&
                ProfileCodec.Encode(fallback.Profile) == ProfileCodec.Encode(seed.P) &&
                ProfileRecovery.Capture(original, catalog) == null, "backup fallback");
            Pair(healthy, BadMain, good);

            File.WriteAllBytes(path, BadMain);
            File.WriteAllBytes(bak, BadBackup);
            Check(roster.Preview(Original, config) == null, "unreadable preview");
            // Cancel = discard the offer without confirming. No archive, draft or roster.
            Offer(path, catalog);
            Check(Directory.GetFileSystemEntries(root).Length == 4, "cancel wrote files");
            var blocked = new ProfileStorage(path).WithCatalog(catalog);
            Check(blocked.Load().Profile == null, "damaged pair loaded");
            Refused<IOException>(() => new Campaign(config, path, Sword), "implicit campaign creation");
            Refused<IOException>(() => blocked.Save(seed.P), "implicit reset");
            Pair(root, BadMain, BadBackup);

            int calls = 0;
            void Count() => calls++;
            var pending = Offer(path, catalog);
            using (new FileStream(path + ".writer", FileMode.CreateNew, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose))
                Refused<IOException>(() => pending.Confirm(Count), "profile writer lock");
            foreach (var changed in new[] { path, bak })
            {
                var stale = Offer(path, catalog);
                // Change one invalid byte without changing length or repairing the file.
                byte[] before = File.ReadAllBytes(changed), after = (byte[])before.Clone();
                after[after.Length - 1] ^= 1;
                File.WriteAllBytes(changed, after);
                Refused<InvalidOperationException>(() => stale.Confirm(Count), "stale " + changed);
                Bytes(changed, after);
                File.WriteAllBytes(changed, before);
            }
            Check(calls == 0 && !Directory.EnumerateDirectories(root).Any(), "premature publication");
            Refused<IOException>(() => pending.Confirm(() => {
                Pair(pending.ArchiveDirectory, BadMain, BadBackup);
                calls++;
                throw new IOException("synthetic publication failure");
            }), "callback failure");
            Check(calls == 1 && !File.Exists(index) && roster.Selected == Original, "failed callback published");
            var previous = pending.ArchiveDirectory;
            Pair(root, BadMain, BadBackup);
            Pair(previous, BadMain, BadBackup);

            void NewSummoner() => roster.CreateCampaign("小星铃", Summon, config);
            using (new FileStream(index + ".writer", FileMode.CreateNew, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose))
                Refused<IOException>(() => pending.Confirm(NewSummoner), "roster writer lock");
            Check(!File.Exists(index) && !Directory.Exists(Path.Combine(root, "Characters")), "roster lock draft");
            pending.Confirm(() => {
                Pair(pending.ArchiveDirectory, BadMain, BadBackup);
                Check(!File.Exists(index), "published before archive verification");
                NewSummoner();
            });
            Check(previous != pending.ArchiveDirectory, "archive reused after failure");
            Refused<InvalidOperationException>(() => pending.Confirm(Count), "duplicate confirmation");
            Check(calls == 1, "duplicate callback");
            var reopened = new CharacterRoster(root);
            var id = reopened.Selected;
            Check(!reopened.Locked && reopened.Count == 2 && id == roster.Selected &&
                Guid.TryParseExact(id, "N", out _) && reopened.Get(id).ClassId == Summon &&
                reopened.Get(Original).ClassId == Sword, "independent selected slot");
            var preview = reopened.Preview(id, config);
            string newPath = reopened.SavePath(id);
            Check(newPath == Path.Combine(root, "Characters", id, "save.json") &&
                preview?.classId == Summon && preview.level == 1 && preview.inventory.Any(i => i.itemId == "worn_staff"),
                "new summoner preview");
            var campaign = new Campaign(config, newPath, reopened.Get(id).ClassId);
            Check(ProfileCodec.Encode(campaign.P) == ProfileCodec.Encode(preview) &&
                !campaign.InRoom && !campaign.Pending && campaign.Options.Count > 0, "reopen campaign");
            Check(reopened.Preview(Original, config) == null, "original slot silently replaced");
            Pair(root, BadMain, BadBackup);
            Pair(previous, BadMain, BadBackup);
            Pair(pending.ArchiveDirectory, BadMain, BadBackup);

            // Both lone files, including zero-length files, must remain distinguishable from absence.
            var future = Encoding.UTF8.GetBytes(SaveEnvelope.Create(ProfileCodec.Encode(seed.P), SaveEnvelope.CurrentVersion + 1));
            foreach (bool onlyMain in new[] { true, false })
            {
                string dir = Case(onlyMain ? "only-main" : "only-backup");
                string file = Path.Combine(dir, "save.json");
                string existing = onlyMain ? file : file + ".bak";
                var damaged = onlyMain ? Array.Empty<byte>() : BadBackup;
                File.WriteAllBytes(existing, damaged);
                var one = Offer(file, catalog);
                int confirmed = 0;
                one.Confirm(() => confirmed++);
                Check(confirmed == 1 && Directory.GetFiles(one.ArchiveDirectory).Length == 1, "lone file");
                foreach (var where in new[] { dir, one.ArchiveDirectory })
                    Pair(where, onlyMain ? damaged : null, onlyMain ? null : damaged);
                var stale = Offer(file, catalog);
                File.WriteAllBytes(onlyMain ? file + ".bak" : file, future);
                Refused<InvalidOperationException>(() => stale.Confirm(Count), "appearing newer file");
                Check(calls == 1 && ProfileRecovery.Capture(file, catalog) == null, "newer version accepted");
                Pair(dir, onlyMain ? damaged : future, onlyMain ? future : damaged);
            }

            // At capacity a failed new-slot attempt must preserve every existing character and both roster files.
            for (int n = reopened.Count; n < CharacterRoster.Capacity; n++)
                reopened.CreateCampaign("旅人" + n, Sword, config);
            reopened.Select(id);
            var files = reopened.Slots.Select(s => reopened.SavePath(s.Id)).Concat(new[] { bak, index, index + ".bak" })
                .ToDictionary(p => p, File.ReadAllBytes);
            var full = Offer(path, catalog);
            Refused<ArgumentException>(() => full.Confirm(() => reopened.CreateCampaign("满席测试", Summon, config)), "full roster");
            foreach (var entry in files) Bytes(entry.Key, entry.Value);
            var final = new CharacterRoster(root);
            Check(!final.Locked && final.Selected == id && final.Count == CharacterRoster.Capacity &&
                Directory.GetDirectories(Path.Combine(root, "Characters")).Length == CharacterRoster.Capacity - 1,
                "full roster changed");
            Bytes(input.FilePath, inputBytes);
            Bytes(prefsPath, prefsBytes);
            Check(input.Load().Profile.GetKey(InputActionId.BasicAttack) == InputKey.C &&
                settings.Load(default, out _).Equals(preferences), "settings changed");
            return "J20 recovery PASS: valid backup, cancel, implicit reset denied, profile/roster locks, stale main/backup, " +
                "callback failure/retry, archived originals, single files, future versions, full roster, summoner campaign reopened, input/audio/display unchanged";
        }
    }
}
