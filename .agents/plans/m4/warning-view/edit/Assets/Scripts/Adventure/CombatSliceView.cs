using System;
using System.Collections.Generic;
using DnfPixel.Characters;
using DnfPixel.Combat;
using DnfPixel.Training;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // 只读战斗快照。倾斜、位移和闪光全部是规则结算后的占位演出，不参与命中。
    internal sealed class CombatSliceView : IDisposable
    {
        private const int PixelsPerUnit = 32;
        private readonly Transform root = new GameObject("Trial Mountain").transform;
        private readonly TrainingSprites art = new TrainingSprites();
        private readonly Sprite actor;
        private readonly Sprite watcherSprite, throwerSprite, bossSprite;
        private readonly SpriteRenderer background, heroShadow, sweep, guardAura;
        private readonly Transform heroRoot;
        private readonly SpriteRenderer hero;
        private readonly HeroIdle idle;
        private readonly Animator animator;
        private readonly Font labelFont;
        private readonly List<EnemyView> enemyViews = new List<EnemyView>();
        public Sprite Portrait { get; }

        private sealed class EnemyView
        {
            public SpriteRenderer Body, Shadow, Warning;
            public Rect WarningBounds;
            public int Direction;
            public bool Ellipse;
            public TextMesh Label;
        }

        public CombatSliceView(GameObject heroPrefab, Sprite backdrop, Sprite enemySprite)
        {
            watcherSprite = EnemyPlaceholder(0);
            throwerSprite = EnemyPlaceholder(1);
            bossSprite = EnemyPlaceholder(2);
            background = Layer("Mountain backdrop", backdrop, -100);
            if (backdrop)
                background.transform.localScale = new Vector3(BattleSimulation.Width / backdrop.rect.width,
                    BattleSimulation.Height / backdrop.rect.height, 1);

            var instance = Object.Instantiate(heroPrefab, root);
            heroRoot = instance.transform;
            idle = instance.GetComponent<HeroIdle>();
            animator = instance.GetComponent<Animator>();
            hero = instance.transform.Find("CompositePreview_NotSeparated").GetComponent<SpriteRenderer>();
            actor = hero.sprite;
            Portrait = actor;
            heroShadow = Layer("Hero shadow", art.Shadow, 0);
            sweep = Layer("Placeholder slash", art.Sweep, 1400);
            guardAura = Layer("Guard arc", art.Warning, 1450);
            labelFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        }

        private SpriteRenderer Layer(string name, Sprite sprite, int order)
        {
            var item = new GameObject(name);
            item.transform.SetParent(root, false);
            var renderer = item.AddComponent<SpriteRenderer>();
            renderer.sprite = sprite;
            renderer.sortingOrder = order;
            return renderer;
        }

        private static Sprite EnemyPlaceholder(int kind)
        {
            const int width = 52, height = 62;
            Color32 primary = kind == 0 ? new Color32(137, 91, 57, 255)
                : kind == 1 ? new Color32(71, 116, 151, 255) : new Color32(160, 58, 58, 255);
            Color32 dark = kind == 0 ? new Color32(77, 47, 38, 255)
                : kind == 1 ? new Color32(39, 59, 82, 255) : new Color32(70, 37, 48, 255);
            Color32 light = kind == 0 ? new Color32(221, 168, 89, 255)
                : kind == 1 ? new Color32(137, 200, 216, 255) : new Color32(242, 173, 79, 255);
            var data = new Color32[width * height];
            for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
            {
                Color32 c = default;
                bool leftLeg = y >= 4 && y <= 23 && x >= 13 && x <= 22;
                bool rightLeg = y >= 4 && y <= 23 && x >= 30 && x <= 39;
                bool torso = y >= 21 && y <= 45 && x >= 10 && x <= 42;
                bool arms = y >= 25 && y <= 39 && ((x >= 3 && x <= 13) || (x >= 39 && x <= 49));
                bool head = y >= 43 && y <= 58 && x >= 14 && x <= 38;
                if (leftLeg || rightLeg || arms) c = dark;
                if (torso) c = primary;
                if (head) c = kind == 1 ? dark : primary;
                if (kind == 1 && y >= 47 && y <= 55 && x >= 9 && x <= 43) c = light;
                if (kind == 2 && y >= 53 && x >= 12 && x <= 17 || kind == 2 && y >= 53 && x >= 35 && x <= 40)
                    c = light;
                if (y >= 30 && y <= 35 && x >= 17 && x <= 35)
                    c = (x / 3 + y / 3) % 2 == 0 ? light : primary;
                if (head && y >= 49 && y <= 53 && (x <= 19 || x >= 33) && x % 3 != 0) c = light;
                data[y * width + x] = c;
            }
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = kind == 0 ? "Watcher placeholder" : kind == 1 ? "Thrower placeholder" : "Gatekeeper placeholder",
                filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            texture.SetPixels32(data);
            texture.Apply(false, true);
            return Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(.5f, 0), 32, 0,
                SpriteMeshType.FullRect);
        }

        public static Vector3 Position(float x, float y) => new Vector3(
            (Mathf.Round(x) - BattleSimulation.Width / 2) / PixelsPerUnit,
            (BattleSimulation.Height / 2 - Mathf.Round(y)) / PixelsPerUnit, 0);

        public void Draw(BattleSimulation battle, bool stopped)
        {
            DrawHero(battle, stopped);
            EnsureEnemies(battle.Enemies.Length);
            for (int i = 0; i < enemyViews.Count; i++)
            {
                bool active = i < battle.Enemies.Length;
                DrawEnemy(enemyViews[i], active ? battle.Enemies[i] : null);
            }
        }

        public void SetVisible(bool visible)
        {
            if (root != null) root.gameObject.SetActive(visible);
        }

        public void SetBackdrop(Sprite replacement)
        {
            if (background == null) return;
            background.sprite = replacement;
            if (replacement)
                background.transform.localScale = new Vector3(BattleSimulation.Width / replacement.rect.width,
                    BattleSimulation.Height / replacement.rect.height, 1);
        }

        private void DrawHero(BattleSimulation battle, bool stopped)
        {
            bool idlePose = battle.Action == CombatAction.None && !battle.Walking;
            if (idle) idle.enabled = !stopped && idlePose;
            if (animator) animator.enabled = !stopped && idlePose;
            float reach = 0, lift = 0, angle = 0, scaleX = 1, scaleY = 1;
            if (battle.Walking) lift = Mathf.Abs(Mathf.Sin(battle.ElapsedMs * .014f)) * 3;
            if (battle.IsJumping) lift += battle.JumpHeight;
            switch (battle.Action)
            {
                case CombatAction.BasicAttack:
                    if (battle.SegmentId == "windup") { reach = -7 * battle.ActionProgress; angle = 7 * battle.ActionProgress; }
                    else if (battle.SegmentId == "strike") { reach = 12; angle = -10; }
                    else { reach = 10 * (1 - battle.ActionProgress); angle = -8 * (1 - battle.ActionProgress); }
                    break;
                case CombatAction.Chase:
                    if (battle.SegmentId == "dash") { reach = 18; angle = -14; scaleX = 1.08f; }
                    else if (battle.SegmentId == "strike") { reach = 27; angle = -18; }
                    else { reach = 18 * (1 - battle.ActionProgress); angle = -8 * (1 - battle.ActionProgress); }
                    break;
                case CombatAction.Break:
                    if (battle.SegmentId == "windup") { reach = -12 * battle.ActionProgress; angle = 13 * battle.ActionProgress; }
                    else if (battle.SegmentId == "strike") { reach = 22; angle = -16; scaleX = 1.08f; }
                    else { reach = 15 * (1 - battle.ActionProgress); angle = -10 * (1 - battle.ActionProgress); }
                    break;
                case CombatAction.Guard:
                    angle = battle.SegmentId == "recovery" ? 4 * battle.ActionProgress : 0;
                    reach = 3;
                    break;
            }

            if (idlePose && battle.Action == CombatAction.None) hero.sprite = actor;
            else if (idle) hero.sprite = actor;
            heroShadow.transform.position = Position(battle.X, battle.Y);
            heroShadow.enabled = true;
            hero.sortingOrder = Mathf.RoundToInt(battle.Y) * 3 + 2;
            hero.flipX = battle.Facing < 0;
            bool fallback = hero.sprite == actor;
            heroRoot.position = Position(battle.X + reach * battle.Facing,
                battle.Y + (fallback ? 13 : 0) - lift);
            heroRoot.localRotation = Quaternion.Euler(0, 0, angle * battle.Facing);
            heroRoot.localScale = new Vector3(scaleX, scaleY, 1);
            hero.color = battle.HurtMs > 0 && (int)(battle.HurtMs / 80) % 2 == 0
                ? new Color(1, .36f, .30f) : Color.white;

            string segment = battle.SegmentId;
            bool sweeping = (battle.Action == CombatAction.BasicAttack && segment == "strike") ||
                            (battle.Action == CombatAction.Chase && segment == "strike") ||
                            (battle.Action == CombatAction.Break && segment == "strike");
            sweep.enabled = sweeping;
            if (sweeping)
            {
                sweep.flipX = hero.flipX;
                sweep.transform.position = Position(battle.X + battle.Facing * (22 + 24 * battle.ActionProgress),
                    battle.Y - 52 + 18 * battle.ActionProgress);
                Color color = battle.Action == CombatAction.Break
                    ? new Color(1f, .72f, .26f, 1) : battle.Action == CombatAction.Chase
                        ? new Color(.55f, .90f, 1, 1) : Color.white;
                color.a = Mathf.Clamp01((1 - battle.ActionProgress) * 2.4f);
                sweep.color = color;
            }

            guardAura.enabled = battle.GuardActive;
            if (guardAura.enabled)
            {
                guardAura.transform.position = Position(battle.X + battle.Facing * 22, battle.Y - 34);
                guardAura.transform.localScale = new Vector3(.28f, .72f, 1);
                guardAura.flipX = hero.flipX;
                guardAura.color = battle.PerfectGuardActive
                    ? new Color32(255, 229, 126, 235) : new Color32(111, 208, 255, 160);
            }
        }

        private void EnsureEnemies(int count)
        {
            while (enemyViews.Count < count)
            {
                var view = new EnemyView {
                    Body = Layer("Enemy placeholder", watcherSprite, 1),
                    Shadow = Layer("Enemy shadow", art.Shadow, 0),
                    Warning = Layer("Enemy warning", null, 2)
                };
                var label = new GameObject("Enemy marker").AddComponent<TextMesh>();
                label.transform.SetParent(root, false);
                label.font = labelFont;
                label.fontSize = 24;
                label.characterSize = .08f;
                label.anchor = TextAnchor.MiddleCenter;
                label.alignment = TextAlignment.Center;
                label.color = new Color32(255, 236, 201, 255);
                label.GetComponent<MeshRenderer>().sortingOrder = 2100;
                view.Label = label;
                enemyViews.Add(view);
            }
        }

        private void DrawEnemy(EnemyView view, CombatEnemy enemy)
        {
            bool alive = enemy != null && enemy.IsAlive;
            view.Body.enabled = alive;
            view.Shadow.enabled = alive;
            view.Label.gameObject.SetActive(enemy != null);
            view.Warning.enabled = alive && enemy.IsWarning && enemy.CurrentAttack != null;
            if (enemy == null) return;

            Vector3 feet = Position(enemy.X, enemy.Y);
            float kindScale = enemy.Definition.kind == "boss" ? 1.25f : enemy.Definition.kind == "thrower" ? .88f : 1;
            view.Body.sprite = enemy.Definition.kind == "boss" ? bossSprite
                : enemy.Definition.kind == "thrower" ? throwerSprite : watcherSprite;
            view.Body.transform.position = feet;
            view.Body.transform.localScale = Vector3.one * kindScale;
            view.Shadow.transform.position = feet;
            view.Shadow.transform.localScale = new Vector3(.75f, .75f, 1) * kindScale;
            view.Body.sortingOrder = Mathf.RoundToInt(enemy.Y) * 3 + 1;
            float flash = enemy.FlashMs > 0 ? Mathf.Clamp01(enemy.FlashMs / 160f) : 0;
            view.Body.color = Color.Lerp(Color.white, new Color(1, .87f, .5f), flash);
            view.Body.flipX = enemy.Facing > 0;
            view.Body.transform.localRotation = Quaternion.Euler(0, 0,
                enemy.State == EnemyState.Staggered ? 10 : enemy.IsWarning ? -6 * enemy.WarningProgress : 0);
            view.Label.text = enemy.Definition.kind == "boss"
                ? (enemy.Phase == 2 ? "GATE II" : "GATE") : enemy.Definition.kind == "thrower" ? "STONE" : "WATCH";
            view.Label.transform.position = feet + Vector3.up * (enemy.Definition.kind == "boss" ? 2.35f : 1.82f);
            view.Label.color = enemy.State == EnemyState.Staggered
                ? new Color32(255, 224, 116, 255) : new Color32(255, 236, 201, 255);

            if (!view.Warning.enabled) return;
            DrawWarning(view, enemy);
            float pulse = .82f + .18f * Mathf.Sin(enemy.WarningProgress * Mathf.PI);
            view.Warning.color = Color.Lerp(new Color(1, .62f, .18f, pulse), new Color(1, .20f, .16f, pulse),
                enemy.WarningProgress);
        }

        // 对齐 AdvanceAttack 和 ResolveCharge/ResolveArea。线显示整段扫掠并集，非瞬时伤害。
        private static void DrawWarning(EnemyView view, CombatEnemy enemy)
        {
            var attack = enemy.CurrentAttack;
            int direction = 0;
            bool ellipse = false;
            Rect bounds;
            if (attack.shape == "line")
            {
                direction = enemy.ChargeDirection == 0 ? -1 : enemy.ChargeDirection;
                float end = Mathf.Clamp(enemy.X + direction * attack.speed * attack.activeMs / 1000f,
                    BattleSimulation.Left + enemy.Radius, BattleSimulation.Right - enemy.Radius);
                float depth = attack.rangeDepth * .5f + 12;
                bounds = Rect.MinMaxRect(Mathf.Min(enemy.X, end) - enemy.Radius, enemy.ChargeAxisY - depth,
                    Mathf.Max(enemy.X, end) + enemy.Radius, enemy.ChargeAxisY + depth);
            }
            else
            {
                // 两招表中均为 circle；飞石实际判定为锁点矩形。
                ellipse = attack.id != "thrower_stone";
                float rx = attack.rangeX * .5f + (ellipse ? 12 : 10);
                float ry = attack.rangeDepth * .5f + (ellipse ? 10 : 8);
                bounds = Rect.MinMaxRect(enemy.TargetX - rx, enemy.TargetY - ry, enemy.TargetX + rx, enemy.TargetY + ry);
            }

            if (view.Warning.sprite && view.WarningBounds == bounds && view.Direction == direction && view.Ellipse == ellipse)
                return;
            view.WarningBounds = bounds;
            view.Direction = direction;
            view.Ellipse = ellipse;

            // 先求完整判定再裁脚底可达区；不能把贴墙椭圆缩小或移心。
            int left = Mathf.FloorToInt(Mathf.Max(bounds.xMin, BattleSimulation.Left));
            int top = Mathf.FloorToInt(Mathf.Max(bounds.yMin, BattleSimulation.Back));
            int width = Mathf.CeilToInt(Mathf.Min(bounds.xMax, BattleSimulation.Right)) - left;
            int height = Mathf.CeilToInt(Mathf.Min(bounds.yMax, BattleSimulation.Front)) - top;
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = "Enemy warning mask", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            var pixels = texture.GetRawTextureData<Color32>();
            Vector2 center = bounds.center;
            float rxPx = bounds.width * .5f, ryPx = bounds.height * .5f;
            for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
            {
                float dx = x + .5f + left - center.x, dy = Mathf.Abs(y + .5f + top - center.y);
                float u = dx / rxPx, v = dy / ryPx;
                float distance = ellipse ? u * u + v * v : Mathf.Max(Mathf.Abs(u), v);
                float inset = ellipse ? (1 - Mathf.Sqrt(distance)) * ryPx : Mathf.Min(rxPx - Mathf.Abs(dx), ryPx - dy);
                float guide = direction == 0 ? float.MaxValue : dy;
                if (direction != 0 && dy < 13)
                    guide = Mathf.Min(guide, Mathf.Abs((rxPx - direction * dx) % 32 - 5 - dy));
                // 描边也收在判定内；浅色石路上保留箭头的暗边，不额外叠第二层。
                pixels[(height - y - 1) * width + x] = distance > 1 ? default
                    : inset < 1.5f ? new Color32(55, 42, 96, 255)
                    : inset < 3.5f || guide < 1.5f ? new Color32(255, 255, 255, 255)
                    : guide < 3f ? new Color32(55, 42, 96, 255)
                    : new Color32(255, 132, 155, 84);
            }
            texture.Apply(false, true);
            ReleaseWarning(view.Warning.sprite);
            view.Warning.sprite = Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(0, 1),
                PixelsPerUnit, 0, SpriteMeshType.FullRect);
            view.Warning.transform.position = Position(left, top);
        }

        private static void ReleaseWarning(Sprite marker)
        {
            if (!marker) return;
            Object.Destroy(marker.texture);
            Object.Destroy(marker);
        }

        public void Dispose()
        {
            art.Dispose();
            foreach (var view in enemyViews) ReleaseWarning(view.Warning.sprite);
            foreach (var sprite in new[] { watcherSprite, throwerSprite, bossSprite })
                if (sprite) { Object.Destroy(sprite.texture); Object.Destroy(sprite); }
            if (root) Object.Destroy(root.gameObject);
        }
    }
}
