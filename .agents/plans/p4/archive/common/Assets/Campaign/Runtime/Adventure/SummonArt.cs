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
        int lastAge, facing, turnStart, turnLength, turnBase;
        bool walking;
        float previousX, previousY, stride;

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

        // Bridge endpoints duplicate a loop pose. Hold it on the new page, never on both.
        internal static (string sheet, int frame) GroundFrame(int ticks, int turnBase, int turnLength, bool left, bool walking)
        {
            const int bridgeTicks = 4, strideTicks = 12;
            int intro = System.Math.Max(0, turnLength - 1) * bridgeTicks;
            if (ticks < intro) return ("bridge", turnBase + ticks / bridgeTicks);
            int step = (ticks - intro) / strideTicks;
            if (!walking) return ("idle", step % 60);

            // Right start ends at walk 1; left start and turns land on a planted foot.
            int support = left ? 0 : 4;
            bool rightStart = !left && turnBase == 0;
            int first = rightStart ? 1 : support;
            int accelerate = rightStart ? 3 : 8;
            if (step <= accelerate) return ("motion", (left ? 8 : 0) + (first + step) % 8);
            int phase = step - accelerate;
            if (phase < 4) return ("bridge", (left ? 36 : 18) + phase);
            return ("motion", (left ? 24 : 16) + ((left ? 4 : 0) + phase - 4) % 8);
        }

        (string sheet, int frame) Ground(BattleSimulation b)
        {
            var s = b.Summon;
            bool left = b.Facing < 0;
            int age = s.Age;
            if (walking != b.Walking || facing != b.Facing)
            {
                bool turn = facing != b.Facing && walking && b.Walking;
                walking = b.Walking; facing = b.Facing; turnStart = age;
                turnBase = turn ? (left ? 46 : 55) : (left ? (walking ? 28 : 32) : (walking ? 0 : 9));
                turnLength = turn || !left ? 9 : 4;
            }
            var (sheet, frame) = GroundFrame(age - turnStart, turnBase, turnLength, left, walking);

            return (sheet,frame);
        }

        internal void Draw(BattleSimulation b, Transform root, SpriteRenderer body, SpriteRenderer shadow,
            LayeredHeroSprites view, WornAppearance worn)
        {
            var s = b.Summon;
            Hide();
            if (run != s.RunId)
            {
                run = s.RunId; stride = 0; previousX = b.X; previousY = b.Y;
                facing = b.Facing; walking = false; turnStart = lastAge = turnLength = 0;
                System.Array.Clear(travelled, 0, travelled.Length);
            }
            int z = Mathf.RoundToInt(b.Y) * 3 + 2;
            float y = b.Hp <= 0 ? b.Y : b.Y - b.JumpHeight;
            bool left = b.Facing < 0;
            root.position = CombatSliceView.Position(b.X, y);
            root.localScale = Vector3.one; root.localRotation = Quaternion.identity;
            shadow.enabled = true; shadow.transform.position = CombatSliceView.Position(b.X, b.Y);
            body.flipX = left; body.sortingOrder = z;
            body.color = Color.white;
            int age = SummonPact.BlinkTime - s.Blink;
            int phase = age * 8 / SummonPact.BlinkTime;
            var ground = Ground(b);
            var pose = Signal.Sample(b, out int tick);
            float delta = Vector2.Distance(new Vector2(previousX, previousY), new Vector2(b.X,b.Y));
            if (s.Age != lastAge && s.Blink == 0 && b.Walking && !b.IsJumping && b.HurtMs <= 0)
                stride = (stride + delta) % 48f;
            if (pose == null) view.Draw(worn, ground.sheet, ground.frame, b.Facing);
            else if (pose == Signal.BlinkCast && s.Phased) view.Conceal();
            else
            {
                int slot = pose.Slot(tick,b.Facing);
                bool stepping = slot < 256 && b.Walking;
                if (stepping) slot = slot * 8 + ((int)(stride / 6) + (left ? 4 : 0)) % 8;
                view.Draw(worn,stepping ? "stride" : "action",slot,b.Facing);
            }

            // The rabbit and glints are already in J48. P11/12 have no attached art; use
            // J38's separate native-side sheets only on complete figures, never during a cut.
            bool attached = s.Blink == 0 || age < 3 || age >= 14;
            if (pose != null && attached && b.Hp > 0)
            {
                int star = (left ? 24 : 16) + s.Age / 12 % 8;
                float x = b.X - b.Facing * 15;
                Place(3, Frame("J38/spirit",star,256,192,180,32), x, y, z-1, false);
                Place(4, Frame("J38/fx",star,256,192,180,32), x, y, z-1, false);
            }
            if (b.Hp <= 0) return;

            Sprite Wind(int index) => Frame("mobility/wind", index, 80, 80, 68);
            if (s.Blink > 0)
            {
                Place(5, Wind(8 + phase), s.FromX, s.FromY, z - 1, left);
                Place(6, Wind(16 + phase), s.ToX, s.ToY, z + 1, left);
            }
            else if (b.WindTicks > 0 || b.Windborne) Place(5, Wind(s.Age / 6 % 8), b.X, y, z - 1, left);
            if (s.Ward > 0 && attached) Place(7, Wind(24 + s.Age / 6 % 8), b.X, y, z + 1, left);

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
                float petY = b.Y + lane[i];
                if (s.Recall > 0) x = b.X + b.Facing * (i == 0 ? 47 : -43);
                if (i == 2 && s.Shelter > 0) x = b.X + b.Facing * 78;
                if (i == 1 && s.Feather > 0)
                {
                    float t = 1f - s.Feather / (float)SummonPact.FeatherDelay;
                    x = Mathf.Lerp(x, s.FeatherX, t);
                    petY = Mathf.Lerp(petY, s.FeatherY - 27, t) - 48 * Mathf.Sin(Mathf.PI * t);
                }
                // Reflect the formation instead of stacking followers on the owner at the room edge.
                if (x < 32 || x > BattleSimulation.Width - 32) x = 2 * b.X - x;
                Place(i, frame, x, petY, z + (i == 2 ? 2 : -2), left);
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
