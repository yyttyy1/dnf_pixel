using System;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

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
        const int Columns = 6, Rows = 11, W = 336, H = 186;
        readonly Sprite[] actionSprites = new Sprite[Columns*Rows];
        Motion[] motions;
        Texture2D actions;
        bool attempted;

        Sprite UnlockedFrame(BattleSimulation battle)
        {
            if (battle.Action != CombatAction.EquippedSkill || battle.Hp <= 0) return null;
            if (!attempted)
            {
                attempted = true;
                if (motions == null)
                {
                    var json = Resources.Load<TextAsset>(SkillFolder+"motions");
                    if (json) motions = JsonUtility.FromJson<MotionMap>(json.text)?.clips;
                }
                actions = Resources.Load<Texture2D>(SkillFolder+Looks[loaded]);
                if (!actions || actions.width != Columns*W || actions.height != Rows*H || motions == null)
                {
                    Debug.LogWarning("解锁技能图集缺失或尺寸异常："+Looks[loaded]);
                    actions = null;
                }
            }
            if (!actions) return null;
            foreach (Motion m in motions)
            {
                if (m.skill != battle.EquippedSkillId || m.segment != battle.SegmentId) continue;
                int i = m.FrameAt(battle.ActionProgress);
                if (!actionSprites[i]) actionSprites[i] = Sprite.Create(actions,
                    new Rect(i%Columns*W,(Rows-1-i/Columns)*H,W,H),new Vector2(100f/W,8f/H),
                    32,0,SpriteMeshType.FullRect);
                return actionSprites[i];
            }
            return null;
        }

        void ReleaseUnlocked()
        {
            for (int i = 0; i < actionSprites.Length; i++)
            {
                if (actionSprites[i]) Object.Destroy(actionSprites[i]);
                actionSprites[i] = null;
            }
            actions = null;
            attempted = false;
        }
    }
}
