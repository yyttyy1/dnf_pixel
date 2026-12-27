using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;

// Capture the candidate's DrawSummoner calls. The production class itself remains unmodified.
internal sealed class TownProbe
{
    enum FilterMode { Unset, Point }
    sealed class Texture2D
    {
        public int width, height;
        public FilterMode filterMode;
        public string path;
        public static implicit operator bool(Texture2D t) => t != null;
    }
    readonly struct Rect
    {
        public readonly float x,y,w,h;
        public Rect(float x,float y,float w,float h) { this.x=x; this.y=y; this.w=w; this.h=h; }
    }
    static class Resources
    {
        public static int invalid;
        public static T Load<T>(string key) where T:class
        {
            var file = "Project/Assets/Resources/"+key+".png";
            if (!File.Exists(file)) throw new FileNotFoundException(file);
            if (invalid==2 || invalid==1 && key.EndsWith("/motion")) return null;
            using var stream = File.OpenRead(file);
            stream.Position=16;
            int Read() => (stream.ReadByte()<<24)|(stream.ReadByte()<<16)|(stream.ReadByte()<<8)|stream.ReadByte();
            return new Texture2D {path=key,width=Read(),height=Read()} as T;
        }
    }
    static class GUI
    {
        public static readonly List<(Texture2D t,Rect uv)> calls = new List<(Texture2D,Rect)>();
        public static string label;
        public static void Label(Rect r,string s) => label=s;
        public static void DrawTextureWithTexCoords(Rect box,Texture2D texture,Rect uv,bool alpha)
        {
            if (!box.Equals(Bounds) || !alpha || texture.filterMode!=FilterMode.Point)
                throw new InvalidDataException("J38 unaligned or unfiltered layer");
            calls.Add((texture,uv));
        }
    }
    static readonly Rect Bounds = new Rect(31,45,224,168);

    // INSERT_DRAW

    public void Sample(SummonTownMotion m, int invalid=0)
    {
        GUI.calls.Clear(); GUI.label=null;
        Resources.invalid=invalid;
        DrawSummoner(m,Bounds);
        Resources.invalid=0;
        if (invalid==2)
        {
            if (GUI.calls.Count!=0 || GUI.label!="召唤师") throw new InvalidDataException("J38 text fallback");
            return;
        }
        int slot=invalid==1?0:m.Slot;
        string page=invalid==1?"idle":m.Page;
        string prefix=page=="motion" ? "" : page+"-";
        var expected=new[]{prefix+"spirit",page,prefix+"fx"}.Select(p=>"P4/J38/"+p);
        if (!GUI.calls.Select(c=>c.t.path).SequenceEqual(expected)) throw new InvalidDataException("J38 layer order "+page);
        foreach (var (t,r) in GUI.calls)
            if (r.w*t.width!=256 || r.h*t.height!=192 || r.x*t.width!=slot%8*256 || (1-r.y-r.h)*t.height!=slot/8*192)
                throw new InvalidDataException("J38 invalid UV "+page+" "+slot);
    }
}
