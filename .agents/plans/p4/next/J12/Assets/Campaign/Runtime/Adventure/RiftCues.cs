using System;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;
using static DnfPixel.Adventure.CombatSliceView;

namespace DnfPixel.Adventure
{
    // Read only. Draw before the generic enemy pass so only a visible replacement suppresses it.
    internal sealed class RiftCues : IDisposable
    {
        private const int Ppu = 32;
        private readonly Transform root;
        private Transform room;
        private CombatEnemy[] enemies;
        private Marker[] markers;
        private Sprite block;
        private Sprite[] surge;
        private Font font;
        private bool disposed;

        private sealed class Marker
        {
            public SpriteRenderer Water, Panel, Meter, Spray;
            public SpriteRenderer Lure;
            public SpriteRenderer[] Trail;
            public bool Stamp;
            public TextMesh Caption;
            public float X, Y;
            public EnemyAttackDefinition Attack;
        }

        public RiftCues(Transform root) { this.root = root; }

        private static bool WaterTell(CombatEnemy enemy)
        {
            // Keep the last mask until the actual pulse, one tick after the state switches.
            if (enemy == null || !enemy.IsAlive || !(enemy.IsWarning || enemy.IsAttacking && !enemy.AttackResolved)) return false;
            string id = enemy.CurrentAttack?.id;
            return id == "rift_ebb" || id == "rift_flood" || id == "rift_reflux";
        }

        public bool ReplacesWarning(CombatEnemy enemy)
        {
            if (enemies == null || !WaterTell(enemy)) return false;
            int i = Array.IndexOf(enemies, enemy);
            return i >= 0 && (markers[i].Water.enabled || markers[i].Lure != null && markers[i].Lure.enabled);
        }

        public void Draw(BattleSimulation battle, bool stopped)
        {
            if (disposed) return;
            if (battle == null || !battle.RoomActive || !battle.EncounterId.StartsWith("C3-", StringComparison.Ordinal))
            {
                Clear();
                return;
            }
            // RetryRoom replaces the array even for the same room, route and simulation.
            if (enemies != battle.Enemies)
            {
                Clear();
                Begin(battle);
            }
            // No separate timer. Paused draws reproduce the same snapshot, including a new room at t=0.
            for (int i = 0; i < enemies.Length; ++i)
            {
                var enemy = enemies[i];
                var mark = markers[i];
                bool water = WaterTell(enemy);
                bool gate = enemy.Definition.id == "rift_lockmaster";
                bool stamp = gate && battle.RiftStamp;
                DrawSurge(battle, enemy, mark.Spray, gate);
                // While the aim follows the player only a dotted outline is shown.
                // Bake the exact, shore-clipped hazard once after it stops moving.
                mark.Water.enabled = water && (!stamp || battle.RiftSealed);
                if (gate) DrawSeal(battle, enemy, mark, water);
                if (water)
                {
                    if (mark.Water.enabled) DrawWater(battle, enemy, mark);
                    bool ready = gate && (battle.RiftSealed ? battle.RiftCounterReady : battle.RiftLinked);
                    string label = enemy.CurrentAttack.id == "rift_flood" ? "深潮 · 可破" : "浅潮 · 可破";
                    float progress = enemy.IsWarning ? enemy.WarningProgress : 1;
                    if (gate)
                    {
                        if (!battle.RiftSealed) label = ready ? (stamp ? "罩住 · 等锁" : "站稳 · 等锁") : stamp ? "引印 · 近身" : "绕背 · 金框";
                        else if (ready) label = "反流已成";
                        else if (battle.OnDryBank(battle.Y) && !battle.RiftLinked) label = "已到干岸";
                        else if (stamp) label = battle.RiftEscaped ? "脱离 · 未中" : "印定 · 出圈";
                        else label = battle.OnDryBank(battle.Y) ? "已到干岸" : "急撤 · 干岸";
                        if (enemy.IsWarning) progress = battle.RiftSealed ? (enemy.StateMs - battle.RiftSealAt) /
                            (enemy.StateDurationMs - battle.RiftSealAt) : enemy.StateMs / battle.RiftSealAt;
                    }
                    Show(mark, enemy, label, ready ? new Color32(136, 250, 206, 255) :
                        gate && battle.RiftSealed ? new Color32(255, 151, 124, 255) : new Color32(255, 218, 108, 255), progress);
                }
                else if (enemy.IsAlive && enemy.IsWarning && enemy.CurrentAttack?.id == "rift_flash")
                    Show(mark, enemy, enemy.Phase == 2 ? "飞潮 · 撤离" : "青闪 · 不可破", new Color32(125, 241, 255, 255), enemy.WarningProgress);
                else if (enemy.IsAlive && enemy.IsWarning && enemy.CurrentAttack?.id == "rift_hammer")
                    Show(mark, enemy, "突槌 · 让线", new Color32(255, 178, 121, 255), enemy.WarningProgress);
                else if (enemy.IsAlive && enemy.State == EnemyState.Staggered)
                    // A phase change also produces Staggered: show the opening, never claim a refund or a hit.
                    Show(mark, enemy, gate && battle.RiftRebounded ? "潮反 · 追击" : "破绽 · 追击", new Color32(149, 255, 170, 255), enemy.StateProgress);
                else
                {
                    mark.Panel.enabled = mark.Meter.enabled = false;
                    mark.Caption.gameObject.SetActive(false);
                }
            }
        }

        private void Begin(BattleSimulation battle)
        {
            room = new GameObject("Rift cues").transform;
            room.SetParent(root, false);
            if (!block) block = Pixels(1, 1, new[] { new Color32(255, 255, 255, 255) });
            if (surge == null)
            {
                // 12 visible frames at 20 fps; the export ends in a transparent 13th cell.
                var atlas = Resources.Load<Texture2D>("P4/beast3/rift-surge");
                surge = new Sprite[12];
                if (atlas && atlas.width == 576 && atlas.height == 480)
                    for (int i = 0; i < surge.Length; ++i)
                        surge[i] = Sprite.Create(atlas, new Rect(i % 3 * 192, 384 - i / 3 * 96, 192, 96),
                            new Vector2(.5f, 18f / 96), Ppu, 0, SpriteMeshType.FullRect);
            }
            if (!font) font = Font.CreateDynamicFontFromOSFont(
                new[] { "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Arial" }, 18);
            enemies = battle.Enemies;
            markers = new Marker[enemies.Length];
            for (int i = 0; i < enemies.Length; ++i)
            {
                markers[i] = new Marker {
                    Water = Layer("Rift water", 1, null),
                    Spray = Layer("Rift spray", 1840, null),
                    Panel = Layer("Rift tell", 2110, block),
                    Meter = Layer("Rift time", 2111, block),
                    Caption = Text("Rift caption", 2112)
                };
                if (enemies[i].Definition.id != "rift_lockmaster") continue;
                markers[i].Lure = Layer("Rift seal", 5, block);
                markers[i].Trail = new SpriteRenderer[48];
                for (int j = 0; j < markers[i].Trail.Length; j++)
                    markers[i].Trail[j] = Layer("Rift current", 2010, block);
            }

            // Match OnDryBank's inclusive foot boundary. This strip stays below all charge and flash masks.
            if (battle.RiftBranch == null) return;
            bool back = battle.OnDryBank(BattleSimulation.Back);
            float depth = BattleSimulation.RiftBankDepth;
            float top = back ? BattleSimulation.Back : BattleSimulation.Front - depth;
            float width = BattleSimulation.Right - BattleSimulation.Left;
            RectLayer(Layer("Rift bank", -6, block), BattleSimulation.Left, top, width, depth,
                new Color32(44, 147, 102, 110));
            RectLayer(Layer("Rift bank edge", -5, block), BattleSimulation.Left, back ? top + depth - 2 : top,
                width, 2, new Color32(167, 255, 174, 240));
            float x = BattleSimulation.Right - 84, y = top + depth / 2;
            RectLayer(Layer("Rift bank key", -4, block), x - 78, y - 12, 156, 24, new Color32(19, 53, 52, 238));
            var bank = Text("Rift bank caption", -3);
            bank.transform.position = Position(x, y);
            bank.color = new Color32(182, 255, 190, 255);
            bank.text = back ? "上岸 · 仅免汲能" : "下岸 · 仅免汲能";
        }

        private void DrawSurge(BattleSimulation b, CombatEnemy e, SpriteRenderer view, bool boss)
        {
            view.enabled = false;
            if (!e.IsAlive || !surge[0]) return;
            bool rebound = boss && e.State == EnemyState.Staggered && b.RiftRebounded;
            if (!rebound && e.State != EnemyState.Recovering && (!e.IsAttacking || !e.AttackResolved)) return;
            bool hammer = e.Definition.id == "rift_warden";
            bool flash = boss && e.AttackSequence % 2 == 1;
            // Water and landings explode on contact. The ram leaves a wake when it brakes.
            if (hammer && e.IsAttacking) return;
            float age = e.StateMs;
            if (!hammer && !rebound)
            {
                if (e.State == EnemyState.Recovering)
                    foreach (var attack in e.Attacks)
                        if (attack.recoveryMs == e.StateDurationMs) { age += attack.activeMs; break; }
                age = Mathf.Max(0, age - BattleSimulation.TickMs);
            }
            int frame = (int)(age / 50);
            if (frame >= surge.Length) return;
            bool atTarget = boss && !rebound && (flash || b.RiftStamp);
            view.enabled = true;
            view.sprite = surge[frame];
            view.transform.position = Position(atTarget ? e.TargetX : e.X, (atTarget ? e.TargetY : e.Y) - 5);
            float scale = rebound ? 1.25f : boss ? 1 : hammer ? .65f : .8f;
            view.transform.localScale = new Vector3(scale, scale, 1);
            view.color = rebound ? new Color32(128, 255, 173, 255) : flash || hammer ? new Color32(255, 255, 255, 255) :
                new Color32(226, 154, 255, 255);
        }

        private static void DrawSeal(BattleSimulation b, CombatEnemy boss, Marker mark, bool water)
        {
            mark.Lure.enabled = water;
            foreach (var dot in mark.Trail) dot.enabled = false;
            if (!water) return;
            var gold = new Color32(255, 200, 73, 255);
            var linked = new Color32(117, 255, 207, 255);
            var danger = new Color32(255, 125, 97, 255);
            Color32 hue = b.RiftLinked ? linked : gold;
            if (b.RiftStamp)
            {
                if (b.RiftSealed) hue = danger;
                RectLayer(mark.Lure, b.RiftAimX - 5, b.RiftAimY - 5, 10, 10, hue);
                for (int i = 0; i < mark.Trail.Length; i++)
                {
                    double a = i * 2 * Math.PI / mark.Trail.Length;
                    float x = b.RiftAimX + (float)Math.Cos(a) * BattleSimulation.RiftStampX;
                    float y = b.RiftAimY + (float)Math.Sin(a) * BattleSimulation.RiftStampY;
                    if (x < BattleSimulation.Left || x > BattleSimulation.Right || y < BattleSimulation.Back || y > BattleSimulation.Front) continue;
                    mark.Trail[i].enabled = true;
                    // The bank clips only the damage fill. Keep a thin boundary there
                    // so the player can see how far to walk for the separate counter.
                    bool bank = b.RiftSealed && b.OnDryBank(y);
                    RectLayer(mark.Trail[i], x - 2, y - 2, 5, bank ? 3 : 5,
                        bank ? new Color32(255, 239, 172, 255) : hue);
                }
                return;
            }

            float x0 = b.RiftApproachSide > 0 ? boss.X - BattleSimulation.RiftCrossMax : boss.X + BattleSimulation.RiftCrossMin;
            float left = Math.Max(BattleSimulation.Left, x0);
            float right = Math.Min(BattleSimulation.Right, x0 + BattleSimulation.RiftCrossMax - BattleSimulation.RiftCrossMin);
            float top = Math.Max(BattleSimulation.Back, boss.Y - BattleSimulation.RiftCrossDepth);
            float bottom = Math.Min(BattleSimulation.Front, boss.Y + BattleSimulation.RiftCrossDepth);
            if (b.RiftSealed && !b.RiftLinked) { mark.Lure.enabled = false; return; }
            RectLayer(mark.Lure, left, top, right - left, bottom - top, new Color32(hue.r, hue.g, hue.b, 110));
            for (int i = 0; i < 32; i++)
            {
                float t = (i % 8) / 8f;
                float x = i < 16 ? left + t * (right - left) : i < 24 ? left : right;
                float y = i < 16 ? (i < 8 ? top : bottom) : top + t * (bottom - top);
                mark.Trail[i].enabled = true;
                RectLayer(mark.Trail[i], x - 2, y - 2, 5, 5, hue);
            }
        }

        private static void Show(Marker mark, CombatEnemy enemy, string text, Color32 color, float progress)
        {
            const int width = 126;
            float x = Mathf.Clamp(enemy.X, BattleSimulation.Left, BattleSimulation.Right);
            float y = enemy.Y - (enemy.Definition.kind == "boss" ? 210 : 125);
            // The warden can charge directly across a post. Keep the two timers apart.
            if (enemy.Definition.id == "rift_warden") y = Mathf.Min(y, BattleSimulation.Back - 110);
            mark.Panel.enabled = mark.Meter.enabled = true;
            mark.Caption.gameObject.SetActive(true);
            RectLayer(mark.Panel, x - width / 2, y - 13, width, 29, new Color32(19, 27, 50, 242));
            RectLayer(mark.Meter, x - width / 2, y + 12, Mathf.CeilToInt(width * (1 - progress)), 4, color);
            mark.Caption.transform.position = Position(x, y - 1);
            mark.Caption.color = color;
            if (mark.Caption.text != text) mark.Caption.text = text;
        }

        private static void DrawWater(BattleSimulation battle, CombatEnemy enemy, Marker mark)
        {
            var attack = enemy.CurrentAttack;
            mark.Water.color = Color.Lerp(Color.white, new Color(1, .55f, .53f), enemy.IsWarning ? enemy.WarningProgress : 1);
            bool stamp = battle.RiftStamp && attack.id == "rift_reflux";
            if (mark.Attack == attack && mark.X == enemy.TargetX && mark.Y == enemy.TargetY && mark.Stamp == stamp) return;
            mark.Stamp = stamp;
            mark.Attack = attack;
            mark.X = enemy.TargetX;
            mark.Y = enemy.TargetY;
            // ResolveRiftArea uses the raw radii. Crop the texture, never recenter or shrink the ellipse.
            float rx = stamp ? BattleSimulation.RiftStampX : attack.rangeX * .5f;
            float ry = stamp ? BattleSimulation.RiftStampY : attack.rangeDepth * .5f;
            bool full = !stamp && attack.id == "rift_reflux";
            int left = Mathf.FloorToInt(Mathf.Max(BattleSimulation.Left, mark.X - rx));
            int top = Mathf.FloorToInt(Mathf.Max(BattleSimulation.Back, mark.Y - ry));
            int w = Mathf.CeilToInt(Mathf.Min(BattleSimulation.Right, mark.X + rx)) - left;
            int h = Mathf.CeilToInt(Mathf.Min(BattleSimulation.Front, mark.Y + ry)) - top;
            var data = new Color32[w * h];
            for (int y = 0; y < h; ++y)
            {
                float py = top + y + .5f;
                if (battle.OnDryBank(py)) continue;
                float dy = (py - mark.Y) / ry;
                bool edge = y < 3 || y >= h - 3 || battle.OnDryBank(py - 3) || battle.OnDryBank(py + 3);
                for (int x = 0; x < w; ++x)
                {
                    float dx = (left + x + .5f - mark.X) / rx;
                    float d = dx * dx + dy * dy;
                    if (!full && d > 1) continue;
                    bool rim = edge || x < 3 || x >= w - 3 || (!full && (1 - Mathf.Sqrt(d)) * ry < 3);
                    data[(h - 1 - y) * w + x] = rim ? new Color32(255, 229, 173, 255)
                        : (left + x + top + y) % 24 < 3 ? new Color32(170, 142, 249, 146)
                        : new Color32(84, 83, 213, 89);
                }
            }
            Release(mark.Water.sprite);
            mark.Water.sprite = Pixels(w, h, data);
            mark.Water.transform.position = Position(left, top);
        }

        private static Sprite Pixels(int w, int h, Color32[] data)
        {
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false) {
                filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            tex.SetPixels32(data);
            tex.Apply(false, true);
            return Sprite.Create(tex, new Rect(0, 0, w, h), new Vector2(0, 1), Ppu, 0, SpriteMeshType.FullRect);
        }

        private SpriteRenderer Layer(string name, int order, Sprite sprite)
        {
            var layer = new GameObject(name).AddComponent<SpriteRenderer>();
            layer.transform.SetParent(room, false);
            layer.sortingOrder = order;
            layer.sprite = sprite;
            return layer;
        }

        private static void RectLayer(SpriteRenderer layer, float x, float y, float w, float h, Color32 color)
        {
            layer.transform.position = Position(x, y);
            layer.transform.localScale = new Vector3(w, h, 1);
            layer.color = color;
        }

        private TextMesh Text(string name, int order)
        {
            var text = new GameObject(name).AddComponent<TextMesh>();
            text.transform.SetParent(room, false);
            text.font = font;
            text.fontSize = 18;
            text.characterSize = 10f / Ppu;
            text.anchor = TextAnchor.MiddleCenter;
            text.alignment = TextAlignment.Center;
            var mesh = text.GetComponent<MeshRenderer>();
            mesh.sharedMaterial = font.material;
            mesh.sortingOrder = order;
            return text;
        }

        private static void Release(Sprite sprite)
        {
            if (!sprite) return;
            Object.Destroy(sprite.texture);
            Object.Destroy(sprite);
        }

        public void Clear()
        {
            if (room)
            {
                room.gameObject.SetActive(false);
                Object.Destroy(room.gameObject);
            }
            if (markers != null) foreach (var mark in markers) Release(mark.Water.sprite);
            room = null;
            markers = null;
            enemies = null;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Clear();
            if (surge != null) foreach (var sprite in surge) if (sprite) Object.Destroy(sprite);
            Release(block);
            if (font) Object.Destroy(font);
        }
    }
}
