using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal static partial class SwordFormPose
    {
        internal static bool TryBattle(BattleSimulation room, out int slot)
        {
            slot = -1;
            return room.Hp > 0 && room.Action == CombatAction.EquippedSkill &&
                TryFrame(room.EquippedSkillId, room.SegmentId, room.ActionProgress, out slot);
        }
    }

    // Only the 120 Hz drill. The separate ten-move cabinet has its own costume and timing.
    internal sealed class SwordDrillArt
    {
        readonly WornBook book = new WornBook();
        readonly BattleHeroPose basePose = new BattleHeroPose();

        internal void Draw(Rect rect, BattleSimulation room, WornAppearance worn)
        {
            string clip = room.EquippedSkillId;
            if (!SwordFormPose.TryBattle(room, out int slot))
            {
                basePose.Sample(room);
                clip = basePose.Clip == "idle" ? "combatIdle" : basePose.Clip;
                var atlas = book.Motion("swordsman", clip);
                slot = 0;
                if (atlas != null)
                    foreach (var c in atlas.clips)
                        if (c.id == clip)
                        {
                            slot = c.frames.Length - 1;
                            while (slot > 0 && c.frames[slot].ms > basePose.Ms + .0001f) --slot;
                            break;
                        }
            }
            if (worn.Hand.Class == "swordsman")
                book.Paint(rect, worn, clip, slot, room.Facing);
            else
            {
                // Guest practice has no swordsman seat. Never borrow a summoner's hand or skin.
                var atlas = book.Motion("swordsman", clip);
                var frame = WornBook.FrameAt(atlas, clip, slot);
                if (frame != null && book.Compose(atlas, frame, 0, 0, "worn_sword", false))
                    book.PaintPose(rect, room.Facing < 0);
            }
        }
    }

}
