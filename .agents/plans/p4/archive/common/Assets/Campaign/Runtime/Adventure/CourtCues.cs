using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;
using static DnfPixel.Adventure.CombatSliceView;
using static DnfPixel.Combat.BattleSimulation;

namespace DnfPixel.Adventure
{
    // Only the wall preview and forward arc supersede DrawWarning. Glint and Drain
    // still use ResolveArea's ordinary ellipse, even after the decoy is cut.
    internal sealed class CourtCues : IDisposable
    {
        const int Ppu = 32;
        readonly Transform layer;
        readonly List<SpriteRenderer> marks = new List<SpriteRenderer>();
        readonly List<Sprite> glyphs = new List<Sprite>();
        int used;
        Sprite shield, exposed, reflection, casing, heart, pointer, footprint, dial, charged, quill, notch, danger, waiting, dialRim;
        readonly Sprite[] verdict = new Sprite[32];
        Texture2D verdictSheet;
        const int Foreground = 1950;
        SpriteRenderer wall, arc;
        CombatEnemy wallCaster, arcCaster;
        (float left, float right, float top, float bottom, bool upper, bool lower, bool solid) wallKey;
        (float x, float y, float width, float depth, int facing) arcKey;
        bool disposed;

        public CourtCues(Transform root)
        {
            layer = new GameObject("Court cues").transform;
            layer.SetParent(root, false);
            layer.gameObject.SetActive(false);
        }

        public bool ReplacesWarning(CombatEnemy enemy) => enemy != null &&
            (enemy == wallCaster || enemy == arcCaster);

        public void Draw(BattleSimulation battle, bool stopped)
        {
            if (disposed) return;
            if (battle == null || !battle.RoomActive ||
                !battle.EncounterId.StartsWith("C4-", StringComparison.Ordinal))
            {
                Clear();
                return;
            }

            // A stopped frame is the same snapshot. Read it even on pause so a retry,
            // room change or first visible frame cannot retain another fight's markers.
            if (wall == null) CreateLayers();
            if (!layer.gameObject.activeSelf) layer.gameObject.SetActive(true);
            wallCaster = arcCaster = null;
            used = 0;
            var gate = battle.CourtWall;
            wall.enabled = gate != null && (gate.Upper || gate.Lower);
            if (wall.enabled) DrawGate(gate);
            if (battle.CourtEchoPending)
            {
                Mark(footprint, battle.CourtEchoX, battle.CourtEchoY, 7);
                Mark(battle.CourtOnDial ? charged : dial, battle.CourtDialX, battle.CourtDialY, 7);
                // The marker stays visible above the player's anchored feet.
                if (battle.CourtOnDial) Mark(waiting, battle.CourtDialX, battle.CourtDialY - 152, Foreground);
                Mark(dialRim, battle.CourtDialX, battle.CourtDialY, Foreground);
                MarkRim(danger, battle.CourtEchoX, battle.CourtEchoY, CourtEchoRx, CourtEchoRy);
            }
            else if (battle.CourtResult != CourtEchoResult.None)
            {
                int row = battle.CourtResult == CourtEchoResult.Reversed ? 2 :
                    battle.CourtResult == CourtEchoResult.Struck ? 0 : 1;
                Verdict(row, CourtResultDuration - battle.CourtResultMs, battle.CourtEchoX, battle.CourtEchoY);
            }
            foreach (var enemy in battle.Enemies)
            {
                if (!enemy.IsAlive) continue;
                if (enemy.Definition.id == "court_mirror")
                {
                    bool guarded = battle.CourtMirrorGuarded(enemy);
                    float side = enemy.X + enemy.Facing * 45;
                    Mark(guarded ? shield : exposed, side, enemy.Y - 40, Foreground);
                    if (battle.CourtShatterMs > 0)
                        Verdict(3, CourtShatterDuration - battle.CourtShatterMs, side, enemy.Y - 15);
                    if (battle.CourtReflection(enemy, out float x, out float y))
                        Mark(reflection, x, y, 5); // No shadow, label, enemy body or extra target area.
                }
                if (enemy.Definition.id == "court_scribe" && enemy.IsInterruptible)
                    Mark(quill, enemy.X, enemy.Y - 122, Foreground);
                if (enemy.Definition.id != "court_keeper") continue;
                Mark(battle.CourtCoreOpen ? heart : casing, enemy.X, enemy.Y - 210, Foreground);
                if (enemy.IsWarning && enemy.CurrentAttack?.id == "court_arc") DrawArc(enemy);
            }
            arc.enabled = arcCaster != null;
            for (int i = used; i < marks.Count; i++) marks[i].enabled = false;
        }

        // Keep four edge accents above feet and VFX, leaving the actual mask under actors.
        void MarkRim(Sprite symbol, float x, float y, int rx, int ry)
        {
            Mark(symbol, x - rx, y, Foreground);
            Mark(symbol, x + rx, y, Foreground);
            Mark(symbol, x, y - ry, Foreground);
            Mark(symbol, x, y + ry, Foreground);
        }

        void Verdict(int row, float elapsed, float x, float y)
        {
            if (!verdictSheet || elapsed >= 400 || elapsed < 0) return;
            int col = (int)(elapsed / 50), index = row * 8 + col;
            if (!verdict[index])
                verdict[index] = Sprite.Create(verdictSheet, new Rect(col*192, (3-row)*144, 192, 144),
                    new Vector2(.5f, 1f/3), Ppu, 0, SpriteMeshType.FullRect);
            Mark(verdict[index], x, y, Foreground - 1);
        }

        public void Clear()
        {
            wallCaster = arcCaster = null;
            if (disposed || !layer || !layer.gameObject.activeSelf) return;
            layer.gameObject.SetActive(false);
            if (wall != null) wall.enabled = arc.enabled = false;
            foreach (var mark in marks) mark.enabled = false;
        }

        SpriteRenderer Renderer(string label, int order)
        {
            var item = new GameObject(label);
            item.transform.SetParent(layer, false);
            var renderer = item.AddComponent<SpriteRenderer>();
            renderer.sortingOrder = order;
            return renderer;
        }

        void Mark(Sprite symbol, float x, float y, int order, bool flip = false)
        {
            if (used == marks.Count) marks.Add(Renderer("Court marker", order));
            var mark = marks[used++];
            mark.sprite = symbol;
            mark.sortingOrder = order;
            mark.transform.position = Position(x, y);
            mark.flipX = flip;
            mark.enabled = true;
        }

        static Color WarningTint(CombatEnemy caster) =>
            Color.Lerp(new Color(1f, .81f, .35f), new Color(1f, .28f, .24f), caster.WarningProgress);

        static readonly Color32 Ink = new Color32(38, 23, 59, 255);
        static readonly Color32 Light = new Color32(255, 250, 228, 255);
        static readonly Color32 Mint = new Color32(98, 255, 215, 255);
        static readonly Color32 Gold = new Color32(255, 184, 68, 255);
        static readonly Color32 Haze = new Color32(230, 130, 164, 90);
        static readonly Color32 Violet = new Color32(137, 111, 216, 225);

        void DrawGate(CourtGate gate)
        {
            if (!gate.Active && gate.Owner.IsWarning && gate.Owner.CurrentAttack?.shape == "court_wall")
                wallCaster = gate.Owner;
            wall.color = wallCaster == null ? Color.white : WarningTint(wallCaster);

            // Only point to a passage through the surviving sections. No coloured
            // fill in the opening: other moves can still hit the player there.
            // A broken panel expands movement, but the original passage still matters.
            float middle = (gate.GapTop + gate.GapBottom) * .5f;
            Mark(pointer, gate.LeftX - 12, middle, Foreground + 1);
            Mark(pointer, gate.RightX + 12, middle, Foreground + 1, true);
            Mark(notch, (gate.LeftX + gate.RightX) * .5f, gate.GapTop, Foreground);
            Mark(notch, (gate.LeftX + gate.RightX) * .5f, gate.GapBottom, Foreground);
            var key = (gate.LeftX, gate.RightX, gate.GapTop, gate.GapBottom, gate.Upper, gate.Lower, gate.Active);
            if (wall.sprite && wallKey == key) return;
            wallKey = key;

            int left = Mathf.FloorToInt(gate.LeftX), width = Mathf.CeilToInt(gate.RightX) - left;
            int height = (int)(Front - Back);
            var pixels = new Color32[width * height];
            for (int j = 0; j < height; j++)
            {
                float y = Back + j + .5f;
                if (!gate.SealedAt(y)) continue;
                float tip = y < gate.GapTop ? gate.GapTop - y : y - gate.GapBottom;
                for (int i = 0; i < width; i++)
                {
                    float x = left + i + .5f;
                    float side = Mathf.Min(x - gate.LeftX, gate.RightX - x);
                    if (side <= 0) continue;
                    float edge = Mathf.Min(Mathf.Min(side, tip), Mathf.Min(j + .5f, height - j - .5f));
                    bool seam = (i + j) % 14 < 3;
                    pixels[(height - j - 1) * width + i] = edge < 1.5f ? Ink : tip < 5 ? Light
                        : gate.Active ? (side < 4 ? Light : seam ? Ink : Violet)
                        : (edge < 4 && j % 12 < 8 || seam ? Light : Haze);
                }
            }
            Release(wall.sprite);
            wall.sprite = Mask("Court gate", width, height, pixels, new Vector2(0, 1));
            wall.transform.position = Position(left, Back);
        }

        void DrawArc(CombatEnemy enemy)
        {
            arcCaster = enemy;
            arc.color = WarningTint(enemy);
            var attack = enemy.CurrentAttack;
            var key = (enemy.TargetX, enemy.TargetY, attack.rangeX, attack.rangeDepth, enemy.Facing);
            if (arc.sprite && arcKey == key) return;
            arcKey = key;

            // Crop the raster, never the locked centre or radii. Use pixel centres
            // like CombatSliceView.DrawWarning. ResolveCourt gives no extra padding.
            float end = enemy.TargetX + enemy.Facing * attack.rangeX;
            float ry = attack.rangeDepth * .5f;
            int left = Mathf.FloorToInt(Mathf.Max(Left, Mathf.Min(enemy.TargetX, end)));
            int top = Mathf.FloorToInt(Mathf.Max(Back, enemy.TargetY - ry));
            int width = Mathf.CeilToInt(Mathf.Min(Right, Mathf.Max(enemy.TargetX, end))) - left;
            int height = Mathf.CeilToInt(Mathf.Min(Front, enemy.TargetY + ry)) - top;
            var pixels = new Color32[width * height];
            for (int j = 0; j < height; j++)
            for (int i = 0; i < width; i++)
            {
                float forward = (left + i + .5f - enemy.TargetX) * enemy.Facing;
                float depth = Mathf.Abs(top + j + .5f - enemy.TargetY);
                float dx = forward / attack.rangeX, dy = depth * 2 / attack.rangeDepth;
                float r2 = dx * dx + dy * dy;
                if (dx < 0 || r2 > 1) continue;
                float rim = Mathf.Min(forward, (1 - Mathf.Sqrt(r2)) * ry);
                float arrow = depth < 10 ? Mathf.Abs(forward % 42 + depth - 31) : 99;
                pixels[(height - j - 1) * width + i] = rim < 1.5f ? Ink
                    : rim < 4 || arrow < 2 ? Light : arrow < 3 ? Ink : Haze;
            }
            Release(arc.sprite);
            arc.sprite = Mask("Court arc", width, height, pixels, new Vector2(0, 1));
            arc.transform.position = Position(left, top);
        }

        Sprite ClockFace(string label, int rx, int ry, Color32 accent, bool danger, bool lit = false, bool rimOnly = false)
        {
            int width = rx * 2, height = ry * 2;
            var pixels = new Color32[width * height];
            for (int j = 0; j < height; j++)
            for (int i = 0; i < width; i++)
            {
                float x = i + .5f - rx, y = j + .5f - ry;
                if (!CourtContains(x, y, rx, ry)) continue;
                float inner = (x*x)/(rx*rx) + (y*y)/(ry*ry);
                if (rimOnly)
                {
                    // The keeper can overlap the entire dial. Draw a hollow rim on top,
                    // but keep its centre transparent so it never masks a character.
                    if (inner >= .72f)
                        pixels[(height-j-1)*width+i] = inner > .92f || inner < .79f ? Ink : accent;
                    continue;
                }
                bool spoke = Mathf.Abs(x) < 2 || Mathf.Abs(y) < 1.5f || Mathf.Abs(Mathf.Abs(x) - 2*Mathf.Abs(y)) < 2;
                bool glyph = danger ? Mathf.Abs(Mathf.Abs(x) - Mathf.Abs(y)) < 2 :
                    Mathf.Abs(y + Mathf.Abs(x) * .6f - 5) < 1.7f;
                pixels[(height-j-1)*width+i] = inner > .93f ? Ink : inner > .75f ? accent :
                    (spoke && inner > .45f || glyph && inner < .35f) ? Light :
                    danger ? new Color32(245, 80, 65, 95) : new Color32(53, 232, 193, (byte)(lit ? 175 : 72));
            }
            var sprite = Mask(label, width, height, pixels, new Vector2(.5f,.5f));
            glyphs.Add(sprite);
            return sprite;
        }

        void CreateLayers()
        {
            verdictSheet = Resources.Load<Texture2D>("P4/beast4/court-verdict");
            if (!verdictSheet || verdictSheet.width != 1536 || verdictSheet.height != 576)
            {
                Debug.LogWarning("Invalid court-verdict atlas");
                verdictSheet = null;
            }
            quill = Glyph("Break the pen", Gold, .5f,
                "...###.....", "..#***#....", ".#*+++#....", "#*+++#..##.", ".#++#..#*#.",
                "..##..#*#..", ".....#*#...", "....#*#..#.", "...#*#..#*#", "..###....#.");
            notch = Glyph("Lit edge", Mint, .5f, "..#..", ".#+#.", "#+*+#", ".#+#.", "..#..");
            danger = Glyph("Recorded edge", Gold, .5f, "##.##", "#+*+#", ".#*#.", "#+*+#", "##.##");
            waiting = Glyph("Hold the dial", Mint, .5f,
                "###########", "#*********#", "##+++++++##", ".#*+++++*#.", "..#*+++*#..",
                "...#*+*#...", "....#+#....", "...#*+*#...", "..#*.+.*#..", ".#*.+++.*#.",
                "##+++++++##", "#*********#", "###########");
            arc = Renderer("Court arc", 3);
            wall = Renderer("Court gate", 4);
            footprint = ClockFace("Recorded footprint", CourtEchoRx, CourtEchoRy, Gold, true);
            dial = ClockFace("Counter dial", CourtDialRx, CourtDialRy, Mint, false);
            charged = ClockFace("Charged dial", CourtDialRx, CourtDialRy, Light, false, true);
            dialRim = ClockFace("Counter rim", CourtDialRx, CourtDialRy, Mint, false, rimOnly:true);
            shield = Glyph("Guarded front", Gold, .5f,
                "...###...", ".##***##.", "#**+++**#", "#*++*++*#", "#*++*++*#",
                "#*++*++*#", ".#*+++*#.", "..#*+*#..", "...#*#...", "....#....");
            exposed = Glyph("Open front", Mint, .5f,
                "###...###", "#+#...#+#", "#+#.*.#+#", "#+.***.+#", "#+**+**+#",
                "#+.***.+#", ".#+.*.+#.", "..#+.+#..", "..##.##..");
            reflection = Glyph("Shadowless reflection", new Color32(110, 218, 252, 210), 0,
                "........*........", "...*...+*+.......", "......+...+..*...", "....++.....++....",
                "...+..*****..+...", "..+..*~~~~~*..+..", "..+..*~~~~~*..+..", ".+....*~~~*....+.",
                ".+..*~~***~~*..+.", ".+.~~~~~~~~~~~.+.", ".+.*~~+~~~+~~*.+.", "...~~~.+++.~~~...",
                ".+.~.*~~~~~*.~.+.", ".+...~~~~~~~...+.", ".....**~~~**.....", "..+.~~~~~~~~~.+..",
                "..+..~~...~~..+..", ".....~~...~~.....", "...+.........+...", "....+.~...~.+....",
                ".......+.+.......", "......+...+......", ".................", "........+........");
            casing = Glyph("Core locked", Gold, .5f,
                "..#####..", ".#+++++#.", ".#+###+#.", ".#+...+#.", "#########",
                "#++***++#", "#+++#+++#", "#++###++#", "#+++++++#", "#########");
            heart = Glyph("Core open", Mint, .5f,
                ".......#.......", "..#...#+#...#..", ".#+#..#*#..#+#.", "..#..#***#..#..",
                "....#**+**#....", "...#**+++**#...", ".##**+++++**##.", "#+**+++*+++**+#",
                ".##**+++++**##.", "...#**+++**#...", "....#**+**#....", "..#..#***#..#..",
                ".#+#..#*#..#+#.", "..#...#+#...#..", ".......#.......");
            pointer = Glyph("Passage", Mint, .5f,
                "###.......", "#**#......", "#*++#.....", ".#*++#....", "..#*++#...", "...#*++#..", "....#*++#.",
                "...#*++#..", "..#*++#...", ".#*++#....", "#*++#.....", "#**#......", "###.......");
        }

        Sprite Glyph(string name, Color32 accent, float pivotY, params string[] rows)
        {
            const int scale = 2;
            int width = rows[0].Length * scale, height = rows.Length * scale;
            var pixels = new Color32[width * height];
            for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
            {
                char c = rows[y / scale][x / scale];
                pixels[(height - y - 1) * width + x] = c == '#' ? Ink : c == '*' ? Light : c == '+' ? accent
                    : c == '~' ? new Color32(108, 180, 255, 107) : default;
            }
            var sprite = Mask(name, width, height, pixels, new Vector2(.5f, pivotY));
            glyphs.Add(sprite);
            return sprite;
        }

        static Sprite Mask(string name, int width, int height, Color32[] pixels, Vector2 pivot)
        {
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = name, filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            texture.SetPixels32(pixels);
            texture.Apply(false, true);
            return Sprite.Create(texture, new Rect(0, 0, width, height), pivot, Ppu, 0, SpriteMeshType.FullRect);
        }

        static void Release(Sprite sprite)
        {
            if (!sprite) return;
            Object.Destroy(sprite.texture);
            Object.Destroy(sprite);
        }

        public void Dispose()
        {
            if (disposed) return;
            Clear();
            disposed = true;
            if (arc) Release(arc.sprite);
            if (wall) Release(wall.sprite);
            foreach (var sprite in glyphs) Release(sprite);
            // Only our slices are owned here. The atlas remains owned by Resources.
            foreach (var frame in verdict) if (frame) Object.Destroy(frame);
            if (layer) Object.Destroy(layer.gameObject);
        }
    }
}
