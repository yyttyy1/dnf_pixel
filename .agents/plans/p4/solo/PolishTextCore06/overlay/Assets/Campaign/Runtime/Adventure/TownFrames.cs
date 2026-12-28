using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace DnfPixel.Adventure
{
    // Drawn in CampaignHud's 1280 x 720 space. Each enamel pixel occupies 2 x 2 units.
    internal static class TownFrames
    {
        static readonly GUIStyle[] frames = new GUIStyle[18];
        static GUIStyle label;
        static readonly GUIContent caption = new GUIContent();
        // Only overflow needs strings for line breaks / ellipses. Cache those layouts,
        // but don't retain an unbounded history of prices, player names or chat text.
        static readonly Dictionary<(Font, int, string, float, float, bool, int), (string text, int size)> fitted = new();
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

        // The engraved edge and the disabled plate both need the same side gutters.
        internal static Rect ButtonInset(Rect rect) => new Rect(rect.x + 8, rect.y, rect.width - 16, rect.height);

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
                var content = ButtonInset(rect);
                if (icon != null)
                {
                    float x = hasText ? content.x : rect.center.x - 20;
                    GUI.DrawTexture(new Rect(x, rect.center.y - 20, 40, 40), icon);
                    content.xMin += 44;
                }
                if (hasText) ButtonText(content, text, font, size, selected ? gold : ivory);
                return hit;
            }
        }

        // IMGUI centers the line box. In the campaign font the visible CJK glyphs
        // sit 3 px low at size 17, 4 at 20–22 and 5 at 28 in the 720p canvas.
        internal static int ButtonTextLift(int size) => Mathf.RoundToInt(size * .18f);

        static Vector2 Measure(string text, Font font, int size)
        {
            label ??= new GUIStyle { clipping = TextClipping.Clip, richText = false, wordWrap = false };
            label.font = font;
            label.fontSize = size;
            caption.text = text;
            return label.CalcSize(caption);
        }

        internal static float MeasureText(string text, Font font, int size) =>
            string.IsNullOrEmpty(text) ? 0 : Measure(text, font, size).x;

        // rect is the usable area after icons and padding. Prefer one full-size line,
        // then a smaller single line. A tall control can take two measured lines.
        internal static string FitText(Rect rect, string text, Font font, int size, out int fittedSize,
            bool twoLines = false, int minSize = 14)
        {
            fittedSize = size;
            if (string.IsNullOrEmpty(text) || rect.width < 1 || rect.height < 1) return "";
            var extent = Measure(text, font, size);
            if (extent.x <= rect.width && extent.y <= rect.height) return text;
            var key = (font, size, text, rect.width, rect.height, twoLines, minSize);
            if (fitted.TryGetValue(key, out var found))
            {
                fittedSize = found.size;
                return found.text;
            }
            while (fittedSize > minSize && (extent.x > rect.width || extent.y > rect.height))
                extent = Measure(text, font, --fittedSize);

            string result = text;
            if (extent.x > rect.width)
            {
                int newline = text.IndexOf('\n');
                if (newline >= 0)
                {
                    // A deliberate split (e.g. value below its currency) takes precedence.
                    result = Ellipsis(text.Substring(0, newline).TrimEnd(), font, fittedSize, rect.width)
                        + "\n" + Ellipsis(text.Substring(newline + 1), font, fittedSize, rect.width);
                }
                else
                {
                    string wrapped = null;
                    if (twoLines && extent.x <= 2 * rect.width + fittedSize && rect.height >= fittedSize * 2 + 6)
                        wrapped = WrapPair(rect, text, font, size, ref fittedSize);
                    result = wrapped ?? Ellipsis(text, font, fittedSize, rect.width);
                }
            }
            if (fitted.Count >= 256) fitted.Clear();
            fitted[key] = (result, fittedSize);
            return result;
        }

        static string WrapPair(Rect rect, string text, Font font, int size, ref int fittedSize)
        {
            // Limit candidates to whole text elements. Prefer balanced word breaks,
            // then try inside an unspaced phrase or a long compound word.
            int[] starts = StringInfo.ParseCombiningCharacters(text);
            string best = null;
            float cost = float.MaxValue;
            for (int i = 1; i < starts.Length; i++)
            {
                int at = starts[i];
                if (char.IsWhiteSpace(text[at])) continue;
                string first = text.Substring(0, at).TrimEnd();
                if (first.Length == 0) continue;
                float left = MeasureText(first, font, fittedSize);
                if (left > rect.width) break;
                string second = text.Substring(at);
                float right = MeasureText(second, font, fittedSize);
                if (right > rect.width) continue;
                bool space = char.IsWhiteSpace(text[at - 1]) || text[at - 1] == '-';
                float score = Mathf.Abs(left - right) + (space ? 0 : rect.width);
                if (score >= cost) continue;
                best = first + "\n" + second;
                cost = score;
            }
            if (best == null) return null;
            for (int s = size; s >= fittedSize; --s)
            {
                var extent = Measure(best, font, s);
                if (extent.x > rect.width || extent.y > rect.height - 6) continue;
                fittedSize = s;
                return best;
            }
            return null;
        }

        static string Ellipsis(string text, Font font, int size, float width)
        {
            if (MeasureText(text, font, size) <= width) return text;
            if (MeasureText("…", font, size) > width) return "";
            string tail = "…";
            // Navigation appends shortcuts after a double space. Keep the key visible.
            int gap = text.LastIndexOf("  ", System.StringComparison.Ordinal);
            if (gap > 0 && text.Length - gap <= 12)
            {
                string key = text.Substring(gap).Trim();
                if (key.Length > 0 && MeasureText("… " + key, font, size) <= width)
                {
                    tail = "… " + key;
                    text = text.Substring(0, gap).TrimEnd();
                }
            }
            int[] starts = StringInfo.ParseCombiningCharacters(text);
            int lo = 0, hi = starts.Length;
            while (lo + 1 < hi)
            {
                int mid = (lo + hi) / 2;
                if (MeasureText(text.Substring(0, starts[mid]) + tail, font, size) <= width) lo = mid;
                else hi = mid;
            }
            return lo == 0 ? tail : text.Substring(0, starts[lo]).TrimEnd() + tail;
        }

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
            size = Mathf.Max(16, Mathf.Min(size, Mathf.FloorToInt(rect.height) - 4));
            // Two lines need the six-pixel text gutter plus four for the button bevel.
            // Only reduce the fitting area: do not move the drawing rect or its centre.
            var area = rect;
            if (button) area.height -= 4;
            caption.text = FitText(area, text, font, size, out int actual, button, button ? 14 : 16);
            label.alignment = anchor;
            label.fontSize = actual;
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
            fitted.Clear();
            label = null;
            caption.text = null;
        }
    }
}
