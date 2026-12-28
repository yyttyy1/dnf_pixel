using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // 霓虹断层 · 世界上方只留锁定目标；玩家信息和指令分别压在两侧。
        static readonly Color NeonInk = new Color32(8, 12, 30, 252),
            NeonPlate = new Color32(24, 28, 53, 250), NeonRail = new Color32(48, 56, 89, 255),
            NeonSteel = new Color32(99, 120, 164, 255), NeonMist = new Color32(163, 184, 217, 255),
            NeonWhite = new Color32(241, 252, 255, 255), NeonIce = new Color32(76, 245, 252, 255),
            NeonTide = new Color32(44, 151, 241, 255), NeonRose = new Color32(255, 61, 110, 255),
            NeonPink = new Color32(255, 149, 163, 255), NeonGold = new Color32(255, 200, 84, 255),
            NeonFlare = new Color32(255, 103, 71, 255), NeonPlum = new Color32(202, 157, 255, 255);

        // Parallel opposing notches; use wide runs to keep the number of IMGUI quads low.
        void NeonCut(int x, int y, int w, int h, Color c, int step = 4)
        {
            FRect(x, y + step * 2, w, h - step * 4, c);
            FRect(x + step * 2, y, w - step * 2, step, c);
            FRect(x + step, y + step, w - step, step, c);
            FRect(x, y + h - step * 2, w - step, step, c);
            FRect(x, y + h - step, w - step * 2, step, c);
        }

        void NeonMeter(int x, int y, int width, int height, float value, float max,
            Color tint, Color shine, int divisions)
        {
            float ratio = max > 0 ? Mathf.Clamp01(value / max) : 0;
            int n = ratio <= 0 ? 0 : ratio >= 1 ? width : Mathf.Clamp(Mathf.RoundToInt(width * ratio), 2, width - 2);
            for (int row = 0; row < height; row += 4)
            {
                int left = x + height - 4 - row;
                FRect(left, y + row, width, 4, NeonRail);
                if (n > 0) FRect(left, y + row, n, 4, row == 0 ? shine : tint);
            }
            for (int i = 1; i < divisions; i++)
                FRect(x + width * i / divisions, y + height - 4, 2, 4, NeonInk);
            if (n > 4) FRect(x + n + height - 8, y, 4, 4, NeonWhite);
        }

        void NeonTarget(FightRead f)
        {
            if (string.IsNullOrEmpty(f.Foe)) return;
            bool boss = f.Boss;
            Color accent = boss ? NeonGold : NeonIce;
            int w = boss ? 784 : 548, x = 640 - w / 2;
            NeonCut(x, 16, w, 62, NeonInk, 6);
            NeonCut(x + 4, 20, w - 8, 54, NeonPlate, 4);
            FRect(x + 16, 16, 78, 2, accent);
            FRect(x + 100, 16, w - 126, 2, NeonSteel);
            // Twin prongs and a suspended prism give the boss its own silhouette.
            int cx = x + 34;
            for (int side = -1; side <= 1; side += 2)
            {
                int dx = side < 0 ? -4 : 0;
                FRect(cx + dx + side * 14, 32, 4, 14, accent);
                FRect(cx + dx + side * 10, 42, 4, 10, accent);
                FRect(cx + dx + side * 6, 50, 4, 6, accent);
                if (boss) FRect(cx + dx + side * 18, 28, 4, 8, NeonFlare);
            }
            FRect(cx - 2, 32, 4, 14, NeonWhite);
            FRect(cx - 6, 36, 12, 6, accent);
            FRect(cx - 2, 58, 4, 4, accent);
            FText(x + 68, 21, 70, 28, boss ? "BOSS" : "目标", 16, accent, TextAnchor.MiddleLeft, true);
            FText(x + 138, 20, w - 376, 30, f.Foe, 20, NeonWhite, TextAnchor.MiddleLeft, true);
            if (f.More > 0) FText(x + w - 236, 21, 64, 28, "+" + f.More, 16, NeonMist);
            FText(x + w - 170, 21, 144, 28, $"{Mathf.CeilToInt(f.Life)} / {f.MaxLife:0}", 17, NeonWhite, TextAnchor.MiddleRight);
            NeonMeter(x + 62, 52, w - 96, 12, f.Life, f.MaxLife, boss ? NeonFlare : NeonTide,
                accent, boss ? 12 : 6);
            FRect(x + w - 106, 76, 88, 2, accent);
        }

        void NeonVitals(FightRead f)
        {
            bool low = f.MaxHp > 0 && f.Hp <= .25f * f.MaxHp;
            Color pulse = low ? NeonRose : NeonIce;
            NeonCut(36, 608, 274, 40, NeonInk, 6);
            NeonCut(40, 612, 70, 30, pulse);
            FText(43, 612, 64, 26, "Lv." + f.Level, 16, NeonInk, TextAnchor.MiddleCenter, true);
            FText(118, 610, 172, 28, f.Name, 18, NeonWhite, TextAnchor.MiddleLeft, true);
            NeonCut(18, 636, 438, 70, NeonInk, 6);
            NeonCut(22, 640, 430, 62, NeonPlate, 4);
            FRect(30, 636, 204, 2, pulse);
            FRect(238, 636, 178, 2, NeonSteel);
            for (int i = 0; i < 3; i++)
            {
                int x = 422 + i * 10;
                FRect(x, 636, 6, 4, pulse);
                FRect(x - 4, 640, 6, 4, pulse);
            }
            FText(28, 642, 38, 30, "HP", 16, NeonPink, TextAnchor.MiddleCenter, true);
            FText(28, 672, 38, 26, "MP", 16, NeonIce, TextAnchor.MiddleCenter, true);
            NeonMeter(68, 648, 244, 20, f.Hp, f.MaxHp, NeonRose, low ? NeonWhite : NeonPink, 8);
            NeonMeter(68, 678, 218, 12, f.Mp, f.MaxMp, NeonTide, NeonIce, 6);
            FText(330, 642, 112, 30, $"{Mathf.CeilToInt(f.Hp)}/{f.MaxHp:0}", 18, low ? NeonPink : NeonWhite,
                TextAnchor.MiddleRight, true);
            FText(296, 670, 118, 28, $"{Mathf.FloorToInt(f.Mp)}/{f.MaxMp:0}", 16, NeonIce, TextAnchor.MiddleRight);
            FRect(22, 704, 60, 2, pulse);
        }

        void NeonBank(FightRead f, int start, int end, int x, int y, int pitch, Color tint)
        {
            if (end <= start) return;
            int width = (end - start) * pitch;
            NeonCut(x, y, width, 82, NeonInk, 6);
            NeonCut(x + 4, y + 4, width - 8, 74, NeonPlate);
            FRect(x + 14, y, width - 20, 2, NeonSteel);
            FRect(x + 14, y, 32, 2, tint);
            for (int i = start; i < end; ++i)
            {
                int left = x + (i - start) * pitch, mid = left + pitch / 2;
                var slot = f.Slots[i];
                bool dim = slot.Disabled && !slot.Active;
                Color edge = slot.Active ? NeonGold : dim ? NeonMist : tint;
                if (i > start) FRect(left - 1, y + 12, 2, 54, NeonRail);
                if (slot.Active)
                {
                    NeonCut(mid - 28, y + 4, 56, 54, NeonRail);
                    FRect(mid - 16, y, 32, 4, NeonGold);
                }
                FIcon(slot.Icon, mid - 24, y + 6, 48, dim);
                FRect(mid - 24, y + 54, 48, 4, NeonRail);
                int charge = slot.Ready >= 1 ? 48 : Mathf.Min(23, Mathf.RoundToInt(Mathf.Clamp01(slot.Ready) * 24)) * 2;
                if (charge > 0) FRect(mid - 24, y + 54, charge, 4, edge);
                FText(left + 6, y + 58, pitch - 12, 22, slot.Key, 16,
                    dim ? NeonMist : NeonWhite, TextAnchor.MiddleCenter, true);
                bool note = !string.IsNullOrEmpty(slot.Note);
                if (note)
                {
                    NeonCut(left + 2, y - 20, pitch - 4, 20, NeonInk, 2);
                    FText(left + 4, y - 20, pitch - 8, 20, slot.Note, 15, edge);
                }
                FHover(i, left, note ? y - 20 : y, pitch, note ? 102 : 82);
            }
        }

        void DrawNeon(FightRead f)
        {
            NeonTarget(f);
            NeonVitals(f);
            int n = f.Slots.Length;
            // Reserve the outer edge for equipped actions without moving the base seven.
            const int pitch = 74;
            int x = 1258 - 10 * pitch - 32;
            NeonBank(f, 0, 4, x, 622, pitch, NeonIce);
            x += 4 * pitch + 16;
            NeonBank(f, 4, 7, x, 614, pitch, NeonPlum);
            NeonBank(f, 7, n, x + 3 * pitch + 16, 622, pitch, NeonPink);
        }
    }
}
