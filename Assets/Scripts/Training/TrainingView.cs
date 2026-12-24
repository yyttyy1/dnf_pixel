using System;
using System.Collections.Generic;
using DnfPixel.Characters;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Training
{
    // 只读取房间快照。缩放、后仰、脚底偏移等演出不会改变碰撞与攻击距离。
    internal sealed class TrainingView : IDisposable
    {
        public const int PixelsPerUnit = 32;
        private readonly Transform root = new GameObject("Dusk Dojo").transform;
        private readonly TrainingSprites art = new TrainingSprites();
        private readonly Dictionary<string, Sprite> frames = new Dictionary<string, Sprite>();
        private readonly SpriteRenderer hero, heroShadow, sweep;
        private readonly Sprite dummy;
        private readonly HeroIdle idle;
        private readonly Animator animator;
        public Sprite Portrait { get; }

        private sealed class TargetView
        {
            public SpriteRenderer Body, Shadow, Area, Pulse;
        }

        private readonly List<TargetView> targets = new List<TargetView>();

        public TrainingView(GameObject heroPrefab, Sprite backdrop, Sprite dummy, Sprite[] actionFrames)
        {
            var background = Layer("Dojo", backdrop, -100);
            background.transform.localScale = new Vector3(TrainingRoom.Width / backdrop.rect.width,
                TrainingRoom.Height / backdrop.rect.height, 1);
            this.dummy = dummy;
            var actor = Object.Instantiate(heroPrefab, root);
            idle = actor.GetComponent<HeroIdle>();
            animator = actor.GetComponent<Animator>();
            hero = actor.transform.Find("CompositePreview_NotSeparated").GetComponent<SpriteRenderer>();
            Portrait = hero.sprite;
            heroShadow = Layer("Hero shadow", art.Shadow, 0);
            sweep = Layer("Sword trail", art.Sweep, 1300);
            foreach (var frame in actionFrames)
                if (frame) frames[frame.name] = frame;
        }

        private SpriteRenderer Layer(string name, Sprite texture, int order)
        {
            var obj = new GameObject(name);
            obj.transform.SetParent(root, false);
            var renderer = obj.AddComponent<SpriteRenderer>();
            renderer.sprite = texture;
            renderer.sortingOrder = order;
            return renderer;
        }

        public static Vector3 Position(float x, float y) => new Vector3(
            (Mathf.Round(x) - TrainingRoom.Width / 2) / PixelsPerUnit,
            (TrainingRoom.Height / 2 - Mathf.Round(y)) / PixelsPerUnit, 0);

        private void DrawHero(TrainingRoom room, bool stopped)
        {
            string name = room.FrameName;
            if (idle) idle.enabled = !stopped && name == null;
            if (animator) animator.enabled = !stopped && name == null;
            float lift = 0, reach = 0, angle = 0;
            if (name != null)
            {
                if (frames.TryGetValue(name, out var frame)) hero.sprite = frame;
                else
                {
                    // 暂用原待机合图配合节奏位移，正式帧按表名替换。
                    hero.sprite = Portrait;
                    float t = room.Skill.SegmentProgress;
                    switch (room.Skill.SegmentId)
                    {
                        case "windup": reach = -6 * t; angle = 5 * t; break;
                        case "strike": reach = 11; angle = -9; break;
                        case "recovery": reach = 11 * (1 - t); angle = -9 * (1 - t); break;
                        default: lift = (room.WalkIndex % 2) * 4; angle = -4; break;
                    }
                }
            }
            heroShadow.transform.position = Position(room.X, room.Y);
            hero.sortingOrder = Mathf.RoundToInt(room.Y) * 2 + 1;
            hero.flipX = room.Facing < 0;
            // IdleV2 的鞋底比底部锚点高 13 px；正式动作帧直接对齐脚底。
            bool fallback = name == null || hero.sprite == Portrait;
            hero.transform.parent.position = Position(room.X + reach * room.Facing, room.Y + (fallback ? 13 : 0) - lift);
            hero.transform.localRotation = Quaternion.Euler(0, 0, angle * room.Facing);
            hero.color = room.HurtMs > 0 && (int)(room.HurtMs / 85) % 2 == 0
                ? new Color(1, .38f, .32f) : Color.white;

            sweep.enabled = room.Skill.SegmentId == "strike";
            if (!sweep.enabled) return;
            float p = room.Skill.SegmentProgress;
            sweep.flipX = hero.flipX;
            sweep.transform.position = Position(room.X + room.Facing * (22 + 17 * p), room.Y - 51 + 14 * p);
            sweep.color = new Color(1, 1, 1, Mathf.Clamp01((1 - p) * 2));
        }

        private static void DrawTarget(TargetView layer, TrainingTarget target)
        {
            bool alive = target.Health > 0;
            layer.Body.enabled = layer.Shadow.enabled = alive || target.FlashMs > 170;
            float flash = Mathf.Clamp01((target.FlashMs - 300) / 120);
            var feet = Position(target.X, target.Y);
            layer.Body.sortingOrder = (int)target.Y * 2;
            layer.Body.transform.position = layer.Shadow.transform.position = feet;
            layer.Body.transform.localRotation = Quaternion.Euler(0, 0, flash * -9);
            var color = Color.Lerp(Color.white, new Color(1, .4f, .32f), flash);
            color.a = alive ? 1 : Mathf.Clamp01((target.FlashMs - 170) / 250);
            layer.Body.color = color;
            layer.Area.enabled = layer.Pulse.enabled = alive && (target.Warning > 0 || target.PulseMs > 0);
            if (!layer.Area.enabled) return;
            layer.Area.transform.position = layer.Pulse.transform.position = feet;
            bool firing = target.PulseMs > 0;
            layer.Pulse.transform.localScale = Vector3.one * (firing ? 1f : target.Warning);
            layer.Pulse.color = new Color(1f, 1f, 1f, firing ? 1 : .7f);
            layer.Area.color = new Color(1f, 1f, 1f, firing ? target.PulseMs / 180f : 1);
        }

        public void Dispose()
        {
            art.Dispose();
            if (root) Object.Destroy(root.gameObject);
        }

        public void Draw(TrainingRoom room, bool stopped)
        {
            DrawHero(room, stopped);
            while (targets.Count < room.Targets.Length)
                targets.Add(new TargetView {
                    Body = Layer("Wooden sentry", dummy, 1), Shadow = Layer("Foot shadow", art.Shadow, 0),
                    Area = Layer("Pulse range", art.Warning, 1), Pulse = Layer("Pulse timing", art.Warning, 2)
                });
            for (int i = 0; i < targets.Count; i++)
            {
                var item = targets[i];
                if (i < room.Targets.Length) DrawTarget(item, room.Targets[i]);
                else item.Body.enabled = item.Shadow.enabled = item.Area.enabled = item.Pulse.enabled = false;
            }
        }
    }
}
