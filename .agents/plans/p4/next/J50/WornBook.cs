using System;
using UnityEngine;
using Atlas = DnfPixel.Adventure.WardrobeMirror.Atlas;

namespace DnfPixel.Adventure
{
    // Shared by IMGUI and J49. Select a complete pose before either path emits a single layer.
    internal sealed class WornBook
    {
        internal const int Count = 7, Weapon = 3, Body = 1;
        internal readonly int[] Id = new int[Count];
        internal Atlas Source { get; private set; }
        internal bool Flip { get; private set; }
        internal bool Behind { get; private set; }
        internal enum Result { Missing, Exact, Unarmed, Standing }
        internal Result Status { get; private set; }
        Atlas standing, moves;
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
        {
            if (a == null || a.cells == null || a.weapons == null) return false;
            foreach (var entry in a.clips)
            {
                if (entry == null || entry.id != clip || entry.frames == null || (uint)slot >= entry.frames.Length) continue;
                var f = entry.frames[slot];
                if (f == null) return false;
                int tone = worn.Look.Tone;
                int sleeve = tone + (worn.Hand.Sleeve == "sleeve" ? a.tones.Length : 0);
                Id[0] = f.rearFx > 0 ? f.rearFx : -1;
                Id[Body] = Cell(f.body,tone);
                Id[2] = Cell(f.back,sleeve);
                Id[Weapon] = -1;
                Id[4] = Cell(f.front,sleeve);
                Id[5] = Cell(f.hands,tone);
                Id[6] = f.frontFx > 0 ? f.frontFx : -1;
                if (Id[Body] <= 0) return false;
                foreach (int id in Id) if (!Valid(a,id)) return false;
                Status = Result.Exact;
                if (worn.Hand.State != "empty")
                {
                    int w = Cell(f.weapon,Array.IndexOf(a.weapons,worn.Hand.Visual));
                    if (worn.Hand.Visual != "none" && w > 0 && Valid(a,w)) Id[Weapon] = w;
                    else Status = Result.Unarmed;
                }
                Source = a; Behind = f.behind;
                return true;
            }
            return false;
        }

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
                moves = null; attempted = false;
            }
            Flip = actor == "swordsman" && face < 0;
            if (clip == "idle")
            {
                if (Select(standing,"angled",slot,worn)) return true;
            }
            else
            {
                if (!attempted) { attempted = true; moves = Open("P4/j50/",actor); }
                if (Select(moves,clip,slot,worn)) return true;
            }
            if (!Select(standing,"angled",0,worn)) return false;
            if (Status == Result.Exact) Status = Result.Standing;
            return true;
        }

        internal bool Paint(Rect rect, WornAppearance worn, string clip, int slot, int face)
        {
            if (!Prepare(worn,clip,slot,face)) return false;
            for (int i = 0; i < Count; ++i)
            {
                if (Behind && i == Body) Source.Paint(rect,Id[Weapon],Flip);
                if (Behind && i == Weapon) continue;
                Source.Paint(rect,Id[i],Flip);
            }
            return true;
        }
    }
}
