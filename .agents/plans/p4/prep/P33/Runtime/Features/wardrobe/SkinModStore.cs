using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal sealed class SkinModStore
    {
        readonly List<string> issues = new List<string>();
        readonly List<SkinModPack> swordsman = new List<SkinModPack>(), summoner = new List<SkinModPack>();
        readonly Func<SkinModPack, string> validate;
        readonly string settings, path;
        string swordId, summonId;
        byte[] observed;
        bool writable, damaged;
        internal string ModsPath { get; }
        internal IReadOnlyList<string> Issues => issues;

        internal SkinModStore(string dataRoot = null, Func<SkinModPack, string> validate = null)
        {
            this.validate = validate;
            if (dataRoot == null)
            {
                string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (string.IsNullOrEmpty(local)) { issues.Add("无法定位本机用户目录。"); return; }
                dataRoot = Path.Combine(local, "DnfPixel");
            }
            string root = Path.GetFullPath(dataRoot);
            ModsPath = Path.Combine(root, "Mods", "Skins");
            settings = Path.Combine(root, "settings");
            path = Path.Combine(settings, "skins.json");
            Reload();
        }

        internal IReadOnlyList<SkinModPack> ForActor(string actor)
        {
            if (actor == "swordsman") return swordsman;
            if (actor == "summoner") return summoner;
            return Array.Empty<SkinModPack>();
        }

        SkinModPack Find(string actor, string id)
        {
            if (!string.IsNullOrEmpty(id))
                foreach (var pack in ForActor(actor)) if (pack.Id == id) return pack;
            return null;
        }

        internal SkinModPack Selected(string actor) => Find(actor, actor == "swordsman" ? swordId : summonId);

        internal bool TryCreateModsFolder(out string error)
        {
            try
            {
                if (!SkinModFiles.DirectoryPresent(ModsPath)) Directory.CreateDirectory(ModsPath);
                if (!SkinModFiles.DirectoryPresent(ModsPath)) throw new IOException();
                error = null;
                return true;
            }
            catch (Exception) { error = "无法打开皮肤目录，请检查权限与链接。"; return false; }
        }

        internal void Reload()
        {
            if (ModsPath == null) return;
            issues.Clear();
            swordsman.Clear(); summoner.Clear();
            try { Scan(); }
            catch (Exception) { issues.Add("皮肤目录无法读取，请检查权限与链接。"); }
            ReadSettings();
            if (swordId != "" && Selected("swordsman") == null) issues.Add("剑士皮肤已失效，暂用原装。");
            if (summonId != "" && Selected("summoner") == null) issues.Add("召唤师皮肤已失效，暂用原装。");
        }

        void Scan()
        {
            if (!SkinModFiles.DirectoryPresent(ModsPath)) return;
            var names = new List<string>();
            var unique = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var duplicates = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string dir in Directory.EnumerateFileSystemEntries(ModsPath))
            {
                if (names.Count == 64) { issues.Add("皮肤目录超过 64 项，精简后请刷新。"); return; }
                string id = Path.GetFileName(dir);
                names.Add(id);
                if (!unique.Add(id)) duplicates.Add(id);
            }
            names.Sort(StringComparer.Ordinal);
            var scan = new SkinModFiles.Scan();
            foreach (string id in names)
            {
                if (!SkinModManifest.Id(id)) { issues.Add("发现无效皮肤目录名。"); continue; }
                if (duplicates.Contains(id)) { issues.Add(id + "：重复标识。"); continue; }
                try
                {
                    var pack = scan.Load(Path.Combine(ModsPath, id), id);
                    string reason = validate?.Invoke(pack);
                    if (!string.IsNullOrEmpty(reason)) { issues.Add(id + "：" + reason); continue; }
                    (pack.Actor == "swordsman" ? swordsman : summoner).Add(pack);
                }
                catch (InvalidDataException ex) { issues.Add(id + "：" + ex.Message); }
                catch (ArgumentException) { issues.Add(id + "：清单不是有效的 UTF-8 JSON。"); }
                catch (Exception) { issues.Add(id + "：无法读取或验证该皮肤。"); }
            }
        }

        static byte[] Encode(string sword, string summon)
        {
            // IDs use a strict ASCII alphabet, no quoting or escaping necessary.
            string fields = "{\"schema\":1,\"swordsman\":\"" + sword + "\",\"summoner\":\"" + summon + "\"";
            using (var hash = SHA256.Create())
            {
                string digest = Convert.ToBase64String(hash.ComputeHash(SkinModManifest.Utf8.GetBytes(fields)));
                return SkinModManifest.Utf8.GetBytes(fields + ",\"checksum\":\"" + digest + "\"}");
            }
        }

        static bool Same(byte[] a, byte[] b)
        {
            if (a == null || b == null) return a == b;
            if (a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; ++i) if (a[i] != b[i]) return false;
            return true;
        }

        static byte[] Read(string file)
        {
            try { return SkinModFiles.Read(file, 1024); }
            catch (FileNotFoundException) { return null; }
        }

        static bool Decode(byte[] data, out string sword, out string summon)
        {
            sword = summon = "";
            if (data == null) return false;
            try
            {
                var obj = SaveJson.Parse(SkinModManifest.Utf8.GetString(data)) as Dictionary<string, object>;
                if (obj == null || !obj.TryGetValue("schema", out object schema)) return false;
                if (!1L.Equals(schema)) throw new NotSupportedException(); // Never replace a newer client’s record.
                if (!obj.TryGetValue("swordsman", out object s) || !(s is string a) ||
                    !obj.TryGetValue("summoner", out object m) || !(m is string b) ||
                    (a != "" && !SkinModManifest.Id(a)) || (b != "" && !SkinModManifest.Id(b)) ||
                    !Same(data, Encode(a, b))) return false;
                sword = a; summon = b;
                return true;
            }
            catch (ArgumentException) { return false; }
        }

        void ReadSettings()
        {
            observed = null; writable = damaged = false;
            swordId = summonId = "";
            try
            {
                if (!SkinModFiles.DirectoryPresent(settings)) { writable = true; return; }
                observed = Read(path);
                if (!Decode(observed, out swordId, out summonId))
                {
                    damaged = observed != null;
                    byte[] backup = Read(path + ".bak");
                    if (Decode(backup, out swordId, out summonId)) issues.Add("已从备份恢复皮肤选择。");
                    else if (damaged || backup != null) issues.Add("皮肤选择记录损坏，暂用原装。");
                }
                writable = true;
            }
            catch (Exception) { issues.Add("皮肤选择版本不兼容或不可读，暂用原装并停用保存。"); }
        }

        internal bool TrySelect(string actor, string id, out string error)
        {
            if (id == null) id = "";
            if (!SkinModManifest.Actor(actor) || (id != "" && Find(actor, id) == null))
            { error = "当前职业无法使用该皮肤，请刷新。"; return false; }
            if (!writable) { error = "皮肤选择记录只读，请刷新。"; return false; }
            string sword = actor == "swordsman" ? id : swordId;
            string summon = actor == "summoner" ? id : summonId;
            try
            {
                if (!SkinModFiles.DirectoryPresent(settings)) Directory.CreateDirectory(settings);
                if (!SkinModFiles.DirectoryPresent(settings)) throw new IOException();
                using (new FileStream(path + ".writer", FileMode.CreateNew, FileAccess.Write, FileShare.None,
                    1, FileOptions.DeleteOnClose))
                {
                    if (!Same(Read(path), observed))
                    { error = "其他窗口已修改皮肤选择，请刷新。"; return false; }
                    byte[] data = Encode(sword, summon);
                    string temp = path + ".tmp." + Guid.NewGuid().ToString("N");
                    bool created = false;
                    try
                    {
                        using (var f = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                        {
                            created = true;
                            f.Write(data, 0, data.Length);
                            f.Flush(true);
                        }
                        var check = Read(temp);
                        if (!Same(check, data) || !Decode(check, out _, out _)) throw new IOException();
                        if (observed == null) File.Move(temp, path);
                        else
                        {
                            string backup = damaged ? path + ".invalid." + Guid.NewGuid().ToString("N") : path + ".bak";
                            Read(backup); // Refuse a linked backup target, too.
                            File.Replace(temp, path, backup);
                        }
                        created = false;
                        observed = data; damaged = false;
                        swordId = sword; summonId = summon;
                    }
                    finally { if (created) try { File.Delete(temp); } catch (Exception) { } }
                }
                error = null;
                return true;
            }
            catch (Exception) { error = "皮肤选择未保存，请检查目录权限后刷新。"; return false; }
        }
    }
}
