// Extra checks for the existing Join15 managed draw recorder. No production code is edited.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        internal WornBook Projected => walker;
    }

    public sealed partial class M4Game
    {
        void Stride(bool blade)
        {
            Check((world.SummonMotion==null)==blade,"wrong motion assigned");
            string actor=game.P.classId, stamp=ProfileStamp();
            var trace=new List<string>();
            var seen=new HashSet<(string,int,int)>();
            void Travel(int direction,int ticks,bool run=false)
            {
                world.Running=run;
                UnityKeyboardAdapter.Held=direction>0 ? InputKey.RightArrow : direction<0 ? InputKey.LeftArrow : InputKey.None;
                double start=world.Nav.X;
                for(int i=0;i<ticks;++i)
                {
                    world.Frame(10,false);
                    Clear();
                    canvas.PaintWalker(world,new Rect(0,0,256,192));
                    var w=canvas.Projected;
                    string clip; int slot,face;
                    if(blade)
                    {
                        var f=world.Motion.Frame;
                        face=f.Face;
                        slot=TownMotion.Look(f.FrameId,world.Look).Slot;
                        clip=slot>=38 && slot<=43 ? "idle" : "town";
                        if(clip=="idle") slot-=38;
                    }
                    else
                    {
                        var f=world.SummonMotion;
                        clip=f.Page; slot=f.Slot; face=f.Face;
                    }
                    Check(w.Status==WornBook.Result.Exact && w.Source.actor==actor && w.Flip==(blade && face<0),"pose fallback");
                    Check(w.Id[WornBook.Body]>0 && w.Id[WornBook.Weapon]>0 && !wornMod.Failed,"missing layer");
                    Check(GUI.calls.All(c=>c.r.width>0 && c.r.height>0),"empty draw");
                    seen.Add((clip,slot,face));
                    var nav=world.Nav;
                    string route=FormattableString.Invariant($"{direction},{run},{clip},{slot},{face},{nav.X:R},{nav.Y:R},{nav.Lens.X},{nav.Lens.Y}");
                    trace.Add(blade ? route : route+","+string.Join(',',w.Id));
                }
                if(direction!=0) Check((world.Nav.X-start)*direction>10,"no displacement");
            }
            // Move up the real south corridor. The spawn gate is only 105 px across.
            Check(world.Nav.Move(0,-126,world.Visual.BridgeOpen,false) && world.Nav.Y==602,"south street");
            Travel(0,20);
            Travel(1,155); Travel(-1,185); Travel(0,60);
            Travel(1,148,true); Travel(-1,188,true); Travel(0,85);
            foreach(int d in new[]{-1,1})
            {
                int n=seen.Count(k=>k.Item1==(blade?"town":"motion") && k.Item3==d && (!blade || k.Item2<38));
                Check(n==(blade?38:16),"incomplete cycles "+actor+" "+d+" "+n);
            }
            Check(stamp==ProfileStamp() && (blade ? world.Motion.Frame.State : world.SummonMotion.State)=="idle","return to idle");
            File.WriteAllLines(actor+".csv",trace);
            Console.WriteLine($"PASS {actor}: {trace.Count} ticks, left and right full walk/run cycles, exact equipped art, dye, idle, profile unchanged");
            world.Running=false; world.Nav.Reset(); world.Freeze();
        }
    }
}
