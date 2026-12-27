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
        private readonly Sprite actor;
        private readonly Sprite enemyFallback;
        private readonly BattleHeroArt motion = new BattleHeroArt();
        private readonly BattleEnemyArt monsters = new BattleEnemyArt();
        private readonly BattleScenery scenery = new BattleScenery();
        private readonly MonsterSkillFx monsterFx;
        private readonly SpriteRenderer background, heroShadow, sweep, guardAura;
        private readonly Transform heroRoot;
        private readonly SpriteRenderer hero;
        private readonly HeroIdle idle;
        private readonly Animator animator;
        private readonly List<EnemyView> enemyViews = new List<EnemyView>();
        public Sprite Portrait { get; }

        private sealed class EnemyView
        {
            public SpriteRenderer Body, Shadow, Warning;
            public Rect WarningBounds;
            public int Direction;
            public bool Ellipse;
            public readonly EnemyPose Pose = new EnemyPose();
        }

        public CombatSliceView(GameObject heroPrefab, Sprite backdrop, Sprite enemySprite)
        {
            mine = new MineCues(root);
            rift = new RiftCues(root);
            court = new CourtCues(root);
            monsterFx = new MonsterSkillFx(root);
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
            actor = hero.sprite;
            Portrait = actor;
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

        public void Draw(BattleSimulation battle, bool stopped)
        {
            mine.Draw(battle, stopped);
            rift.Draw(battle, stopped);
            court.Draw(battle, stopped);
            DrawHero(battle, stopped);
            EnsureEnemies(battle.Enemies.Length);
            for (int i = 0; i < enemyViews.Count; i++)
            {
                bool active = i < battle.Enemies.Length;
                DrawEnemy(enemyViews[i], active ? battle.Enemies[i] : null, battle.ElapsedMs);
            }
            monsterFx.Draw(battle, stopped);
        }

        public void SetVisible(bool visible)
        {
            if (!visible) { mine.Clear(); rift.Clear(); court.Clear(); monsterFx.Clear(); }
            if (root != null && root.gameObject.activeSelf != visible) root.gameObject.SetActive(visible);
        }

        public void SetBackdrop(Sprite replacement)
        {
            if (background == null || background.sprite == replacement) return;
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
        }

        private void DrawHero(BattleSimulation battle, bool stopped)
        {
            if (motion.Available)
            {
                if (idle) idle.enabled = false;
                if (animator) animator.enabled = false;
                motion.Draw(battle, heroRoot, hero, heroShadow, sweep, guardAura);
                return;
            }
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
                    Body = Layer("Enemy", enemyFallback, 1),
                    Shadow = Layer("Enemy shadow", art.Shadow, 0),
                    Warning = Layer("Enemy warning", null, 2)
                };
                enemyViews.Add(view);
            }
        }

        private void DrawEnemy(EnemyView view, CombatEnemy enemy, float elapsedMs)
        {
            bool alive = enemy != null && enemy.IsAlive;
            view.Body.enabled = alive;
            view.Shadow.enabled = alive;
            view.Warning.enabled = alive && enemy.IsWarning && enemy.CurrentAttack != null
                && !mine.ReplacesWarning(enemy) && !rift.ReplacesWarning(enemy) && !court.ReplacesWarning(enemy);
            if (!alive) return;

            Vector3 feet = Position(enemy.X, enemy.Y);
            view.Pose.Read(enemy, elapsedMs);
            var sprite = monsters.Frame(view.Pose);
            view.Body.sprite = sprite ? sprite : enemyFallback;
            view.Body.transform.position = feet;
            view.Shadow.transform.position = feet;
            view.Shadow.transform.localScale = enemy.Definition.kind == "boss" ? new Vector3(1.6f, 1.35f, 1) : Vector3.one;
            view.Body.sortingOrder = Mathf.RoundToInt(enemy.Y) * 3 + 1;
            float flash = enemy.FlashMs > 0 ? Mathf.Clamp01(enemy.FlashMs / 160f) : 0;
            view.Body.color = Color.Lerp(Color.white, new Color(1, .87f, .5f), flash);
            view.Body.flipX = enemy.Facing > 0;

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
            mine.Dispose(); rift.Dispose(); court.Dispose();
            art.Dispose();
            foreach (var view in enemyViews) ReleaseWarning(view.Warning.sprite);
            monsterFx.Dispose(); motion.Dispose(); monsters.Dispose(); scenery.Dispose();
            if (root) Object.Destroy(root.gameObject);
        }
    }
}
