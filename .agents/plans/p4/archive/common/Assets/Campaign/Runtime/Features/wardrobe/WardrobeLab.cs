#if UNITY_EDITOR || DEVELOPMENT_BUILD
using System;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        internal Texture2D MirrorPage(int sleeve, int page)
        {
            ReleaseUnused(sleeve);
            return HeroPage(sleeve, page);
        }
    }

    internal sealed partial class WardrobeMirror
    {
        Atlas lab, summonActions;
        readonly WornBook actions = new WornBook();
        int action = -1, occlusion;
        bool paused, slow, grip, flip;
        Texture2D raw;
        internal Func<int, int, Texture2D> TownPage;
        string rawName;
        internal bool Lab { get; private set; }
        Clip Active => action == -1 ? standing.clips[View] : lab.clips[action];
        Frame Current => Active.frames[FrameIndex];
        internal string ActionId => Active.id;
        internal bool Paused => paused;
        internal bool Slow => slow;
        internal bool Grip => grip;
        internal string Layers => occlusion == 0 ? "全层" : occlusion == 1 ? "藏武器" : "仅武器";
        internal string StepText => (FrameIndex + 1) + "/" + Active.frames.Length + "  " + Current.ms + " ms";
        internal string LayerHint => !Layered ? "旧合图 · 原色" :
            (Current.behind ? "武器在身后" : "手指在前") + (Current.inspect ? " · 核遮挡" : "");
        internal bool Layered => string.IsNullOrEmpty(Current.sheet);

        internal void ToggleLab()
        {
            if (lab == null) lab = Atlas.Load("P4/j56/lab/" + Actor + "/", Actor);
            Lab = !Lab;
            paused = slow = grip = flip = false;
            action = -1; occlusion = 0;
            time = FrameIndex = 0;
        }
        internal void Action(int delta)
        {
            int total = lab.clips.Length + 1;
            action = (action + 1 + total + delta) % total - 1;
            time = FrameIndex = 0;
            occlusion = 0;
            flip = false;
        }
        internal void Step(int delta)
        {
            paused = true;
            int n = Active.frames.Length;
            FrameIndex = (FrameIndex + delta + n) % n;
            time = Current.ms;
        }
        internal void TogglePlay() => paused = !paused;
        internal void ToggleSlow() => slow = !slow;
        internal void ToggleGrip() => grip = !grip;
        internal void ToggleLayers() => occlusion = (occlusion + 1) % 3;
        internal void TurnLab()
        {
            if (action == -1) Rotate(1);
            else if (Actor == "swordsman") flip = !flip;
            else
            {
                // Both directions are separate original clips. Never mirror a staff or the spirit.
                int other = action ^ 1;
                if (other >= lab.clips.Length) return;
                time *= lab.clips[other].duration / (double)Active.duration;
                action = other;
                FrameIndex = Active.frames.Length - 1;
                while (FrameIndex > 0 && Current.ms > time) --FrameIndex;
            }
        }

        void DrawLab(Rect rect, WardrobeLook look, string visual)
        {
            Atlas atlas = action == -1 ? standing : lab;
            Frame f = Current;
            if (Actor == "summoner" && f.summonCell > 0)
            {
                if (summonActions == null) summonActions = Atlas.Load("P4/j52/summoner/", Actor);
                atlas = summonActions;
                f = atlas.clips[0].frames[f.summonCell - 1];
                if (f.body[0] == -1) return; // Intentional transit, including weapon-only view.
            }
            if (Actor == "swordsman" && !string.IsNullOrEmpty(f.route))
            {
                // Use the actual in-game cells. Give the forward reach of J14 room in the panel.
                if (f.route == "j14") rect.x += flip ? 36 : -36;
                atlas = actions.Motion(Actor,f.route);
                f = WornBook.FrameAt(atlas,f.route,f.slot) ?? throw new InvalidOperationException();
            }
            float x = rect.x, y = rect.y;
            int width = 256;
            if (!Layered)
            {
                // Development reference frames without separated layers use J16 in place.
                string sheet = f.sheet.Replace("@", look.Sleeve == 0 ? "base" : "sleeve");
                if (sheet != rawName || !raw)
                {
                    raw = sheet.StartsWith("town:", StringComparison.Ordinal)
                        ? TownPage(look.Sleeve, sheet[5] - '0') : Resources.Load<Texture2D>(sheet);
                    rawName = sheet;
                    if (!raw) throw new InvalidOperationException();
                }
                width = f.sheet.StartsWith("P4/j14/", StringComparison.Ordinal) ? 336 : 256;
                x -= (width - 256) / 2;
                var dst = new Rect(x + (flip ? width-f.dx-f.w : f.dx), y + f.dy, f.w, f.h);
                var uv = new Rect((f.x + (flip ? f.w : 0)) / (float)raw.width, f.y / (float)raw.height,
                    (flip ? -f.w : f.w) / (float)raw.width, f.h / (float)raw.height);
                GUI.DrawTextureWithTexCoords(dst, raw, uv, true);
            }
            else if (occlusion == 2) atlas.Paint(rect, f.weapon[Array.IndexOf(atlas.weapons, visual)], flip);
            else atlas.Draw(rect, f, look, occlusion == 1 ? "none" : visual, flip);

            if (!grip) return;
            void Cross(int[] point, Color color)
            {
                if (point == null || point.Length != 2) return;
                float cx = x + (flip ? width - 1 - point[0] : point[0]), cy = y + point[1];
                GUI.color = color;
                GUI.DrawTexture(new Rect(cx-4, cy, 9, 1), Texture2D.whiteTexture);
                GUI.DrawTexture(new Rect(cx, cy-4, 1, 9), Texture2D.whiteTexture);
            }
            var previous = GUI.color;
            try { Cross(Current.grip, Color.cyan); Cross(Current.off, Color.magenta); }
            finally { GUI.color = previous; }
        }
    }
}
#endif
