using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // Status cues and the foreman's vent. CombatSliceView owns the rail sweep and both ellipses.
    internal sealed class MineCues : IDisposable
    {
        private readonly Transform root;
        private readonly List<SpriteRenderer> pool = new List<SpriteRenderer>();
        private readonly Sprite shield, broken, priority, bracket, locked, clasp, link, copperPin, armedPin;
        private readonly Sprite strip, crosses;
        private int used;
        private bool disposed;

        public MineCues(Transform root)
        {
            this.root = new GameObject("Mine status").transform;
            this.root.SetParent(root, false);
            strip = Icon("Vent strip", "+");
            // A single row of crosses per hot lane. No per-frame textures or per-cross renderers.
            string Repeat(string row) => string.Concat(System.Linq.Enumerable.Repeat(".........." + row + "...........", 20));
            string tips = Repeat("+...+"), arms = Repeat(".+.+."), centre = Repeat("..+..");
            crosses = Icon("Vent crosses", tips, arms, centre, arms, tips);
            shield = Icon("Rail face",
                "..###....",
                ".#www##..",
                ".#ccwww#.",
                ".#ccggw#.",
                ".#c#cgw#.",
                ".#cw#cw#.",
                "#ccww#cw#",
                "#cccww#w#",
                "#ccww#cw#",
                ".#cw#cw#.",
                ".#c#cgw#.",
                ".#ccggw#.",
                ".#ccgw#..",
                "..#gw#...",
                "...##....");
            broken = Icon("Rail open",
                ".####..####.",
                "#waaa##aaww#",
                "#awwa#..#wa#",
                "#aaa#..#aaa#",
                "#aa#..###aa#",
                "#a###...#aa#",
                ".#aaa#.#aa#.",
                ".#aa#.#aaa#.",
                "..##.#aaw#..",
                "....#aw##...",
                ".....##.....");
            priority = Icon("Rear first",
                "..#######..",
                ".#aaaaaaa#.",
                "#aaa##aaaa#",
                "#aa###aaaa#",
                "#aaa##aaaa#",
                "#aaa##aaaa#",
                "#aaa##aaaa#",
                "#aa####aaa#",
                ".#aaaaaaa#.",
                "..#######..",
                "..#wwwww#..",
                "...#www#...",
                "....#w#....",
                ".....#.....");
            bracket = Icon("Focus foot", ".###....", "#wa#....", "#wa#....", "#wa####.", "#waaaaw#", ".######.");
            locked = Icon("Rear covered",
                "...#####...",
                "..#wwwww#..",
                ".#ww###ww#.",
                ".#w#...#w#.",
                ".#w#...#w#.",
                "###########",
                "#ggggggggg#",
                "#gcg###gcg#",
                "#gcg###gcg#",
                "#gcgg#ggcg#",
                "#ccccccccc#",
                ".#########.");
            clasp = Icon("Foreman clasp", "..###..", ".#gwg#.", "#gwcwg#", "#wc#cw#", "#gwcwg#", ".#gwg#.", "..###..");
            link = Icon("Copper link", "####", "#wg#", "####");
            copperPin = Icon("Rail pin",
                "......###......", ".....#gwg#.....", "....#gwwwg#....", "....#ccccg#....",
                ".....#cwg#.....", "..####cwg####..", ".#gww#cwg#wwg#.", "#gcg##cwg##gcg#",
                "#cgc#ccccg#cgc#", ".#cgc#####cgc#.", "..##ccgggcc##..", "....#######....");
            armedPin = Icon("Rail pin targeted",
                "..##.......##..", "..#a#.....#a#..", "...#a#####a#...", "....#awwwa#....",
                ".....#awa#.....", "..####awa####..", ".#aww#awa#wwa#.", "#aw###awa###wa#",
                "#wa##aaaaa##aw#", ".#aa#######aa#.", "..##aaaaaaa##..", "....#######....");
        }

        public bool ReplacesWarning(CombatEnemy enemy) => enemy.CurrentAttack?.shape == "mine_rails";

        public void Draw(BattleSimulation battle, bool stopped)
        {
            // No local clock or transition history: even a retry under pause gets the new snapshot.
            if (disposed || battle == null || !battle.RoomActive ||
                !battle.EncounterId.StartsWith("C2-", StringComparison.Ordinal))
            {
                Clear();
                return;
            }
            int previous = used;
            used = 0;
            var target = battle.MinePriority;
            if (battle.MineLinkActive) DrawChain(battle.MineForeman, battle.MineSlinger);
            if (target != null)
            {
                // Close overlaps can put the number over the hero's hair. Pin its feet too.
                float markerY = target.Y - 132;
                float feet = battle.Y - battle.JumpHeight;
                if (Mathf.Abs(target.X - battle.X) < 46 && markerY < feet + 16)
                    markerY = feet >= 382 ? Mathf.Min(markerY, feet - 154) : feet + 20;
                Show(priority, target.X, markerY);
                Show(bracket, target.X - target.Radius - 4, target.Y - 4);
                Show(bracket, target.X + target.Radius + 4, target.Y - 4, true);
            }
            if (battle.MinePinPresent) Show(battle.MinePinLocked ? armedPin : copperPin,
                BattleSimulation.MinePinX, battle.MinePinY - 7);
            foreach (var e in battle.Enemies)
                if (e.IsAlive && e.Definition.id == "mine_shield" && (e != target || battle.MineShieldRaised(e)))
                    ShowRail(e, battle.MineShieldRaised(e));
            // Add ground sprites last so marker collision checks only see status icons.
            if (battle.MineVenting && battle.MineVentResponse == MineResponse.None)
                DrawVent(battle);
            HideTo(previous);
        }

        private void DrawVent(BattleSimulation battle)
        {
            var boss = battle.MineForeman;
            const float back = BattleSimulation.Back, front = BattleSimulation.Front;
            float lo = Mathf.Clamp(boss.TargetY - BattleSimulation.MineCoolRadius, back, front);
            float hi = Mathf.Clamp(boss.TargetY + BattleSimulation.MineCoolRadius, back, front);
            float heat = boss.IsWarning ? .10f + .16f * boss.StateProgress : .45f;
            Lane(back, lo, !battle.MineInnerVent, heat);
            Lane(lo, hi, battle.MineInnerVent, heat);
            Lane(hi, front, !battle.MineInnerVent, heat);
        }

        private void Lane(float from, float to, bool hot, float heat)
        {
            if (to <= from) return;
            const float width = BattleSimulation.Right - BattleSimulation.Left;
            const float centre = (BattleSimulation.Left + BattleSimulation.Right) * .5f;
            float mid = (from + to) * .5f, height = to - from;
            Color tint = hot ? new Color32(255, 113, 75, 255) : new Color32(95, 235, 190, 255);
            tint.a = hot ? heat : .08f;
            var fill = Show(strip, centre, mid);
            fill.sortingOrder = 3;
            fill.color = tint;
            fill.transform.localScale = new Vector3(width * .5f, height * .5f, 1);
            tint.a = .9f;
            float edge = Mathf.Min(2, height);
            void Rule(float y)
            {
                var rule = Show(strip, centre, y);
                rule.sortingOrder = 9;
                rule.color = tint;
                rule.transform.localScale = new Vector3(width * .5f, edge * .5f, 1);
            }
            Rule(from + edge * .5f);
            if (height > edge) Rule(to - edge * .5f);
            if (!hot || height < 14) return;
            var row = Show(crosses, centre, mid);
            row.sortingOrder = 9;
            row.color = tint;
        }

        private void ShowRail(CombatEnemy e, bool raised)
        {
            float x = raised ? e.X + e.Facing * (e.Radius + 5) : e.X;
            float y = e.Y - (raised ? 32 : 132);
            // Two carts may meet at the same spot. Keep the first target fixed, fan shields
            // towards the guarded side, and stack open markers above the enemy.
            var sprite = raised ? shield : broken;
            for (int i = 0; i < used; ++i)
            {
                var other = pool[i];
                var at = CombatSliceView.Position(x, y);
                var previous = other.transform.position;
                if (Mathf.Abs(at.x - previous.x) * 64 >= sprite.texture.width + other.sprite.texture.width ||
                    Mathf.Abs(at.y - previous.y) * 64 >= sprite.texture.height + other.sprite.texture.height) continue;
                if (raised) x += e.Facing * 20;
                else y -= 28;
                i = -1;
            }
            Show(sprite, x, y, raised && e.Facing < 0);
        }

        private void DrawChain(CombatEnemy boss, CombatEnemy rear)
        {
            // The chain runs above the existing labels, never on the ground like a charge lane.
            float dx = rear.X - boss.X;
            float top = boss.Y - 213;
            float dy = rear.Y - 132 - top;
            int count = Mathf.CeilToInt(Mathf.Sqrt(dx * dx + dy * dy) / 11);
            for (int i = 1; i < count; ++i)
                Show(link, boss.X + dx * i / count, top + dy * i / count);
            Show(clasp, boss.X, top);
            Show(locked, rear.X, rear.Y - 132);
        }

        private SpriteRenderer Show(Sprite sprite, float x, float y, bool flip = false)
        {
            if (pool.Count == used)
            {
                var marker = new GameObject("Mine cue").AddComponent<SpriteRenderer>();
                marker.transform.SetParent(root, false);
                pool.Add(marker);
            }
            var view = pool[used++];
            view.sprite = sprite;
            view.color = Color.white;
            view.transform.localScale = Vector3.one;
            view.sortingOrder = sprite == link ? 1950 : 1951;
            view.transform.position = CombatSliceView.Position(x, y);
            view.flipX = flip;
            view.enabled = true;
            return view;
        }

        private void HideTo(int previous)
        {
            for (int i = used; i < previous; ++i) pool[i].enabled = false;
        }

        public void Clear()
        {
            int previous = used;
            used = 0;
            HideTo(previous);
        }

        // Two pixels per cell. Even dimensions keep the central pivot on the 32 PPU grid.
        private static Sprite Icon(string name, params string[] rows)
        {
            int width = rows[0].Length * 2, height = rows.Length * 2;
            var pixels = new Color32[width * height];
            for (int y = 0; y < height; y++)
            for (int x = 0; x < width; x++)
            {
                char cell = rows[y / 2][x / 2];
                pixels[(height - 1 - y) * width + x] =
                    cell == '+' ? new Color32(255, 255, 255, 255) :
                    cell == '#' ? new Color32(31, 27, 46, 255) :
                    cell == 'w' ? new Color32(255, 250, 220, 255) :
                    cell == 'g' ? new Color32(255, 191, 86, 255) :
                    cell == 'c' ? new Color32(179, 90, 52, 255) :
                    cell == 'a' ? new Color32(97, 249, 214, 255) : default;
            }
            var texture = new Texture2D(width, height, TextureFormat.RGBA32, false)
            {
                name = name, filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            texture.SetPixels32(pixels);
            texture.Apply(false, true);
            return Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(.5f, .5f), 32,
                0, SpriteMeshType.FullRect);
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Clear();
            if (root) Object.Destroy(root.gameObject);
            foreach (var sprite in new[] { strip, crosses, shield, broken, priority, bracket, locked, clasp, link, copperPin, armedPin })
                if (sprite) { Object.Destroy(sprite.texture); Object.Destroy(sprite); }
        }
    }
}
