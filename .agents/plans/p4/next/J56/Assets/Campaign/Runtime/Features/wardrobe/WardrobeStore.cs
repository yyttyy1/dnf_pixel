using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace DnfPixel.Adventure
{
    // W1 bit 1 is a historical weapon preference, never a grant or an equipped weapon.
    internal readonly struct WardrobeLook
    {
        internal static readonly string[] Ids = { "original", "porcelain", "peach", "honey", "bronze", "chestnut" };
        internal static readonly string[] Names = { "原色", "瓷白", "蜜桃", "浅麦", "古铜", "深栗" };
        internal readonly int Bits, Tone;
        internal string SkinId => Ids[Tone];
        internal int Sleeve => Bits & 1;
        internal WardrobeLook(int bits, int tone)
        {
            if ((uint)bits > 3 || (uint)tone >= Ids.Length) throw new ArgumentOutOfRangeException();
            Bits = bits;
            Tone = tone;
        }
        internal WardrobeLook WithSleeve(int sleeve) => new WardrobeLook((Bits & 2) | (sleeve & 1), Tone);
        internal WardrobeLook WithTone(int tone) => new WardrobeLook(Bits, tone);
    }

    internal sealed class WardrobeStore
    {
        readonly string path;
        string observed;
        bool writable;
        internal WardrobeStore(string savePath) => path = Path.GetFullPath(savePath) + ".wardrobe";

        static string Encode(WardrobeLook look)
        {
            string data = "W2:" + (char)('0' + look.Bits) + ":" + look.SkinId;
            using (var sha = SHA256.Create())
                return data + ":" + Convert.ToBase64String(sha.ComputeHash(Encoding.ASCII.GetBytes(data)));
        }

        static string Read(string file)
        {
            try
            {
                using (var f = File.OpenRead(file))
                {
                    if (f.Length > 128) throw new InvalidDataException("外观记录过长。");
                    using (var r = new BinaryReader(f))
                        return Encoding.ASCII.GetString(r.ReadBytes((int)f.Length));
                }
            }
            catch (FileNotFoundException) { return null; }
            catch (DirectoryNotFoundException) { return null; }
        }

        static bool Decode(string record, out WardrobeLook look)
        {
            look = default;
            if (record == null || record.Length < 4 || (uint)(record[3] - '0') > 3) return false;
            int bits = record[3] - '0';
            if (record.Length == 4 && record.StartsWith("W1:", StringComparison.Ordinal))
            {
                look = new WardrobeLook(bits, 0);
                return true;
            }
            string[] fields = record.Split(':');
            if (fields.Length != 4 || fields[0] != "W2") return false;
            int tone = Array.IndexOf(WardrobeLook.Ids, fields[2]);
            if (tone < 0) return false;
            var valid = new WardrobeLook(bits, tone);
            if (Encode(valid) != record) return false;
            look = valid;
            return true;
        }

        internal WardrobeLook Load(out string hint)
        {
            hint = null;
            writable = false;
            try
            {
                observed = Read(path);
                writable = true;
                if (Decode(observed, out var look))
                {
                    if (observed[1] == '1' && look.Bits >= 2) hint = "佩剑已跟随当前装备，原有衣袖已保留。";
                    return look;
                }
                // A newer client owns this version. Do not downgrade even with a readable backup.
                if (observed != null && observed.Length >= 3 && observed[0] == 'W' &&
                    observed[1] >= '3' && observed[1] <= '9') writable = false;
            }
            catch (Exception) { /* Read errors never authorize replacing the original. */ }
            try
            {
                string previous = Read(path + ".bak");
                if (Decode(previous, out var look))
                {
                    hint = writable ? "已恢复上次搭配。确认穿戴后可重新保存。" : "已读取备份，当前外观记录只读。";
                    return look;
                }
                if (previous == null && writable && observed == null) return default;
            }
            catch (Exception) { }
            hint = writable ? "外观记录不可读，暂用原装原色。" : "外观记录只读，暂用原装原色。";
            return default;
        }

        internal void Save(WardrobeLook look)
        {
            if (!writable) throw new InvalidOperationException("请重新读取外观记录。");
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using (new FileStream(path + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose))
            {
                if (Read(path) != observed) throw new IOException("其他窗口已修改外观，请重新读取。");
                string text = Encode(look), temp = path + ".tmp." + Guid.NewGuid().ToString("N");
                bool created = false;
                try
                {
                    using (var f = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                    {
                        created = true;
                        byte[] bytes = Encoding.ASCII.GetBytes(text);
                        f.Write(bytes, 0, bytes.Length);
                        f.Flush(true);
                    }
                    string check = Read(temp);
                    if (check != text || !Decode(check, out _)) throw new InvalidDataException();
                    if (observed == null) File.Move(temp, path);
                    else File.Replace(temp, path, Decode(observed, out _) ? path + ".bak" :
                        path + ".invalid." + Guid.NewGuid().ToString("N"));
                    observed = text;
                    created = false;
                }
                finally { if (created) try { File.Delete(temp); } catch (Exception) { } }
            }
        }
    }
}
