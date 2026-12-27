// Test-only Unity call recorder. The original, patched ResidentStreet and P51 view/panel run unmodified.
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace UnityEngine
{
    public class Object
    {
        bool dead;
        public static implicit operator bool(Object o) => o != null && !o.dead;
        public static void Destroy(Object o)
        {
            if (!o || !(o is Texture2D t) || t.builtin) throw new Exception("Destroyed a borrowed or dead texture");
            o.dead = true;
            Texture2D.alive--;
        }
    }
    public enum TextureFormat { RGBA32 }
    public enum FilterMode { Point }
    public enum TextureWrapMode { Clamp }
    public enum ScaleMode { ScaleToFit }
    public class Texture2D : Object
    {
        public int width, height;
        public byte[] bytes;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public bool builtin;
        public static int alive;
        public static bool fail;
        public static Texture2D whiteTexture = new Texture2D();
        public Texture2D() { builtin = true; }
        public Texture2D(int w, int h, TextureFormat format, bool mipmaps) { width = w; height = h; alive++; }
        public void LoadRawTextureData(byte[] raw) { bytes = (byte[])raw.Clone(); }
        public void Apply(bool mipmaps, bool unreadable) { if (fail) throw new Exception("simulated device failure"); }
    }
    public static class Resources
    {
        public static T Load<T>(string id) where T : class => new Texture2D { width = id.Contains("idle/") ? 1536 : 64, height = 64 } as T;
    }
    public struct Vector2 { public float x, y; }
    public struct Rect
    {
        public float x, y, width, height;
        public Rect(float x, float y, float w, float h) { this.x = x; this.y = y; width = w; height = h; }
        public float xMax => x + width;
        public float yMax => y + height;
        public float yMin { set { height += y - value; y = value; } }
        public Vector2 center => new Vector2 { x = x + width/2, y = y + height/2 };
        public bool Contains(Vector2 p) => x <= p.x && p.x < xMax && y <= p.y && p.y < yMax;
    }
    public static class Time { public static double unscaledTimeAsDouble; }
    public static class GUIStyle { public static object none; }
    public static class GUIContent { public static object none; }
    public static class Mathf
    {
        public static float Min(float a, float b) => Math.Min(a,b);
        public static float Max(float a, float b) => Math.Max(a,b);
        public static float Clamp(float n, float a, float b) => Math.Max(a, Math.Min(n,b));
    }
    public static class Color { public static object white; }
    public class Color32 { public Color32(int r, int g, int b, int a) {} }
    public class Event { public static Event current = new Event(); public Vector2 mousePosition; }
    public static class GUI
    {
        public static object color;
        public static Texture2D tile;
        public static Rect uv;
        public static void DrawTexture(Rect rect, Texture2D tex, ScaleMode scale = ScaleMode.ScaleToFit) {}
        public static void DrawTextureWithTexCoords(Rect rect, Texture2D image, Rect coords)
        { if (rect.x == 576 && rect.y == 284) { tile = image; uv = coords; } }
        public static bool Button(Rect hit, object content, object style) => hit.Contains(Event.current.mousePosition);
    }
}

namespace DnfPixel.Adventure
{
    internal static class TownWalkV02
    {
        internal sealed class Window { internal int X, Y, FootY = 200; }
    }
    internal sealed class WorldDriver
    {
        internal WorldDriver Nav => this;
        internal TownWalkV02.Window Lens = new TownWalkV02.Window();
        internal int Panel = 0;
        internal WorldDriver Visual => this;
        internal bool LamplighterRescued;
    }
    public sealed partial class M4Game
    {
        sealed class FakeGame
        {
            public bool Walking = true, Paused = false, Ended, Available = false;
            public FakeGame P => this;
            public FakeGame world => this;
            public FakeGame Rumors => this;
            public string landmarkChoice = "unselected";
            public string name = "";
            public List<FakeGame> Options = new List<FakeGame>();
            public List<string> claimedRewards = new List<string>();
            public FakeGame Chapter(int n) => this;
            public void Sound(string key) {}
        }
        readonly FakeGame game = new FakeGame(), controls = new FakeGame();
        readonly WorldDriver world = new WorldDriver();
        readonly object title = null, small = null, body = null;
        string press;
        readonly List<string> labels = new List<string>();
        bool Button(int x, int y, int w, string text, bool selected = false) => press == text;
        void Label(int x, int y, int w, string text, object style = null, int h = 42) => labels.Add(text);
        void Panel(float x, float y, float w, float h) {}
        bool ResidentLandmark(int i) => false;

        internal static void Bind(ResidentModStore data)
        {
            ResidentModView.Release();
            typeof(ResidentModView).GetField("store", BindingFlags.Static | BindingFlags.NonPublic).SetValue(null, data);
        }
        internal void Open(int i) { VisitResident(i); Page("居民外观"); Page(null); }
        internal void Page(string click) { press = click; DrawResidents(default); press = null; }
        internal void Close() => CloseResidentMods();
        internal string Record(int i, int frame, bool after, bool foreground, out Texture2D tile)
        {
            var p = ResidentStories.People[i];
            var f = world.Lens;
            f.X = p.x - 320; f.Y = p.y - 200; f.FootY = foreground ? 190 : 200;
            GUI.tile = null;
            Time.unscaledTimeAsDouble = (frame + .25) * .120;
            ResidentStreet.Draw(world, !foreground);
            if (GUI.tile) throw new Exception("wrong depth");
            ResidentStreet.Draw(world, foreground);
            tile = GUI.tile;
            if (!tile || tile.width != 1536 || Math.Abs(GUI.uv.x * 24 - (frame + i * 3) % 24) > .00001 || Math.Abs(GUI.uv.width * 24 - 1) > .00001)
                throw new Exception($"missing frame or wrong phase: {i}/{frame}, tile={tile?.width}, uv={GUI.uv.x},{GUI.uv.width}");
            if (frame != 0) return "";
            game.claimedRewards.Clear();
            if (after) game.claimedRewards.AddRange(new[] { "c2_h01_shift", "c3_h01_ferry", "c4_h01_star", "c4_q05_close" });
            game.Ended = world.LamplighterRescued = after;
            game.landmarkChoice = after ? "bridge" : "unselected";
            labels.Clear();
            Event.current.mousePosition = new Vector2 { x = 0, y = 0 };
            if (ResidentClick() || !labels.Contains(p.name)) throw new Exception("caption");
            foreach (int y in new[] { 262, 330 })
            {
                residentIndex = -1;
                Event.current.mousePosition = new Vector2 { x = 640, y = y };
                if (!ResidentClick() || residentIndex != i) throw new Exception("click");
            }
            Page(null);
            if (residentThreads[i].Stage != (after ? ResidentStage.Home : ResidentStage.Waiting)) throw new Exception("story");
            return string.Join("|", labels);
        }
    }
}
