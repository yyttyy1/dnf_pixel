// Test-only extension to the existing offscreen renderer. The production HUD and view
// are compiled separately against the Editor's real managed assemblies first.
using DnfPixel.Input;
using DnfPixel.Combat;
using UnityEngine;
namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        public static bool IsDown(InputKey key) => false;
        public static bool IsHeld(InputKey key) => false;
    }
}
namespace UnityEngine
{
    public static class Resources
    {
        public static Texture2D Atlas = new Texture2D(1536,576,TextureFormat.RGBA32,false) {
            name = "court-verdict", pixels = new Color32[1536*576] };
        public static T Load<T>(string path) where T : class => path == "P4/beast4/court-verdict" ? Atlas as T : null;
    }
    public static class Debug { public static void LogWarning(string text) => throw new System.Exception(text); }
    public static class GUI
    {
        public static Color color = Color.white;
        public static void DrawTexture(Rect r, object texture) { }
    }
}
namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly Color Jade = Color.white, Gold = Color.white;
        readonly int small=1, body=2;
        string text;
        string Key(InputActionId action) => action == InputActionId.Break ? "V" : "R";
        void Panel(int x, int y, int w, int h) { }
        void Label(int x, int y, int w, string value, int style) { if (x==216) text=value; }
        public string Read(BattleSimulation b) { text=""; ShowBoss4(b); return text; }
    }
}
