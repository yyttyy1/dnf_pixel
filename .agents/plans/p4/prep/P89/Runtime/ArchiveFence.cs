using System;
using System.IO;
using DnfPixel.Expedition;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal static partial class CampaignDataFolder
    {
        // The envelope stays at v6 while the available skills and side activities change.
        // Gate the directory before roster recovery can publish a new character.
        internal const int ReaderVersion = 15;

        // An older process can still hold exactly the same v6 bytes after a directory
        // upgrade. Check the marker under its writer lock, before replacing either copy.
        internal static void CheckSaveWriter(string file)
        {
            if (Path.GetFileName(file) != "save.json") return;
            var dir = Directory.GetParent(file);
            if (dir?.Parent?.Name == "Characters") dir = dir.Parent.Parent;
            if (dir == null) return;
            if (File.Exists(dir.FullName + ".upgrade.lock")) throw new IOException("版本迁移中，请稍后重新读取。");
            CheckGeneration(dir.FullName, ReaderVersion);
        }

        static void CheckGeneration(string root, int reader)
        {
            string marker = Path.Combine(root, "adventures.version");
            if (Directory.Exists(marker)) throw new InvalidDataException("版本标记被目录占用。");
            string version;
            try { version = File.ReadAllText(marker); }
            catch (FileNotFoundException) { return; } // original V11 and pre-marker saves
            if (version != "v12" && version != "v13" && version != "v14" && version != "v15" ||
                String.CompareOrdinal(version, "v" + reader) > 0)
                throw new InvalidDataException("请使用对应版本的迁前副本，不能覆盖新版存档。");
        }

        static void CheckHeaders(string root, int reader)
        {
            CheckGeneration(root, reader);
            foreach (string name in new[] { "characters.json", "characters.json.bak" })
            {
                string file = Path.Combine(root, name);
                if (File.Exists(file) && ProfileRecovery.Newer(File.ReadAllBytes(file), 2))
                    throw new InvalidDataException("名册或备份来自新版本，请恢复对应版本的完整副本。");
            }
            // P74 import validation also applies to already installed and restored directories.
            var roster = new CharacterRoster(root);
            if (roster.Locked) throw new InvalidDataException(roster.Notice);
            CheckExpeditionFiles(root, roster);
            foreach (var slot in roster.Slots)
            {
                string file = roster.SavePath(slot.Id);
                if (reader < 13 && File.Exists(file + ".side.pending"))
                    throw new InvalidDataException("该角色有新版支线待领取，请使用对应版本的迁前副本。");
                foreach (var path in new[] { file, file + ".bak" })
                {
                    if (!File.Exists(path)) continue;
                    byte[] bytes = File.ReadAllBytes(path);
                    if (ProfileRecovery.Newer(bytes)) throw new InvalidDataException("角色主档或备份来自新版本。");
                    var copy = new ProfileStorage(path).Load();
                    if (copy.Status != ProfileLoadStatus.Current) continue; // J20 owns damaged envelopes.
                    var profile = copy.Profile;
                    CheckOwner(profile, file);
                    if (reader < 13 && profile.unlockedFeatures.Exists(k => k.StartsWith("cosmetic.adventure.", StringComparison.Ordinal)))
                        throw new InvalidDataException("该角色已有新版支线纪念，请使用迁前副本。");
                }
            }
        }

        static void CheckOwner(GameProfile profile, string file)
        {
            foreach (string claim in profile.world.claimedWorldRewards)
            {
                if (!claim.StartsWith("expedition.v1.", StringComparison.Ordinal)) continue;
                string id = Path.Combine(Path.GetDirectoryName(file), "expedition.id");
                string[] fields = claim.Split('.');
                if (!File.Exists(id) || fields.Length != 5 || fields[3] != ExpeditionOwner.Encode(File.ReadAllText(id)))
                    throw new InvalidDataException("远征首胜与角色编号不符，请恢复同一份完整副本。");
            }
        }
    }
}
