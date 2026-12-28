using UnityEngine;

namespace DnfPixel.Adventure
{
    // Drawn in CampaignHud's 1280 x 720 space. Each enamel pixel occupies 2 x 2 units.
    internal static class TownFrames
    {
        static readonly GUIStyle[] frames = new GUIStyle[18];
        static GUIStyle label;
        static readonly GUIContent caption = new GUIContent();
        static readonly Color ivory = Rgb(0xfff5db), gold = Rgb(0xffdf8c), ink = Rgb(0x101524);

        static Color32 Rgb(int rgb, byte alpha = 255) =>
            new Color32((byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb, alpha);

        // All corners share the same cut but the upper left faces the light.
        static int Edge(int x, int y, int cut)
        {
            int u = Mathf.Min(x, 23 - x), v = Mathf.Min(y, 23 - y);
            return Mathf.Min(Mathf.Min(u, v), u + v - cut);
        }

        static Color32 Pixel(int x, int y, bool button, bool accent, int state, int look, bool dark)
        {
            int cut = look == 1 ? 2 : look == 2 ? (button ? 4 : 6) : button ? 3 : 4;
            int edge = Edge(x, y, cut);
            if (edge < 0)
            {
                int shadow = Edge(x, y - 1, cut);
                return Rgb(0x170f23, shadow >= 0 ? (byte)100 : shadow == -1 ? (byte)48 : (byte)0);
            }
            if (edge == 0) return Rgb(0x191829);
            int u = Mathf.Min(x, 23 - x), v = Mathf.Min(y, 23 - y);
            bool down = state == 2, over = state == 1;
            bool light = (v <= u ? y < 12 : x < 12) != down;
            if (look == 1)
            {
                // Paper leaves on a walnut board. The two brass binders catch the top light.
                if (u <= 4 && v <= 4 && u + v <= 6)
                {
                    if (u == 3 && v == 3) return Rgb(0xffdc88);
                    if (edge == 1) return Rgb(light ? 0xd39a59 : 0x7f4932);
                    return Rgb(accent ? 0xad3429 : 0x68402d);
                }
                if (edge == 1) return Rgb(accent ? (light ? 0xe2653e : 0x912d25) : light ? 0xae7040 : 0x674032);
                if (edge == 2) return Rgb(light ? 0xffe7a4 : 0xb17a47);
                if (dark)
                {
                    if (edge == 3) return Rgb(0x301d20);
                    if (edge == 4 || y == 17) return Rgb(0x573932);
                    return Rgb(0x412929, 250);
                }
                if (edge == 3) return Rgb(accent ? 0xb83c27 : over ? 0xf6c878 : 0xd4a66a);
                if (button && down) return Rgb(y < 6 ? 0xc59460 : 0xe3bf84);
                if (y < 6 || (x < 6 && y < 8)) return Rgb(over ? 0xfff9d9 : 0xffefbe);
                if (y >= 18 || (x >= 18 && y >= 17)) return Rgb(accent ? 0xe2a769 : 0xe7c58b);
                return Rgb(over ? 0xffefbb : accent ? 0xf9d397 : 0xf5dfa8);
            }
            if (look == 2)
            {
                // A bevel of bright steel wraps a garnet rivet. A crimson sash runs inside the rim.
                int tip = button ? 3 : 4;
                if (u >= 2 && v >= 2 && Mathf.Abs(u-tip) + Mathf.Abs(v-tip) <= (button ? 1 : 2))
                {
                    if (u == tip && v == tip) return Rgb(light ? 0xffc1a8 : 0xfc4851);
                    return Rgb(light ? 0xde3349 : 0x7a1732);
                }
                if (edge == 1) return Rgb(light ? 0xe6ecf4 : 0x818299);
                if (edge == 2) return Rgb(light ? 0x8489a2 : 0x494a5c);
                if (edge == 3) return Rgb(accent || over ? 0xf34949 : 0x13121e);
                if (!button)
                {
                    if (accent && (u <= 5 || y >= 19)) return Rgb(light ? 0xa42b43 : 0x721e36);
                    return Rgb(y < 6 ? 0x363748 : y >= 18 ? 0x1a1925 : 0x242433, 249);
                }
                if (down) return Rgb(accent ? 0x60162b : 0x221f2d);
                if (accent || over) return Rgb(y < 7 ? 0xc7384a : y >= 18 ? 0x64162d : over ? 0xb22638 : 0x92223a);
                return Rgb(y < 7 ? 0x50516a : y >= 18 ? 0x302e40 : 0x39394c);
            }
            int brass = light ? 0xffd482 : 0xb87339;
            int sea = light ? 0x64b4ab : 0x235368;
            if (!button)
            {
                // Cast brass brackets with flared ends, a countersunk stud and a polished lip.
                if (u + v <= 9 && (u <= 2 || v <= 2 || u + v <= 7))
                {
                    if (u == 3 && v == 3) return Rgb(accent ? 0xff7453 : 0xffefb0);
                    if (u + v == 7 && u >= 3 && v >= 3) return Rgb(0x713e34);
                    if (edge == 1) return Rgb(light ? 0xffecad : 0xe6a452);
                    return Rgb(light ? 0xdb9349 : 0x92512e);
                }
                if (edge == 1) return Rgb(accent ? brass : sea);
                if (edge == 2) return Rgb(0x10212e);
                if (edge == 3) return Rgb(light ? 0x285362 : 0x1a394d);
                return Rgb(y < 6 ? 0x183747 : y >= 18 ? 0x102432 : 0x142d3b, 246);
            }
            if (edge == 1) return Rgb(accent ? brass : over ? (light ? 0xadfbea : 0x4c9d99) : sea);
            if (u + v == 5 && accent) return Rgb(0xff805c);
            if (edge == 2) return Rgb(light ? (accent ? 0xa2633f : 0x33767d) : 0x142a3b);
            if (down) return Rgb(y < 6 ? 0x142738 : 0x1b3d4a);
            if (y == 3) return Rgb(over ? 0x57aca6 : accent ? 0x53938a : 0x397c85);
            if (y < 7) return Rgb(over ? 0x347c7d : accent ? 0x306d6c : 0x2c5969);
            if (y >= 18) return Rgb(over ? 0x23505b : accent ? 0x224952 : 0x1b3648);
            return Rgb(over ? 0x286568 : accent ? 0x265657 : 0x224356);
        }

        // Expand once before slicing: GUIStyle.border uses the same units for texels and screen space.
        static Texture2D Bake(bool button, bool accent, int state, int look, bool dark)
        {
            const int n = 52;
            var pixels = new Color32[n * n];
            for (int y = 0; y < n; y += 2)
                for (int x = 0; x < n; x += 2)
                {
                    int i = (n - 2 - y) * n + x;
                    pixels[i] = pixels[i+1] = pixels[i+n] = pixels[i+n+1] =
                        Pixel(x / 2 - 1, y / 2, button, accent, state, look, dark);
                }
            var tex = new Texture2D(n, n, TextureFormat.RGBA32, false) {
                hideFlags = HideFlags.HideAndDontSave, name = "Town enamel",
                filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            tex.SetPixels32(pixels);
            tex.Apply(false, true);
            return tex;
        }

        static GUIStyle Frame(bool button, bool accent, bool dark = false)
        {
            int look = Mathf.Clamp(TownLook.Index, 0, 2);
            int slot = 6 * look + (button ? 2 : dark && look == 1 ? 4 : 0) + (accent ? 1 : 0);
            if (frames[slot] != null) return frames[slot];
            // Keep the stretch band clear of corner hardware even on 28-high shop controls.
            int cap = button ? 12 : 16;
            var style = new GUIStyle { border = new RectOffset(20,20,cap,cap+4), overflow = new RectOffset(2,2,0,4) };
            style.normal.background = Bake(button, accent, 0, look, dark);
            if (button)
            {
                style.hover.background = Bake(true, accent, 1, look, dark);
                style.active.background = Bake(true, accent, 2, look, dark);
            }
            return frames[slot] = style;
        }

        readonly struct Tint : System.IDisposable
        {
            readonly Color previous, content, background;
            internal Tint(Color color)
            {
                previous = GUI.color; content = GUI.contentColor; background = GUI.backgroundColor;
                GUI.color = GUI.contentColor = GUI.backgroundColor = color;
            }
            public void Dispose()
            {
                GUI.color = previous; GUI.contentColor = content; GUI.backgroundColor = background;
            }
        }

        internal static void Plate(Rect rect, bool accent = false, bool dark = false)
        {
            if (Event.current.type != EventType.Repaint) return;
            var style = Frame(false, accent, dark);
            using (new Tint(Color.white)) style.Draw(rect, false, false, false, false);
        }

        internal static bool Button(Rect rect, string text, Font font, bool selected = false,
            Texture2D icon = null, int size = 20)
        {
            var style = Frame(true, selected);
            using (new Tint(Color.white))
            {
                bool hit = GUI.Button(rect, GUIContent.none, style);
                if (Event.current.type != EventType.Repaint) return hit;
                bool hasText = !string.IsNullOrEmpty(text);
                if (GUI.enabled && GUIUtility.hotControl != 0 && rect.Contains(Event.current.mousePosition))
                    rect.y += 2;
                float left = rect.x + 8;
                if (icon != null)
                {
                    float x = hasText ? left : rect.center.x - 20;
                    GUI.DrawTexture(new Rect(x, rect.center.y - 20, 40, 40), icon);
                    left += 44;
                }
                if (hasText) ButtonText(new Rect(left, rect.y, rect.xMax - left - 8, rect.height),
                    text, font, size, selected ? gold : ivory);
                return hit;
            }
        }

        // IMGUI centers the line box. In the campaign font the visible CJK glyphs
        // sit 3 px low at size 17, 4 at 20–22 and 5 at 28 in the 720p canvas.
        internal static int ButtonTextLift(int size) => Mathf.RoundToInt(size * .18f);

        internal static void ButtonText(Rect rect, string text, Font font, int size, Color color,
            TextAnchor anchor = TextAnchor.MiddleCenter, bool dark = false) =>
            DrawText(rect, text, font, size, color, anchor, dark, true);

        internal static void Text(Rect rect, string text, Font font, int size, Color color,
            TextAnchor anchor = TextAnchor.MiddleLeft, bool dark = false) =>
            DrawText(rect, text, font, size, color, anchor, dark, false);

        static void DrawText(Rect rect, string text, Font font, int size, Color color,
            TextAnchor anchor, bool dark, bool button)
        {
            if (Event.current.type != EventType.Repaint || string.IsNullOrEmpty(text) ||
                rect.width < 1 || rect.height < 16) return;
            label ??= new GUIStyle { clipping = TextClipping.Clip, richText = false, wordWrap = false };
            label.font = font;
            label.alignment = anchor;
            label.fontSize = Mathf.Max(16, Mathf.Min(size, Mathf.FloorToInt(rect.height) - 4));
            caption.text = text;
            var extent = label.CalcSize(caption);
            while (label.fontSize > 16 && (extent.x > rect.width || extent.y > rect.height))
            {
                label.fontSize--;
                extent = label.CalcSize(caption);
            }
            if (extent.x > rect.width)
            {
                int lo = 0, hi = text.Length;
                while (lo + 1 < hi)
                {
                    int mid = (lo + hi) / 2;
                    caption.text = text.Substring(0, mid) + "…";
                    if (label.CalcSize(caption).x <= rect.width) lo = mid; else hi = mid;
                }
                if (lo > 0 && char.IsHighSurrogate(text[lo-1])) lo--;
                caption.text = text.Substring(0, lo) + "…";
            }
            if (button) rect.y -= ButtonTextLift(label.fontSize);
            using (new Tint(Color.white))
            {
                bool paper = TownLook.Index == 1 && !dark;
                label.normal.textColor = paper ? Rgb(0xfff6d3, 145) : ink;
                var shadow = rect;
                shadow.y += paper ? 1 : 2;
                label.Draw(shadow, caption, false, false, false, false);
                label.normal.textColor = paper ? Ink(color) : color;
                label.Draw(rect, caption, false, false, false, false);
            }
        }

        static Color Ink(Color original)
        {
            if (original.maxColorComponent < .68f) return original;
            Color mapped = Rgb(original.g > original.r + .08f ? 0x185151 :
                original.r > original.b + .22f ? 0x943627 : 0x422b27);
            mapped.a = original.a;
            return mapped;
        }

        internal static void Dispose()
        {
            foreach (var style in frames)
            {
                if (style == null) continue;
                Object.Destroy(style.normal.background);
                Object.Destroy(style.hover.background);
                Object.Destroy(style.active.background);
            }
            System.Array.Clear(frames, 0, frames.Length);
            label = null;
            caption.text = null;
        }
    }
}
