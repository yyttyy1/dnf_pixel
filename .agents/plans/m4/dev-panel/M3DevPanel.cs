#if DEVELOPMENT_BUILD && !UNITY_EDITOR
using System;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    // The existing HUD supplies scale, font, textures and the town-only draw pass.
    public sealed partial class M3TownHud
    {
        internal bool DevPanelOpen { get; private set; }
        private int devRoom, devItem, devClue;
        private string level = "1", amount = "1", seed = "411", samples = "1";
        private string feedback = "模拟掉落只展示结果，不会领取或放入背包。";
        private bool repeat;
        private GUIStyle devField;

        private bool DrawDevPanel()
        {
            if (HasModal || Game.KeyBindings.IsOpen) return false;
            var sandbox = Game.Sandbox;
            if (!DevPanelOpen)
            {
                if (!GUI.Button(new Rect(1032, 82, 224, 38), "开发工具 · 仅内存", button)) return false;
                Game.Input.ClearUnconsumed();
                DevPanelOpen = true;
                level = Game.Service.Profile.level.ToString();
            }
            if (devField == null) devField = new GUIStyle(GUI.skin.textField) {
                font = font, fontSize = 18, alignment = TextAnchor.MiddleCenter
            };
            Box(new Rect(0, 0, W, H), inkTexture);
            Box(new Rect(140, 46, 1000, 628), panelStyle);
            Label(new Rect(174, 73, 640, 50), "开发工具 · 临时角色", title);
            if (GUI.Button(new Rect(1002, 74, 104, 38), "回城镇", button)) CloseDevPanel();
            Label(new Rect(174, 121, 910, 35), $"Lv.{Game.Service.Profile.level}    背包 " +
                $"{Game.Service.Profile.inventory.Count}/{ProgressionService.InventoryCapacity}    仅存于本次运行，退出后清空。", body);

            var rooms = sandbox.Config.dungeons;
            int layer = 0;
            if (rooms != null && rooms.Length > 0)
            {
                Choose(174, "关卡", ref devRoom, rooms.Length);
                layer = rooms[devRoom].layer;
                Label(new Rect(358, 180, 310, 35), $"第 {layer} 层 · {rooms[devRoom].name}", body);
                if (GUI.Button(new Rect(920, 174, 186, 38), "直接进房", button))
                {
                    if (Game.JumpDevLayer(layer, out feedback)) { CloseDevPanel(); return true; }
                }
            }
            Label(new Rect(174, 242, 150, 32), "等级", heading);
            level = GUI.TextField(new Rect(294, 236, 138, 38), level, 3, devField);
            Label(new Rect(459, 243, 430, 36), $"1–{sandbox.Config.progression.Length} 级 · 重置本级经验", small);
            if (GUI.Button(new Rect(920, 236, 186, 38), "设置等级", button))
                feedback = int.TryParse(level, out int target) ? sandbox.SetLevel(target) : "请输入整数等级";

            var items = sandbox.Config.items;
            if (items != null && items.Length > 0)
            {
                Choose(298, "物品", ref devItem, items.Length);
                var selected = items[devItem];
                int have = selected.kind == "material" ? Game.Service.MaterialCount(selected.id) :
                    Game.Service.Profile.inventory.FindAll(i => i.itemId == selected.id).Count;
                Label(new Rect(358, 305, 355, 32), $"{selected.name}  ·  已有 {have}", body);
                Label(new Rect(705, 306, 70, 30), "数量", small);
                amount = GUI.TextField(new Rect(762, 298, 130, 38), amount, 4, devField);
                if (GUI.Button(new Rect(920, 298, 186, 38), selected.kind == "material" ? "发放材料" : "发放装备", button))
                    feedback = int.TryParse(amount, out int qty) ? sandbox.Give(selected.id, qty) : "请输入整数数量";
            }

            var clues = Array.FindAll(sandbox.World.Interactables, r => r.outcomeKind == "clue");
            if (clues.Length > 0)
            {
                Choose(360, "线索", ref devClue, clues.Length);
                var clue = clues[devClue];
                Label(new Rect(358, 367, 530, 35), clue.name + " · " + clue.outcomeValue, body);
                if (GUI.Button(new Rect(920, 360, 186, 38), sandbox.World.HasEvent(clue.outcomeValue) ? "取消已发现" : "标记已发现", button))
                    feedback = sandbox.ToggleDiscovery(clue.outcomeValue);
            }

            Label(new Rect(174, 426, 670, 34), "掉落模拟    每次从新角色开始，种子逐次加一", heading);
            Label(new Rect(174, 480, 64, 32), "种子", body);
            seed = GUI.TextField(new Rect(238, 473, 272, 38), seed, 20, devField);
            Label(new Rect(530, 480, 64, 32), "次数", body);
            samples = GUI.TextField(new Rect(590, 473, 96, 38), samples, 4, devField);
            if (GUI.Button(new Rect(704, 473, 188, 38), repeat ? "重复通关" : "首次通关", button)) repeat = !repeat;
            if (GUI.Button(new Rect(920, 473, 186, 38), $"模拟第 {layer} 层", button))
                feedback = long.TryParse(seed, out long start) && int.TryParse(samples, out int count)
                    ? sandbox.Preview(layer, start, count, repeat) : "请输入整数种子和次数";

            Box(new Rect(174, 534, 932, 112), boxStyle);
            Label(new Rect(194, 549, 892, 88), feedback, body);
            return true;
        }

        private void Choose(int y, string text, ref int index, int count)
        {
            Label(new Rect(174, y + 6, 72, 32), text, heading);
            if (GUI.Button(new Rect(256, y, 44, 38), "<", button)) index = (index + count - 1) % count;
            if (GUI.Button(new Rect(304, y, 44, 38), ">", button)) index = (index + 1) % count;
        }

        private void CloseDevPanel()
        {
            GUI.FocusControl(null);
            Game.Input.ClearUnconsumed();
            DevPanelOpen = false;
        }
    }
}
#endif
