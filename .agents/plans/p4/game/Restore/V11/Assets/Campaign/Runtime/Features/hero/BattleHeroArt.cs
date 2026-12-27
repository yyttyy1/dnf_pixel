using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroArt : IDisposable
    {
        private const string Folder = "P4/hero/";
        [Serializable]
        private sealed class Frame
        {
            public string clip = "";
            public float ms = 0;
        }

        [Serializable]
        private sealed class Index { public Frame[] frames = null; }

        private readonly Dictionary<string, List<Frame>> clips = new Dictionary<string, List<Frame>>();
        private readonly BattleHeroPose pose = new BattleHeroPose();

        public BattleHeroArt()
        {
            var data = Resources.Load<TextAsset>(Folder + "poses");
            if (!data) return;
            foreach (var f in JsonUtility.FromJson<Index>(data.text).frames)
            {
                if (!clips.TryGetValue(f.clip, out var frames)) clips.Add(f.clip, frames = new List<Frame>());
                frames.Add(f);
            }
        }

        void DrawSelected(LayeredHeroSprites view, WornAppearance worn, int face)
        {
            if (!clips.TryGetValue(pose.Clip,out var frames) || frames.Count == 0)
            {
                view.Draw(worn,"idle",0,face);
                return;
            }
            int index = frames.Count-1;
            while (index > 0 && frames[index].ms > pose.Ms + .0001f) --index;
            view.Draw(worn,pose.Clip == "idle" ? "combatIdle" : pose.Clip,index,face);
        }

        public void Draw(BattleSimulation battle, Transform heroRoot, SpriteRenderer hero,
            SpriteRenderer shadow, SpriteRenderer guardAura, LayeredHeroSprites view, WornAppearance worn)
        {
            shadow.enabled = true;
            shadow.transform.position = CombatSliceView.Position(battle.X, battle.Y);
            heroRoot.position = CombatSliceView.Position(battle.X, battle.Y - battle.JumpHeight);
            heroRoot.localRotation = Quaternion.identity;
            heroRoot.localScale = Vector3.one;
            hero.sortingOrder = Mathf.RoundToInt(battle.Y) * 3 + 2;
            hero.flipX = battle.Facing < 0;
            hero.color = battle.HurtMs > 0 && (int)(battle.HurtMs / 80) % 2 == 0
                ? new Color(1, .48f, .40f) : Color.white;
            int cut = MobilityFrame(battle, guardAura, hero.sortingOrder);
            if (cut >= 0) { view.Draw(worn,"cut",cut,battle.Facing); return; }
            if (SwordFormPose.TryBattle(battle, out int form))
            {
                view.Draw(worn,battle.EquippedSkillId,form,battle.Facing);
                return;
            }
            int unlocked = UnlockedFrame(battle);
            if (unlocked >= 0) { view.Draw(worn,"j14",unlocked,battle.Facing); return; }
            pose.Sample(battle);
            DrawSelected(view,worn,battle.Facing);
        }

        public void Dispose()
        {
            foreach (var frame in windSprites) if (frame) Object.Destroy(frame);
            clips.Clear();
        }
    }
}
