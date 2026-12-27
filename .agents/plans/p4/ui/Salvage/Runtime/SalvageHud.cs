using System;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        SalvageBench salvage;
        GUIStyle salvageText;

        void CloseSalvage() => salvage = null;
        bool SalvageBack() => salvage != null && salvage.Cancel();

        bool SalvageReady()
        {
            if (!game.Walking || world.AtQuay || world.Party != null || world.TravelOpen)
            {
                CloseSalvage();
                return false;
            }
            if (salvage == null || salvage.Owner != game.P) salvage = new SalvageBench(game.Service);
            return true;
        }

        void SalvageAdvance()
        {
            bool commit = salvage.Reviewing && salvage.Confirm;
            bool ok = salvage.Advance();
            game.Sound(!ok ? "UiError" : commit ? "Saved" : "UiConfirm");
            Fence();
        }

        void SalvageKeys()
        {
            if (!SalvageReady()) return;
            if (salvage.Reviewing)
            {
                if (keys.IsPressed(MoveLeft)) salvage.Confirm = false;
                else if (keys.IsPressed(MoveRight)) salvage.Confirm = true;
                else if (keys.IsPressed(Interact)) SalvageAdvance();
                return;
            }
            int index = salvage.Index;
            if (keys.IsPressed(MoveUp)) salvage.Select(index - 1);
            else if (keys.IsPressed(MoveDown)) salvage.Select(index + 1);
            else if (keys.IsPressed(MoveLeft)) salvage.Select(index - SalvageBench.PageSize);
            else if (keys.IsPressed(MoveRight)) salvage.Select(index + SalvageBench.PageSize);
            else if (keys.IsPressed(Interact)) SalvageAdvance();
        }

        void SalvageLabel(int x, int y, int w, int h, string text, Color color, int size = 17)
        {
            if (salvageText == null) salvageText = Style(size, color);
            salvageText.fontSize = size;
            salvageText.normal.textColor = color;
            Label(x, y, w, text, salvageText, h);
        }

        void DrawSalvage(Rect area)
        {
            if (!SalvageReady())
            {
                Label(25, 170, 850, "请先完成结算，独自回到暮铃镇后再分解。", body);
                return;
            }
            ForgeFill(area, Ink);
            Panel(5, 4, 354, 442);
            Panel(369, 4, 526, 442);
            SalvageLabel(20, 10, 325, 38, $"背包装备    {salvage.Rows.Count} / {game.P.inventoryCapacity}", Gold, 21);
            if (SalvageList()) return;

            bool done = salvage.Receipt != null;
            bool review = salvage.Reviewing;
            var row = salvage.Selected;
            string title = done ? "分解完成 · 已存档" : review ? "确认分解这件装备？" : "分解机  /  单件预览";
            SalvageLabel(390, 10, 480, 44, title, done ? Jade : Gold, 23);
            if (done)
                SalvageLabel(390, 62, 490, 73, salvage.Receipt, Ivory, 19);
            else if (row == null)
            {
                SalvageLabel(390, 145, 480, 100, "背包里还没有装备。\n获得多余装备后，可以在这里换成材料。", Ivory, 19);
                return;
            }
            else
            {
                ForgeTile(row.Item, 390, 60, 48);
                SalvageLabel(450, 55, 425, 32, $"#{salvage.Index + 1}   {row.Name}  ×1", Ivory, 21);
                SalvageLabel(450, 86, 425, 29, row.Detail, ForgeMuted);
                if (salvage.Blocked != null)
                {
                    SalvageLabel(390, 130, 480, 42, $"已锁定    ·    同款持有 {row.Copies} 件", Gold, 20);
                    if (row.Usage.Length != 0) SalvageLabel(390, 175, 480, 67, "使用中：" + row.Usage, Jade);
                    SalvageLabel(390, 243, 480, 86, salvage.Blocked, Ivory, 18);
                    SalvageLabel(390, 342, 480, 89, "请选择其他装备。锁定物品不能放入分解机。", ForgeMuted);
                    return;
                }
                SalvageLabel(390, 116, 480, 35, $"消耗 1 件    ·    同款 {row.Copies} → {row.Copies - 1}    ·    空出 1 格", Ivory);
            }
            ForgeFill(new Rect(387, 158, 490, 90), new Color32(35, 62, 65, 255));
            ForgeTile(salvage.Material, 401, 180, 46);
            SalvageLabel(460, 163, 410, 40, (done ? "已获得  " : "将获得  ") + salvage.Yield, Jade, 21);
            SalvageLabel(460, 202, 410, 38, salvage.Balance, Ivory, 18);
            SalvageLabel(390, 250, 480, 36, salvage.Cost, Ivory);
            if (done)
            {
                SalvageLabel(390, 292, 480, 54, "材料已放入背包。装备序号已更新。", Jade);
                if (Button(390, 375, 222, Key(Interact) + "   继续选物", true)) SalvageAdvance();
                return;
            }
            if (review)
            {
                SalvageLabel(390, 287, 480, 36, "分解后装备永久消失，无法找回。", ForgeRose, 19);
                SalvageLabel(390, 324, 485, 42, $"{Key(MoveLeft)} / {Key(MoveRight)} 选择    {Key(Interact)} 执行    {Key(Pause)} 取消", Ivory);
                if (Button(390, 375, 222, !salvage.Confirm ? "› 取消" : "取消", !salvage.Confirm))
                { salvage.Confirm = false; SalvageAdvance(); return; }
                if (Button(639, 375, 232, salvage.Confirm ? "› 确认分解" : "确认分解", salvage.Confirm))
                { salvage.Confirm = true; SalvageAdvance(); }
                return;
            }
            string guide = $"{Key(MoveUp)} / {Key(MoveDown)} 选物    {Key(MoveLeft)} / {Key(MoveRight)} 翻页\n每次仅分解选中的一件，分解前需再次确认。";
            SalvageLabel(390, 286, 485, 84, salvage.Error == null ? guide : "未分解：" + salvage.Error,
                salvage.Error == null ? ForgeMuted : ForgeRose);
            // The first button occupies the later cancel position so a double click cannot commit.
            if (Button(390, 375, 222, Key(Interact) + "   核对分解", true)) SalvageAdvance();
        }

        bool SalvageList()
        {
            int size = SalvageBench.PageSize, count = salvage.Rows.Count;
            int first = salvage.Index / size * size;
            for (int i = first; i < Math.Min(first + size, count); i++)
            {
                var row = salvage.Rows[i];
                bool selected = i == salvage.Index && salvage.Receipt == null;
                int y = 52 + (i - first) * 52;
                var rect = new Rect(14, y, 336, 48);
                bool hover = !salvage.Reviewing && rect.Contains(Event.current.mousePosition);
                ForgeFill(rect, selected ? new Color32(91, 69, 47, 255) : hover ? new Color32(63, 67, 91, 255) : new Color32(35, 44, 63, 255));
                ForgeTile(row.Item, 23, y + 7, 34);
                SalvageLabel(64, y, 208, 48, (selected ? "› " : "") + $"#{i + 1}  {row.Name}", selected ? Gold : Ivory);
                string state = row.Usage.Length > 0 ? "使用中" : row.Reason != null ? "锁定" : "可选";
                SalvageLabel(279, y, 69, 48, state, row.Reason == null ? Jade : ForgeMuted, 16);
                if (salvage.Reviewing || !GUI.Button(rect, GUIContent.none, GUIStyle.none)) continue;
                salvage.Select(i);
                return true;
            }
            if (count == 0) SalvageLabel(22, 162, 300, 40, "暂无装备", ForgeMuted, 19);
            else SalvageLabel(152, 375, 94, 50, $"{first / size + 1} / {(count + size - 1) / size}", Ivory, 19);
            if (salvage.Reviewing) return false;
            if (first > 0 && Button(14, 375, 110, "上一页")) { salvage.Select(first - size); return true; }
            if (first + size < count && Button(240, 375, 110, "下一页")) { salvage.Select(first + size); return true; }
            return false;
        }
    }
}
