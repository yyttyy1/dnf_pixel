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
        private Font font;
        private bool disposed;

        private sealed class Marker
        {
            public SpriteRenderer Water, Panel, Meter;
            public TextMesh Caption;
            public float X, Y;
            public EnemyAttackDefinition Attack;
        }

        public RiftCues(Transform root) { this.root = root; }

        private static bool WaterTell(CombatEnemy enemy)
        {
            if (enemy == null || !enemy.IsAlive || !enemy.IsWarning) return false;
            string id = enemy.CurrentAttack?.id;
            return id == "rift_ebb" || id == "rift_flood" || id == "rift_reflux";
        }

        public bool ReplacesWarning(CombatEnemy enemy)
        {
            if (enemies == null || !WaterTell(enemy)) return false;
            int i = Array.IndexOf(enemies, enemy);
            return i >= 0 && markers[i].Water.enabled;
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
                mark.Water.enabled = water;
                if (water)
                {
                    DrawWater(battle, enemy, mark);
                    Show(mark, enemy, enemy.IsInterruptible ? "汲能 · 可破" : "汲能 · 避开",
                        new Color32(255, 218, 108, 255), enemy.WarningProgress);
                }
                else if (enemy.IsAlive && enemy.IsWarning && enemy.CurrentAttack?.id == "rift_flash")
                    Show(mark, enemy, "青闪 · 不可破", new Color32(125, 241, 255, 255), enemy.WarningProgress);
                else if (enemy.IsAlive && enemy.State == EnemyState.Staggered)
                    // A phase change also produces Staggered: show the opening, never claim a refund or a hit.
                    Show(mark, enemy, "破绽 · 追击", new Color32(149, 255, 170, 255), enemy.StateProgress);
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
            if (!font) font = Font.CreateDynamicFontFromOSFont(
                new[] { "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Arial" }, 18);
            enemies = battle.Enemies;
            markers = new Marker[enemies.Length];
            for (int i = 0; i < enemies.Length; ++i)
                markers[i] = new Marker {
                    Water = Layer("Rift water", 1, null),
                    Panel = Layer("Rift tell", 2110, block),
                    Meter = Layer("Rift time", 2111, block),
                    Caption = Text("Rift caption", 2112)
                };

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
            bank.text = "干岸 · 仅免汲能";
        }

        private static void Show(Marker mark, CombatEnemy enemy, string text, Color32 color, float progress)
        {
            const int width = 126;
            float x = Mathf.Clamp(enemy.X, BattleSimulation.Left, BattleSimulation.Right);
            float y = enemy.Y - (enemy.Definition.kind == "boss" ? 110 : 92);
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
            mark.Water.color = Color.Lerp(Color.white, new Color(1, .55f, .53f), enemy.WarningProgress);
            if (mark.Attack == attack && mark.X == enemy.TargetX && mark.Y == enemy.TargetY) return;
            mark.Attack = attack;
            mark.X = enemy.TargetX;
            mark.Y = enemy.TargetY;
            // ResolveRiftArea uses the raw radii. Crop the texture, never recenter or shrink the ellipse.
            float rx = attack.rangeX * .5f, ry = attack.rangeDepth * .5f;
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
                    if (d > 1) continue;
                    bool rim = edge || x < 3 || x >= w - 3 || (1 - Mathf.Sqrt(d)) * ry < 3;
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
            Release(block);
            if (font) Object.Destroy(font);
        }
    }
}
