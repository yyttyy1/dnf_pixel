using System.Collections.Generic;
using DnfPixel.Progression;
using UnityEngine;

// Record draw calls and replay clicks; no Unity scene, font or rendering claims.
namespace UnityEngine
{
    internal struct Rect
    {
        public float X, Y, W, H;
        public Rect(float x, float y, float w, float h) { X = x; Y = y; W = w; H = h; }
    }
    internal struct Vector2 { }
    internal class GUIStyle { }
    internal static class GUI
    {
        public static readonly List<(Rect box, string text)> Calls = new List<(Rect, string)>();
        public static string Click;
        public static float Height;
        public static void Label(Rect box, string text, GUIStyle style) => Calls.Add((box, text));
        public static bool Button(Rect box, string text, GUIStyle style)
        {
            Calls.Add((box, text));
            if (text != Click) return false;
            Click = null;
            return true;
        }
        public static Vector2 BeginScrollView(Rect view, Vector2 scroll, Rect content)
        {
            Height = content.H;
            return scroll;
        }
        public static void EndScrollView() { }
    }
}

namespace DnfPixel.Adventure
{
    internal partial class HudProbe
    {
        public Vector2 inventoryScroll = default;
        public string selectedInstanceId = null;
        public GUIStyle button = new GUIStyle(), heading = new GUIStyle(), small = new GUIStyle();
        private HudProbe Game => this;
        private bool IsEquipped(string id) => false;
        private string ItemName(ItemInstance item) => item.instanceId;
        private string ItemLabel(string id) => id;
        private void Label(Rect box, string text, GUIStyle style) => GUI.Label(box, text, style);
        public void Draw(GameProfile p, bool town, string click = null)
        {
            GUI.Calls.Clear();
            GUI.Click = click;
            GUI.Height = 0;
            if (town) DrawM3(p); else DrawM2(p);
            if (GUI.Click != null) throw new System.Exception("No button for " + click);
        }
    }
}
