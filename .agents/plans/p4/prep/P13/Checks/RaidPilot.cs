using System;
using DnfPixel.Combat;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // Test-only tape source. Sample on each host tick, then transport these button edges normally.
    public static class RaidPilot
    {
        public static RaidPress Next(RaidFrame f, int seat)
        {
            var p = f.Seats[seat];
            if (p.Hp <= 0 || f.State != TrialState.Fighting) return default;
            bool pair = f.Seats.Length == 2, fold = f.Step == 3 || f.Step == 4;
            bool help = pair && f.Seats[1-seat].Hp == 0;
            float x = help ? f.Seats[1-seat].X : fold ? p.PadX : f.TargetX;
            float y = help ? f.Seats[1-seat].Y : fold ? p.PadY : f.TargetY;
            float goal = !help && f.Step == 5 ? x + (seat == 0 ? 56 : -56) : x;
            int dx = (fold || f.Step == 5 || help) && Math.Abs(goal-p.X) > 35 ? Math.Sign(goal-p.X) : 0;
            int dy = Math.Abs(y-p.Y) > 22 ? Math.Sign(y-p.Y) : 0;
            if (dx != 0 || dy != 0) return new RaidPress(new CombatCommand(dx,dy));
            if (help) return new RaidPress(default, true);
            if (fold && pair && p.Marked) return default;
            int t = f.LocalTick;
            if (t < f.OpenTick - 1 || t % 12 >= 6) return default;
            int face = Math.Abs(x-p.X) > 20 && p.Facing != Math.Sign(x-p.X) ? -p.Facing : 0;
            bool mage = p.Job == "summoner";
            if (f.Step == 2 && t >= 132 && t <= 168)
                return new RaidPress(new CombatCommand(guard: !mage, ward: mage));
            bool counter = f.Step == 2 || f.Step == 5 && f.LockedSeat >= 0;
            if (counter && p.Mp >= p.InterruptCost && p.InterruptCooldown == 0)
                return new RaidPress(new CombatCommand(face,@break:true, held:SummonHold.Owl));
            return new RaidPress(new CombatCommand(face,basicAttack:true, held:SummonHold.Attack));
        }
    }
}
