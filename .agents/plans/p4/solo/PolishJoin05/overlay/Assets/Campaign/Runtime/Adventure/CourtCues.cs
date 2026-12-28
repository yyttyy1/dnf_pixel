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
        Sprite shield, exposed, reflection, casing, heart, dial, charged, quill, notch, spark, glint;
        readonly Sprite[] verdict = new Sprite[32];
        Texture2D verdictSheet;
        const int Foreground = 1950;
        const int FloorRim = 9;
        readonly RedRing echoRing = new RedRing(), arcRing = new RedRing();
        SpriteRenderer wall, arc, echo;
        CombatEnemy wallCaster, arcCaster;
        (float left, float right, float top, float bottom, bool upper, bool lower, bool solid) wallKey;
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
            echo.enabled = battle.CourtEchoPending;
            if (echo.enabled) DrawClocks(battle);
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
            if (wall != null) wall.enabled = arc.enabled = echo.enabled = false;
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

        SpriteRenderer Mark(Sprite symbol, float x, float y, int order)
        {
            if (used == marks.Count) marks.Add(Renderer("Court marker", order));
            var mark = marks[used++];
            mark.sprite = symbol;
            mark.sortingOrder = order;
            mark.transform.position = Position(x, y);
            mark.color = Color.white;
            mark.enabled = true;
            return mark;
        }

        static readonly Color32 Ink = new Color32(38, 23, 59, 255);
        static readonly Color32 Light = new Color32(255, 250, 228, 255);
        static readonly Color32 Mint = new Color32(98, 255, 215, 255);
        static readonly Color32 Gold = new Color32(255, 184, 68, 255);

        void DrawGate(CourtGate gate)
        {
            if (!gate.Active && gate.Owner.IsWarning && gate.Owner.CurrentAttack?.shape == "court_wall")
                wallCaster = gate.Owner;
            float lockIn = wallCaster == null ? 1 : wallCaster.WarningProgress;
            wall.color = gate.Active ? Color.white : Color.Lerp(new Color(1,.50f,.47f,.68f),
                new Color(1,.86f,.69f,1), lockIn * lockIn);

            // Only point to a passage through the surviving sections. No coloured
            // fill in the opening: other moves can still hit the player there.
            // A broken panel expands movement, but the original passage still matters.
            float mid = (gate.LeftX + gate.RightX) * .5f;
            Mark(notch, mid, gate.GapTop, FloorRim + 3);
            Mark(notch, mid, gate.GapBottom, FloorRim + 3);
            if (wallCaster != null)
            {
                // The two teeth close towards the hinges, never into the actual opening.
                if (gate.Upper) Mark(spark, mid, Back + 5 + (gate.GapTop - Back - 10) * lockIn, FloorRim + 2);
                if (gate.Lower) Mark(spark, mid, Front - 5 - (Front - gate.GapBottom - 10) * lockIn, FloorRim + 2);
            }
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
                    // Each hinged leaf is inset in the stone. The spectral outlines light
                    // before impact; only materialised leaves have solid mirror facets.
                    float dx = x - mid, dy = Mathf.Abs(tip % 30 - 15);
                    float jewel = Mathf.Abs(dx) + dy * .58f;
                    Color32 pane;
                    if (edge < 1.5f) pane = Ink;
                    else if (edge < 3.5f) pane = gate.Active ? (dx < 0 ? Gold : new Color32(177,112,70,255)) : Light;
                    else if (!gate.Active)
                        pane = jewel < 2 ? Light : jewel < 4 || side < 6 ? new Color32(255,75,72,210) : new Color32(199,45,64,48);
                    else if (side < 5 || dy > 13 || jewel > 9) pane = new Color32(57,35,80,245);
                    else if (jewel < 2) pane = Light;
                    else if (jewel < 4) pane = new Color32(223,158,91,255);
                    else if (jewel < 5) pane = Ink;
                    else pane = dx < 0 ? new Color32(157,150,242,235) : new Color32(100,76,178,238);
                    pixels[(height - j - 1) * width + i] = pane;
                }
            }
            Release(wall.sprite);
            wall.sprite = Mask("Court gate", width, height, pixels, new Vector2(0, 1));
            wall.transform.position = Position(left, Back);
        }

        void DrawArc(CombatEnemy enemy)
        {
            arcCaster = enemy;
            var attack = enemy.CurrentAttack;
            arcRing.Draw(arc, enemy.TargetX, enemy.TargetY, attack.rangeX, attack.rangeDepth * .5f,
                enemy.WarningProgress, enemy.StateDurationMs - enemy.StateMs, enemy.Facing);
        }

        void DrawClocks(BattleSimulation b)
        {
            // The seal and the echo are separate hits. The latter runs through the
            // seal's wind-up and another 1.2 seconds, even if the gate is broken.
            float remaining = b.CourtEchoMs;
            const float afterSealMs = 1200f; // CourtEncounter.EchoDelay, measured after the wall lands.
            float duration = b.CourtKeeper.Attacks[2].warningMs + afterSealMs;
            float progress = Mathf.Clamp01(1 - remaining / duration);
            float x = b.CourtEchoX, y = b.CourtEchoY;
            echoRing.Draw(echo, x, y, CourtEchoRx, CourtEchoRy, progress, remaining);

            // A single ember sweeps the recorded footprint. Keep all twelve indices
            // inside the true contour; their warm colour belongs to the old position.
            for (int hour = 0; hour < 12; hour++)
            {
                float angle = hour * Mathf.PI / 6;
                float tx = x + Mathf.Sin(angle) * (CourtEchoRx - 13);
                float ty = y - Mathf.Cos(angle) * (CourtEchoRy - 7);
                if (tx < Left + 2 || tx > Right - 2 || ty < Back + 2 || ty > Front - 2) continue;
                Mark(glint, tx, ty, FloorRim).color = hour <= progress * 12 ?
                    new Color(1,.91f,.63f,1) : new Color(1,.65f,.44f,.65f);
            }
            float turn = progress * Mathf.PI * 2;
            float sx = x + Mathf.Sin(turn) * (CourtEchoRx - 13);
            float sy = y - Mathf.Cos(turn) * (CourtEchoRy - 7);
            if (sx >= Left + 5 && sx <= Right - 5 && sy >= Back + 5 && sy <= Front - 5)
                Mark(spark, sx, sy, FloorRim + 1);

            // The opposite dial is a socket, not a second damaging circle. Light the
            // whole bezel as soon as the player's feet make contact. It stays below them.
            bool on = b.CourtOnDial;
            float beat = .5f + .5f * Mathf.Cos(turn * 4);
            Mark(on ? charged : dial, b.CourtDialX, b.CourtDialY, FloorRim).color = on ? Color.white :
                Color.Lerp(new Color(.73f,.84f,1,.93f), Color.white, beat);
        }

        Sprite ClockFace(bool lit)
        {
            const int rx = CourtDialRx, ry = CourtDialRy;
            const int width = rx * 2, height = ry * 2;
            var pixels = new Color32[width * height];
            var enamel = new Color32(18, 135, 164, 230);
            var recess = new Color32(16, 48, 81, 240);
            var inlay = lit ? Light : Mint;
            var floor = lit ? new Color32(56,240,204,151) : new Color32(26,169,161,73);
            for (int j = 0; j < height; j++)
            for (int i = 0; i < width; i++)
            {
                float x = i + .5f - rx, y = j + .5f - ry;
                if (!CourtContains(x, y, rx, ry)) continue;
                float u = x / rx, v = y / ry, r = Mathf.Sqrt(u*u + v*v);
                float sector = (float)(Math.Atan2(v,u) * (6 / Math.PI));
                bool index = Mathf.Abs(sector - Mathf.RoundToInt(sector)) < .11f;
                float ax = Mathf.Abs(x), ay = Mathf.Abs(y);
                float star = Mathf.Min(ax + ay * .3f, ax * .24f + ay);
                Color32 c = r > .95f ? Ink : r > .87f ? (y < 0 || lit ? inlay : enamel) :
                    r > .83f ? enamel : index && r > .62f ? inlay : r > .69f ? recess :
                    r > .61f ? enamel : star < 2.7f ? Light : star < 4 ? Mint :
                    ax + ay * 1.9f < 14 ? recess : floor;
                pixels[(height - j - 1) * width + i] = c;
            }
            var sprite = Mask(lit ? "Charged dial" : "Counter dial", width, height, pixels, new Vector2(.5f,.5f));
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
            notch = Glyph("Lit hinge", Mint, .5f,
                "......#......", "..###+++###..", "#+++*****+++#", "..###+++###..", "......#......");
            glint = Glyph("Minute mark", Gold, .5f, "**", "**");
            spark = Glyph("Minute hand", Gold, .5f, "..+..", ".+*+.", "+***+", ".+*+.", "..+..");
            arc = Renderer("Court arc", 3);
            echo = Renderer("Court echo", 7);
            wall = Renderer("Court gate", FloorRim + 2);
            dial = ClockFace(false);
            charged = ClockFace(true);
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
            arcRing.Dispose();
            echoRing.Dispose();
            if (wall) Release(wall.sprite);
            foreach (var sprite in glyphs) Release(sprite);
            // Only our slices are owned here. The atlas remains owned by Resources.
            foreach (var frame in verdict) if (frame) Object.Destroy(frame);
            if (layer) Object.Destroy(layer.gameObject);
        }
    }
}
