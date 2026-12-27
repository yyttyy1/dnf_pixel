// Only the keyboard and drawing surface are stand-ins. Labels are collected for result checks.
using System.Collections.Generic;
namespace DnfPixel.Input
{
    static class UnityKeyboardAdapter
    {
        internal static InputKey Down, Held;
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Down;
        public static bool IsHeld(InputKey key) => key != InputKey.None && key == Held;
    }
}

namespace UnityEngine
{
    static class Application { public static bool isFocused = true; }
    class Font { }
    class Texture2D
    {
        public static Texture2D whiteTexture => null;
        public static implicit operator bool(Texture2D texture) => texture != null;
    }
    static class Resources { public static T Load<T>(string name) where T:class => null; }
    struct Rect { public Rect(float x, float y, float width, float height) { } }
    struct Color32 { public Color32(byte r, byte g, byte b, byte a) { } }
    struct Color
    {
        public static Color white => default;
        public readonly float r, g, b;
        public Color(float r, float g, float b, float a=1) { this.r = r; this.g = g; this.b = b; }
        public static implicit operator Color(Color32 source) => default;
    }
    enum TextAnchor { MiddleCenter }
    enum TextClipping { Clip }
    class GUIStyle
    {
        public GUIStyle(GUIStyle parent=null) { }
        public GUIStyle normal => this;
        public Color textColor;
        public int fontSize;
        public Font font;
        public bool wordWrap;
        public TextClipping clipping;
        public TextAnchor alignment;
    }
    static class GUI
    {
        internal class Skin { public readonly GUIStyle label = new GUIStyle(), button = new GUIStyle(); }
        public static readonly Skin skin = new Skin();
        public static readonly List<string> Labels = new List<string>();
        public static Color color;
        public static void Label(Rect area, string text, GUIStyle style) => Labels.Add(text);
        public static bool Button(Rect area, string text, GUIStyle style) => false;
        public static void DrawTexture(Rect area, Texture2D texture) { }
        public static void DrawTextureWithTexCoords(Rect area, Texture2D texture, Rect src) { }
    }
    static class Mathf
    {
        public const float PI = (float)System.Math.PI;
        public static float Sin(float x) => (float)System.Math.Sin(x);
        public static int RoundToInt(float x) => (int)System.Math.Round(x);
    }
}
