using System.Collections.Generic;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // Visual-only. All clocks sample the 120 Hz simulation, including a paused or retried room.
    internal sealed class SummonArt
    {
        readonly Dictionary<string, Texture2D> textures = new Dictionary<string, Texture2D>();
        readonly Dictionary<(string, int), Sprite> sprites = new Dictionary<(string, int), Sprite>();
        readonly SpriteRenderer[] layers = new SpriteRenderer[8];
        static readonly string[] pets = { "ember", "mist", "stone" };
        static readonly int[] offset = { 75, -75, -58 }, lane = { -8, -42, 16 };
        readonly float[] travelled = new float[3];
        long run;
        int lastAge, stepStart, facing, turnStart, turnLength, turnBase;
        bool walking;
        float previousX, previousY;

        internal SummonArt(Transform root)
        {
            for (int i = 0; i < layers.Length; ++i)
            {
                var node = new GameObject("Summon " + i);
                node.transform.SetParent(root, false);
                layers[i] = node.AddComponent<SpriteRenderer>();
            }
        }

        Sprite Frame(string path, int slot, int w = 64, int h = 64, float ground = 56, float ppu = 16)
        {
            var key = (path, slot);
            if (sprites.TryGetValue(key, out var sprite)) return sprite;
            if (!textures.TryGetValue(path, out var sheet))
                textures[path] = sheet = Resources.Load<Texture2D>("P4/" + path);
            if (!sheet || sheet.width % w != 0 || sheet.height % h != 0) return null;
            int cols = sheet.width / w;
            if (slot < 0 || slot >= cols * (sheet.height / h)) return null;
            var rect = new Rect(slot % cols * w, sheet.height - (slot / cols + 1) * h, w, h);
            return sprites[key] = Sprite.Create(sheet, rect, new Vector2(.5f, 1 - ground / h), ppu, 0, SpriteMeshType.FullRect);
        }

        void Place(int i, Sprite sprite, float x, float y, int z, bool left)
        {
            var layer = layers[i];
            layer.enabled = sprite != null;
            layer.sprite = sprite;
            layer.flipX = left;
            layer.transform.localPosition = CombatSliceView.Position(x, y);
            layer.sortingOrder = z;
        }

        Sprite Ground(BattleSimulation b, SpriteRenderer body, int z)
        {
            var s = b.Summon;
            bool left = b.Facing < 0;
            int age = s.Age;
            if (walking != b.Walking || facing != b.Facing)
            {
                bool turn = facing != b.Facing && walking && b.Walking;
                walking = b.Walking; facing = b.Facing; stepStart = turnStart = age;
                turnBase = turn ? (left ? 46 : 55) : (left ? (walking ? 28 : 32) : (walking ? 0 : 9));
                turnLength = turn || !left ? 9 : 4;
            }
            int t = (age - stepStart) / 12;
            // Short bridges are sampled faster in combat; they never move the collision anchor.
            int bridge = (age - turnStart) / 4;
            string sheet;
            int frame;
            if (bridge < turnLength) { sheet = "bridge"; frame = turnBase + bridge; }
            else if (!walking) { sheet = "idle"; frame = t % 60; }
            else if (t >= 8 && t < 13) { sheet = "bridge"; frame = (left ? 36 : 18) + t - 8; }
            else { sheet = "motion"; frame = (left ? 8 : 0) + (t >= 13 ? 16 : 0) + (t >= 13 ? t - 13 : t) % 8; }

            Sprite Read(string key) => Frame("J38/" + key, frame, 256, 192, 179.5f, 32);
            var sprite = Read(sheet);
            if (!sprite) return walking ? Frame("mageart/walk", age / 12 % 6) : Frame("mageart/hero", age / 24 % 4);
            // J38's left stop returns to the same three-quarter idle; do not mirror the key hand.
            body.flipX = false;
            string prefix = sheet == "motion" ? "" : sheet + "-";
            Place(3, Read(prefix + "spirit"), b.X, b.Y, z - 1, body.flipX);
            Place(4, Read(prefix + "fx"), b.X, b.Y, z + 1, body.flipX);
            return sprite;
        }

        internal void Draw(BattleSimulation b, Transform root, SpriteRenderer body, SpriteRenderer shadow)
        {
            var s = b.Summon;
            Hide();
            if (run != s.RunId)
            {
                run = s.RunId; previousX = b.X; previousY = b.Y;
                facing = b.Facing; walking = false; stepStart = turnStart = lastAge = turnLength = 0;
                System.Array.Clear(travelled, 0, travelled.Length);
            }
            int z = Mathf.RoundToInt(b.Y) * 3 + 2;
            float y = b.Y - b.JumpHeight;
            bool left = b.Facing < 0;
            root.position = CombatSliceView.Position(b.X, y);
            root.localScale = Vector3.one; root.localRotation = Quaternion.identity;
            shadow.enabled = true; shadow.transform.position = CombatSliceView.Position(b.X, b.Y);
            body.flipX = left; body.sortingOrder = z;
            body.color = s.Phased ? new Color(.6f,.88f,1,.45f) : Color.white;
            int phase = (SummonPact.BlinkTime - s.Blink) * 8 / SummonPact.BlinkTime;
            if (b.HurtMs > 0 || b.Hp <= 0) body.sprite = Frame("mageart/hurt", Mathf.Clamp((int)((360-b.HurtMs)/120),0,2));
            else if (s.Blink > 0) body.sprite = Frame("mobility/mage", 8 + phase);
            else if (b.IsJumping) body.sprite = Frame("mobility/mage", Mathf.Clamp((int)(b.HeroFlightMs / 70),0,7));
            else if (s.Cast > 0) body.sprite = Frame("mageart/cast", (60 - s.Cast) / 10);
            else body.sprite = Ground(b, body, z);

            Sprite Wind(int index) => Frame("mobility/wind", index, 80, 80, 68);
            if (s.Blink > 0)
            {
                Place(5, Wind(8 + phase), s.FromX, s.FromY, z - 1, left);
                Place(6, Wind(16 + phase), s.ToX, s.ToY, z + 1, left);
            }
            else if (b.WindTicks > 0 || b.Windborne) Place(5, Wind(s.Age / 6 % 8), b.X, y, z - 1, left);
            if (s.Ward > 0) Place(7, Wind(24 + s.Age / 6 % 8), b.X, y, z + 1, left);

            float delta = Vector2.Distance(new Vector2(previousX, previousY), new Vector2(b.X,b.Y));
            for (int i = 0; i < 3; ++i)
            {
                if (!s.IsActive(i)) { travelled[i] = 0; continue; }
                if (s.Age != lastAge && s.Blink == 0 && b.Walking) travelled[i] += delta;
                bool move = b.Walking && s.Blink == 0;
                int attack = s.Attack[i];
                string name = pets[i];
                string extra = "familiar_motion/" + name;
                Sprite frame;
                if (s.Burst > 0) frame = Frame(extra, 8 + Mathf.Min(7, (50 - s.Burst) / 6), ppu: 64f/3);
                else if (attack > 32) frame = Frame("familiar/" + name, 8 + (62-attack)*8/30, ppu: 64f/3);
                else if (move) frame = Frame(extra, (int)(travelled[i] / (i == 2 ? 4.5f : 6)) % 8, ppu: 64f/3);
                else if (attack > 0) frame = Frame(extra, 16 + (32-attack)/4, ppu: 64f/3);
                else frame = Frame("familiar/" + name, s.Age/15%8, ppu: 64f/3);
                float x = b.X + b.Facing * (offset[i] + (attack > 32 ? attack - 32 : 0));
                // Reflect the formation instead of stacking followers on the owner at the room edge.
                if (x < 32 || x > BattleSimulation.Width - 32) x = 2 * b.X - x;
                Place(i, frame, x, b.Y + lane[i], z + (i == 2 ? 2 : -2), left);
            }
            lastAge = s.Age; previousX = b.X; previousY = b.Y;
        }

        internal void Hide() { foreach (var renderer in layers) renderer.enabled = false; }
        internal void Dispose()
        {
            foreach (var sprite in sprites.Values) if (sprite) Object.Destroy(sprite);
            sprites.Clear(); textures.Clear();
        }
    }
}
