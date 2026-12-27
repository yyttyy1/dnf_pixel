using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;

namespace DnfPixel.Adventure
{
    // A separate preference for each built-in slot. A V13 client never rewrites V14's 06A choice.
    internal sealed class ResidentModChoice
    {
        readonly string directory, file, key;
        readonly bool writable;
        bool corrupt;
        string observed;
        internal string Id { get; private set; } = "";

        internal ResidentModChoice(string root, ResidentModSlot slot, List<string> issues)
            : this(Path.Combine(root, "settings", "residents"), slot.Resident + "-" + slot.Skin + "-idle", slot.Skin, issues) {}

        internal ResidentModChoice(string directory, string key, string label, List<string> issues)
        {
            if (!SkinModManifest.Id(key, true)) throw new ArgumentException(nameof(key));
            this.directory = directory;
            this.key = key;
            file = Path.Combine(directory, key + ".txt");
            try
            {
                if (SkinModFiles.DirectoryPresent(directory))
                {
                    observed = Read(file);
                    if (!Decode(observed))
                    {
                        corrupt = observed != null;
                        string backup = Read(file + ".bak");
                        if (Decode(backup)) issues.Add(label + " 已从备份恢复选择。");
                        else if (corrupt || backup != null) issues.Add(label + " 选择记录损坏，暂用原版。");
                    }
                }
                writable = true;
            }
            catch (Exception) { issues.Add(label + " 选择记录不可读或版本过新，暂停保存。"); }
        }

        static string Read(string path)
        {
            try { return Convert.ToBase64String(SkinModFiles.Read(path, 512)); }
            catch (FileNotFoundException) { return null; }
        }

        byte[] Encode(string id)
        {
            string body = "1\n" + key + "\n" + id + "\n";
            using (var hash = SHA256.Create())
                return SkinModManifest.Utf8.GetBytes(body + Convert.ToBase64String(hash.ComputeHash(SkinModManifest.Utf8.GetBytes(body))));
        }

        bool Decode(string encoded)
        {
            if (encoded == null) return false;
            string[] fields;
            try { fields = SkinModManifest.Utf8.GetString(Convert.FromBase64String(encoded)).Split('\n'); }
            catch (ArgumentException) { return false; }
            if (int.TryParse(fields[0], out int version) && version != 1) throw new NotSupportedException();
            if (fields.Length != 4 || (fields[2] != "" && !SkinModManifest.Id(fields[2])) ||
                Convert.ToBase64String(Encode(fields[2])) != encoded) return false;
            Id = fields[2];
            return true;
        }

        internal bool TrySave(string id, out string error)
        {
            if (id != "" && !SkinModManifest.Id(id)) { error = "外观标识无效。"; return false; }
            if (!writable) { error = "该造型的选择记录只读，请刷新。"; return false; }
            try
            {
                if (!SkinModFiles.DirectoryPresent(directory)) Directory.CreateDirectory(directory);
                if (!SkinModFiles.DirectoryPresent(directory)) throw new IOException();
                using (new FileStream(file + ".writer", FileMode.CreateNew, FileAccess.Write, FileShare.None,
                    1, FileOptions.DeleteOnClose))
                {
                    if (Read(file) != observed) { error = "另一窗口已更改选择，请刷新。"; return false; }
                    string temp = file + ".tmp." + Guid.NewGuid().ToString("N");
                    bool created = false;
                    try
                    {
                        byte[] data = Encode(id);
                        using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                        {
                            created = true;
                            output.Write(data, 0, data.Length);
                            output.Flush(true);
                        }
                        var check = Read(temp);
                        if (check != Convert.ToBase64String(data)) throw new IOException();
                        if (observed == null) File.Move(temp, file);
                        else
                        {
                            string backup = file + (corrupt ? ".invalid." + Guid.NewGuid().ToString("N") : ".bak");
                            Read(backup);
                            File.Replace(temp, file, backup);
                        }
                        created = false;
                        Id = id; observed = check; corrupt = false;
                    }
                    finally { if (created) try { File.Delete(temp); } catch (Exception) { } }
                }
                error = null;
                return true;
            }
            catch (Exception) { error = "未能保存外观，请检查目录权限后刷新。"; return false; }
        }
    }
}
