using System;
using System.IO;
using DnfPixel.Adventure;
// Minimal drawing recorder, not a Unity runtime. Use with render.py only.
namespace DnfPixel.Adventure {
    internal class BattleReport {
        public const float FloatLife=.79f;
        public struct Pop { public bool Heavy; public string Label; public float Age; public int LabelX, LabelY, Actor; }
    }
}
namespace UnityEngine {
    class Object { public static void Destroy(Object obj){} public static implicit operator bool(Object obj) {return obj!=null;} }
    enum FilterMode{Point} enum TextureWrapMode { Clamp } enum TextureFormat { RGBA32 }
    class Texture2D:Object {
        public string name; public FilterMode filterMode; public TextureWrapMode wrapMode; public int w,h;
        public Texture2D(int wi,int hi,TextureFormat fmt,bool mip){w=wi;h=hi;}
        public void SetPixels32(Color32[] pixels){using(var wr = new BinaryWriter(File.Create("atlas.rgba"))){wr.Write(w);wr.Write(h);foreach (var c in pixels) { wr.Write(c.r); wr.Write(c.g); wr.Write(c.b); wr.Write(c.a); }}}
        public void Apply(bool m,bool f){}
    }
    struct Color32 { public byte r,g,b,a; public Color32(byte R,byte G,byte B,byte A){r=R;g=G;b=B;a=A;} }
    struct Color {  public float a; public Color(float R,float G,float B,float A){a=A;} }
    enum EventType { Repaint }
    class Event {public static Event current=new Event(); public EventType type=EventType.Repaint;}
    class Mathf {
        public static float Min(float a,float b)=> Math.Min(a,b);
        public static float Clamp01(float v){ return Math.Max(0f,Math.Min(1f,v)); }
        public static int RoundToInt(float v){return (int)Math.Round(v);}
        public static float Lerp(float a,float b,float t){ return a+(b-a)*Clamp01(t); }
    }
    struct Rect {public float x,y,w,h;
        public float width => w; public float height => h;
        public Rect(float a,float b,float c,float d){x=a;y=b;w=c;h=d;}}
    class GUI {
        public static Color color;
        public static void DrawTextureWithTexCoords(Rect p, Texture2D img, Rect uv){
            Console.WriteLine("{0},{1},{2},{3},{4},{5},{6},{7},{8}", p.x,p.y,p.w,p.h,Math.Round(uv.x*img.w), Math.Round(uv.y*img.h),Math.Round(uv.w*img.w),Math.Round(uv.h*img.h), color.a);
        }
    }
}
class Sample {
    static void Main() {
        System.Threading.Thread.CurrentThread.CurrentCulture=System.Globalization.CultureInfo.InvariantCulture;
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        var digits = new ArtDigits();
        foreach(int style in new int[]{0,1,2,3,4,5})
        foreach(int theme in new int[]{0,1,2})
        foreach(string label in new string[]{"62","230","−48","1286","<1","−<1","8888","0123456789","000","303","9671","88","11","00"})
        foreach(int ms in new int[]{0,17,33,50,74,94,127,160,550,650}){
            var pop=new BattleReport.Pop { Heavy=label=="230" || label=="303", Label=label, Age=ms/1000f, LabelX=128, LabelY=80, Actor=label[0]=='−' ? -1 : 1};
            Console.WriteLine("@{0},{1},{2},{3},{4}",style,theme,label,ms,ArtDigits.HalfWidth(pop));
            digits.Draw(pop,theme,23,style);
        }
        foreach(int style in new int[]{0,1,2,3,4,5}){
            Console.WriteLine("@{0},0,1286,-1,78",style);
            digits.Preview(new UnityEngine.Rect(50,20,156,60),style,0,"1286");
        }
        digits.Dispose();
    }
}
