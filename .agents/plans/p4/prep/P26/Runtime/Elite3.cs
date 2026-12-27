using System;
using DnfPixel.Combat;

namespace DnfPixel.SideHunts
{
    // Anchored in the ferry shallows. All timings are in 120 Hz room ticks.
    public sealed class Elite3 : IElite
    {
        public int Chapter => 3;
        public string Name => "引潮贝";
        public float MaxHp => 520;
        public string Guide => "迟归渡口的铜扣贝，张壳连吸三次。上下离开水带可避开吸蓝。珠亮时用破势或铃鸮截令命中，取回本轮被吸的蓝并追击。合壳就走出锁定浪区。";

        const int DrawAt = 90, Pulse = 48, LockAt = 252, ReleaseAt = 336, RecoverAt = 360;
        const int Cycle = 432, Opening = 180;
        int age, broken;
        float pool;
        HuntMark wave;

        public void Reset(HuntFrame f)
        {
            age = broken = 0;
            pool = 0;
            wave = default;
            f.EnemyX = 472;
            f.EnemyY = 500;
            f.Facing = -1;
            f.DamageScale = 1;
            f.Pose = 0;
            f.Cue = "引潮贝 · 张壳吸蓝，珠亮可断";
        }

        static bool Inside(HuntFrame f, HuntMark rect) =>
            Math.Abs(f.X - rect.X) <= rect.HalfWidth && Math.Abs(f.Y - rect.Y) <= rect.HalfDepth;

        // Clip the displayed lock and the actual damaging region together at every bank.
        static HuntMark Lock(HuntFrame f)
        {
            float x0 = Math.Max(BattleSimulation.Left, f.X - 126), x1 = Math.Min(BattleSimulation.Right, f.X + 126);
            float y0 = Math.Max(BattleSimulation.Back, f.Y - 32), y1 = Math.Min(BattleSimulation.Front, f.Y + 32);
            return new HuntMark("danger", (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2);
        }

        public void Step(HuntFrame f)
        {
            // The actor's hit was resolved first. A break on a pulse cancels even that
            // pulse. A break on the first sealed tick is late, regardless of key-down time.
            if (age >= DrawAt && age < LockAt && f.Interrupted &&
                (f.HitSource & (f.Summoner ? HuntHit.Owl : HuntHit.Break)) != 0)
            {
                float credit = pool;
                pool = 0;
                float returned = credit > 0 ? f.Refund(credit) : 0;
                f.Cue = $"截断 · 返还 {returned:0.##} 蓝 · 趁机追击";
                age = 0;
                broken = Opening;
            }
            if (broken > 0)
            {
                f.Pose = 40 + (Opening - broken) * 8 / Opening;
                // DamageScale is sampled before the NEXT call to Step.
                f.DamageScale = 1.5f;
                broken--;
                return;
            }
            f.DamageScale = 1;

            if (age < LockAt)
            {
                var water = new HuntMark("target", f.EnemyX, f.EnemyY, 228, 42);
                f.Marks.Add(water);
                if (age < DrawAt)
                {
                    f.Pose = age < 36 ? age * 8 / 36 : 8 + (age - 36) * 8 / (DrawAt - 36);
                    f.Cue = "即将吸蓝 · 上下离开水带，或等珠亮截断";
                }
                else
                {
                    int t = age - DrawAt;
                    if (t < 3 * Pulse && t % Pulse == 0 && Inside(f, water) && !f.Phased)
                        pool += f.Drain(12);
                    f.Pose = 16 + Math.Min(t, 3 * Pulse - 1) % Pulse * 8 / Pulse;
                    if (t == 0 || t == Pulse || t == 2 * Pulse)
                    {
                        string beats = t == 0 ? "◆◇◇" : t == Pulse ? "◆◆◇" : "◆◆◆";
                        f.Cue = $"{beats} 池 {pool:0.##} · {(f.Summoner ? "截令" : "破势")}可断";
                    }
                }
            }
            else if (age < ReleaseAt)
            {
                if (age == LockAt)
                {
                    wave = Lock(f);
                    f.Cue = "合壳 · 已锁定，走出浪区";
                }
                f.Pose = 24 + (age - LockAt) * 8 / (ReleaseAt - LockAt);
                f.Marks.Add(wave);
            }
            else if (age < RecoverAt)
            {
                if (age == ReleaseAt)
                {
                    bool hit = Inside(f, wave) && f.Strike(30 + pool / 3);
                    pool = 0;
                    f.Cue = hit ? "浪击 · 潮池已空" : "避过浪击 · 反击";
                }
                f.Pose = 32 + (age - ReleaseAt) * 8 / (RecoverAt - ReleaseAt);
            }
            else
            {
                f.Pose = (age - RecoverAt) * 8 / (Cycle - RecoverAt);
                f.Cue = f.Summoner ? "退潮 · 贴近手击回蓝" : "退潮 · 贴近普攻回蓝";
            }
            age = (age + 1) % Cycle;
        }
    }
}
