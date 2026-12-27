using System;
using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroArt
    {
        [Serializable]
        internal sealed class Motion
        {
            public string skill = null, segment = null;
            public int start = 0, duration = 0;
            public int[] ms = null;

            // This is the segment clock, including hit-stop, not a second animation clock.
            internal int FrameAt(float progress)
            {
                int i = ms.Length-1;
                while (i > 0 && ms[i] > progress * duration + .0001f) i--;
                return start+i;
            }
        }

        [Serializable]
        sealed class MotionMap { public Motion[] clips = null; }
        const string SkillFolder = "P4/j14/";
        Motion[] motions;
        bool attempted;

        int UnlockedFrame(BattleSimulation battle)
        {
            if (battle.Action != CombatAction.EquippedSkill || battle.Hp <= 0) return -1;
            if (!attempted)
            {
                attempted = true;
                var json = Resources.Load<TextAsset>(SkillFolder+"motions");
                if (json) motions = JsonUtility.FromJson<MotionMap>(json.text)?.clips;
            }
            if (motions != null)
                foreach (Motion m in motions)
                    if (m.skill == battle.EquippedSkillId && m.segment == battle.SegmentId)
                        return m.FrameAt(battle.ActionProgress);
            return -1;
        }
    }
}
