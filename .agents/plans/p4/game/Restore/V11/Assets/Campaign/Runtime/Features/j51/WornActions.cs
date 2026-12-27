using System;
using UnityEngine;
using Atlas = DnfPixel.Adventure.WardrobeMirror.Atlas;
using Frame = DnfPixel.Adventure.WardrobeMirror.Frame;

namespace DnfPixel.Adventure
{
    internal sealed partial class WornBook
    {
        // Keep J50 slots, including summon FX. A pose always writes *every* slot.
        internal const int Count = 10, Weapon = 3, Body = 1, Ghost = 7, UnderBlade = 8, Glint = 9;
        static readonly int[] Normal = { 0, Ghost, Body, 2, UnderBlade, Glint, Weapon, 4, 5, 6 };
        static readonly int[] Reverse = { 0, Ghost, Weapon, Body, 2, UnderBlade, Glint, 4, 5, 6 };
        internal int Order(int layer) => Array.IndexOf(Behind ? Reverse : Normal,layer);
        internal static bool IsLight(int layer) => layer == 0 || layer >= 6;

        // Independent books: a town walk never has to load all the combat effects.
        Atlas town, battle;
        bool openedTown, openedBattle;
        internal Atlas Motion(string actorId, string clip)
        {
            if (actorId == "swordsman" && clip != "X" && clip != DnfPixel.Combat.SwordForms.Arc)
            {
                bool street = clip == "town";
                if (street ? openedTown : openedBattle) return street ? town : battle;
                if (street) openedTown = true; else openedBattle = true;
                try
                {
                    var a = Atlas.Load(street ? "P4/j51/town/" : "P4/j51/battle/",actorId);
                    if (street) town = a; else battle = a;
                    return a;
                }
                catch (Exception) { return null; }
            }
            if (!attempted) { attempted = true; moves = Open("P4/j50/",actorId); }
            return moves;
        }

        internal static Frame FrameAt(Atlas a, string clip, int slot)
        {
            if (a?.clips != null)
                foreach (var c in a.clips)
                    if (c != null && c.id == clip && c.frames != null && (uint)slot < c.frames.Length)
                        return c.frames[slot];
            return null;
        }

        internal bool Compose(Atlas a, Frame f, int tone, int sleeve, string visual, bool empty)
        {
            if (f == null || a?.cells == null || a.weapons == null || a.tones == null ||
                (uint)tone >= a.tones.Length || (uint)sleeve > 1) return false;
            int w = Array.IndexOf(a.weapons,visual);
            int sword = Cell(f.weapon,w);
            Status = Result.Exact;
            if (empty || visual == "none" || sword < 1 || !Valid(a,sword))
            {
                if (!empty) Status = Result.Unarmed;
                w = Array.IndexOf(a.weapons,"none");
                sword = -1;
            }
            if (w < 0) return false;
            int s = tone + sleeve * a.tones.Length;
            int Light(int[] ids, int index, int common = -1) => ids != null && ids.Length != 0 ?
                Cell(ids,index) : common > 0 ? common : -1;
            Id[0] = Light(f.rearByWeapon,w,f.rearFx);
            Id[Body] = Cell(f.body,tone);
            Id[2] = Cell(f.back,s);
            Id[Weapon] = sword;
            Id[4] = Cell(f.front,s);
            Id[5] = Cell(f.hands,tone);
            Id[6] = Light(f.frontByWeapon,w,f.frontFx);
            Id[Ghost] = Light(f.ghosts,sleeve*a.weapons.Length+w);
            Id[UnderBlade] = f.underBlade > 0 ? f.underBlade : -1;
            Id[Glint] = Light(f.glints,w);
            if (Id[Body] <= 0) return false;
            foreach (int id in Id) if (!Valid(a,id)) return false;
            Source = a; Behind = f.behind;
            return true;
        }

        internal void PaintPose(Rect rect, bool flip)
        {
            foreach (int i in Behind ? Reverse : Normal) Source.Paint(rect,Id[i],flip);
        }
    }
}
