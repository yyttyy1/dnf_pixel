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
        private static readonly string[] Looks = { "base", "sleeve", "sword", "both" };
        public static int Outfit { get; set; }

        [Serializable]
        private sealed class Frame
        {
            public string clip = "";
            public float ms = 0;
            public int x = 0, y = 0, w = 0, h = 0, px = 0, py = 0;
            [NonSerialized] public Sprite sprite;
        }

        [Serializable]
        private sealed class Index { public Frame[] frames = null; }

        private readonly Dictionary<string, List<Frame>> clips = new Dictionary<string, List<Frame>>();
        private readonly BattleHeroPose pose = new BattleHeroPose();
        private Texture2D atlas;
        private int loaded = -1;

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

        public bool Available
        {
            get
            {
                if (clips.Count == 0) return false;
                int look = Mathf.Clamp(Outfit, 0, Looks.Length - 1);
                if (look != loaded)
                {
                    ReleaseSprites();
                    loaded = look;
                    atlas = Resources.Load<Texture2D>(Folder + Looks[look]);
                    if (!atlas || atlas.width != 2048 || atlas.height != 2048)
                    {
                        Debug.LogWarning("剑士战斗图集缺失或尺寸异常：" + Looks[look]);
                        atlas = null;
                        return false;
                    }
                    atlas.filterMode = FilterMode.Point;
                    atlas.wrapMode = TextureWrapMode.Clamp;
                }
                return atlas != null;
            }
        }

        private Sprite Sample(BattleSimulation battle)
        {
            pose.Sample(battle);
            var frames = clips[pose.Clip];
            int index = frames.Count - 1;
            // Unity 调度和命中事件使用 float；容纳归一化、反归一化的微小舍入误差。
            while (index > 0 && frames[index].ms > pose.Ms + .0001f) --index;
            Frame frame = frames[index];
            if (!frame.sprite)
                frame.sprite = Sprite.Create(atlas, new Rect(frame.x, frame.y, frame.w, frame.h),
                    new Vector2((float)frame.px / frame.w, (float)frame.py / frame.h), 32, 0, SpriteMeshType.FullRect);
            return frame.sprite;
        }

        public void Draw(BattleSimulation battle, Transform heroRoot, SpriteRenderer hero,
            SpriteRenderer shadow, SpriteRenderer sweep, SpriteRenderer guardAura)
        {
            // 只用战斗脚底和一次跳高；刀光与盾光已经按完全相同的持帧烘焙。
            sweep.enabled = guardAura.enabled = false;
            shadow.enabled = true;
            shadow.transform.position = CombatSliceView.Position(battle.X, battle.Y);
            heroRoot.position = CombatSliceView.Position(battle.X, battle.Y - battle.JumpHeight);
            heroRoot.localRotation = Quaternion.identity;
            heroRoot.localScale = Vector3.one;
            hero.sortingOrder = Mathf.RoundToInt(battle.Y) * 3 + 2;
            hero.flipX = battle.Facing < 0;
            hero.sprite = MobilityFrame(battle, guardAura, hero.sortingOrder) ?? Sample(battle);
            hero.color = battle.HurtMs > 0 && (int)(battle.HurtMs / 80) % 2 == 0
                ? new Color(1, .48f, .40f) : Color.white;
        }

        private void ReleaseSprites()
        {
            ReleaseCrossings();
            foreach (var clip in clips.Values)
                foreach (var frame in clip)
                {
                    if (frame.sprite) Object.Destroy(frame.sprite);
                    frame.sprite = null;
                }
        }

        public void Dispose()
        {
            ReleaseSprites();
            foreach (var frame in windSprites) if (frame) Object.Destroy(frame);
            clips.Clear();
            atlas = null;
        }
    }
}
