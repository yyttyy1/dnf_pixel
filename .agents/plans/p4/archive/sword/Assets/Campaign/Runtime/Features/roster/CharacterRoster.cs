using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // The original campaign always lives at save.json. Names are never used in a path.
    internal sealed class CharacterRoster
    {
        internal const string Original = "default";
        internal const int Capacity = 6;
        internal sealed class Slot
        {
            internal readonly string Id, Name, ClassId;
            internal readonly bool Archived;
            internal Slot(string id, string name, bool archived = false, string classId = CharacterClassCatalog.Swordsman)
            { Id = id; Name = name; Archived = archived; ClassId = CharacterClassCatalog.Require(classId); }
        }

        readonly string root, path;
        static readonly Encoding Utf8 = new UTF8Encoding(false, true);
        string observed, observedBackup;
        bool recovered, locked;
        List<Slot> slots = new List<Slot> { new Slot(Original, "初行剑士") };
        internal IReadOnlyList<Slot> Slots => slots;
        internal string Selected { get; private set; } = Original;
        internal string Notice { get; private set; }
        internal int Count => slots.Count(x => !x.Archived);
        internal bool Locked => locked;
        internal Slot Get(string id) => slots.Single(x => x.Id == id);
        internal void UseSwordSeat()
        {
            // Original is always an active sword. Opening a different edition must not rewrite the roster.
            if (Get(Selected).ClassId == CharacterClassCatalog.Swordsman) return;
            Selected = Original;
            Notice = (Notice ?? "") + "本版仅开放剑士，已使用首位剑士。其他职业的进度已保留。";
        }

        internal ProgressionCatalog CatalogFor(string id, CombatConfig source) =>
            new ProgressionCatalog(SummonGrowth.Project(source, Get(id).ClassId));

        internal GameProfile Preview(string id, CombatConfig source)
        {
            var disk = new ProfileStorage(SavePath(id));
            var raw = disk.Load().Profile;
            if (raw != null && raw.classId != Get(id).ClassId)
                throw new InvalidOperationException("名册与存档职业不符，原件已保留。");
            var profile = disk.WithCatalog(CatalogFor(id, source)).Load().Profile;
            if (profile != null && profile.classId != Get(id).ClassId)
                throw new InvalidOperationException("名册与存档职业不符，原件已保留。");
            return profile;
        }
        internal string SavePath(string id)
        {
            if (!ValidId(id)) throw new ArgumentException("角色编号无效");
            return id == Original ? Path.Combine(root, "save.json") :
                Path.Combine(root, "Characters", id, "save.json");
        }

        static bool ValidId(string id) => id == Original ||
            (Guid.TryParseExact(id, "N", out var guid) && guid.ToString("N") == id);
        static string Key(string name) => name.Normalize(NormalizationForm.FormKC).ToUpperInvariant();

        static string Clean(string raw)
        {
            if (string.IsNullOrWhiteSpace(raw)) throw new ArgumentException("请填写角色名。");
            if (raw.Any(c => char.IsControl(c) || char.IsSurrogate(c)))
                throw new ArgumentException("请去掉换行、控制符或表情。");
            string name = raw.Trim().Normalize();
            if (name.Length > 12) throw new ArgumentException("角色名最多 12 个字。");
            if (!name.Any(char.IsLetterOrDigit) || name.Any(c => !char.IsLetterOrDigit(c) && "_·-".IndexOf(c) < 0))
                throw new ArgumentException("名字可用汉字、字母、数字、_ · -，不可全是符号。");
            return name;
        }

        internal string CheckName(string raw, string except = null)
        {
            string name = Clean(raw);
            var duplicate = slots.FirstOrDefault(x => x.Id != except && Key(x.Name) == Key(name));
            if (duplicate != null) throw new ArgumentException(duplicate.Archived ?
                "归档中已有同名角色，可直接恢复。" : "名册中已有同名角色，请换个名字。");
            return name;
        }

        internal CharacterRoster(string folder)
        {
            root = Path.GetFullPath(folder);
            path = Path.Combine(root, "characters.json");
            try
            {
                observed = Read(path);
                observedBackup = Read(path + ".bak");
                if (observed == null && observedBackup == null) return;
                try { slots = Decode(observed, out string selected); Selected = selected; }
                catch (Exception ex) when (!(ex is NotSupportedException))
                {
                    slots = Decode(observedBackup, out string selected);
                    Selected = selected;
                    recovered = true;
                    Notice = "名册损坏，已读取上一份备份。";
                }
            }
            catch (Exception)
            {
                locked = true;
                Notice = "名册无法读取，已保留原件。请恢复名册后重启。";
            }
        }

        internal void Create(string raw, Action<string> initialize)
            => Create(raw, CharacterClassCatalog.Swordsman, initialize);

        internal void CreateCampaign(string raw, string classId, CombatConfig source)
        {
            Create(raw, classId, file => {
                var campaign = new Campaign(source, file, classId);
                var check = new ProfileStorage(file).WithCatalog(campaign.Service.Catalog).Load();
                if (check.Status != ProfileLoadStatus.Current || check.Profile?.classId != classId ||
                    ProfileCodec.Encode(check.Profile) != ProfileCodec.Encode(campaign.P))
                    throw new IOException("新角色存档核验失败。");
            });
        }

        internal void Create(string raw, string classId, Action<string> initialize)
        {
            string name = CheckName(raw);
            string id = Guid.NewGuid().ToString("N");
            var next = new List<Slot>(slots) { new Slot(id, name, false, classId) };
            Commit(next, id, initialize ?? throw new ArgumentNullException(nameof(initialize)));
        }

        // Called under the roster writer lock, only for a newly allocated, unpublished ID.
        // Never recursively remove a directory or erase files if publication is uncertain.
        void DiscardDraft(string file)
        {
            try
            {
                string folder = Path.GetDirectoryName(file);
                if (Read(path) != observed || !Directory.Exists(folder) ||
                    (File.GetAttributes(folder) & FileAttributes.ReparsePoint) != 0) return;
                File.Delete(file + ".tmp");
                File.Delete(file + ".bak");
                File.Delete(file);
                Directory.Delete(folder, false);
            }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException) { }
        }

        internal void Select(string id)
        {
            if (Get(id).Archived) throw new ArgumentException("请先恢复角色。");
            Commit(slots, id);
        }

        internal void Rename(string id, string raw)
        {
            var old = Get(id);
            var next = new List<Slot>(slots);
            next[slots.IndexOf(old)] = new Slot(id, CheckName(raw, id), old.Archived, old.ClassId);
            Commit(next, Selected);
        }

        internal void Archive(string id, bool archive)
        {
            if (id == Original || id == Selected) throw new ArgumentException("原始档与出战中的角色不能归档。");
            var old = Get(id);
            var next = new List<Slot>(slots);
            next[slots.IndexOf(old)] = new Slot(id, old.Name, archive, old.ClassId);
            Commit(next, Selected);
        }

        static string Read(string file) => File.Exists(file) ? File.ReadAllText(file, Encoding.UTF8) : null;
        static string Checksum(string payload)
        {
            using (var sha = SHA256.Create()) return Convert.ToBase64String(sha.ComputeHash(Utf8.GetBytes(payload)));
        }

        static string Encode(IEnumerable<Slot> entries, string id)
        {
            string payload = "{\"selected\":" + SaveJson.Quote(id) + ",\"slots\":[" +
                string.Join(",", entries.Select(x => "[" + SaveJson.Quote(x.Id) + "," + SaveJson.Quote(x.Name) +
                    (x.Archived ? ",true," : ",false,") + SaveJson.Quote(x.ClassId) + "]")) + "]}";
            return "{\"version\":2,\"checksum\":" + SaveJson.Quote(Checksum(payload)) +
                ",\"payload\":" + SaveJson.Quote(payload) + "}";
        }

        static List<Slot> Decode(string text, out string selected)
        {
            var envelope = (Dictionary<string, object>)SaveJson.Parse(text);
            long version = (long)envelope["version"];
            if (version != 1 && version != 2) throw new NotSupportedException("名册版本不受支持");
            var payload = (string)envelope["payload"];
            if (Checksum(payload) != (string)envelope["checksum"]) throw new InvalidDataException();
            var data = (Dictionary<string, object>)SaveJson.Parse(payload);
            string id = (string)data["selected"];
            var result = new List<Slot>();
            var ids = new HashSet<string>();
            var names = new HashSet<string>();
            foreach (List<object> row in (List<object>)data["slots"])
            {
                if (row.Count != (version == 1 ? 3 : 4)) throw new InvalidDataException();
                var slot = new Slot((string)row[0], (string)row[1], (bool)row[2],
                    version == 1 ? CharacterClassCatalog.Swordsman : (string)row[3]);
                if (!ValidId(slot.Id) || Clean(slot.Name) != slot.Name || !ids.Add(slot.Id) ||
                    !names.Add(Key(slot.Name))) throw new InvalidDataException();
                result.Add(slot);
            }
            if (result.Count == 0 || result[0].Id != Original || result[0].Archived ||
                result[0].ClassId != CharacterClassCatalog.Swordsman ||
                result.Count(x => !x.Archived) > Capacity || !result.Any(x => x.Id == id && !x.Archived))
                throw new InvalidDataException();
            selected = id;
            return result;
        }

        void Commit(List<Slot> next, string selected, Action<string> initialize = null)
        {
            if (locked) throw new InvalidOperationException(Notice);
            if (next.Count(x => !x.Archived) > Capacity) throw new ArgumentException("席位已满，先归档一个角色。");
            Directory.CreateDirectory(root);
            using (new FileStream(path + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose))
            {
                if (Read(path) != observed || Read(path + ".bak") != observedBackup)
                    throw new InvalidOperationException("其他窗口已修改名册，请重新启动游戏。");
                string text = Encode(next, selected);
                string tmp = path + ".tmp";
                string draft = null;
                try
                {
                    ProfileStorage.WriteComplete(tmp, Utf8.GetBytes(text));
                    string check = Read(tmp);
                    Decode(check, out _);
                    if (check != text) throw new IOException("名册写入校验失败。");
                    if (initialize != null)
                    {
                        string file = SavePath(selected);
                        if (Directory.Exists(Path.GetDirectoryName(file))) throw new IOException("角色编号已使用，请重试。");
                        draft = file;
                        initialize(file);
                        if (!File.Exists(file)) throw new IOException("未完成新角色存档。");
                        var preview = new ProfileStorage(file).Load();
                        if (preview.Status != ProfileLoadStatus.Current || preview.Profile?.classId != next.Single(x => x.Id == selected).ClassId)
                            throw new IOException("角色职业与新建档案不符。");
                    }
                    if (observed == null) File.Move(tmp, path);
                    else
                    {
                        File.Replace(tmp, path, recovered ? path + ".rejected-" + Guid.NewGuid().ToString("N") : path + ".bak", true);
                        if (!recovered) observedBackup = observed;
                    }
                }
                catch
                {
                    if (draft != null) DiscardDraft(draft);
                    try { File.Delete(tmp); }
                    catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException) { }
                    throw;
                }
                observed = text;
                slots = next;
                Selected = selected;
                recovered = false;
                Notice = null;
            }
        }
    }
}
