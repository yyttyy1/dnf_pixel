using System;
using DnfPixel.Combat;

namespace DnfPixel.SideHunts
{
    // The two hands on the dial are separate registers: sampling this round must
    // never drag the previous round's attack towards the player's new position.
    public sealed class Elite4 : IElite
    {
        public int Chapter => 4;
        public string Name => "校时官";
        public string Guide => "深庭·星井｜双针记下脚印，首轮击本印，往后只复写上轮旧印。落针前一拍亮出缺口。走出红带可避伤，站进缺口等落针可令它停摆，趁机追击。";
        public float MaxHp => 450;

        public const int Beat = 72, Period = Beat * 6, Impact = Beat * 3 + 1;
        const int LastBonus = Impact + 180;
        const float Reach = 232, Depth = 60, Offset = 92, HalfGap = 46;

        struct Footprint
        {
            public float X, Y;
            public Footprint(HuntFrame f) { X = f.X; Y = f.Y; }
        }

        Footprint previous, next;
        bool hasPrevious, stopped;
        string result;

        public void Reset(HuntFrame f)
        {
            previous = next = default;
            hasPrevious = stopped = false;
            result = null;
            f.EnemyX = 520;
            f.EnemyY = 500;
            f.Facing = -1;
            f.DamageScale = 1;
            f.Pose = 0;
            f.Cue = "双针记足迹 · 看准旧印";
        }

        public void Step(HuntFrame f)
        {
            int t = (f.Tick - 1) % Period + 1;
            if (t <= Beat)
            {
                f.Facing = f.X < f.EnemyX ? -1 : 1;
                next = new Footprint(f);
                f.Pose = (t - 1) / 9;
                f.Marks.Add(new HuntMark("target", next.X, next.Y, 28, 14));
                f.Cue = hasPrevious ? "记录新印 · 这一轮击上次旧印" : "首次记印 · 留意脚下";
                if (t == Beat && !hasPrevious) previous = next;
                return;
            }

            // Point into the arena, including when the recorded foot is on the wall.
            bool right = previous.X < BattleSimulation.Width / 2;
            if (t <= Beat * 2)
            {
                f.Pose = 8 + (t - Beat - 1) / 9;
                f.Marks.Add(new HuntMark("target", previous.X, previous.Y, 28, 14));
                f.Cue = right ? "旧印锁定 · 缺口将开在右侧" : "旧印锁定 · 缺口将开在左侧";
                return;
            }

            if (t <= Impact)
            {
                float gap = previous.X + (right ? Offset : -Offset);
                float left = Math.Max(BattleSimulation.Left, previous.X - Reach);
                float end = Math.Min(BattleSimulation.Right, previous.X + Reach);
                float top = Math.Max(BattleSimulation.Back, previous.Y - Depth);
                float bottom = Math.Min(BattleSimulation.Front, previous.Y + Depth);
                // Same closed edges for cue and contact. A shared edge belongs to the gap.
                Band(f, "danger", left, gap - HalfGap, top, bottom);
                Band(f, "danger", gap + HalfGap, end, top, bottom);
                Band(f, "safe", gap - HalfGap, gap + HalfGap, top, bottom);
                if (t < Impact)
                {
                    f.Pose = 16 + (t - 2 * Beat - 1) / 9;
                    f.Cue = right ? "还剩一拍 · 进旧印右侧缺口或离开红带" : "还剩一拍 · 进旧印左侧缺口或离开红带";
                    return;
                }

                bool inBand = f.Y >= top && f.Y <= bottom && f.X >= left && f.X <= end;
                stopped = inBand && f.X >= gap - HalfGap && f.X <= gap + HalfGap;
                if (stopped) result = "踏准缺口 · 停摆！追击增伤";
                else if (!inBand) result = "离开红带 · 复写落空";
                else result = f.Strike(36) ? "旧印复写 · 下次往缺口走" : "挡下复写 · 缺口可令双针停摆";
                previous = next;
                hasPrevious = true;
            }

            // HuntBattle applies this multiplier to the NEXT tick, not the strike tick.
            f.DamageScale = stopped && t < LastBonus ? 2 : 1;
            if (t < Impact + 36) f.Pose = 24 + (t - Impact) * 8 / 36;
            else if (!stopped) f.Pose = 32 + (t - Impact - 36) * 8 / 180;
            else if (t < LastBonus) f.Pose = 40 + (t - Impact - 36) / 18;
            else f.Pose = 32 + (t - LastBonus) * 8 / 36;
            f.Cue = t < LastBonus ? result : "双针归位 · 即将记印";
        }

        static void Band(HuntFrame f, string kind, float left, float right, float top, float bottom)
        {
            f.Marks.Add(new HuntMark(kind, (left + right) / 2, (top + bottom) / 2,
                (right - left) / 2, (bottom - top) / 2));
        }
    }
}
