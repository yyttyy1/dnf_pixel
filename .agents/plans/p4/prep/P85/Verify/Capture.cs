using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Buffers.Binary;
using DnfPixel.Input;
using DnfPixel.Adventure;
using Stage;

// No engine, no main scene. Record the real IMGUI methods in a parallel type.
namespace Stage
{
    static class Keyboard
    {
        internal static InputKey Down;
        internal static readonly HashSet<InputKey> Held = new HashSet<InputKey>();
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Down;
        public static bool IsHeld(InputKey key) => key != InputKey.None && Held.Contains(key);
    }
    enum EventType { Repaint }
    enum FilterMode { Point }
    enum TextAnchor { MiddleCenter }
    class GUIStyle { internal TextAnchor alignment; }
    static class Event { public static (EventType type, int unused) current; }
    static class Mathf { public static int RoundToInt(float value) => (int)Math.Round(value); }
    static class Debug { public static void LogWarning(string s) => throw new Exception(s); }
    static class Resources
    {
        public static string Missing;
        internal static T Load<T>(string name) where T : class
        {
            if (name == Missing) return null;
            string path = "Assets/Resources/" + name + (name.StartsWith("TownV02/") ? ".bytes" : ".png");
            byte[] raw = File.ReadAllBytes(path);
            return new Texture2D { name = name, width = BinaryPrimitives.ReadInt32BigEndian(raw.AsSpan(16)),
                height = BinaryPrimitives.ReadInt32BigEndian(raw.AsSpan(20)) } as T;
        }
    }
    class Texture2D
    {
        internal string name;
        internal int width, height;
        internal FilterMode filterMode;
        internal static Texture2D whiteTexture = new Texture2D { name = "white" };
        public static implicit operator bool(Texture2D t) => t != null;
    }
    static class Object { public static void Destroy(Texture2D t) { } }
    struct Color
    {
        public static Color white => default;
        public Color(float r, float g, float b, float a) { }
    }
    struct Color32
    {
        public Color32(int r, int g, int b, int a) { }
        public static implicit operator Color(Color32 c) => default;
    }
    readonly struct Rect
    {
        public readonly float x,y,width,height;
        public float xMax => x+width;
        public float yMax => y+height;
        public Rect(float x,float y,float w,float h) { this.x=x; this.y=y; width=w; height=h; }
    }
    static class GUI
    {
        internal static Color color;
        internal static readonly List<(string name,Rect rect,Rect uv)> Draws = new();
        public static void DrawTexture(Rect dest, Texture2D sheet) => DrawTextureWithTexCoords(dest,sheet,new Rect(0,0,1,1));
        public static void DrawTextureWithTexCoords(Rect dest,Texture2D sheet,Rect uv,bool alpha=true)
        {
            if (!sheet || !alpha || uv.x<0 || uv.y<0 || uv.xMax>1 || uv.yMax>1) throw new Exception("Invalid sheet draw");
            Draws.Add((sheet.name,dest,uv));
        }
        public static float HorizontalSlider(Rect at,float value,float min,float max) => value;
    }
}

namespace DnfPixel.Adventure
{
    internal class PoseLog
    {
        internal bool Paint(Rect dest,WornAppearance worn,string clip,int slot,int face)
        {
            GUI.Draws.Add((worn.Hand.Class+":"+clip,dest,new Rect(slot,face,0,0)));
            return true;
        }
    }
    internal sealed partial class ViewCanvas
    {
        internal Func<WornAppearance> Appearance;
        internal void DrawWalker(WorldDriver world,int x,int y) => throw new Exception("No appearance");
        Texture2D Load(string key,int w,int h)
        {
            var sheet=Resources.Load<Texture2D>("TownV02/"+key);
            if (!sheet || sheet.width!=w || sheet.height!=h) throw new InvalidOperationException(key);
            return sheet;
        }
    }
    public sealed partial class ViewGame
    {
        static readonly Color Ink=default, Jade=default, Gold=default, Ivory=default;
        readonly GUIStyle title=new(), body=new(), small=new(), storyType=new(), rosterHeading=new();
        readonly ViewCanvas canvas=new();
        readonly List<string> labels=new();
        readonly Campaign game;
        readonly WorldDriver world;
        readonly InputRouter keys;
        readonly CampaignControls controls;
        const string RosterId="default";
        string rosterTarget=RosterId;
        sealed class NameTable { public NameTable Get(string seat)=>this; public string Name=>"测试席"; }
        readonly NameTable roster=new();
        string Key(InputActionId a)=>keys.KeyLabel(a);
        GUIStyle Style(int size,Color ink)=>new GUIStyle();
        void Panel(float x,float y,float w,float h) { }
        string click;
        bool Button(int x,int y,int w,string text,bool selected=false)
        {
            labels.Add(text);
            if (text!=click) return false;
            click=null; return true;
        }
        void Label(int x,int y,int w,string text,GUIStyle style=null,int h=42) { labels.Add(text); }
    }
}
