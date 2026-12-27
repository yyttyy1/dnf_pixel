using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using DnfPixel.Progression;
using Obj = System.Collections.Generic.Dictionary<string, object>;

namespace DnfPixel.Adventure
{
    internal readonly struct TownModSlot
    {
        internal const int Width = 64, Height = 32, Count = 4;
        internal const string Map = "dc377053f8d7b6ea411cee71d63c0f088bb6420521ff17bfad4376745075f457";
        internal const string Basis = "43f87b3bf2aa0fac42c989a080f3bade201b83428aa62fe739c08b6f1c9a477b";
        internal readonly string Key, Label;
        internal readonly int X, Y;
        TownModSlot(string key, string label, int x, int y) { Key = key; Label = label; X = x; Y = y; }
        internal static TownModSlot At(int index) => index switch {
            0 => new TownModSlot("roof", "青瓦屋顶", 832, 290),
            1 => new TownModSlot("sign", "西街招牌", 440, 340),
            2 => new TownModSlot("paving", "广场花砖", 672, 536),
            3 => new TownModSlot("festival", "灯会挂饰", 350, 505),
            _ => throw new ArgumentOutOfRangeException(nameof(index))
        };
        internal bool Visible(bool lampDrawn) => Key != "festival" || lampDrawn;
    }

    internal sealed class TownModPack
    {
        internal readonly string Id, Name;
        // Always the same four positions, never coordinates or paths from a pack.
        internal readonly SkinModPng[] Tiles = new SkinModPng[TownModSlot.Count];
        internal TownModPack(string id, string name) { Id = id; Name = name; }
    }

    internal sealed class TownModStore
    {
        readonly List<TownModPack> packs = new List<TownModPack>();
        readonly List<string> issues = new List<string>();
        readonly string root, path;
        ResidentModChoice choice;
        internal IReadOnlyList<TownModPack> Packs => packs;
        internal IReadOnlyList<string> Issues => issues;
        internal TownModPack Active { get; private set; }

        internal TownModStore(byte[] townBase, string root = null)
        {
            using (var hash = SHA256.Create())
                if (BitConverter.ToString(hash.ComputeHash(townBase)).Replace("-", "").ToLowerInvariant() != TownModSlot.Map)
                { issues.Add("此版镇图不匹配，已停用布景包。"); return; }
            if (root == null)
            {
                string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (string.IsNullOrEmpty(local)) { issues.Add("找不到本机用户目录。"); return; }
                root = Path.Combine(local, "DnfPixel");
            }
            this.root = Path.GetFullPath(root);
            path = Path.Combine(this.root, "Mods", "Towns");
            Reload();
        }

        internal void Reload()
        {
            if (path == null) return;
            packs.Clear(); issues.Clear(); Active = null;
            try { Scan(); }
            catch (Exception) { packs.Clear(); issues.Add("无法读取布景目录，请检查权限与链接。"); }
            choice = new ResidentModChoice(Path.Combine(root, "settings"), "town", "镇景", issues);
            if (choice.Id == "") return;
            Active = packs.Find(p => p.Id == choice.Id);
            if (Active == null) issues.Add(choice.Id + " 已失效，暂用原街景。");
        }

        internal bool Select(TownModPack pack, out string error)
        {
            if (choice == null || (pack != null && !packs.Contains(pack)))
            { error = "布景不可用，请重新读取。"; return false; }
            if (!choice.TrySave(pack?.Id ?? "", out error)) return false;
            Active = pack;
            return true;
        }

        void Scan()
        {
            if (!SkinModFiles.DirectoryPresent(path)) return;
            var ids = new List<string>();
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var duplicates = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string entry in Directory.EnumerateFileSystemEntries(path))
            {
                if (ids.Count == 64) { issues.Add("布景目录超过 64 项，精简后请重新读取。"); return; }
                var id = Path.GetFileName(entry);
                if (!seen.Add(id)) duplicates.Add(id);
                ids.Add(id);
            }
            ids.Sort(StringComparer.Ordinal);
            int budget = 16 << 20;
            foreach (string id in ids)
            {
                if (!SkinModManifest.Id(id) || duplicates.Contains(id)) { issues.Add("布景目录名称重复或无效。"); continue; }
                try { packs.Add(Load(Path.Combine(path, id), id, ref budget)); }
                catch (InvalidDataException ex) { issues.Add(id + "：" + ex.Message); }
                catch (ArgumentException) { issues.Add(id + "：清单不是有效的 UTF-8 JSON。"); }
                catch (Exception) { issues.Add(id + "：无法读取或验证布景。"); }
            }
        }

        static Obj Object(object value, params string[] keys)
        {
            if (!(value is Obj obj) || obj.Count != keys.Length || !Array.TrueForAll(keys, obj.ContainsKey))
                throw new InvalidDataException("字段缺失或不支持。");
            return obj;
        }

        static TownModPack Load(string dir, string id, ref int budget)
        {
            SkinModFiles.RequireType(dir, true);
            var files = new HashSet<string>(StringComparer.Ordinal);
            foreach (string file in Directory.EnumerateFileSystemEntries(dir))
            {
                SkinModFiles.RequireType(file, false);
                if (!files.Add(Path.GetFileName(file)) || files.Count > 5) throw new InvalidDataException("文件过多或重复。");
            }
            if (!files.Remove("town.json")) throw new InvalidDataException("缺少 town.json。");
            var data = SkinModFiles.Read(Path.Combine(dir, "town.json"), 32 << 10);
            var doc = Object(SaveJson.Parse(SkinModManifest.Json(data)), "schema", "id", "name", "basis", "patches");
            if (!1L.Equals(doc["schema"]) || !id.Equals(doc["id"]) || !TownModSlot.Basis.Equals(doc["basis"]))
                throw new InvalidDataException("版本、目录名或镇图不匹配。");
            if (!(doc["name"] is string name) || !SkinModManifest.Name(name)) throw new InvalidDataException("布景名称无效。");
            if (!(doc["patches"] is List<object> entries) || entries.Count == 0 || entries.Count > TownModSlot.Count)
                throw new InvalidDataException("需要一到四组装饰。");
            var pack = new TownModPack(id, name);
            foreach (object entry in entries)
            {
                var item = Object(entry, "slot", "file");
                int i = 0;
                while (i < TownModSlot.Count && !TownModSlot.At(i).Key.Equals(item["slot"])) ++i;
                if (i == TownModSlot.Count || pack.Tiles[i] != null) throw new InvalidDataException("不支持或重复的装饰位置。");
                string file = TownModSlot.At(i).Key + ".png";
                if (!file.Equals(item["file"]) || !files.Remove(file)) throw new InvalidDataException("需要同目录的 " + file + "。");
                byte[] png = SkinModFiles.Read(Path.Combine(dir, file), Math.Min(1 << 20, budget));
                budget -= png.Length;
                var tile = new SkinModPng(png, bytes => {
                    if (bytes != TownModSlot.Width * TownModSlot.Height * 4) throw new InvalidDataException("装饰必须是 64×32。");
                });
                if (tile.Width != TownModSlot.Width || tile.Height != TownModSlot.Height) throw new InvalidDataException("装饰必须是 64×32。");
                int a = 3;
                while (a < tile.Rgba.Length && tile.Rgba[a] == 0) a += 4;
                if (a >= tile.Rgba.Length) throw new InvalidDataException("装饰不能全透明。");
                pack.Tiles[i] = tile;
            }
            if (files.Count != 0) throw new InvalidDataException("含未声明文件。");
            return pack;
        }
    }
}
