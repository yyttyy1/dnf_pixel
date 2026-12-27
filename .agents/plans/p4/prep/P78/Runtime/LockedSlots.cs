using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    public sealed partial class EraserRaid
    {
        // Filled once from the host's validated roster. A retry rebuilds both
        // actors from this snapshot, never from the current town equipment.
        readonly string[][] lockedSlots;

        static string[][] FreezeSlots(string[] jobs, CombatBuild[] builds, string[][] slots)
        {
            if (slots != null && slots.Length != jobs.Length)
                throw new ArgumentException("装配与远征人数不符");
            var copy = new string[jobs.Length][];
            for (int seat = 0; seat < copy.Length; seat++)
            {
                if (slots == null) { copy[seat] = new string[3]; continue; }
                var row = slots[seat];
                if (row == null || row.Length != 3) throw new ArgumentException("需要三个技能槽");
                copy[seat] = (string[])row.Clone();
                var learned = new HashSet<string>(StringComparer.Ordinal);
                foreach (string id in copy[seat])
                    if (id != null && (!SkillLoadout.IsChoice(id) || !id.StartsWith(jobs[seat] + "_", StringComparison.Ordinal) ||
                        !builds[seat].HasUnlockedSkill(id) || !learned.Add(id)))
                        throw new ArgumentException("技能未学、重复或职业不符");
            }
            return copy;
        }
    }
}
