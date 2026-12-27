using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

namespace DnfPixel.Adventure
{
    // P30's whole-tree copy retains every roster, recovery and sidecar file. The only new
    // versioned datum written at startup is the marker: v6 features need no backfill.
    internal static partial class CampaignDataFolder
    {
        // On a pristine installation no save exists until Campaign has initialized the first seat.
        // Creating the marker earlier would leave a marker-only directory on failed initialization.
        internal static void MarkFirstCampaign(string root, int target)
        {
            string marker = Path.Combine(root, "adventures.version");
            if (File.Exists(marker)) return;
            if (target < 13 || target > 15 || !File.Exists(Path.Combine(root, "save.json")))
                throw new InvalidDataException("请先完成初始角色建档。");
            string temp = marker + "." + Guid.NewGuid().ToString("N");
            ProfileStorage.WriteComplete(temp, Encoding.ASCII.GetBytes("v" + target));
            File.Move(temp, marker);
        }

        internal static string UpgradeAdventures(string root, CombatConfig config, int target)
        {
            if (target < 13 || target > 15) throw new ArgumentOutOfRangeException(nameof(target));
            root = Absolute(root);
            CheckParents(root);
            string marker = Path.Combine(root, "adventures.version");
            string previous = File.Exists(marker) ? File.ReadAllText(marker) : null;
            if (previous == "v" + target) return null;
            int from = previous == "v13" ? 13 : previous == "v14" ? 14 : previous == null ? 12 : 99;
            if (from >= target) throw new InvalidDataException("请使用对应版本的迁前副本，不能覆盖新版存档。");
            string name = root + ".before-v" + target;
            using (Exclusive(name + ".lock"))
            {
                string[] names = Inspect(root);
                if (names.Length == 0) return null; // first launch: let the campaign create its first save
                if (names.Any(n => n.EndsWith(".writer", StringComparison.OrdinalIgnoreCase)))
                    throw new IOException("存档正在写入，稍后重新读取。");
                var held = new List<FileStream>();
                try
                {
                    foreach (string file in names.Where(n => !IsDirectory(n)))
                        held.Add(File.OpenRead(Path.Combine(root, file)));
                    if ((File.Exists(marker) ? File.ReadAllText(marker) : null) != previous) throw new IOException("版本已改变。");
                    var before = CheckSeats(root, config, from);
                    string backup = name + "-" + Guid.NewGuid().ToString("N");
                    string temporary = backup + ".partial";
                    Copy(root, temporary, names);
                    if (!Inspect(root).SequenceEqual(names) || !Inspect(temporary).SequenceEqual(names) ||
                        !CheckSeats(temporary, config, from).SequenceEqual(before)) throw new IOException("迁前备份校验失败。");
                    Directory.Move(temporary, backup);
                    if (previous != null)
                    {
                        var stream = held.Single(h => h.Name == marker);
                        stream.Dispose();
                        if (File.ReadAllText(marker) != previous) throw new IOException("版本已改变。");
                    }
                    string temp = name + ".marker";
                    ProfileStorage.WriteComplete(temp, Encoding.ASCII.GetBytes("v" + target));
                    if (File.ReadAllText(temp) != "v" + target) throw new IOException("迁移版本写入失败。");
                    if (previous == null) File.Move(temp, marker);
                    else File.Replace(temp, marker, null);
                    if (!CheckSeats(root, config, target).SequenceEqual(before)) throw new IOException("迁移核验失败。");
                    return backup;
                }
                finally { foreach (var stream in held) stream.Dispose(); }
            }
        }

        static string[] CheckSeats(string root, CombatConfig config, int version)
        {
            var roster = new CharacterRoster(root);
            if (roster.Locked) throw new InvalidDataException(roster.Notice);
            var result = new List<string>();
            foreach (var slot in roster.Slots)
            {
                string file = roster.SavePath(slot.Id);
                foreach (string input in new[] { file, file + ".bak" })
                {
                    if (!File.Exists(input)) continue;
                    Dictionary<string, object> envelope;
                    try { envelope = SaveJson.Parse(File.ReadAllText(input)) as Dictionary<string, object>; }
                    catch (Exception e) when (e is ArgumentException || e is IndexOutOfRangeException) { continue; }
                    if (envelope != null && envelope.TryGetValue("version", out object raw) &&
                        (raw is long n && n > SaveEnvelope.CurrentVersion || raw is double d && d > SaveEnvelope.CurrentVersion))
                        throw new InvalidDataException("角色主档或备份来自新版本。");
                }
                var profile = roster.Preview(slot.Id, config) ?? throw new InvalidDataException("请先恢复受损的角色主档和备份。");
                SideStore.Read(profile, slot.Id, version);
                SideRequest.Load(file + ".side.pending", slot.Id, profile, version);
                result.Add(slot.Id + ":" + ProfileCodec.Encode(profile));
            }
            return result.ToArray();
        }
    }
}
