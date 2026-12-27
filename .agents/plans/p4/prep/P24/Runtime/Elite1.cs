using System;

namespace DnfPixel.SideHunts
{
    // The lantern takes exactly two snapshots. Neither target follows the player.
    public sealed class Elite1 : IElite
    {
        public int Chapter => 1;
        public string Name => "引灯匠";
        public string Guide => "虚框还会换一次。提灯举过斗笠、实框落锁后上下闪身；灯砸空时回身追击。";
        public float MaxHp => 380;

        // Zero-based age in an individual cast, at 120 Hz. Atlas rows progress
        // from rest through lift, lock, impact, exposed and relight.
        public const int Lift = 48, Lock = 120, Drop = 192, ImpactEnd = 216;
        public const int Relight = 360, Cycle = 408;
        public const float HalfWidth = 62, HalfDepth = 25;
        public const float CounterScale = 1.5f;
        int age;
        float targetX, targetY;
        bool opened;

        public void Reset(HuntFrame f)
        {
            age = 0;
            targetX = targetY = 0;
            opened = false;
            f.EnemyX = 480;
            f.EnemyY = 500;
            f.Facing = -1;
            f.DamageScale = 1;
            f.Cue = Guide;
            f.Pose = 0;
        }

        // Shared with the illustrated bestiary. The miss gives a long blackout;
        // a landed hit goes straight from impact to relighting the lamp.
        public static int PoseAt(int t)
        {
            if (t < Lift) return t * 8 / Lift;
            if (t < Lock) return 8 + (t - Lift) * 8 / (Lock - Lift);
            if (t < Drop) return 16 + (t - Lock) * 8 / (Drop - Lock);
            if (t < ImpactEnd) return 24 + (t - Drop) * 8 / (ImpactEnd - Drop);
            if (t < Relight) return 32 + (t - ImpactEnd) * 8 / (Relight - ImpactEnd);
            return 40 + (t - Relight) * 8 / (Cycle - Relight);
        }

        public void Step(HuntFrame f)
        {
            f.Pose = PoseAt(age);
            if (age <= Lock && f.X != f.EnemyX) f.Facing = f.X < f.EnemyX ? -1 : 1;
            if (age == Lift || age == Lock)
            {
                targetX = f.X;
                targetY = f.Y;
            }
            if (age >= Lift && age <= Drop)
                f.Marks.Add(new HuntMark(age < Lock ? "target" : "danger", targetX, targetY, HalfWidth, HalfDepth));

            if (age == Drop)
            {
                bool inside = Math.Abs(f.X - targetX) <= HalfWidth && Math.Abs(f.Y - targetY) <= HalfDepth;
                opened = !inside || !f.Strike(32);
            }
            // HuntBattle already applied this tick's player attack. These values
            // therefore boost hits at Drop + 1 through Relight, exactly 168 ticks.
            f.DamageScale = opened && age >= Drop && age < Relight ? CounterScale : 1;
            if (age < Lift) f.Cue = "灯芯亮起 · 看斗笠上方";
            else if (age < Lock) f.Cue = "虚框 · 还会换一次落点";
            else if (age < Drop) f.Cue = "实框已锁 · 上下闪开";
            else if (age < Relight) f.Cue = opened ? "灯灭 · 反击伤害增加一半" : "等实框锁住再上下走";
            else f.Cue = "重新点灯";

            ++age;
            if (age == ImpactEnd && !opened) age = Relight;
            if (age == Cycle) { age = 0; opened = false; }
        }
    }
}
