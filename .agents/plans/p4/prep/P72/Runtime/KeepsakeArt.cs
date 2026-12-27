using System;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        internal Func<SideState> ReadKeepsakes;
        Texture2D keepsakeAtlas;
        bool keepsakeUnavailable;

        // Top-left source rectangles in Art/atlas.json; Unity UV origin is bottom left.
        static readonly Rect Sail = new Rect(0, 0, 320, 88);
        static readonly Rect Lamp = new Rect(0, 92, 48, 64);
        static readonly Rect Badge = new Rect(56, 92, 72, 24);

        bool PaintKeepsake(Rect source, Rect destination)
        {
            if (Event.current.type != EventType.Repaint || keepsakeUnavailable) return false;
            if (!keepsakeAtlas)
            {
                try { keepsakeAtlas = Load("side_keepsakes", 320, 160); }
                catch (InvalidOperationException) { keepsakeUnavailable = true; return false; }
            }
            var uv = new Rect(source.x / 320f, 1f - source.yMax / 160f, source.width / 320f, source.height / 160f);
            GUI.DrawTextureWithTexCoords(destination, keepsakeAtlas, uv, true);
            return true;
        }

        internal bool DrawSailInsert() => PaintKeepsake(Sail, new Rect(236, 20, 640, 176));
        internal void DrawMirrorPlate() => PaintKeepsake(Badge, new Rect(724, 10, 144, 48));

        // Same camera transform as the existing pier. Also covers the festival preview.
        void DrawVoyageLamp(int left, int top, float scale)
        {
            var dest = new Rect(left + 144 * scale, top + 584 * scale, Lamp.width * scale, Lamp.height * scale);
            if (dest.x >= 1280 || dest.y >= 720 || dest.xMax <= 0 || dest.yMax <= 0) return;
            if (ReadKeepsakes?.Invoke().FerryLamp == true) PaintKeepsake(Lamp, dest);
        }

        void ReleaseKeepsakes()
        {
            ReadKeepsakes = null;
            if (keepsakeAtlas) UnityEngine.Object.Destroy(keepsakeAtlas);
        }
    }

    public sealed partial class M4Game
    {
        readonly KeepsakeReader insert = new KeepsakeReader();
        GUIStyle mirrorText;
        SideState CurrentKeepsakes() => KeepsakeReader.ForSeat(game?.Sides?.State ?? default, RosterId);

        void DrawInsertButton(SideState state)
        {
            if (!state.MistSail) { Label(21, 11, 180, "暮铃镇志", title, 44); return; }
            bool opened = insert.Reading(state);
            if (Button(14, 9, 184, opened ? "返回正文" : "插页 · 雾帆", opened))
            {
                insert.Toggle(state);
                game.Sound(opened ? "UiCancel" : "UiConfirm");
            }
        }

        void DrawMistStory()
        {
            if (canvas == null || !canvas.DrawSailInsert())
                Label(236, 20, 640, "西河渡口   /   首航夜记", title, 176);
            Label(236, 203, 440, "雾帆", title, 46);
            Label(690, 208, 184, "镇志   /   插页", small, 40);
            Label(236, 252, 640, "靠岸时，帆上沾满了水珠。你抖了一抖，落了一船月亮。\n" +
                "庄伯提来一盏灯，问你雾里能看多远。\n" +
                "你往栈桥下游走了几步。\u201c放这儿吧。过了弯就能看见。\u201d", storyType, 112);
            if (Button(236, 379, 176, "合起插页")) { insert.Close(); game.Sound("UiCancel"); }
        }

        void DrawKeepsakeName()
        {
            bool badge = KeepsakeReader.ShowBadge(CurrentKeepsakes(), rosterTarget);
            Label(412, 14, badge ? 308 : 458, roster.Get(rosterTarget).Name, rosterHeading);
            if (!badge) return;
            canvas?.DrawMirrorPlate();
            if (mirrorText == null)
            {
                mirrorText = Style(20, Ivory);
                mirrorText.alignment = TextAnchor.MiddleCenter;
            }
            Label(766, 10, 60, "双影", mirrorText, 48);
        }
    }
}
