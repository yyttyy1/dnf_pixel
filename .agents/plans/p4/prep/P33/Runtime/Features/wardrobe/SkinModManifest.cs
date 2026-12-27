using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using DnfPixel.Progression;
using Obj = System.Collections.Generic.Dictionary<string, object>;

namespace DnfPixel.Adventure
{
    internal readonly struct SkinModColor
    {
        internal readonly int From, To;
        internal SkinModColor(int from, int to) { From = from; To = to; }
    }

    internal sealed class SkinModPatch
    {
        internal readonly string Atlas, File, Basis;
        internal readonly int Cell, Width, Height;
        internal readonly byte[] Rgba; // Top left first, straight alpha. No path lookup at draw time.

        internal SkinModPatch(string atlas, string file, string basis, int cell, SkinModPng image)
        {
            Atlas = atlas; File = file; Basis = basis; Cell = cell;
            Width = image.Width; Height = image.Height; Rgba = image.Rgba;
        }
    }

    internal sealed class SkinModPack
    {
        internal readonly string Id, Name, Actor;
        internal readonly SkinModColor[] Colors;
        internal readonly SkinModPatch[] Patches;

        internal SkinModPack(string id, string name, string actor, SkinModColor[] colors, SkinModPatch[] patches)
        {
            Id = id; Name = name; Actor = actor; Colors = colors; Patches = patches;
        }
    }

    internal static class SkinModManifest
    {
        internal const int MaxPatches = 32;
        internal static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        internal static bool Actor(string actor) => actor == "swordsman" || actor == "summoner";

        // Restrict path components before ever passing a manifest value to Path.Combine.
        internal static bool Id(string id, bool file = false)
        {
            if (string.IsNullOrEmpty(id) || id.Length > 48) return false;
            for (int i = 0; i < id.Length; ++i)
            {
                char c = id[i];
                if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                    (file && c >= 'A' && c <= 'Z') || (i != 0 && (c == '-' || c == '_'))) continue;
                return false;
            }
            string upper = id.ToUpperInvariant();
            if (upper == "CON" || upper == "NUL" || upper == "PRN" || upper == "AUX") return false;
            return !(upper.Length == 4 && upper[3] >= '0' && upper[3] <= '9' &&
                (upper.StartsWith("COM", StringComparison.Ordinal) || upper.StartsWith("LPT", StringComparison.Ordinal)));
        }

        static bool Name(string text)
        {
            if (text.Length == 0 || text.Length > 32 || text.Trim() != text || text.Contains("<") || text.Contains(">"))
                return false;
            for (int i = 0; i < text.Length; ++i)
            {
                var type = CharUnicodeInfo.GetUnicodeCategory(text, i);
                if (type == UnicodeCategory.Control || type == UnicodeCategory.Format || type == UnicodeCategory.Surrogate ||
                    type == UnicodeCategory.LineSeparator || type == UnicodeCategory.ParagraphSeparator) return false;
                if (char.IsHighSurrogate(text[i])) ++i;
            }
            return true;
        }

        static Obj Fields(object item, params string[] allowed)
        {
            if (!(item is Obj obj)) throw new InvalidDataException("需要 JSON 对象。");
            foreach (string key in obj.Keys)
                if (Array.IndexOf(allowed, key) < 0) throw new InvalidDataException("含不支持的字段。");
            return obj;
        }

        static string Text(Obj obj, string key)
        {
            if (obj.TryGetValue(key, out object value) && value is string s) return s;
            throw new InvalidDataException(key + " 必须是字符串。");
        }

        static int Rgb(Obj obj, string key)
        {
            string s = Text(obj, key);
            if (s.Length == 6 && int.TryParse(s, NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out int rgb) &&
                s.IndexOf('\0') < 0) return rgb;
            throw new InvalidDataException("颜色须为不带 # 的六位 RGB。");
        }

        static List<object> Items(Obj obj, string key, int max)
        {
            if (obj.TryGetValue(key, out object value) && value is List<object> list && list.Count <= max) return list;
            throw new InvalidDataException(key + " 须为不超过 " + max + " 项的数组。");
        }

        // SaveJson accepts extra whitespace for historical campaign saves. Mods use JSON whitespace only.
        static string Json(byte[] data)
        {
            string text = Utf8.GetString(data);
            if (text.Length > 0 && text[0] == '\ufeff') text = text.Substring(1);
            bool quoted = false;
            for (int i = 0; i < text.Length; ++i)
            {
                char c = text[i];
                if (c == '"') quoted = !quoted;
                else if (quoted && c == '\\' && ++i < text.Length)
                {
                    if (text[i] == 'u')
                        for (int digit = 0; digit < 4; ++digit)
                            if (++i >= text.Length || !Uri.IsHexDigit(text[i])) throw new ArgumentException();
                }
                else if (quoted ? c < ' ' : char.IsWhiteSpace(c) && " \t\n\r".IndexOf(c) < 0)
                    throw new ArgumentException();
            }
            return text;
        }

        internal static SkinModPack Parse(byte[] data, string id, Func<string, SkinModPng> load)
        {
            var obj = Fields(SaveJson.Parse(Json(data)), "schema", "id", "name", "actor", "colors", "patches");
            if (!obj.TryGetValue("schema", out object schema) || !1L.Equals(schema))
                throw new InvalidDataException("仅支持 schema 1。");
            if (Text(obj, "id") != id || !Id(id)) throw new InvalidDataException("id 必须与目录名一致。");
            string name = Text(obj, "name"), actor = Text(obj, "actor");
            if (!Name(name)) throw new InvalidDataException("名称不合法或超过 32 个字符。");
            if (!Actor(actor)) throw new InvalidDataException("不支持该职业。");

            var colors = new List<SkinModColor>();
            var used = new HashSet<int>();
            foreach (object item in Items(obj, "colors", 64))
            {
                var pair = Fields(item, "from", "to");
                int from = Rgb(pair, "from");
                if (!used.Add(from)) throw new InvalidDataException("重复的源颜色。");
                colors.Add(new SkinModColor(from, Rgb(pair, "to")));
            }
            var patches = new List<SkinModPatch>();
            var cells = new HashSet<(string, int)>();
            var entries = obj.ContainsKey("patches") ? Items(obj, "patches", MaxPatches) : new List<object>();
            foreach (object item in entries)
            {
                var patch = Fields(item, "atlas", "cell", "file", "basis");
                string atlas = Text(patch, "atlas"), file = Text(patch, "file"), basis = Text(patch, "basis");
                if (basis.Length != 64) throw new InvalidDataException("需提供图集的 basis 摘要。");
                foreach (char c in basis)
                    if ("0123456789abcdef".IndexOf(c) < 0) throw new InvalidDataException("basis 必须用小写十六进制。");
                if (atlas != "idle" && atlas != "move" &&
                    !(actor == "swordsman" ? atlas == "town" || atlas == "battle" : atlas == "action"))
                    throw new InvalidDataException("图集与职业不匹配。");
                if (!patch.TryGetValue("cell", out object cell) || !(cell is long n) || n < 1 || n > 8192 ||
                    !cells.Add((atlas, (int)n))) throw new InvalidDataException("格号无效或重复。");
                if (!file.EndsWith(".png", StringComparison.Ordinal) || !Id(file.Substring(0, file.Length - 4), true))
                    throw new InvalidDataException("仅允许同目录内的 .png 文件名。");
                patches.Add(new SkinModPatch(atlas, file, basis, (int)n, load(file)));
            }
            if (colors.Count + patches.Count == 0) throw new InvalidDataException("至少需要一组换色或补丁。");
            return new SkinModPack(id, name, actor, colors.ToArray(), patches.ToArray());
        }
    }
}
