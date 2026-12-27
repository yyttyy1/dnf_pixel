using System;
using System.Collections.Generic;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int BagLines = 9;
        BagIndex bag;
        int bagSection, bagLeaf;
        GUIStyle bagFont;
        readonly List<(string text, BagIndex.Ink color)> bagLines = new List<(string, BagIndex.Ink)>();

        void CloseItems()
        {
            bag = null;
            BagSection(0);
        }

        void BagSection(int section)
        {
            bagSection = section;
            bagLeaf = 0;
            bagLines.Clear();
        }

        void BagRefresh()
        {
            if (bag != null && bag.Profile == game.P) return;
            bool changed = bag != null;
            bag = new BagIndex(game.Service, GearEffect);
            if (changed) bag.Pick(false, -1, "角色或背包已更新，请重新选择。");
            BagSection(0);
        }

        void SelectItemInstance(string instanceId)
        {
            BagRefresh();
            bag.SelectInstance(instanceId);
            BagSection(0);
        }

        void BagPick(bool material, int index)
        {
            bag.Pick(material, index);
            BagSection(0);
        }

        void ItemsKeys()
        {
            BagRefresh();
            if (keys.IsPressed(Interact)) { BagPick(!bag.IsMaterial, 0); return; }
            int count = bag.Rows.Length;
            int step = keys.IsPressed(MoveUp) ? -1 : keys.IsPressed(MoveDown) ? 1 : 0;
            if (step != 0 && count > 0)
            {
                BagPick(bag.IsMaterial, bag.Index < 0 ? 0 : (bag.Index + count + step) % count);
                return;
            }
            step = keys.IsPressed(MoveLeft) ? -1 : keys.IsPressed(MoveRight) ? 1 : 0;
            if (step == 0 || bag.Selected == null) return;
            if (bagLeaf + step >= 0 && (bagLeaf + step) * BagLines < bagLines.Count) bagLeaf += step;
            else { BagSection((bagSection + 3 + step) % 3); if (step < 0) bagLeaf = -1; }
        }

        void BagText(int x, int y, int w, int h, string text, Color color, int size = 17, bool center = false)
        {
            bagFont.fontSize = size;
            bagFont.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            bagFont.normal.textColor = color;
            Label(x, y, w, text, bagFont, h);
        }

        bool BagButton(int x, int y, int w, string text, bool active = false)
        {
            var rect = new Rect(x, y, w, 37);
            ForgeFill(rect, active ? new Color32(45,83,86,255) : rect.Contains(Event.current.mousePosition)
                ? new Color32(73,82,104,255) : new Color32(47,54,77,255));
            if (active) ForgeFill(new Rect(x, y+35, w, 2), Gold);
            BagText(x, y, w, 37, text, active ? Gold : Ivory, 17, true);
            return GUI.Button(rect, GUIContent.none, GUIStyle.none);
        }

        void DrawItems(Rect area)
        {
            if (bagFont == null)
            {
                bagFont = Style(17, Ivory);
                bagFont.wordWrap = bagFont.richText = false;
                bagFont.clipping = TextClipping.Clip;
            }
            BagRefresh();
            Panel(0, 0, 309, area.height);
            Panel(317, 0, area.width - 317, area.height);
            if (BagButton(5, 7, 158, $"装备 {bag.Equipment.Length}/{game.P.inventoryCapacity}", !bag.IsMaterial))
            { BagPick(false, 0); return; }
            if (BagButton(167, 7, 137, $"材料 {bag.Materials.Length} 种", bag.IsMaterial))
            { BagPick(true, 0); return; }
            int first = bag.Page * BagIndex.PageSize;
            for (int i = first; i < Math.Min(first + BagIndex.PageSize, bag.Rows.Length); ++i)
            {
                var r = bag.Rows[i];
                int y = 49 + (i - first) * 49;
                var rect = new Rect(5, y, 299, 47);
                bool chosen = bag.Index == i;
                ForgeFill(rect, chosen ? new Color32(90,71,49,255) : rect.Contains(Event.current.mousePosition)
                    ? new Color32(59,64,86,255) : new Color32(34,40,60,255));
                if (chosen) ForgeFill(new Rect(5, y, 3, 47), Gold);
                ForgeTile(r.Def.id, 11, y+3, 40);
                BagText(56, y, 192, 24, r.Title, chosen ? Gold : Ivory);
                BagText(56, y+23, 242, 23, r.Note, r.Stock == 0 ? ForgeMuted : Jade, 15);
                BagText(244, y, 58, 24, chosen ? "选中" : r.Badge, chosen ? Gold : Jade, 15, true);
                if (GUI.Button(rect, GUIContent.none, GUIStyle.none)) { BagPick(bag.IsMaterial, i); return; }
            }
            if (first > 0 && BagButton(5, 400, 89, "上一页")) { BagPick(bag.IsMaterial, first-BagIndex.PageSize); return; }
            if (first+BagIndex.PageSize < bag.Rows.Length && BagButton(215, 400, 89, "下一页"))
            { BagPick(bag.IsMaterial, first+BagIndex.PageSize); return; }
            int pages = Math.Max(1, (bag.Rows.Length + BagIndex.PageSize - 1) / BagIndex.PageSize);
            BagText(95, 400, 119, 37, $"{bag.Page+1} / {pages}", Ivory, 17, true);
            if (bag.Selected == null) { BagText(335, 45, 552, 40, bag.Notice, Gold); return; }
            BagDetail(bag.Selected);
        }

        void BagDetail(BagIndex.Row row)
        {
            string rarity = row.Def.rarity switch {
                "common" => "普通", "rare" => "稀有", "artifact" => "神器", "legendary" => "传说", "epic" => "史诗", _ => ""
            };
            ForgeTile(row.Def.id, 329, 9, 60);
            BagText(398, 5, 490, 37, $"{row.Title}    ·    {rarity}  {row.Badge}", Gold, 21);
            BagText(398, 40, 490, 30, $"{Key(MoveUp)}/{Key(MoveDown)} 选物    {Key(MoveLeft)}/{Key(MoveRight)} 翻阅    {Key(Interact)} 切分类", Ivory, 15);
            if (BagButton(329, 77, 180, bag.IsMaterial ? "库存概览" : "属性对比", bagSection == 0)) BagSection(0);
            if (BagButton(517, 77, 180, "获取途径", bagSection == 1)) BagSection(1);
            if (BagButton(705, 77, 182, bag.IsMaterial ? "用料清单" : "用途与引用", bagSection == 2)) BagSection(2);

            if (bagLines.Count == 0)
            {
                bagFont.fontSize = 17;
                var lines = bagSection == 0 ? bag.Info : bagSection == 1 ? bag.Sources : bag.Uses;
                foreach (var line in lines)
                {
                    string rest = line.text;
                    while (rest.Length > 0)
                    {
                        // Measure actual font widths; GetNumCharactersThatFitWithinWidth is editor-only.
                        int n = 1, end = rest.Length;
                        while (n < end)
                        {
                            int mid = (n + end + 1) / 2;
                            if (bagFont.CalcSize(new GUIContent(rest.Substring(0,mid))).x <= 538f) n = mid;
                            else end = mid - 1;
                        }
                        if (n < rest.Length && char.IsHighSurrogate(rest[n-1])) n = n == 1 ? 2 : n - 1;
                        bagLines.Add((rest.Substring(0, n), line.color));
                        rest = rest.Substring(n);
                    }
                }
            }
            int last = Math.Max(0, (bagLines.Count-1) / BagLines);
            if (bagLeaf < 0) bagLeaf = last;
            for (int i = 0; i < BagLines && bagLeaf*BagLines+i < bagLines.Count; ++i)
            {
                var line = bagLines[bagLeaf*BagLines+i];
                var c = line.color == BagIndex.Ink.Value ? Jade : line.color == BagIndex.Ink.Loss ? ForgeRose :
                    line.color == BagIndex.Ink.Heading ? Gold : Ivory;
                BagText(336, 121 + i*30, 550, 30, line.text, c);
            }
            if (last == 0) return;
            if (bagLeaf > 0 && BagButton(329, 400, 112, "上一页")) bagLeaf--;
            if (bagLeaf < last && BagButton(775, 400, 112, "下一页")) bagLeaf++;
            BagText(446, 400, 324, 37, $"详情 {bagLeaf+1} / {last+1}", Ivory, 17, true);
        }
    }
}
