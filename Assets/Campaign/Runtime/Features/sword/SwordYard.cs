using System;

namespace DnfPixel.Adventure
{
    // Practice owns its own clock, tuning and loadout. No access to the campaign or its profile.
    internal sealed class SwordYard
    {
        internal sealed class Move
        {
            internal readonly string Name, Hint;
            internal readonly int Pose, Wind, End, Reach, Damage, Hits, Gap, Cooldown, Cost;
            internal Move(string name, string hint, int pose, int wind, int end, int reach, int damage,
                int hits, int gap, int cooldown, int cost = 0)
            {
                Name = name; Hint = hint; Pose = pose; Wind = wind; End = end; Reach = reach;
                Damage = damage; Hits = hits; Gap = gap; Cooldown = cooldown; Cost = cost;
            }
        }

        // Four moves retain the candidate windup/total times (lift, thrust, wave, crossing).
        // Attacks are numbered in slash/skills.png row order, top first.
        internal static readonly Move[] Book = {
            new Move("拂灯", "近斩，每次命中回 12 剑意", 0, 96, 335, 119, 38, 1, 0, 180),
            new Move("穿林", "踏前双刺，快速接近木偶", 1, 90, 430, 139, 43, 2, 87, 950),
            new Move("挑星", "挑起木偶，追击伤害加成", 1, 100, 400, 113, 58, 1, 0, 1100),
            new Move("燕落", "跃起重劈，击落浮空目标", 2, 215, 510, 128, 120, 1, 0, 1420),
            new Move("归铃", "身周三连，收回木偶", 0, 110, 510, 145, 34, 3, 85, 1700),
            new Move("远岫", "长弧横扫，击退木偶", 0, 185, 485, 185, 99, 1, 0, 1100),
            new Move("叩山", "双震，第二击弹起木偶", 2, 170, 600, 153, 67, 2, 140, 1720),
            new Move("绣结", "十字追切，第二击续浮空", 1, 100, 510, 132, 48, 2, 110, 1310),
            new Move("松风", "放出风刃，可脱手追击", 0, 150, 410, 440, 85, 1, 0, 1480),
            new Move("满庭月", "耗 50 剑意，月轮五连", 2, 135, 760, 172, 75, 5, 95, 3100, 50)
        };

        internal readonly int[] Slots = { 0, 1, 2, 3, 7, 8, 9 };
        internal readonly int[] Cool = new int[Book.Length];
        internal int Active = -1, Age, Combo, Best, Damage, Last, Focus = 25, Facing = 1, Clock;
        internal int Launch, HitFlash, Chain, Fx = -1, FxLife, FxFace, Wave, WaveFace;
        internal float Player = 279, Dummy = 373, FxX, WaveX;
        internal string Notice = "先挑星，再绣结、燕落，试着接到十二击。";
        internal bool Walking;
        internal bool Medal;
        int emitted, stop, direction, requested = -1, queueMs;
        double remainder;
        const int Interval = 5;
        internal const int ChainMax = 1050;
        internal bool CanLink => Active >= 0 && emitted == Book[Active].Hits &&
            Age >= Book[Active].Wind + (emitted - 1) * Book[Active].Gap + 67;

        internal void Equip(int slot, int move)
        {
            if (slot <= 0 || slot >= Slots.Length || move <= 0 || move >= Book.Length) return;
            int previous = Array.IndexOf(Slots, move);
            if (previous > 0) Slots[previous] = Slots[slot];
            Slots[slot] = move;
            requested = -1;
            Notice = "已装配「" + Book[move].Name + "」 · " + Book[move].Hint;
        }

        internal void Request(int slot)
        {
            if (slot < 0 || slot >= Slots.Length) return;
            requested = Slots[slot];
            queueMs = 215;
        }

        internal void Advance(float seconds, int axis)
        {
            remainder += Math.Min(0.125, Math.Max(0, seconds)) * 1000.0;
            direction = Math.Sign(axis);
            while (remainder >= Interval)
            {
                Step();
                remainder -= Interval;
            }
        }

        static float Clamp(float x) => Math.Max(65f, Math.Min(532f, x));
        static int Dec(int ms) => Math.Max(0, ms - Interval);

        void Step()
        {
            if (stop > 0) { stop = Dec(stop); return; }
            Clock = (Clock + Interval) % 600000;
            for (int i = 0; i < Cool.Length; ++i) Cool[i] = Dec(Cool[i]);
            FxLife = Dec(FxLife); Launch = Dec(Launch); HitFlash = Dec(HitFlash);
            Chain = Dec(Chain);
            if (Chain == 0) Combo = 0;
            if (Wave > 0)
            {
                Wave = Dec(Wave);
                WaveX += WaveFace * Interval * .78f;
                if (Math.Abs(WaveX - Dummy) <= 23)
                {
                    Wave = 0;
                    Hit(8);
                }
                else if (WaveX < -30 || WaveX > 627) Wave = 0;
            }
            if (requested >= 0)
            {
                if (Active < 0 || CanLink)
                {
                    if (Cool[requested] > 0) Notice = Book[requested].Name + " 冷却中";
                    else if (Focus < Book[requested].Cost) Notice = "剑意不足 · 用拂灯积攒";
                    else
                    {
                        Active = requested;
                        emitted = Age = 0;
                        Facing = Dummy < Player ? -1 : 1;
                        Focus -= Book[Active].Cost;
                        Cool[Active] = Book[Active].Cooldown;
                        Notice = Book[Active].Name + " · " + Book[Active].Hint;
                    }
                    requested = -1;
                }
                else if ((queueMs = Dec(queueMs)) == 0) requested = -1;
            }
            Walking = Active < 0 && direction != 0;
            if (Walking)
            {
                Player = Clamp(Player + direction * 1.15f);
                Facing = direction;
            }
            if (Active < 0) return;

            var move = Book[Active];
            Age += Interval;
            if (Active == 1 && Age <= move.Wind && Math.Abs(Dummy - Player) > 75)
                Player = Clamp(Player + 4f * Facing);
            if (emitted < move.Hits && Age >= move.Wind + emitted * move.Gap)
            {
                emitted++;
                float distance = Math.Abs(Dummy - Player);
                if (Active == 8)
                {
                    WaveFace = Facing; WaveX = Player; Wave = 565;
                }
                else
                {
                    Fx = Active; FxLife = 240; FxFace = Facing;
                    FxX = Active == 4 || Active == 6 || Active == 9 ? Player :
                        Player + Facing * Math.Min(move.Reach * .78f, distance);
                    if (distance <= move.Reach)
                    {
                        Hit(Active);
                        if (Active == 2 || Active == 6 && emitted == 2) Launch = 700;
                        if (Active == 3) Launch = 0;
                        if (Active == 7 && emitted == 2 && Launch > 0) Launch = 520;
                        if (Active == 4 && distance > 80) Dummy = Clamp(Dummy - Facing * 19);
                        if (Active == 5) Dummy = Clamp(Dummy + Facing * 48);
                    }
                    else Notice = "挥空了 · 靠近木偶或用松风";
                }
            }
            if (Age >= move.End) Active = -1;
        }

        void Hit(int id)
        {
            Combo++;
            Best = Math.Max(Best, Combo);
            Last = Book[id].Damage * (Launch > 0 ? 125 : 100) / 100;
            Damage += Last;
            Focus = Math.Min(100, Focus + (id == 0 ? 12 : id == 9 ? 0 : 6));
            Chain = ChainMax; HitFlash = 170;
            stop = id == 3 || id == 6 ? 55 : 25;
            if (Combo >= 12) Medal = true;
        }
    }
}
