using System;
using DnfPixel.Combat;

namespace DnfPixel.SideHunts
{
    // The far bumper alternates with the cart's direction. A sidestep after lock can
    // avoid the ram, but only aligning the chassis with the bumper opens the casing.
    public sealed class Elite2 : IElite
    {
        public int Chapter => 2;
        public string Name => "脱钩车";
        public string Guide => "车头指左引上轨，指右引下轨。虚线时与轨盾并排，实线后上下躲开。铁壳减伤一半；撞盾露芯 2 秒，按原伤害的两倍反击。";
        public float MaxHp => 420;

        public const int Windup = 24, Reading = 120, Locked = 64, Opening = 240;
        public const float HalfLength = 46, HalfDepth = 28, ShieldDepth = 20, ShieldWidth = 12;
        public const float Clearance = 36, Speed = 10, RamDamage = 36;
        const int Brake = 48;
        const float Armour = .5f;
        public enum Motion { Raise, Read, Lock, Run, Open, BrakeOnly }
        public Motion Phase { get; private set; }
        public int Age { get; private set; }
        public float ShieldX => left ? 108 : BattleSimulation.Width - 108;
        public float ShieldY => left ? 450 : 556;
        public bool Aligned { get; private set; }

        bool left, contact, impact;
        int Direction => left ? -1 : 1;
        float EndX => Aligned ? ShieldX - Direction * (ShieldWidth + HalfLength) :
            left ? BattleSimulation.Left + HalfLength : BattleSimulation.Right - HalfLength;

        public void Reset(HuntFrame f)
        {
            f.EnemyX = 860;
            f.EnemyY = 500;
            left = true;
            Begin(f);
        }

        void Begin(HuntFrame f)
        {
            contact = impact = Aligned = false;
            f.Facing = Direction;
            f.DamageScale = Armour;
            f.Cue = left ? "车头向左 · 引到上轨盾" : "车头向右 · 引到下轨盾";
            f.Pose = 0;
            Enter(Motion.Raise);
        }

        void Enter(Motion phase) { Phase = phase; Age = 0; }

        public void Step(HuntFrame f)
        {
            // The pose shown on the last tick of a phase belongs to that phase.
            if (Phase == Motion.Raise && Age == Windup) Enter(Motion.Read);
            if (Phase == Motion.Read && Age == Reading) Enter(Motion.Lock);
            if (Phase == Motion.Lock && Age == Locked) Enter(Motion.Run);
            if ((Phase == Motion.Open && Age == Opening) || (Phase == Motion.BrakeOnly && Age == Brake))
            {
                left = !left;
                Begin(f);
            }
            if (Phase == Motion.Read)
            {
                // Follow the feet only during the dashed tell. Do not snap a late
                // teleport across the screen or retarget during the solid tell.
                float aim = Math.Max(450, Math.Min(556, f.Y));
                f.EnemyY += Math.Max(-3, Math.Min(3, aim - f.EnemyY));
                Aligned = Math.Abs(f.EnemyY - ShieldY) <= ShieldDepth;
            }
            if (Phase == Motion.Run && impact) Enter(Aligned ? Motion.Open : Motion.BrakeOnly);
            f.Facing = Direction;
            f.Marks.Add(new HuntMark(Aligned ? "target" : "prop", ShieldX, ShieldY, ShieldWidth, ShieldDepth));
            switch (Phase)
            {
                case Motion.Raise:
                    f.Pose = Age / 6;
                    break;
                case Motion.Read:
                    f.Pose = 4 + Age / 10 % 4;
                    f.Cue = Aligned ? "已对盾 · 等实线再躲" : left ? "虚线向左 · 走上轨" : "虚线向右 · 走下轨";
                    Lane(f, "track");
                    break;
                case Motion.Lock:
                    f.Pose = 8 + Age / 16;
                    f.Cue = f.EnemyY <= 503 ? "实线锁轨 · 向下躲" : "实线锁轨 · 向上躲";
                    Lane(f, "danger");
                    break;
                case Motion.Run:
                    if (Age > 0) f.EnemyX += Direction * Math.Min(Speed, Math.Abs(EndX - f.EnemyX));
                    impact = f.EnemyX == EndX;
                    f.Pose = 12 + Age / 4 % 4;
                    f.Cue = left ? "向左冲撞 · 让开车身" : "向右冲撞 · 让开车身";
                    if (!contact)
                    {
                        Lane(f, "danger");
                        f.Marks.Add(new HuntMark("ram", f.EnemyX, f.EnemyY, HalfLength, HalfDepth));
                        Touch(f);
                    }
                    break;
                case Motion.Open:
                    f.Pose = Age < 24 ? 16 + Age / 6 : 20 + (Age - 24) / 12 % 4;
                    f.Cue = Age < 180 ? "撞盾露芯 · 现在反击" : "闸门将合 · 准备换轨";
                    f.Marks.Add(new HuntMark("safe", f.EnemyX, f.EnemyY, HalfLength, HalfDepth));
                    break;
                case Motion.BrakeOnly:
                    f.Pose = 3 - Age / 12;
                    f.Cue = "错过轨盾 · 下次先对盾";
                    break;
            }
            Age++;
            // HuntBattle resolves the player's hit before Step. Set the NEXT tick's scale.
            f.DamageScale = Phase == Motion.Open ? 2 : Armour;
        }

        void Lane(HuntFrame f, string kind)
        {
            f.Marks.Add(new HuntMark(kind, (f.EnemyX + EndX) / 2, f.EnemyY,
                Math.Abs(f.EnemyX - EndX) / 2 + HalfLength, HalfDepth));
        }

        void Touch(HuntFrame f)
        {
            // At most one contact per pass, including a guard, jump or phase through the nose.
            if (Math.Abs(f.X - f.EnemyX) <= HalfLength && Math.Abs(f.Y - f.EnemyY) <= HalfDepth)
            {
                contact = true;
                if (f.JumpHeight < Clearance) f.Strike(RamDamage);
            }
        }
    }
}
