using System;
using UnityEngine;

namespace DnfPixel.Adventure
{
    // One independent clock and five pre-drawn viewpoints, never world.Motion or BattleSimulation.
    internal sealed partial class WardrobeMirror
    {
        internal static readonly string[] Views = { "斜侧", "右侧", "背面", "左侧", "正面" };
        [Serializable] internal sealed class Frame
        {
            public float ms;
            public int[] body, back, weapon, front, hands;
            public bool behind;
            public int rearFx, frontFx, underBlade;
            public int[] rearByWeapon, frontByWeapon, ghosts, glints;
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            public int[] grip, off;
            public int summonCell;
            public int x, y, w, h, dx, dy;
            public string sheet, key, route;
            public int slot;
            public bool inspect;
#endif
        }
        [Serializable] internal sealed class Clip
        {
            public string id;
            public float duration;
            public Frame[] frames;
        }
        [Serializable] internal sealed class Cell { public int page, x, y, w, h, dx, dy; }
        [Serializable] internal sealed class Page { public int w, h; [NonSerialized] public Texture2D texture; }
        [Serializable] internal sealed class Atlas
        {
            public string actor;
            public string[] weapons, tones;
            public Page[] pages;
            public Cell[] cells;
            public Clip[] clips;

            internal static Atlas Load(string path, string actor)
            {
                var raw = Resources.Load<TextAsset>(path + "index");
                if (!raw) throw new InvalidOperationException();
                var a = JsonUtility.FromJson<Atlas>(raw.text);
                if (a == null || a.actor != actor || a.clips.Length == 0 ||
                    a.tones.Length != WardrobeLook.Ids.Length) throw new InvalidOperationException();
                for (int i = 0; i < a.tones.Length; ++i)
                    if (a.tones[i] != WardrobeLook.Ids[i]) throw new InvalidOperationException();
                for (int i = 0; i < a.pages.Length; ++i)
                {
                    Page p = a.pages[i];
                    p.texture = Resources.Load<Texture2D>(path + "page" + i);
                    if (!p.texture || p.texture.width != p.w || p.texture.height != p.h)
                        throw new InvalidOperationException();
                }
                return a;
            }

            // All cell offsets refer to the original untrimmed frame with a planted foot at (128,180).
            internal void Paint(Rect rect, int id, bool flip)
            {
                if (id == -1) return;
                var c = cells[id - 1];
                var p = pages[c.page];
                float sx = rect.width / 256f, sy = rect.height / 192f;
                var dst = new Rect(rect.x + (128 + (flip ? -c.dx-c.w : c.dx)) * sx,
                    rect.y + (180 - c.dy - c.h) * sy, c.w * sx, c.h * sy);
                var uv = new Rect((c.x + (flip ? c.w : 0)) / (float)p.w, c.y / (float)p.h,
                    (flip ? -c.w : c.w) / (float)p.w, c.h / (float)p.h);
                GUI.DrawTextureWithTexCoords(dst, p.texture, uv, true);
            }

            [NonSerialized] WornBook preview;
            internal void Draw(Rect rect, Frame frame, WardrobeLook look, string visual, bool flip)
            {
                if (preview == null) preview = new WornBook();
                int sleeve = actor == "swordsman" ? look.Sleeve : 0;
                if (!preview.Compose(this,frame,look.Tone,sleeve,visual,visual == "none") ||
                    preview.Status != WornBook.Result.Exact) throw new InvalidOperationException();
                preview.PaintPose(rect,flip);
            }
        }

        readonly Atlas standing;
        internal int View { get; private set; }
        internal int FrameIndex { get; private set; }
        internal string Actor => standing.actor;
        internal string ViewId => standing.clips[View].id;
        double time;
        int lastTick = -1;

        internal WardrobeMirror(string actor) : this(Atlas.Load("P4/j56/" + actor + "/", actor)) { }
        internal WardrobeMirror(Atlas atlas)
        {
            standing = atlas;
            if (atlas.clips.Length != Views.Length) throw new InvalidOperationException();
        }

        internal void Rotate(int direction) => View = (View + Views.Length + Math.Sign(direction)) % Views.Length;

        // Optional consumer for town/portrait integrations. Caller owns the idle pose clock and snapshot.
        internal void DrawStandingFrame(Rect rect, int view, int frame, WardrobeLook worn, string visual, bool flip = false)
        {
            standing.Draw(rect, standing.clips[view].frames[frame], worn, visual, flip && view == 0 && Actor == "swordsman");
        }
        internal void Advance(int tick, double ms)
        {
            if (lastTick == tick || ms < 0 || double.IsNaN(ms) || double.IsInfinity(ms)) return;
            lastTick = tick;
            var clip = standing.clips[View];
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            if (Lab)
            {
                if (paused) return;
                clip = Active;
                if (slow) ms *= .25;
            }
#endif
            time = (time + ms) % clip.duration;
            int index = clip.frames.Length - 1;
            while (index > 0 && clip.frames[index].ms > time) --index;
            FrameIndex = index;
        }

        internal void Draw(Rect rect, WardrobeLook look, string visual)
        {
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            if (Lab) { DrawLab(rect, look, visual); return; }
#endif
            DrawStandingFrame(rect, View, FrameIndex, look, visual);
        }
    }
}
