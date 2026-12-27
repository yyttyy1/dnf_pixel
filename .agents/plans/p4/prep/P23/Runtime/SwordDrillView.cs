using System;
using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    // Project a real 120 Hz room onto the existing sword-yard sprites, without
    // advancing the separate ten-move cabinet or reading the current save.
    internal sealed class SwordDrillView
    {
        internal readonly SwordYard View = new SwordYard();
        internal readonly BattleSimulation Room;
        readonly CombatFrameClock clock = new CombatFrameClock();
        bool basic, lift, arc;
        int flashTick;

        internal SwordDrillView(CombatConfig config)
        {
            Room = BattleSimulation.SwordDrill(config);
            Sample();
        }

        internal void Clear()
        {
            basic = lift = arc = false;
            Room.ClearPendingInput();
            clock.Clear();
        }

        internal void Press(InputActionId id)
        {
            basic |= id == InputActionId.BasicAttack;
            lift |= id == InputActionId.SkillSlotF;
            arc |= id == InputActionId.SkillSlotG;
        }

        internal bool Advance(float seconds, int axis, Func<InputActionId, bool> down)
        {
            basic |= down(InputActionId.BasicAttack);
            lift |= down(InputActionId.SkillSlotF);
            arc |= down(InputActionId.SkillSlotG);
            int ticks = clock.AccumulateMs(seconds * 1000);
            bool landed = false;
            while (ticks-- > 0)
            {
                Room.Tick(new CombatCommand(axis, basicAttack: basic, equippedSkillId: lift ? SwordForms.Lift : null,
                    secondSkillId: arc ? SwordForms.Arc : null));
                basic = lift = arc = false;
                while (Room.TryDrainEvent(out var e))
                {
                    if (e.Type != CombatEventType.Hit) continue;
                    landed = true;
                    View.Last = (int)e.Damage;
                    View.Damage += View.Last;
                    flashTick = (int)Room.ElapsedMs;
                }
            }
            Sample();
            return landed;
        }

        void Sample()
        {
            var dummy = Room.Enemies[0];
            float camera = (Room.X + dummy.X) * .5f - 298;
            View.Player = Room.X - camera;
            View.Dummy = dummy.X - camera;
            View.Facing = Room.Facing;
            View.Clock = (int)Room.ElapsedMs;
            View.Walking = Room.Walking;
            View.Launch = (int)Math.Round(dummy.LiftMs);
            View.HitFlash = flashTick > 0 ? Math.Max(0, 170 - (View.Clock - flashTick)) : 0;
            View.Active = SwordForms.Row(Room.EquippedSkillId);
            View.Age = (int)Room.FormAge;
            if (Room.Action == CombatAction.BasicAttack)
            {
                View.Active = 0;
                float u = Room.ActionProgress;
                View.Age = (int)(Room.SegmentId == "windup" ? 70*u : Room.SegmentId == "strike" ? 70+75*u : 145+189*u);
            }
            if (View.Active < 0) { View.FxLife = 0; return; }
            var move = SwordYard.Book[View.Active];
            View.Fx = View.Active;
            View.FxFace = Room.Facing;
            View.FxX = View.Player + Room.Facing * move.Reach * .55f;
            View.FxLife = View.Age < move.Wind ? 0 : Math.Max(0, 240 - (View.Age - move.Wind));
        }
    }
}
