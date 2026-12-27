using System;
using DnfPixel.Combat;
using static DnfPixel.Combat.PetVariantBook;

namespace DnfPixel.Adventure
{
    // Presentation only. A stopped simulation produces the same stamps; no event subscriptions.
    internal struct TideVisual
    {
        internal const int Capacity = 32;
        internal readonly struct Stamp
        {
            internal readonly string Page;
            internal readonly int Slot, Depth;
            internal readonly float X, Y, ScaleX, Angle;
            internal readonly bool Left;
            internal Stamp(string page, int slot, float x, float y, int depth, bool left, float sx, float angle)
            { Page = page; Slot = slot; X = x; Y = y; Depth = depth; Left = left; ScaleX = sx; Angle = angle; }
        }

        Stamp[] buffer;
        int n;
        void Add(string page, int slot, float x, float y, int depth = 1, bool left = false, float scaleX = 1, float angle = 0)
        {
            if (scaleX > 0) buffer[n++] = new Stamp(page, slot, x, y, depth, left, scaleX, angle);
        }

        internal static int Sample(Stamp[] buffer, BattleSimulation b)
        {
            var image = new TideVisual { buffer = buffer };
            if (b.Hp <= 0 || !b.RoomActive || b.Summon == null) return 0;
            image.Hart(b.Tide,b.X,b.Y,b.Facing);
            for (int pet=0;pet<3;pet++) image.Pet(b.PetCue(pet),b.Y);
            return image.n;
        }

        void Hart(Tidehart t, float ownerX, float ownerY, int facing)
        {
            if (!t.Enabled || t.Phase == "idle") return;
            int age = t.PhaseAge, slot;
            float x = t.X1, y = t.Y1;
            float dx = (t.Waiting ? ownerX : t.X2) - x, dy = (t.Waiting ? ownerY : t.Y2) - y;
            bool left = dx == 0 ? facing < 0 : dx < 0;
            bool fade = t.Phase == "fade";
            if (!fade)
            {
                bool ready = t.Waiting && t.PreviewValid(ownerX,ownerY) && age >= Tidehart.DelayTicks;
                int state = t.Waiting ? (ready ? 1 : 0) : t.EchoPending ? 2 : 3;
                int frame = t.Waiting ? age/6%4 : Math.Min(3,age*4/Tidehart.EchoTicks);
                int strip = state*8 + frame*2;
                float distance = (float)Math.Sqrt(dx*dx+dy*dy);
                float angle = (float)(-Math.Atan2(dy,dx)*180/Math.PI);
                Add("line",strip,x+dx/2,y+dy/2,1,false,distance/80,angle);
                if (ready || !t.Waiting) Add("line",strip+1,x,y,1,false,1,angle);
                Add("line",strip+1,x+dx,y+dy,1,true,1,angle);
            }
            if (t.Waiting)
                slot = age < Tidehart.DelayTicks ? 8+age*4/Tidehart.DelayTicks : (age-Tidehart.DelayTicks)/9%8;
            else
            {
                slot = (t.EchoPending?12:18)+Math.Min(5,age*6/Tidehart.EchoTicks);
                float amount = fade ? 0 : t.EchoPending ? age/(Tidehart.EchoTicks-1f) : 1;
                x += amount*dx; y += amount*dy;
            }
            // Keep the bank fixed, but let the animal stand beside the owner at coincident feet.
            float step = Math.Clamp(1-Math.Max(Math.Abs(x-ownerX)/68,Math.Abs(y-ownerY)/46),0,1);
            if (step > 0)
            {
                float offset = left ? 52 : -52;
                if (x+offset < 36 || x+offset > BattleSimulation.Width-36) offset = -offset;
                x += step*offset;
            }
            int depth = (int)Math.Round(y)*3-2;
            Add("ford",slot,x,y,1,left);
            Add("hart",slot,x,y,depth,left);
            Add("crest",slot,x,y,depth+1,left);
        }

        void Side(int slot, bool vertical, float axis, float a, float b)
        {
            if (a >= b) return;
            float mid = (a+b)/2;
            Add("edge",slot,vertical?axis:mid,vertical?mid:axis,1,false,(b-a)/120,vertical?90:0);
        }

        void Border(int slot, bool vertical, float axis, float a, float b, float cut, float low, float high, float end)
        {
            if (axis<cut || axis>end || low>=b || high<=a) Side(slot,vertical,axis,a,b);
            else
            {
                Side(slot,vertical,axis,a,low);
                Side(slot,vertical,axis,high,b);
            }
        }

        void Pet(PetVariantCue cue, float ownerY)
        {
            if (!cue.Active || (uint)cue.Age >= cue.Delay) return;
            int pet = cue.Pet, frame = 8*cue.Age/cue.Delay;
            float x = cue.X, y = cue.Y;
            float a = pet==0 ? Math.Min(x,cue.FromX) : x-(pet==1?LatchX:FieldX);
            float b = pet==0 ? Math.Max(x,cue.FromX) : x+(pet==1?LatchX:FieldX);
            float radius = pet==0 ? RailDepth : pet==1 ? LatchY : FieldY;
            float top = y-radius, bottom = y+radius;
            bool locked = pet==0 ? Math.Abs(ownerY-y)>RailDepth : cue.Locked;
            int edge = 2*pet+(locked ? 1 : 0);
            // Clip the *outline* against the hole. A notch crossing the perimeter stays open.
            float l = pet==2 ? cue.GapX-GapX : b+1, r = l+2*GapX;
            float u = pet==2 ? cue.GapY-GapY : bottom+1, v = u+2*GapY;
            Border(edge,false,top,a,b,u,l,r,v); Border(edge,false,bottom,a,b,u,l,r,v);
            Border(edge,true,a,top,bottom,l,u,v,r); Border(edge,true,b,top,bottom,l,u,v,r);
            if (pet==2)
            {
                int cut = locked ? 7 : 6;
                if (u>top && u<bottom) Side(cut,false,u,Math.Max(a,l),Math.Min(b,r));
                if (v>top && v<bottom) Side(cut,false,v,Math.Max(a,l),Math.Min(b,r));
                if (l>a && l<b) Side(cut,true,l,Math.Max(top,u),Math.Min(bottom,v));
                if (r>a && r<b) Side(cut,true,r,Math.Max(top,u),Math.Min(bottom,v));
            }
            if (pet==0) x = cue.FromX + (cue.X-cue.FromX)*(cue.Age+1)/cue.Delay;
            if (pet==2) { x = cue.GapX>=x ? a+44 : b-44; y = top+6; }
            Add("chorus",8*pet+frame,x,y,1,cue.Facing<0);
        }
    }
}
