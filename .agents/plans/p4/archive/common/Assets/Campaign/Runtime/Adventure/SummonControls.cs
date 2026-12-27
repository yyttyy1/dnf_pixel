using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal static class SummonControls
    {
        // Use rebound actions. A successful context interaction owns its entire key-down edge.
        internal static CombatCommand Read(int x, int y, Func<InputActionId, bool> down,
            Func<InputActionId, bool> held, bool consumed, int? dx = null, int? dy = null,
            CombatCommand slots = default)
        {
            var mask = SummonHold.None;
            if (held(BasicAttack)) mask |= SummonHold.Attack;
            if (held(Chase)) mask |= SummonHold.Fox;
            if (held(Break)) mask |= SummonHold.Owl;
            if (held(Guard)) mask |= SummonHold.Stone;
            return new CombatCommand(x, y, down(BasicAttack), down(Chase), down(Break), down(Guard),
                down(Jump), slots.EquippedSkillId, slots.SecondSkillId, slots.ThirdSkillId,
                updraft: down(Updraft), traverse: down(Traverse), traverseX: dx, traverseY: dy,
                ward: !consumed && down(Interact), held: mask);
        }
    }
}
