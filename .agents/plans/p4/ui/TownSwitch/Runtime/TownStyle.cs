using System;
using System.IO;
using System.Text;

namespace DnfPixel.Adventure
{
    // One local visual preference across all characters. Never edit a character or its map state.
    internal sealed class TownStyle
    {
        internal static readonly string[] Names = { "暮铃原貌", "樱花春庭", "雾港水城", "雪松炉街", "灯火夜市" };
        static readonly string[] Ids = { "base", "spring", "harbor", "snow", "lantern" };
        internal static string Resource(int index) => index == 0 ? "town_base" : "town_style_" + Ids[index];
        internal static int Next(int index, int direction) => (index + direction + Names.Length) % Names.Length;
        readonly string path;
        internal int Applied { get; private set; }

        internal TownStyle(string folder)
        {
            path = Path.Combine(folder, "town-style-v1.txt");
            try
            {
                if (!File.Exists(path) || new FileInfo(path).Length > 64) return;
                int index = Array.IndexOf(Ids, File.ReadAllText(path, Encoding.UTF8).Trim());
                if (index >= 0) Applied = index;
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        internal bool Save(int index)
        {
            if ((uint)index >= Ids.Length) return false;
            string tmp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            bool owned = false;
            try
            {
                using (var stream = new FileStream(tmp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    owned = true;
                    var bytes = Encoding.UTF8.GetBytes(Ids[index]);
                    stream.Write(bytes, 0, bytes.Length);
                    stream.Flush(true);
                }
                if (File.Exists(path)) File.Replace(tmp, path, null);
                else File.Move(tmp, path);
                owned = false;
                Applied = index;
                return true;
            }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
            finally
            {
                if (owned) try { File.Delete(tmp); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }
}
