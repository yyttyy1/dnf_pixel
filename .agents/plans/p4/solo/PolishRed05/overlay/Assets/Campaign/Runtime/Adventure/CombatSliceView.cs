using System;
using System.Collections.Generic;
using DnfPixel.Characters;
using DnfPixel.Combat;
using DnfPixel.Training;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // 只读战斗快照。人物、敌人与招式共用规则坐标和时钟，不参与命中。
    internal sealed class CombatSliceView : IDisposable
    {
        private const int PixelsPerUnit = 32;
        private readonly Transform root = new GameObject("Trial Mountain").transform;
        private readonly MineCues mine;
        private readonly RiftCues rift;
        private readonly CourtCues court;
        private readonly TrainingSprites art = new TrainingSprites();
        private readonly LayeredHeroSprites layers;
        private readonly Sprite enemyFallback;
        private SummonArt summoner;
        private readonly BattleHeroArt motion = new BattleHeroArt();
        private readonly BattleEnemyArt monsters = new BattleEnemyArt();
        private readonly BattleAtmosphere atmosphere;
        private readonly BattleScenery scenery = new BattleScenery();
        private readonly MonsterSkillFx monsterFx;
        private readonly ChapterSkillFx chapterFx;
        private readonly SpriteRenderer background, heroShadow, sweep, guardAura;
        private readonly Transform heroRoot;
        private readonly SpriteRenderer hero;
        private readonly HeroIdle idle;
        private readonly Animator animator;
        private readonly List<EnemyView> enemyViews = new List<EnemyView>();
        private readonly CombatSilhouette silhouette = new CombatSilhouette(PixelsPerUnit);
        private bool disposed;
        internal string AppearanceIssue => layers.Issue;

        private sealed class EnemyView
        {
            public SpriteRenderer Body, Shadow, Warning, Edge, Wave;
            public readonly RedRing Ring = new RedRing();
            public Material BodyMaterial;
            // These generated sprites outlive their renderers during scene teardown.
            public Sprite WarningMask, WarningOutline;
            public Rect WarningBounds;
            public int Direction;
            public readonly EnemyPose Pose = new EnemyPose();
        }

        public CombatSliceView(GameObject heroPrefab, Sprite backdrop, Sprite enemySprite)
        {
            atmosphere = new BattleAtmosphere(Layer);
            mine = new MineCues(root);
            rift = new RiftCues(root);
            court = new CourtCues(root);
            monsterFx = new MonsterSkillFx(root);
            chapterFx = new ChapterSkillFx(root);
            enemyFallback = enemySprite;
            background = Layer("Mountain backdrop", backdrop, -100);
            if (backdrop)
                background.transform.localScale = new Vector3(BattleSimulation.Width / backdrop.rect.width,
                    BattleSimulation.Height / backdrop.rect.height, 1);

            var instance = Object.Instantiate(heroPrefab, root);
            heroRoot = instance.transform;
            idle = instance.GetComponent<HeroIdle>();
            animator = instance.GetComponent<Animator>();
            hero = instance.transform.Find("CompositePreview_NotSeparated").GetComponent<SpriteRenderer>();
            if (idle) idle.enabled = false;
            if (animator) animator.enabled = false;
            layers = new LayeredHeroSprites(heroRoot,hero);
            heroShadow = Layer("Hero shadow", art.Shadow, 0);
            sweep = Layer("Placeholder slash", art.Sweep, 1400);
            guardAura = Layer("Guard arc", art.Warning, 1450);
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

        public static Vector3 Position(float x, float y) => new Vector3(
            (Mathf.Round(x) - BattleSimulation.Width / 2) / PixelsPerUnit,
            (BattleSimulation.Height / 2 - Mathf.Round(y)) / PixelsPerUnit, 0);

        internal void OnMonsterSignal(CombatEvent e) => monsterFx.Signal(e);
        internal void OnChapterSignal(BattleSimulation battle, CombatEvent e) => chapterFx.Signal(battle, e);

        public void Draw(BattleSimulation battle, bool stopped, WornAppearance worn)
        {
            atmosphere.Draw(battle.ElapsedMs);
            mine.Draw(battle, stopped);
            rift.Draw(battle, stopped);
            court.Draw(battle, stopped);
            DrawHero(battle, worn);
            EnsureEnemies(battle.Enemies.Length);
            // Hero order uses planted Y * 3 + 2, enemies + 1. Ties belong to the player even in midair.
            silhouette.Begin(layers, hero.sortingOrder);
            for (int i = 0; i < enemyViews.Count; i++)
            {
                bool active = i < battle.Enemies.Length;
                DrawEnemy(enemyViews[i], active ? battle.Enemies[i] : null, battle.ElapsedMs);
                silhouette.Apply(enemyViews[i].Body, enemyViews[i].BodyMaterial);
            }
            monsterFx.Draw(battle, stopped);
            chapterFx.Draw(battle);
        }

        public void SetVisible(bool visible)
        {
            if (!visible) { mine.Clear(); rift.Clear(); court.Clear(); monsterFx.Clear(); }
            if (!visible) chapterFx.Clear();
            if (root != null && root.gameObject.activeSelf != visible) root.gameObject.SetActive(visible);
        }

        public void SetBackdrop(Sprite replacement)
        {
            if (background == null || background.sprite == replacement) return;
            atmosphere.Use(null);
            background.sprite = replacement;
            if (replacement)
                background.transform.localScale = new Vector3(BattleSimulation.Width / replacement.rect.width,
                    BattleSimulation.Height / replacement.rect.height, 1);
        }

        // Campaign-only entry; legacy stages still call SetBackdrop with their own sprites.
        internal void SetCampaignBackdrop(Campaign campaign, Sprite mountain, Sprite tower)
        {
            string path = BattleScenery.PathFor(campaign.Battle.EncounterId, campaign.ClockFight, campaign.First.BellAvailable);
            var active = scenery.Resolve(path);
            SetBackdrop(active ? active : campaign.ClockFight ? tower : mountain);
            atmosphere.Use(active ? path : null);
        }

        private void DrawHero(BattleSimulation battle, WornAppearance worn)
        {
            sweep.enabled = guardAura.enabled = false;
            // The shared shadow stays on the ground, outside the jumping sprite group.
            atmosphere.GroundHero(heroShadow, battle);
            if (battle.Summon != null)
            {
                if (summoner == null) summoner = new SummonArt(root);
                summoner.Draw(battle, heroRoot, hero, heroShadow, layers, worn);
                return;
            }
            summoner?.Hide();
            motion.Draw(battle, heroRoot, hero, heroShadow, guardAura, layers, worn);
        }

        private void EnsureEnemies(int count)
        {
            while (enemyViews.Count < count)
            {
                var view = new EnemyView {
                    Body = Layer("Enemy", enemyFallback, 1),
                    Shadow = Layer("Enemy shadow", art.Shadow, 0),
                    Warning = Layer("Enemy warning", null, 2),
                    Edge = Layer("Locked attack outline", null, 8),
                    Wave = Layer("Area warning", null, 8)
                };
                view.BodyMaterial = view.Body.sharedMaterial;
                enemyViews.Add(view);
            }
        }

        private void DrawEnemy(EnemyView view, CombatEnemy enemy, float elapsedMs)
        {
            bool alive = enemy != null && enemy.IsAlive;
            view.Body.enabled = alive;
            view.Shadow.enabled = alive;
            bool warning = alive && enemy.IsWarning && enemy.CurrentAttack != null
                && !mine.ReplacesWarning(enemy) && !rift.ReplacesWarning(enemy) && !court.ReplacesWarning(enemy);
            // Flying stones are tagged circle in the definitions but ResolveArea tests a box.
            view.Wave.enabled = warning && enemy.CurrentAttack.shape != "line" && enemy.CurrentAttack.id != "thrower_stone";
            view.Edge.enabled = view.Warning.enabled = warning && !view.Wave.enabled;
            if (!alive) return;

            Vector3 feet = Position(enemy.X, enemy.Y);
            view.Pose.Read(enemy, elapsedMs);
            var sprite = monsters.Frame(view.Pose);
            view.Body.sprite = sprite ? sprite : enemyFallback;
            view.Body.transform.position = feet;
            view.Shadow.transform.position = feet;
            view.Shadow.sprite = atmosphere.Footprint(view.Pose.Boss, enemy.Definition.id);
            view.Body.sortingOrder = Mathf.RoundToInt(enemy.Y) * 3 + 1;
            float flash = enemy.FlashMs > 0 ? Mathf.Clamp01(enemy.FlashMs / 160f) : 0;
            view.Body.color = Color.Lerp(Color.white, new Color(1, .87f, .5f), flash);
            view.Body.flipX = enemy.Facing > 0;

            if (view.Wave.enabled)
            {
                var attack = enemy.CurrentAttack;
                view.Ring.Draw(view.Wave, enemy.TargetX, enemy.TargetY, attack.rangeX * .5f + 12,
                    attack.rangeDepth * .5f + 10, enemy.WarningProgress, enemy.StateDurationMs - enemy.StateMs);
                return;
            }
            if (!view.Warning.enabled) return;
            DrawWarning(view, enemy);
            // Keep a legible amber edge over light stone. The last 300 ms warm the fill
            // and light the rim, without animating the boundary away from the hit area.
            float lockIn = 1f - Mathf.Clamp01((enemy.StateDurationMs - enemy.StateMs) / 300f);
            view.Edge.color = Color.Lerp(new Color(1, .76f, .34f), new Color(1, .98f, .84f), lockIn);
            view.Warning.color = Color.Lerp(new Color(1, .86f, .58f, .86f), new Color(1, .48f, .44f),
                enemy.WarningProgress);
        }

        // A fixed, cropped foot-space outline. The moving front measures time, never range.
        // Court attacks pass their own radii and optionally a signed forward half-plane.
        internal sealed class RedRing : IDisposable
        {
            const int Steps = 256;
            readonly Color32[] palette = new Color32[Steps + 4];
            ushort[] bands;
            Sprite sprite;
            Texture2D texture;
            (float x, float y, float rx, float ry, int face) shape;
            int phase = -1, heat;

            internal void Draw(SpriteRenderer renderer, float cx, float cy, float rx, float ry,
                float progress, float remainingMs, int facing = 0)
            {
                var key = (cx, cy, rx, ry, facing);
                if (!sprite || shape != key)
                {
                    Dispose();
                    shape = key;
                    int left = Mathf.FloorToInt(Mathf.Max(BattleSimulation.Left, facing > 0 ? cx : cx - rx));
                    int top = Mathf.FloorToInt(Mathf.Max(BattleSimulation.Back, cy - ry));
                    int w = Mathf.CeilToInt(Mathf.Min(BattleSimulation.Right, facing < 0 ? cx : cx + rx)) - left;
                    int h = Mathf.CeilToInt(Mathf.Min(BattleSimulation.Front, cy + ry)) - top;
                    if (w <= 0 || h <= 0) { renderer.sprite = null; return; }
                    bands = new ushort[w * h];
                    for (int y = 0; y < h; ++y)
                    for (int x = 0; x < w; ++x)
                        bands[(h - y - 1) * w + x] = Band(left + x + .5f - cx, top + y + .5f - cy, rx, ry, facing);
                    texture = new Texture2D(w, h, TextureFormat.RGBA32, false) {
                        name = "Ember wave", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
                    sprite = Sprite.Create(texture, new Rect(0, 0, w, h), new Vector2(0, 1),
                        PixelsPerUnit, 0, SpriteMeshType.FullRect);
                    renderer.transform.position = Position(left, top);
                    renderer.sprite = sprite;
                    renderer.color = Color.white;
                    phase = -1;
                }
                // Snapshot time only: a hit stop or a paused frame produces no new upload.
                int step = Mathf.FloorToInt(Mathf.Clamp01(progress) * Steps);
                int lockIn = remainingMs < 55 ? 2 : remainingMs < 135 ? 1 : 0;
                if (step == phase && lockIn == heat) return;
                phase = step;
                heat = lockIn;
                Paint(palette, phase, heat, ry);
                var pixels = texture.GetRawTextureData<Color32>();
                for (int i = 0; i < bands.Length; ++i) pixels[i] = palette[bands[i]];
                texture.Apply(false, false);
            }

            // Pixel centres outside the precise ellipse are always transparent, including at a wall.
            static ushort Band(float dx, float dy, float rx, float ry, int facing)
            {
                float u = dx / rx, v = dy / ry;
                float d = u * u + v * v;
                if (d > 1 || dx * facing < 0) return Steps;
                float radius = Mathf.Sqrt(d);
                float edge = (1 - radius) * ry;
                if (facing != 0) edge = Mathf.Min(edge, Mathf.Abs(dx));
                if (edge < 1f) return Steps + 1;
                if (edge < 2.2f) return Steps + 2;
                if (edge < 3.5f) return Steps + 3;
                // Map the front to the live interior: a narrow cast must not appear full
                // while there is still a fifth of the wind-up left on the clock.
                return (ushort)Mathf.Min(Steps - 1, radius * ry / (ry - 3.5f) * Steps);
            }

            static void Paint(Color32[] colors, int step, int lockIn, float ry)
            {
                colors[Steps] = default;
                colors[Steps+1] = new Color32(107, 10, 34, 244);
                colors[Steps+2] = lockIn == 2 ? new Color32(255, 238, 174, 255) :
                    lockIn == 1 ? new Color32(255, 167, 77, 255) : new Color32(255, 101, 56, 255);
                colors[Steps+3] = lockIn == 2 ? new Color32(255, 92, 36, 252) : new Color32(253, 27, 22, 227);
                for (int i = 0; i < Steps; i++)
                {
                    float inset = (step - i) * (ry - 3.5f) / Steps;
                    float edge = (Steps - i) * (ry - 3.5f) / Steps;
                    colors[i] = inset < 0 || step == 0 ?
                        (edge < 2 ? new Color32(232, 10, 37, 120) :
                         edge < 4 ? new Color32(187, 10, 43, 76) : new Color32(99, 3, 34, 61)) :
                        inset < 1.3f ? (edge < 2.5f ? new Color32(255, 71, 30, 241) : new Color32(255, 153, 76, 255)) :
                        inset < 3 ? new Color32(255, 35, 25, 201) :
                        inset < 6 ? new Color32(246, 15, 35, 137) :
                        new Color32(231, 7, 32, (byte)(96 + lockIn * 14));
                }
            }

            public void Dispose()
            {
                ReleaseWarning(sprite);
                sprite = null;
                texture = null;
                bands = null;
            }
        }

        // 对齐 AdvanceAttack 和 ResolveCharge/ResolveArea。线显示整段扫掠并集，非瞬时伤害。
        private static void DrawWarning(EnemyView view, CombatEnemy enemy)
        {
            var attack = enemy.CurrentAttack;
            int direction = 0;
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
                float rx = attack.rangeX * .5f + 10;
                float ry = attack.rangeDepth * .5f + 8;
                bounds = Rect.MinMaxRect(enemy.TargetX - rx, enemy.TargetY - ry, enemy.TargetX + rx, enemy.TargetY + ry);
            }

            if (view.WarningMask && view.WarningBounds == bounds && view.Direction == direction)
                return;
            view.WarningBounds = bounds;
            view.Direction = direction;

            // 先求完整判定再裁脚底可达区；不能把贴墙椭圆缩小或移心。
            int left = Mathf.FloorToInt(Mathf.Max(bounds.xMin, BattleSimulation.Left));
            int top = Mathf.FloorToInt(Mathf.Max(bounds.yMin, BattleSimulation.Back));
            int width = Mathf.CeilToInt(Mathf.Min(bounds.xMax, BattleSimulation.Right)) - left;
            int height = Mathf.CeilToInt(Mathf.Min(bounds.yMax, BattleSimulation.Front)) - top;
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = "Enemy warning mask", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            var edge = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = "Locked attack outline", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            var outline = edge.GetRawTextureData<Color32>();
            var pixels = texture.GetRawTextureData<Color32>();
            Vector2 center = bounds.center;
            float rxPx = bounds.width * .5f, ryPx = bounds.height * .5f;
            for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
            {
                float dx = x + .5f + left - center.x, dy = Mathf.Abs(y + .5f + top - center.y);
                float u = dx / rxPx, v = dy / ryPx;
                float distance = Mathf.Max(Mathf.Abs(u), v);
                float inset = Mathf.Min(rxPx - Mathf.Abs(dx), ryPx - dy);
                // Broken chevrons read as travel rather than a second collision edge.
                float guide = direction != 0 && dy < 11
                    ? Mathf.Abs((rxPx - direction * dx) % 38 - 8 - dy) : float.MaxValue;
                // Draw the bright guides and their dark keyline above all fills, below actors.
                int index = (height - y - 1) * width + x;
                outline[index] = distance > 1 ? default : inset < 4
                    ? (inset < 1 || inset >= 3 ? new Color32(63, 36, 56, 246) : new Color32(255, 255, 255, 255))
                    : guide < 2 ? new Color32(255, 244, 204, 248)
                    : guide < 3 ? new Color32(77, 44, 46, 234) : default;
                pixels[index] = distance > 1 ? default : new Color32(255, 115, 94, 92);
            }
            texture.Apply(false, true);
            ReleaseWarning(view.WarningMask);
            view.Warning.sprite = view.WarningMask = Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(0, 1),
                PixelsPerUnit, 0, SpriteMeshType.FullRect);
            edge.Apply(false, true);
            ReleaseWarning(view.WarningOutline);
            view.Edge.sprite = view.WarningOutline = Sprite.Create(edge, new Rect(0, 0, width, height), new Vector2(0, 1),
                PixelsPerUnit, 0, SpriteMeshType.FullRect);
            view.Edge.transform.position = view.Warning.transform.position = Position(left, top);
        }

        private static void ReleaseWarning(Sprite marker)
        {
            if (!marker) return;
            Object.Destroy(marker.texture);
            Object.Destroy(marker);
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            mine.Dispose(); rift.Dispose(); court.Dispose();
            atmosphere.Dispose();
            art.Dispose();
            foreach (var view in enemyViews)
            {
                view.Ring.Dispose();
                ReleaseWarning(view.WarningMask);
                ReleaseWarning(view.WarningOutline);
            }
            silhouette.Dispose();
            layers.Dispose();
            summoner?.Dispose(); monsterFx.Dispose(); motion.Dispose(); monsters.Dispose(); scenery.Dispose();
            chapterFx.Dispose();
            if (root) Object.Destroy(root.gameObject);
        }
    }
}
