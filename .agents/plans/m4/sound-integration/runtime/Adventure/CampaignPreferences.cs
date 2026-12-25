using System;
using System.IO;
using System.Text;
using DnfPixel.Progression;
using JsonObject = System.Collections.Generic.Dictionary<string, object>;

namespace DnfPixel.Adventure
{
    internal struct AudioPrefs
    {
        internal int Master, Music, Sfx;
        internal bool Muted, MusicMuted, SfxMuted;
        internal static AudioPrefs Default => new AudioPrefs { Master=80, Music=60, Sfx=80 };
        internal float MusicGain => Muted || MusicMuted ? 0 : Master * Music / 10000f;
        internal float SfxGain => Muted || SfxMuted ? 0 : Master * Sfx / 10000f;
    }

    internal readonly struct ScreenMode
    {
        internal readonly int W, H;
        internal readonly bool Full;
        internal ScreenMode(int w, int h, bool full=false) { W=w; H=h; Full=full; }
        internal bool Same(ScreenMode other) => W==other.W && H==other.H && Full==other.Full;
        public override string ToString() => $"{W} × {H}   " + (Full ? "无边框全屏" : "窗口");
    }

    internal struct Preferences
    {
        internal AudioPrefs Sound;
        internal ScreenMode Screen;
        internal static Preferences Default(ScreenMode screen) => new Preferences { Sound=AudioPrefs.Default, Screen=screen };
    }

    // Same profile root as the standalone preview, but independent of both character and input transactions.
    internal sealed class PreferenceStore
    {
        readonly string path;
        static readonly UTF8Encoding Encoding = new UTF8Encoding(false,true);
        internal PreferenceStore(string folder) => path=Path.Combine(folder,"preferences.json");
        static int Number(object x, int low, int high) => x is long n && n>=low && n<=high ? (int)n : throw new InvalidDataException();
        sealed class Newer : Exception { }
        static Preferences Read(string file)
        {
            if (new FileInfo(file).Length>16384) throw new InvalidDataException();
            var raw=File.ReadAllText(file,Encoding);
            // Only two object levels are valid; cap depth before entering the recursive JSON reader.
            int depth=0;
            foreach (char c in raw)
            {
                if ((c=='{' || c=='[') && ++depth>8) throw new InvalidDataException();
                if (c=='}' || c==']') depth--;
            }
            var root=(JsonObject)SaveJson.Parse(raw);
            if (root["version"] is long ver && ver>1) throw new Newer();
            Number(root["version"],1,1);
            var a=(JsonObject)root["audio"]; var d=(JsonObject)root["display"];
            if (root.Count!=3 || a.Count!=6 || d.Count!=3) throw new InvalidDataException();
            return new Preferences {
                Sound=new AudioPrefs {
                    Master=Number(a["master"],0,100),Music=Number(a["music"],0,100),Sfx=Number(a["sfx"],0,100),
                    Muted=(bool)a["muted"], MusicMuted=(bool)a["musicMuted"], SfxMuted=(bool)a["sfxMuted"] },
                Screen=new ScreenMode(Number(d["width"],1,int.MaxValue),Number(d["height"],1,int.MaxValue),
                    d["mode"] switch { "windowed" => false, "borderless" => true, _ => throw new InvalidDataException() }) };
        }
        static string Pack(Preferences p)
        {
            string B(bool b) => b ? "true":"false";
            var a=p.Sound; var d=p.Screen;
            return $"{{\"version\":1,\"audio\":{{\"master\":{a.Master},\"music\":{a.Music},\"sfx\":{a.Sfx},"+
                $"\"muted\":{B(a.Muted)},\"musicMuted\":{B(a.MusicMuted)},\"sfxMuted\":{B(a.SfxMuted)}}},"+
                $"\"display\":{{\"mode\":\"{(d.Full?"borderless":"windowed")}\",\"width\":{d.W},\"height\":{d.H}}}}}";
        }
        internal Preferences Load(ScreenMode safe, out string status)
        {
            status="";
            try { if (File.Exists(path)) return Read(path); }
            catch (Newer) { status="设置来自更新的版本，已保留原文件，本版只读。"; }
            catch (Exception) { status="无法读取设置，已保留原文件，使用安全默认值。"; }
            return Preferences.Default(safe);
        }
        internal bool Save(Preferences value, out string status)
        {
            string temp=path+".tmp."+Guid.NewGuid().ToString("N");
            bool owned=false;
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                using (var f=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                {
                    owned=true;
                    var bytes=Encoding.GetBytes(Pack(value));
                    f.Write(bytes,0,bytes.Length); f.Flush(true);
                }
                if (!Read(temp).Equals(value)) throw new InvalidDataException();
                if (File.Exists(path))
                {
                    string backup=path+".bak";
                    try { Read(path); }
                    catch (Newer) { throw; }
                    catch (IOException) { throw; }
                    catch (UnauthorizedAccessException) { throw; }
                    catch (Exception) { backup=path+".invalid."+Guid.NewGuid().ToString("N"); }
                    File.Replace(temp,path,backup);
                }
                else File.Move(temp,path);
                owned=false; status="设置已保存"; return true;
            }
            catch (Newer) { status="保留新版设置，当前版本无法写入。"; }
            catch (Exception) { status="未保存，已恢复原设置。请检查目录写入权限。"; }
            finally { if (owned) try { File.Delete(temp); } catch (Exception) { } }
            return false;
        }
    }
}
