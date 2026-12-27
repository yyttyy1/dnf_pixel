using System;

namespace DnfPixel.SummonTactics
{
    // One geometric pass. Targets are sampled at impact, never at the cast or by the renderer.
    public readonly struct OrderLeg
    {
        public readonly string SkillId, Phase;
        public readonly long CommandSequence, PetInstanceId;
        public readonly int Power, Facing;
        public readonly float FromX, FromY, ToX, ToY;

        internal OrderLeg(string skill, string phase, long command, long pet, int power,
            float fromX, float fromY, float toX, float toY, int facing)
        {
            SkillId = skill; Phase = phase; CommandSequence = command; PetInstanceId = pet; Power = power;
            FromX = fromX; FromY = fromY; ToX = toX; ToY = toY; Facing = facing;
        }

        // Depth is measured along the stage's Y axis. Endpoints are inclusive, with no X overshoot.
        public bool Contains(float x, float y)
        {
            if (Power == 0 || x < Math.Min(FromX, ToX) || x > Math.Max(FromX, ToX)) return false;
            if (FromX == ToX)
                return x == FromX && y >= Math.Min(FromY, ToY) - 32 && y <= Math.Max(FromY, ToY) + 32;
            float center = FromY + (x - FromX) / (ToX - FromX) * (ToY - FromY);
            return Math.Abs(y - center) <= 32;
        }
    }

    public interface IOrderView
    {
        int ArcWindup { get; }
        int ReturnTicks { get; }
        int WallWindup { get; }
        int WallTicks { get; }
        int WallFacing { get; }
        int ArcFacing { get; }
        float ArcFromX { get; }
        float ArcFromY { get; }
        float WallFromX { get; }
        float WallFromY { get; }
        float ArcX { get; }
        float ArcY { get; }
        float WallX { get; }
        float WallY { get; }
    }

    // Room-local timing. The owner admits a paid cast once; return is an edge on that same cast.
    public sealed class OrderState : IOrderView
    {
        public const string Arc = "summoner_return_arc", Wall = "summoner_step_wall";
        public const int ArcPower = 16, WallPower = 18, ArcDelay = 18, WallDelay = 24,
            ReturnWindow = 120, WallDuration = 144;
        public event Action<OrderLeg> Resolve;
        public event Action<OrderLeg> Closed;
        public int ArcWindup { get; private set; }
        public int ReturnTicks { get; private set; }
        public int WallWindup { get; private set; }
        public int WallTicks { get; private set; }
        public int WallFacing => wall.Facing;
        public int ArcFacing => arc.Facing;
        public float ArcFromX => arc.FromX;
        public float ArcFromY => arc.FromY;
        public float WallFromX => wall.FromX;
        public float WallFromY => wall.FromY;
        public float ArcX => arc.ToX;
        public float ArcY => arc.ToY;
        public float WallX => wall.ToX;
        public float WallY => wall.ToY;
        OrderLeg arc, wall;
        long latest;
        internal OrderLeg Active(string id) => id == Arc ? arc : wall;

        public bool Start(string skillId, long command, long pet, float x, float y, int facing, float left, float right)
        {
            if (command <= latest || pet <= 0 || (facing != 1 && facing != -1) || !(left <= x && x <= right) ||
                float.IsInfinity(x) || float.IsInfinity(y) || float.IsNaN(y)) return false;
            if (skillId == Arc && arc.SkillId == null)
            {
                arc = new OrderLeg(Arc, "out", command, pet, ArcPower, x, y, Math.Clamp(x + 200 * facing, left, right), y, facing);
                ArcWindup = ArcDelay;
            }
            else if (skillId == Wall && wall.SkillId == null)
            {
                wall = new OrderLeg(Wall, "step", command, pet, WallPower, x, y, Math.Clamp(x + 80 * facing, left, right), y, facing);
                WallWindup = WallDelay;
            }
            else return false;
            latest = command;
            return true;
        }

        public void Tick(long fox, long stone)
        {
            if (arc.SkillId != null && fox != arc.PetInstanceId) CancelArc();
            if (wall.SkillId != null && stone != wall.PetInstanceId) EndWall("cancel");
            if (ReturnTicks > 0 && --ReturnTicks == 0) EndArc("expire");
            if (WallTicks > 0 && --WallTicks == 0) EndWall("expire");
            if (ArcWindup > 0 && --ArcWindup == 0)
            {
                ReturnTicks = ReturnWindow;
                Resolve?.Invoke(arc);
            }
            if (WallWindup > 0 && --WallWindup == 0)
            {
                WallTicks = WallDuration;
                Resolve?.Invoke(wall);
            }
        }

        public bool Return(float x, float y)
        {
            if (ReturnTicks <= 0 || float.IsNaN(x) || float.IsInfinity(x) || float.IsNaN(y) || float.IsInfinity(y))
                return false;
            var back = new OrderLeg(Arc, "back", arc.CommandSequence, arc.PetInstanceId, ArcPower, ArcX, ArcY, x, y, ArcFacing);
            ReturnTicks = 0;
            arc = default;
            Resolve?.Invoke(back);
            return true;
        }

        public bool Block(float x, float y, float sourceX, bool plainProjectile)
        {
            float depth = (WallX - x) * WallFacing;
            if (WallTicks <= 0 || !plainProjectile || !(depth >= 0 && depth <= 96 && Math.Abs(y - WallY) <= 32 &&
                (sourceX - WallX) * WallFacing > 0)) return false;
            EndWall("block");
            return true;
        }

        static OrderLeg End(OrderLeg leg, string phase) => new OrderLeg(leg.SkillId, phase, leg.CommandSequence,
            leg.PetInstanceId, 0, leg.FromX, leg.FromY, leg.ToX, leg.ToY, leg.Facing);

        void EndArc(string phase)
        {
            var leg = arc;
            arc = default;
            ArcWindup = ReturnTicks = 0;
            if (leg.SkillId != null) Closed?.Invoke(End(leg, phase));
        }

        void EndWall(string phase)
        {
            var leg = wall;
            wall = default;
            WallWindup = WallTicks = 0;
            if (leg.SkillId != null) Closed?.Invoke(End(leg, phase));
        }

        public void CancelArc() => EndArc("cancel");
        public void Clear() { CancelArc(); EndWall("cancel"); }
    }
}
