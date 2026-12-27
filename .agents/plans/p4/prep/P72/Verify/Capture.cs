using System;
using System.Collections.Generic;
using DnfPixel.SideAdventures;
using Capture;

// Offline control doubles for the second compilation only. The production build
// still links the original J26 IMGUI, canvas and book partials directly.
namespace Capture
{
    enum EventType { Repaint }
    enum FilterMode { Point }
    enum TextAnchor { MiddleCenter }
    class GUIStyle { internal TextAnchor alignment; }
    static class Event { internal static (EventType type, int frame) current = (EventType.Repaint, 0); }
    static class Mathf { internal static int Max(int a, int b) => Math.Max(a, b); }
    static class Resources { internal static T Load<T>(string path) where T : new() => new T(); }
    class Texture2D
    {
        internal FilterMode filterMode;
        internal bool destroyed;
        public static implicit operator bool(Texture2D t) => t != null && !t.destroyed;
    }
    static class Object { internal static void Destroy(Texture2D t) => t.destroyed = true; }
    readonly struct Rect
    {
        internal readonly float x,y,width,height;
        internal float yMax => y+height;
        internal float xMax => x+width;
        internal Rect(float x, float y, float w, float h) { this.x=x; this.y=y; width=w; height=h; }
    }
    static class GUI
    {
        internal static readonly List<(Rect dest,Rect uv)> atlas = new List<(Rect,Rect)>();
        internal static void DrawTexture(Rect dest, Texture2D image) { }
        internal static void DrawTextureWithTexCoords(Rect dest, Texture2D image, Rect uv, bool alpha)
        {
            if (!alpha || !image) throw new Exception("Invalid texture or alpha");
            atlas.Add((dest,uv));
        }
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedCanvas
    {
        internal int loads;
        internal bool unavailable;
        internal readonly List<string> landmarks = new List<string>();
        internal Texture2D LandmarkImage(string id) { landmarks.Add(id); return new Texture2D(); }
        Texture2D Load(string id, int w, int h)
        {
            if (id!="side_keepsakes" || w!=320 || h!=160) throw new Exception("Atlas contract");
            loads++;
            if (unavailable) throw new InvalidOperationException("Missing optional image");
            return new Texture2D();
        }
        internal bool Disposed() { ReleaseKeepsakes(); return ReadKeepsakes == null && !keepsakeAtlas; }
        internal void Map(TownRumors r, int left, int top, float scale)
        {
            GUI.atlas.Clear(); landmarks.Clear(); DrawLandmarks(r,left,top,scale);
        }
    }

    public sealed partial class RecordedHud
    {
        readonly Campaign game;
        internal readonly RecordedCanvas canvas = new RecordedCanvas();
        internal string RosterId,rosterTarget;
        readonly NameTable roster = new NameTable();
        sealed class NameTable { internal NameTable Get(string id)=>this; internal string Name=>"名册里相同的十二个字姓名"; }
        readonly GUIStyle title=new GUIStyle(), small=new GUIStyle(),rosterHeading=new GUIStyle();
        const int Ivory=0;
        GUIStyle Style(int size,int color)=>new GUIStyle();
        string click;
        internal readonly List<string> labels=new List<string>();
        internal RecordedHud(Campaign game,string id)
        {
            this.game=game; RosterId=rosterTarget=id; canvas.ReadKeepsakes=CurrentKeepsakes;
        }
        void Label(int x,int y,int w,string text,GUIStyle font,int h=42) { labels.Add(text); }
        bool Button(int x,int y,int w,string text,bool selected=false)
        {
            labels.Add(text);
            if (text!=click) return false;
            click=null;
            return true;
        }
        void OpenHomecoming(bool first) => labels.Add("homecoming");
        void Panel(int x,int y,int w,int h) { }
        internal void Page(string action=null)
        {
            click=action; labels.Clear(); GUI.atlas.Clear(); DrawStory(default);
            if (click!=null) throw new Exception("Missing button: "+click);
        }
        internal void Name(string target)
        {
            labels.Clear(); GUI.atlas.Clear(); rosterTarget=target; DrawKeepsakeName();
        }
        internal int Position=>storyIndex;
        internal int Length=>ReadStory().Pages.Count;
        internal int Lights=>ReadStory().Lamps;
    }
}
