using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;

namespace DnfPixel.Adventure
{
    // Resolve once, before reading the roster or constructing any store (even input).
    // A missing directory is distinct from one that could not be inspected.
    internal static class CampaignDataFolder
    {
        const string Name = "CampaignProfile";
        const string Pending = Name + ".pending-";
        const string Backup = Name + ".backup-";
        const string Conflict = "存档目录不完整。请保留现场，恢复完整的 CampaignProfile 后重新读取。";
        const string Redirect = "存档路径包含链接或重定向。请恢复为普通目录和文件后重新读取。";

        internal static string Open(string dataPath, string persistentDataPath, bool isEditor) =>
            Open(dataPath, persistentDataPath, isEditor, out _);

        internal static string Open(string dataPath, string persistentDataPath, bool isEditor, out string notice)
        {
            notice = null;
            string phase = "无法定位游戏目录，请检查安装路径。";
            try
            {
                string data = Absolute(dataPath);
                CheckParents(data);
                if (!Folder(data)) throw new InvalidOperationException(phase);
                string install = Path.GetDirectoryName(data);
                if (isEditor)
                {
                    phase = "无法写入编辑器调试档，请检查项目目录权限后重新读取。";
                    string editor = Path.Combine(install, ".agents", "tmp", "campaign-editor-save");
                    EnsureFolder(editor);
                    Inspect(editor);
                    Probe(editor);
                    return editor;
                }

                phase = "用户存档目录不可用，请检查路径、权限和剩余空间后重新读取。";
                string user = Absolute(persistentDataPath);
                string live = Path.Combine(user, Name);
                string old = Path.Combine(install, Name);
                if (Inside(user, install) || Inside(install, live))
                    throw new InvalidOperationException("用户存档与安装目录重叠，请分开两个目录后重新读取。");
                EnsureFolder(user);

                phase = "用户存档目录不可写或正被占用，请关闭其他窗口并检查权限后重新读取。";
                using (var gate = Exclusive(Path.Combine(user, Name + ".opening")))
                {
                    bool exists = Folder(live);
                    if (exists && Inspect(live).Length > 0)
                    {
                        Ready(live);
                        // Never merge, refresh or repair this tree from an old installation.
                        if (Directory.Exists(old)) notice = "使用用户存档，安装目录的旧档未合并。";
                        return live;
                    }

                    // After a committed migration the install copy can be much older.
                    // Do not silently roll a missing live tree back to that copy.
                    foreach (string path in Directory.GetFileSystemEntries(user, Backup + "*"))
                    {
                        string name = Path.GetFileName(path);
                        if (!name.StartsWith(Backup, StringComparison.OrdinalIgnoreCase) ||
                            !Folder(Path.Combine(user, Pending + name.Substring(Backup.Length) + "-working")))
                            throw new InvalidOperationException("检测到旧档备份。请先恢复最新的完整 CampaignProfile 后重新读取。");
                    }
                    phase = "无法读取安装目录的旧档。请关闭旧版游戏，检查文件占用与读取权限后重试。";
                    string[] names = Folder(old) ? Inspect(old) : Array.Empty<string>();
                    if (names.Length > 0)
                    {
                        if (exists) throw new InvalidOperationException("发现旧档，但用户存档目录为空。请移走空的 CampaignProfile 后重新读取。");
                        phase = "旧档迁入未完成。请关闭旧版游戏，检查文件占用、用户目录权限和剩余空间后重新读取。";
                        Import(old, live, names);
                        notice = "旧档已迁入用户目录，原件和独立备份均已保留。";
                        return live;
                    }

                    phase = "无法新建用户存档。请检查用户目录权限和剩余空间后重新读取。";
                    if (Directory.GetFileSystemEntries(user, Pending + "*").Length > 0)
                        throw new InvalidOperationException("检测到未完成的迁入。请恢复完整存档后重新读取，暂不新建。");
                    EnsureFolder(live);
                    Probe(live);
                    return live;
                }
            }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException ||
                ex is ArgumentException || ex is NotSupportedException || ex is System.Security.SecurityException)
            {
                throw new InvalidOperationException(phase, ex);
            }
        }

        static string Absolute(string path)
        {
            if (string.IsNullOrWhiteSpace(path)) throw new ArgumentException();
            char sep = Path.DirectorySeparatorChar;
            path = path.Replace(Path.AltDirectorySeparatorChar, sep);
            string root = Path.GetPathRoot(path);
            if (string.IsNullOrEmpty(root) || (sep == '\\' && (root.Length != 3 || root[1] != ':')) ||
                path.Length <= root.Length || path.Substring(root.Length).Split(sep).Any(c =>
                    c.EndsWith(".", StringComparison.Ordinal) || c.EndsWith(" ", StringComparison.Ordinal) || c.Contains(":")))
                throw new ArgumentException();
            string full = Path.GetFullPath(path).TrimEnd(sep);
            if (full.Length <= root.Length) throw new ArgumentException();
            return full;
        }

        static bool Inside(string path, string parent) => (path + Path.DirectorySeparatorChar).StartsWith(
            parent.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase);

        static FileAttributes Attributes(string path)
        {
            FileAttributes value = File.GetAttributes(path);
            if ((value & FileAttributes.ReparsePoint) != 0) throw new InvalidOperationException(Redirect);
            return value;
        }

        static bool Folder(string path)
        {
            try
            {
                if ((Attributes(path) & FileAttributes.Directory) == 0)
                    throw new InvalidOperationException("存档目录与文件重名，请保留并移走冲突文件后重新读取。");
                return true;
            }
            catch (FileNotFoundException) { return false; }
            catch (DirectoryNotFoundException) { return false; }
        }

        static void CheckParents(string path)
        {
            var names = new Stack<string>();
            for (var p = new DirectoryInfo(path); p != null; p = p.Parent) names.Push(p.FullName);
            foreach (string name in names) if (!Folder(name)) break;
        }

        static void EnsureFolder(string path)
        {
            CheckParents(path);
            Directory.CreateDirectory(path);
            CheckParents(path);
        }

        static FileStream Exclusive(string path) => new FileStream(path, FileMode.CreateNew,
            FileAccess.Write, FileShare.None, 1, FileOptions.DeleteOnClose);

        static void Probe(string folder)
        {
            using (var file = Exclusive(Path.Combine(folder, ".write-" + Guid.NewGuid().ToString("N"))))
            {
                file.WriteByte(1);
                file.Flush(true);
            }
        }

        // Check each entry before descending. Never recurse through a junction or link.
        static string[] Inspect(string root)
        {
            var names = new List<string>();
            var folders = new Stack<string>();
            folders.Push(root);
            while (folders.Count > 0)
            {
                string dir = folders.Pop();
                if (!Folder(dir)) throw new IOException();
                foreach (string item in Directory.GetFileSystemEntries(dir))
                {
                    if (Absolute(item) != item || !Inside(item, root)) throw new InvalidOperationException(Redirect);
                    bool directory = (Attributes(item) & FileAttributes.Directory) != 0;
                    if (directory) folders.Push(item);
                    names.Add(item.Substring(root.Length + 1) + (directory ? Path.DirectorySeparatorChar.ToString() : ""));
                }
            }
            names.Sort(StringComparer.Ordinal);
            return names.ToArray();
        }

        static void Ready(string root)
        {
            // J25 may initiate a new default character when no save is visible. Never
            // interpret a partial tree or unreadable roster as permission to do that.
            var roster = new CharacterRoster(root);
            if (roster.Locked) throw new InvalidOperationException(roster.Notice);
            if (!File.Exists(Path.Combine(root, "characters.json")) && !File.Exists(Path.Combine(root, "characters.json.bak")) &&
                Folder(Path.Combine(root, "Characters")) && Directory.GetFileSystemEntries(Path.Combine(root, "Characters")).Length != 0)
                throw new InvalidOperationException("发现其他角色，但名册缺失。请恢复同一份存档的名册后重新读取。");
            string selected = roster.SavePath(roster.Selected);
            if (!File.Exists(selected) && !File.Exists(selected + ".bak")) throw new InvalidOperationException(Conflict);
            foreach (string path in new[] { selected, selected + ".bak", selected + ".wardrobe", selected + ".bounties",
                         Path.Combine(root, "characters.json"), Path.Combine(root, "input.json"), Path.Combine(root, "preferences.json") })
            {
                if (!File.Exists(path)) continue;
                if ((Attributes(path) & FileAttributes.ReadOnly) != 0)
                    throw new InvalidOperationException("用户存档文件为只读，请检查文件属性与写入权限后重新读取。");
                // A lock or denial is not a broken input file. In particular the J25
                // input fallback would otherwise attempt to replace it with defaults.
                using (File.OpenRead(path)) { }
            }
            Probe(root);
            if (roster.Selected != CharacterRoster.Original) Probe(Path.GetDirectoryName(selected));
        }

        static void Import(string old, string live, string[] names)
        {
            string id = Guid.NewGuid().ToString("N");
            string user = Path.GetDirectoryName(live);
            string original = Path.Combine(user, Pending + id + "-original");
            string working = Path.Combine(user, Pending + id + "-working");
            string backup = Path.Combine(user, Backup + id);
            var held = new List<FileStream>();
            try
            {
                foreach (string name in names)
                {
                    if (IsDirectory(name)) continue;
                    held.Add(new FileStream(Path.Combine(old, name), FileMode.Open, FileAccess.Read, FileShare.Read));
                }
                if (Folder(original) || Folder(working) || Folder(backup)) throw new IOException();
                Copy(old, original, names);
                Copy(original, working, names);
                Ready(working);
                // Check inactive and archived seats before publishing a migrated roster.
                // Existing user trees and damaged-but-present saves still go through J20.
                var roster = new CharacterRoster(working);
                var identities = new HashSet<string>(StringComparer.Ordinal);
                foreach (var slot in roster.Slots)
                {
                    string path = roster.SavePath(slot.Id);
                    if (!File.Exists(path) && !File.Exists(path + ".bak"))
                        throw new InvalidOperationException("名册中的角色缺少存档和备份。请恢复完整的旧档后重新读取。");
                    string key = Path.Combine(Path.GetDirectoryName(path), "expedition.id");
                    if (!File.Exists(key)) continue;
                    string playerId = File.ReadAllText(key);
                    if (!Expedition.ExpeditionIdentity.Valid(playerId) || !identities.Add(playerId))
                        throw new InvalidOperationException("角色远征编号损坏或重复，请恢复完整旧档后重新读取。");
                }
                try { new Expedition.ExpeditionLedger(Path.Combine(working, "Expedition")).ValidateMigration(); }
                catch (InvalidDataException e) { throw new InvalidOperationException("远征凭据异常，请恢复完整旧档后重试。", e); }
                foreach (string folder in new[] { old, original, working })
                    if (!Inspect(folder).SequenceEqual(names)) throw new IOException();
                // Two same-volume, non-overwriting renames. A failure between them
                // leaves only a complete backup. Pending names are never opened for play.
                Directory.Move(original, backup);
                Directory.Move(working, live);
            }
            finally { foreach (var file in held) file.Dispose(); }
        }

        static bool IsDirectory(string name) => name[name.Length - 1] == Path.DirectorySeparatorChar;

        static void Copy(string source, string target, string[] names)
        {
            EnsureFolder(target);
            using (var hash = SHA256.Create())
            foreach (string name in names)
            {
                string dest = Path.Combine(target, name);
                if (IsDirectory(name)) { EnsureFolder(dest); continue; }
                using (var input = File.OpenRead(Path.Combine(source, name)))
                using (var output = new FileStream(dest, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None))
                {
                    // File.Copy would also copy the old read-only attribute into the live save.
                    input.CopyTo(output);
                    output.Flush(true);
                    input.Position = output.Position = 0;
                    if (!hash.ComputeHash(input).SequenceEqual(hash.ComputeHash(output))) throw new IOException();
                }
            }
        }
    }
}
