using System;
using System.IO;

namespace DnfPixel.Adventure
{
    // Cosmetic sidecar, keyed by the stable save path rather than the display name.
    // W1:0..3. Low bit = sleeves, high bit = blade.
    internal sealed class WardrobeStore
    {
        readonly string path;
        internal WardrobeStore(string savePath) => path = savePath + ".wardrobe";

        static int Read(string file)
        {
            using (var f = File.OpenRead(file))
            {
                if (f.Length != 4 || f.ReadByte() != 'W' || f.ReadByte() != '1' || f.ReadByte() != ':')
                    throw new InvalidDataException();
                int look = f.ReadByte() - '0';
                if ((uint)look > 3) throw new InvalidDataException();
                return look;
            }
        }

        internal int Load(out string hint)
        {
            hint = null;
            try
            {
                if (File.Exists(path)) return Read(path);
                if (!File.Exists(path + ".bak")) return 0;
            }
            catch (Exception) { /* Try the last known good choice. */ }
            try
            {
                int look = Read(path + ".bak");
                hint = "已恢复上次搭配。穿戴后可重新保存。";
                return look;
            }
            catch (Exception)
            {
                hint = "外观记录不可读，暂用原装。";
                return 0;
            }
        }

        internal void Save(int look)
        {
            if ((uint)look > 3) throw new ArgumentOutOfRangeException(nameof(look));
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string temp = path + ".tmp." + Guid.NewGuid().ToString("N");
            bool created = false;
            try
            {
                using (var f = new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                {
                    created = true;
                    f.WriteByte((byte)'W'); f.WriteByte((byte)'1'); f.WriteByte((byte)':');
                    f.WriteByte((byte)('0' + look));
                    f.Flush(true);
                }
                if (Read(temp) != look) throw new InvalidDataException();
                if (File.Exists(path))
                {
                    string backup = path + ".bak";
                    try { Read(path); }
                    catch (InvalidDataException) { backup = path + ".invalid." + Guid.NewGuid().ToString("N"); }
                    File.Replace(temp,path,backup);
                }
                else File.Move(temp,path);
                created = false;
            }
            finally
            {
                if (created) try { File.Delete(temp); } catch (Exception) { }
            }
        }
    }
}
