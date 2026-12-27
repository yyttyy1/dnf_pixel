using System;
using UnityEngine;
using Atlas = DnfPixel.Adventure.WardrobeMirror.Atlas;

namespace DnfPixel.Adventure
{
    // Shared by IMGUI and J49. Select a complete pose before either path emits a single layer.
    internal sealed partial class WornBook
    {
        internal readonly int[] Id = new int[Count];
        internal Atlas Source { get; private set; }
        internal bool Flip { get; private set; }
        internal bool Behind { get; private set; }
        internal enum Result { Missing, Exact, Unarmed, Standing }
        internal Result Status { get; private set; }
        Atlas standing, moves, signals;
        string actor;
        bool attempted;

        static Atlas Open(string path, string actor)
        {
            try { return Atlas.Load(path + actor + "/",actor); }
            catch (Exception) { return null; }
        }

        static bool Valid(Atlas a, int id)
        {
            if (id == -1) return true; // Explicitly transparent.
            if (id < 1 || id > a.cells.Length) return false;
            var c = a.cells[id-1];
            if (c == null || (uint)c.page >= a.pages.Length) return false;
            var p = a.pages[c.page];
            return p != null && p.texture && c.w > 0 && c.h > 0 && c.x >= 0 && c.y >= 0 &&
                c.x <= p.w - c.w && c.y <= p.h - c.h;
        }

        static int Cell(int[] ids, int n) => ids != null && (uint)n < ids.Length ? ids[n] : 0;

        bool Select(Atlas a, string clip, int slot, WornAppearance worn)
            => Compose(a,FrameAt(a,clip,slot),worn.Look.Tone,worn.Hand.Sleeve == "sleeve" ? 1 : 0,
                worn.Hand.Visual,worn.Hand.State == "empty");

        // Do not invent a clock for an uncovered clip. A missing motion uses the same equipped
        // idle; a missing weapon uses the exact same body without its weapon; never a baked hero.
        internal bool Prepare(WornAppearance worn, string clip, int slot, int face)
        {
            Source = null; Status = Result.Missing;
            if (face != 1 && face != -1 || (worn.Hand.Class != "swordsman" && worn.Hand.Class != "summoner")) return false;
            if (actor != worn.Hand.Class)
            {
                actor = worn.Hand.Class;
                standing = Open("P4/j56/",actor);
                moves = town = battle = null;
                attempted = openedTown = openedBattle = false;
            }
            Flip = actor == "swordsman" && face < 0;
            if (actor == "summoner" && (clip == "action" || clip == "stride"))
            {
                if (signals == null) signals = Open("P4/j52/",actor);
                if (Select(signals,clip,slot,worn)) return true;
            }
            else if (clip == "idle")
            {
                if (Select(standing,"angled",slot,worn)) return true;
            }
            else if (Select(Motion(actor,clip),clip,slot,worn)) return true;
            if (!Select(standing,"angled",0,worn)) return false;
            if (Status == Result.Exact) Status = Result.Standing;
            return true;
        }

        internal bool Paint(Rect rect, WornAppearance worn, string clip, int slot, int face)
        {
            if (!Prepare(worn,clip,slot,face)) return false;
            PaintPose(rect,Flip);
            return true;
        }
    }
}
