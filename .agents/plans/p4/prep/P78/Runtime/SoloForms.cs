#if UNITY_5_3_OR_NEWER
using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly WornBook soloForms = new WornBook();

        // J30 paints its own stage over the trial camera. Replace only that
        // actor sprite, keeping the marker, warning and shadow at its feet.
        bool PaintSoloForm(Rect bodyRect)
        {
            var trial = game.Trial;
            if (!SwordFormPose.TryFrame(trial.FormId,trial.VisualSegment,trial.VisualProgress,out int slot))
                return false;
            float scale = bodyRect.width / 160f;
            var anchor = new Rect(bodyRect.center.x - 128*scale, bodyRect.y + (113-180)*scale, 256*scale, 192*scale);
            return soloForms.Paint(anchor,Appearance,trial.FormId,slot,trial.Facing);
        }

        // Replace the solo summary only during an open core. There are two
        // eligible commands; report the actual binding, cost or recovery.
        void SoloFormStatus()
        {
            var trial = game.Trial;
            int row = 0;
            for (int i = 0; i < Campaign.Slots.Length; ++i)
            {
                string id = trial.FormSlot(i);
                if (!SwordForms.Includes(id)) continue;
                if (row == 0) Panel(950,8,320,100);
                var skill = config.Skill(id);
                float cd = trial.FormCooldown(id);
                string cost = cd > 0 ? $"{cd/1000:0.0} 秒" : trial.Mp < skill.mp ? "蓝量不足" : $"{skill.mp:0} 蓝";
                Label(964,14+44*row++,294,Key(Campaign.Slots[i])+"  "+skill.name+"  "+cost,small,42);
            }
        }
    }
}
#endif
