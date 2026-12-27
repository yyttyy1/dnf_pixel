using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal sealed class ResidentModSlot
    {
        internal const int Size = 64, Count = 24, Width = Size * Count;
        internal readonly string Resident, Skin, Basis, Alpha;
        internal ResidentModSlot(string resident, string skin, string basis, string alpha)
        { Resident = resident; Skin = skin; Basis = basis; Alpha = alpha; }

        internal static ResidentModSlot Find(string resident, string skin)
        {
            foreach (var slot in ResidentModAtlas.Slots)
                if (slot.Resident == resident && slot.Skin == skin) return slot;
            return null;
        }
    }

    internal sealed class ResidentModPack
    {
        internal readonly ResidentModSlot Slot;
        internal readonly string Id, Name;
        internal readonly byte[] Pixels; // Straight RGBA32, rows bottom first, ready for Unity upload.

        ResidentModPack(ResidentModSlot slot, string id, string name, byte[] pixels)
        { Slot = slot; Id = id; Name = name; Pixels = pixels; }

        // Metadata never supplies a path. Enumerate a flat directory once, then use fixed filenames.
        internal static ResidentModPack Load(string directory, string id)
        {
            const int size = ResidentModSlot.Size, count = ResidentModSlot.Count, width = ResidentModSlot.Width;
            SkinModFiles.RequireType(directory, true);
            var files = new HashSet<string>(StringComparer.Ordinal);
            foreach (string path in Directory.EnumerateFileSystemEntries(directory))
            {
                SkinModFiles.RequireType(path, false);
                if (!files.Add(Path.GetFileName(path)) || files.Count > count + 1)
                    throw new InvalidDataException("仅允许清单和 24 张帧图。");
            }
            if (!files.Remove("resident.json")) throw new InvalidDataException("缺少 resident.json。");
            var json = SkinModManifest.Json(SkinModFiles.Read(Path.Combine(directory, "resident.json"), 32 << 10));
            if (!(SaveJson.Parse(json) is Dictionary<string, object> data) || data.Count != 8 ||
                !data.TryGetValue("schema", out var schema) || !1L.Equals(schema))
                throw new InvalidDataException("需使用第 1 版居民清单，不能增减字段。");
            string Text(string key) => data.TryGetValue(key, out var field) && field is string s ? s :
                throw new InvalidDataException("清单字段缺失或类型错误。");
            string name = Text("name");
            if (Text("id") != id || !SkinModManifest.Name(name))
                throw new InvalidDataException("标识与目录不符或名称无效。");
            var slot = ResidentModSlot.Find(Text("resident"), Text("skin"));
            if (slot == null || Text("action") != "idle" || Text("basis") != slot.Basis)
                throw new InvalidDataException("居民、造型、动作或图集版本不匹配。");
            if (!data.TryGetValue("frames", out var value) || !(value is List<object> frames) || frames.Count != count)
                throw new InvalidDataException("需完整列出 24 帧。");

            var pixels = new byte[width * size * 4];
            for (int i = 0; i < count; ++i)
            {
                string file = "f" + i.ToString("00", CultureInfo.InvariantCulture) + ".png";
                if (!(frames[i] is string frame) || frame != file || !files.Remove(file))
                    throw new InvalidDataException(file + " 缺失或顺序错误。");
                var image = new SkinModPng(SkinModFiles.Read(Path.Combine(directory, file), 64 << 10), bytes => {
                    if (bytes != size * size * 4) throw new InvalidDataException(file + " 必须为 64×64。");
                });
                if (image.Width != size || image.Height != size)
                    throw new InvalidDataException(file + " 必须为 64×64。");
                for (int y = 0; y < size; ++y)
                    Buffer.BlockCopy(image.Rgba, y * size * 4, pixels, ((size - 1 - y) * width + i * size) * 4, size * 4);
            }
            // Only expose a completed strip. The digest covers the entire original silhouette in frame order.
            var alpha = new byte[width * size];
            for (int p = 0; p < alpha.Length; ++p) alpha[p] = pixels[4 * p + 3];
            using (var hash = SHA256.Create())
                if (Convert.ToBase64String(hash.ComputeHash(alpha)) != slot.Alpha)
                    throw new InvalidDataException("待机轮廓与内置帧不一致，请保留原透明度。");
            return new ResidentModPack(slot, id, name, pixels);
        }
    }

    internal sealed class ResidentModStore
    {
        readonly string root;
        readonly List<ResidentModPack> packs = new List<ResidentModPack>();
        readonly List<string> issues = new List<string>();
        readonly Dictionary<ResidentModSlot, ResidentModChoice> choices = new Dictionary<ResidentModSlot, ResidentModChoice>();
        internal IReadOnlyList<ResidentModPack> Packs => packs;
        internal IReadOnlyList<string> Issues => issues;

        internal ResidentModStore(string dataRoot = null)
        {
            if (dataRoot == null)
            {
                var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (string.IsNullOrEmpty(local)) { issues.Add("无法定位本机用户目录。"); return; }
                dataRoot = Path.Combine(local, "DnfPixel");
            }
            root = Path.GetFullPath(dataRoot);
            Reload();
        }

        internal void Reload()
        {
            if (root == null) return;
            packs.Clear(); issues.Clear(); choices.Clear();
            try { Scan(Path.Combine(root, "Mods", "Residents")); }
            catch (Exception) { packs.Clear(); issues.Add("居民包目录不可用，请检查权限和链接。"); }
            foreach (var slot in ResidentModAtlas.Slots)
            {
                var choice = new ResidentModChoice(root, slot, issues);
                choices.Add(slot, choice);
                if (choice.Id != "" && Selected(slot) == null) issues.Add(slot.Skin + " 已选包失效，暂用原版。");
            }
        }

        // 32 entries × 24 fixed frames: at most 12 MiB of retained pixels, including all alternatives.
        void Scan(string path)
        {
            if (!SkinModFiles.DirectoryPresent(path)) return;
            var names = new List<string>();
            var unique = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var repeated = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string entry in Directory.EnumerateFileSystemEntries(path))
            {
                if (names.Count == 32) { issues.Add("居民包目录超过 32 项，精简后刷新。"); return; }
                string id = Path.GetFileName(entry);
                if (!unique.Add(id)) repeated.Add(id);
                names.Add(id);
            }
            names.Sort(StringComparer.Ordinal);
            foreach (string id in names)
            {
                if (!SkinModManifest.Id(id) || repeated.Contains(id)) { issues.Add("居民包目录名无效或重复。"); continue; }
                try { packs.Add(ResidentModPack.Load(Path.Combine(path, id), id)); }
                catch (InvalidDataException ex) { issues.Add(id + "：" + ex.Message); }
                catch (ArgumentException) { issues.Add(id + "：清单不是有效的 UTF-8 JSON。"); }
                catch (Exception) { issues.Add(id + "：无法读取居民包。"); }
            }
        }

        ResidentModPack Find(ResidentModSlot slot, string id)
        {
            foreach (var pack in packs) if (pack.Slot == slot && pack.Id == id) return pack;
            return null;
        }

        internal ResidentModPack Selected(ResidentModSlot slot) =>
            slot != null && choices.TryGetValue(slot, out var choice) ? Find(slot, choice.Id) : null;

        internal bool TrySelect(ResidentModSlot slot, string id, out string error)
        {
            id = id ?? "";
            if (slot == null || !choices.TryGetValue(slot, out var choice) || (id != "" && Find(slot, id) == null))
            { error = "该外观不适用于此居民造型，请刷新。"; return false; }
            return choice.TrySave(id, out error);
        }
    }
}
