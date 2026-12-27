using DnfPixel.Combat;
using DnfPixel.SummonTactics;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal OrderVisual OrderArt { get; } = new OrderVisual();
        void RememberOrderPose(OrderEvent e) => OrderArt.Observe(Summon, e);
    }
}

namespace DnfPixel.SummonTactics
{
    // The renderer samples only. Never tick an order or hold a callback on a past room.
    internal sealed class OrderVisual
    {
        internal readonly struct Stamp
        {
            internal readonly int Slot, Facing;
            internal readonly float X, Y;
            internal Stamp(int slot, float x, float y, int facing)
            { Slot = slot; X = x; Y = y; Facing = facing; }
            internal bool Visible => Facing != 0;
        }

        OrderEvent back, blocked;
        long lastCommand;

        internal void Observe(SummonPact s, OrderEvent e)
        {
            if (s.RunId != e.RunId || s.Age != e.Tick) return;
            if (e.SkillId == OrderState.Arc && e.Phase == "back")
            {
                if (back.RunId == e.RunId && back.CommandSequence == e.CommandSequence) return;
                back = e;
                lastCommand = s.Sequence;
            }
            if (e.SkillId == OrderState.Wall && e.Phase == "block") blocked = e;
        }

        static int Age(SummonPact s, OrderEvent e, int pet) => e.RunId == s.RunId &&
            s.IsActive(pet) && s.Instance[pet] == e.PetInstanceId ? s.Age - e.Tick : -1;

        internal bool Hook(SummonPact s, out int tick)
        {
            tick = Age(s,back,0);
            return (uint)tick < 30 && s.Sequence == lastCommand;
        }

        static float Mix(float a, float b, float t) => a + (b-a)*t;
        static float Start(float x, int facing, int offset)
        {
            float p = x + facing*offset;
            return p < 32 || p > BattleSimulation.Width-32 ? 2*x-p : p;
        }

        internal Stamp Fox(SummonPact s, float formationX, float formationY)
        {
            if (!s.IsActive(0)) return default;
            var o = s.Orders;
            if (o.ArcWindup > 0)
            {
                int t = OrderState.ArcDelay - o.ArcWindup;
                float u = t < 6 ? 0 : (t-6)/12f;
                float x = Mix(Start(o.ArcFromX,o.ArcFacing,75),o.ArcX,u);
                return new Stamp(t/3,x,o.ArcFromY-8*(1-u)-40*u*(1-u),o.ArcFacing);
            }
            if (o.ReturnTicks > 0)
            {
                int t = OrderState.ReturnWindow-o.ReturnTicks;
                return new Stamp(t < 10 ? 6+t/5 : 8+(t-10)/9%4,o.ArcX,o.ArcY,t < 10 ? o.ArcFacing : -o.ArcFacing);
            }
            int age = Age(s,back,0);
            if ((uint)age >= 16) return default;
            // The return deals damage instantly. Show the pet at the destination, not in transit.
            float a = age <= 4 ? 0 : (age-4)/12f;
            return new Stamp(12+age/4,Mix(back.ToX,formationX,a),Mix(back.ToY,formationY,a),BackFacing);
        }

        int BackFacing => back.ToX == back.FromX ? -back.Facing : back.ToX > back.FromX ? 1 : -1;

        internal Stamp Stroke(SummonPact s, int index)
        {
            int age = Age(s,back,0);
            if ((uint)age >= 12) return default;
            float t = (index+1)/4f;
            return new Stamp(16+age/3,Mix(back.FromX,back.ToX,t),Mix(back.FromY,back.ToY,t)-20,BackFacing);
        }

        internal Stamp Stone(SummonPact s, float formationX, float formationY)
        {
            if (!s.IsActive(2)) return default;
            var o = s.Orders;
            if (o.WallWindup > 0)
            {
                int t = OrderState.WallDelay-o.WallWindup;
                float u = t < 8 ? 0 : (t-8)/16f;
                float x = Mix(Start(o.WallFromX,o.WallFacing,-58),o.WallX,u);
                return new Stamp(t/4,x,o.WallFromY+16*(1-u)-64*u*(1-u),o.WallFacing);
            }
            if (o.WallTicks <= 0) return default;
            int age = OrderState.WallDuration-o.WallTicks;
            if (age >= 48) return default;
            float a = age < 32 ? 0 : (age-32)/16f;
            int frame = age < 8 ? 6+age/4 : age < 32 ? 8+(age-8)/6 : 12+(age-32)/4;
            return new Stamp(frame,Mix(o.WallX,formationX,a),Mix(o.WallY,formationY,a),o.WallFacing);
        }

        internal Stamp Barrier(SummonPact s, bool ground)
        {
            if (!s.IsActive(2)) return default;
            var o = s.Orders;
            if (o.WallTicks > 0)
            {
                int t = OrderState.WallDuration-o.WallTicks;
                if (ground) return new Stamp(12+t/8%4,o.WallX-48*o.WallFacing,o.WallY,o.WallFacing);
                return new Stamp(t < 16 ? t/4 : 4+(t-16)/8%4,o.WallX,o.WallY,o.WallFacing);
            }
            int age = Age(s,blocked,2);
            return ground || (uint)age >= 16 ? default : new Stamp(8+age/4,blocked.ToX,blocked.ToY,blocked.Facing);
        }
    }
}
