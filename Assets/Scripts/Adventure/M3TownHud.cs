using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed class M3TownHud : MonoBehaviour
    {
        private const float W = 1280, H = 720;
        private readonly Color ink = new Color32(22, 21, 32, 242);
        private readonly Color panel = new Color32(39, 37, 53, 247);
        private readonly Color brass = new Color32(166, 118, 74, 255);
        private readonly Color gold = new Color32(255, 217, 136, 255);
        private readonly Color ivory = new Color32(250, 239, 214, 255);
        private readonly Color coral = new Color32(255, 123, 105, 255);
        private readonly Color jade = new Color32(109, 226, 185, 255);
        private Font font;
        private GUIStyle title, heading, body, small, footer, button, panelStyle, boxStyle, redButton;
        private Texture2D inkTexture, panelTexture, buttonTexture, brassTexture;
        private Vector2 inventoryScroll;
        private string selectedInstanceId;
        private string modal = "";
        private WorldInteractableDefinition current;

        public M3TownGame Game { get; set; }
        public bool HasModal => !string.IsNullOrEmpty(modal);

        private void Awake()
        {
            font = Font.CreateDynamicFontFromOSFont(new[] {
                "Microsoft YaHei", "Microsoft YaHei UI", "SimHei", "PingFang SC", "Noto Sans CJK SC", "Arial"
            }, 22);
            inkTexture = Texture(ink);
            panelTexture = Texture(panel);
            buttonTexture = Texture(new Color32(66, 61, 83, 255));
            brassTexture = Texture(brass);
            title = Style(32, gold, FontStyle.Bold);
            heading = Style(22, ivory, FontStyle.Bold);
            body = Style(18, ivory, FontStyle.Normal);
            small = Style(15, new Color32(211, 201, 184, 255), FontStyle.Normal);
            footer = Style(14, new Color32(224, 214, 194, 255), FontStyle.Normal);
            footer.wordWrap = false;
            button = Style(17, ivory, FontStyle.Normal);
            button.normal.background = buttonTexture;
            button.hover.background = brassTexture;
            button.active.background = brassTexture;
            button.alignment = TextAnchor.MiddleCenter;
            button.padding = new RectOffset(10, 10, 6, 6);
            redButton = new GUIStyle(button);
            redButton.normal.textColor = coral;
            panelStyle = new GUIStyle { normal = { background = panelTexture } };
            boxStyle = new GUIStyle { normal = { background = inkTexture } };
        }

        private GUIStyle Style(int size, Color color, FontStyle style) => new GUIStyle {
            font = font, fontSize = size, fontStyle = style, normal = { textColor = color }, wordWrap = true,
        };

        private static Texture2D Texture(Color color)
        {
            var texture = new Texture2D(1, 1, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point };
            texture.SetPixel(0, 0, color);
            texture.Apply(false, true);
            return texture;
        }

        public void OpenInteractable(WorldInteractableDefinition row)
        {
            current = row;
            selectedInstanceId = null;
            if (row.kind == "repair") modal = "repair";
            else if (row.kind == "clue") modal = "clue";
            else modal = row.outcomeValue ?? "";
        }

        public void CloseModal()
        {
            modal = "";
            current = null;
        }

        private void OnGUI()
        {
            if (Game == null || Game.Service == null) return;
            float scale = Mathf.Min(Screen.width / W, Screen.height / H);
            float offsetX = (Screen.width - W * scale) * .5f;
            float offsetY = (Screen.height - H * scale) * .5f;
            GUI.matrix = Matrix4x4.TRS(new Vector3(offsetX, offsetY, 0), Quaternion.identity,
                new Vector3(scale, scale, 1));
            if (Game.Mode == M3Mode.Town)
            {
                DrawTownChrome();
                if (HasModal) DrawModal();
            }
            else DrawDungeon();
        }

        private void DrawTownChrome()
        {
            var profile = Game.Service.Profile;
            Box(new Rect(0, 0, W, 68), inkTexture);
            Label(new Rect(28, 13, 320, 36), "暮铃镇 · 山城入口", title);
            Label(new Rect(340, 18, 500, 34),
                $"剑士 Lv.{profile.level}  经验 {profile.experience}/{Game.Service.LevelData.expToNext}   " +
                Materials(profile), body);
            if (GUI.Button(new Rect(1024, 14, 112, 38), Game.Input.KeyLabel(InputActionId.QuickSave) + " 保存", button))
                Game.SaveNow();
            if (GUI.Button(new Rect(1144, 14, 112, 38), "按键设置", button)) Game.OpenInputSettings();

            Box(new Rect(0, 674, W, 46), inkTexture);
            string directions = InputKeyCatalog.DisplayName(Game.Input.Profile.GetKey(InputActionId.MoveLeft)) +
                                InputKeyCatalog.DisplayName(Game.Input.Profile.GetKey(InputActionId.MoveUp)) +
                                InputKeyCatalog.DisplayName(Game.Input.Profile.GetKey(InputActionId.MoveDown)) +
                                InputKeyCatalog.DisplayName(Game.Input.Profile.GetKey(InputActionId.MoveRight));
            Label(new Rect(24, 684, 750, 28),
                $"[{directions}] 行走与纵深换位   [{Game.Input.KeyLabel(InputActionId.Interact)}] 靠近后交互   " +
                $"[{Game.Input.KeyLabel(InputActionId.Pause)}] 返回/关闭", footer);
            Label(new Rect(774, 684, 486, 28), Game.Message ?? "", footer);
            if (!HasModal && !string.IsNullOrEmpty(Game.InteractionPrompt))
            {
                Box(new Rect(386, 616, 508, 46), panelStyle);
                Label(new Rect(402, 624, 476, 30), Game.InteractionPrompt, body);
            }
        }

        private void DrawModal()
        {
            GUI.color = new Color(1, 1, 1, .55f);
            Box(new Rect(0, 68, W, 606), inkTexture);
            GUI.color = Color.white;
            switch (modal)
            {
                case "repair": DrawRepair(); break;
                case "clue": DrawClue(); break;
                case "notice_board": DrawNoticeBoard(); break;
                case "dojo": DrawDojo(); break;
                case "workshop": DrawWorkshop(); break;
                case "storage": DrawStorage(); break;
                case "inn": DrawInn(); break;
                case "gate": DrawGate(); break;
                default: CloseModal(); break;
            }
        }

        private void Frame(string headingText, float height = 508)
        {
            float y = (720 - height) * .5f;
            Box(new Rect(170, y, 940, height), panelStyle);
            Label(new Rect(198, y + 18, 760, 42), headingText, title);
            if (GUI.Button(new Rect(1006, y + 18, 76, 36), "关闭", button)) CloseModal();
        }

        private void DrawRepair()
        {
            Frame(current.name);
            var preview = Game.World.PreviewRepair(current.id);
            Label(new Rect(206, 220, 360, 32), preview.Cost, heading);
            Label(new Rect(206, 266, 820, 76), preview.Consequence, body);
            Label(new Rect(206, 354, 820, 48), current.confirmText, small);
            Label(new Rect(206, 414, 820, 48),
                preview.CanConfirm ? "确认后将原子完成：检查、扣除、写标记、开放路线与保存。" : preview.Reason, small);
            if (preview.CanConfirm &&
                GUI.Button(new Rect(394, 542, 220, 46), "确认修复并交付", button))
                Game.ConfirmRepair(current);
            if (GUI.Button(new Rect(666, 542, 220, 46), "取消，不扣材料", button)) CloseModal();
        }

        private void DrawClue()
        {
            Frame(current.name, 420);
            Label(new Rect(206, 230, 820, 72), current.description, body);
            if (GUI.Button(new Rect(206, 386, 260, 44), "记下线索并关闭", button)) CloseModal();
        }

        private void DrawNoticeBoard()
        {
            Frame("公告栏 · 主线、线索与世界变化", 520);
            var world = Game.World;
            float y = 208;
            string[] lines = {
                Game.Service.MaterialCount(WorldService.KeyMaterial) > 0
                    ? "山道首通已带回唯一材料：暮铃铜丝绳。断桥与钟楼只能选择一处。"
                    : "主线：从山门进入山道，完成第一趟巡山偶战斗；首通必得暮铃铜丝绳。",
                world.State.landmarkChoice == "bridge"
                    ? "已完成：断桥接通，哨塔侧路可直达守门人。"
                    : world.State.landmarkChoice == "clock"
                        ? "已完成：钟楼恢复摆动，旧门后可在首领预警时敲铃。"
                        : "未选择：查看断桥/钟楼时先读用途、代价和后果，确认才会扣除。",
                world.HasEvent(WorldService.HiddenEventId)
                    ? "传闻已解：守门人撞开裂墙，点灯人获救，整条街灯火恢复。"
                    : "线索：钟楼南侧裂墙与守门人盾沿齐高；战斗中留意他撞墙后的异常。",
                world.Facility("town.inn") == "open"
                    ? "旅店药铺：已经完成过一次明确休整，营业窗灯已点亮。"
                    : "旅店药铺：可进入完成休整；恢复后窗灯和药炉状态会改变。",
            };
            foreach (var line in lines)
            {
                Box(new Rect(202, y, 876, 72), boxStyle);
                Label(new Rect(220, y + 14, 840, 48), line, body);
                y += 82;
            }
        }

        private void DrawDojo()
        {
            Frame("暮铃道场 · 训练与已开放试炼", 520);
            var profile = Game.Service.Profile;
            Label(new Rect(206, 202, 860, 54),
                "沿用 M1/M2 的手动战斗、房间重练、首通幂等与装备构筑；不提供自动讨伐、托管或扫荡。", body);
            float y = 270;
            for (int layer = 1; layer <= 3; layer++)
            {
                bool open = Game.Service.CanEnterLayer(layer, out string reason);
                var room = Game.Service.Catalog.Dungeon(layer);
                if (layer == 1)
                {
                    if (GUI.Button(new Rect(206, y, 860, 48),
                        "进入山道训练房 · 巡山偶教学（手动战斗）", button))
                        Game.EnterLayer(1);
                    y += 58;
                    continue;
                }
                if (!open) continue;
                if (GUI.Button(new Rect(206, y, 860, 48),
                    $"进入第 {layer} 层 · {room.name}（当前可进入）", button))
                    Game.EnterLayer(layer);
                y += 58;
            }
            Label(new Rect(206, 456, 860, 44),
                $"当前四槽与强化直接生效；武器强化标记：{FlagText(profile, "weapon.enhancement.1")}", small);
        }

        private void DrawGate()
        {
            Frame("山门与路牌 · 当前可进入的地区", 540);
            Label(new Rect(206, 202, 860, 44),
                "只列出当前实际可进入的路线。普通试炼遵守 M2 等级/装备门槛；修通路线改变进入或处理方式。", small);
            float y = 266;
            foreach (var route in Game.World.AvailableRoutes())
            {
                Box(new Rect(202, y, 876, 76), boxStyle);
                var area = Game.World.Area(route.area);
                Label(new Rect(220, y + 8, 620, 28), $"{route.name}  ·  {area.name}", heading);
                Label(new Rect(220, y + 40, 650, 26), route.description, small);
                if (GUI.Button(new Rect(936, y + 18, 126, 40), "进入", button))
                    Game.OpenRoute(route.id);
                y += 86;
            }
            if (y == 266) Label(new Rect(206, 286, 840, 40), "当前没有可进入的路线。", body);
        }

        private void DrawWorkshop()
        {
            Frame("工坊 · M2 配方、强化与材料", 560);
            var profile = Game.Service.Profile;
            Label(new Rect(206, 202, 860, 34), "材料：" + Materials(profile), heading);
            float y = 252;
            foreach (var recipe in Game.Service.Catalog.Config.recipes)
            {
                var output = Game.Service.Catalog.Item(recipe.outputItem);
                bool unlocked = string.IsNullOrEmpty(recipe.unlockFlag) ||
                                profile.unlockedFeatures.Contains(recipe.unlockFlag);
                bool made = profile.recipes.Exists(mark => mark.recipeId == recipe.id);
                bool can = unlocked && (!made || recipe.repeatable);
                Box(new Rect(202, y, 876, 68), boxStyle);
                Label(new Rect(220, y + 8, 600, 30),
                    $"{output.name}  ·  {CostText(recipe.materialCosts)}", body);
                Label(new Rect(220, y + 40, 590, 22),
                    !unlocked ? "尚未达到解锁条件" : made && !recipe.repeatable ? "该图纸已制作" :
                    "点击制作；材料不足时整次事务不扣费", small);
                if (can && GUI.Button(new Rect(962, y + 14, 96, 40), "制作", button))
                    Game.Craft(recipe.id);
                y += 78;
            }
            var preset = CombatBuildFactory.ActivePreset(profile);
            var weapon = Game.Find(preset.weapon);
            if (weapon != null)
            {
                string weaponName = Game.Service.Catalog.Item(weapon.itemId).name;
                if (GUI.Button(new Rect(202, 500, 876, 42),
                    $"强化当前武器：{weaponName} +{weapon.enhancement}（只消耗本次材料，失败不碎装）", button))
                    Game.EnhanceSelected(weapon.instanceId);
            }
        }

        private void DrawStorage()
        {
            Frame("仓库与装备架 · 四槽、背包、双预设", 560);
            var profile = Game.Service.Profile;
            Box(new Rect(202, 202, 210, 70), boxStyle);
            if (GUI.Button(new Rect(212, 216, 92, 40),
                (profile.activePresetId == "build_a" ? "● " : "") + "预设 A", button))
                Game.SwitchPreset("build_a");
            if (GUI.Button(new Rect(310, 216, 92, 40),
                (profile.activePresetId == "build_b" ? "● " : "") + "预设 B", button))
                Game.SwitchPreset("build_b");
            var active = CombatBuildFactory.ActivePreset(profile);
            string[] slots = { "武器", "上衣", "鞋", "饰品" };
            string[] ids = { active.weapon, active.top, active.boots, active.accessory };
            for (int i = 0; i < 4; i++)
                Label(new Rect(202, 286 + i * 48, 250, 34), slots[i] + "  " + ItemLabel(ids[i]), body);
            Box(new Rect(470, 202, 370, 382), boxStyle);
            Label(new Rect(486, 212, 330, 30), $"背包 {profile.inventory.Count}/{ProgressionService.InventoryCapacity}", heading);
            Rect view = new Rect(486, 250, 334, 320);
            inventoryScroll = GUI.BeginScrollView(view, inventoryScroll,
                new Rect(0, 0, 316, profile.inventory.Count * 38 + 6));
            for (int i = 0; i < profile.inventory.Count; i++)
            {
                var item = profile.inventory[i];
                if (GUI.Button(new Rect(0, i * 38, 312, 34),
                    (item.instanceId == selectedInstanceId ? "▶ " : "") + ItemLabel(item.instanceId), button))
                    selectedInstanceId = item.instanceId;
            }
            GUI.EndScrollView();
            var selected = Game.Find(selectedInstanceId);
            if (selected != null)
            {
                var definition = Game.Service.Catalog.Item(selected.itemId);
                Box(new Rect(858, 202, 224, 382), boxStyle);
                Label(new Rect(872, 216, 196, 150),
                    definition.name + "\n" + Rarity(definition.rarity) + "\n" + Stats(definition) +
                    "\n" + EffectDescription(definition), small);
                if (!Game.IsEquipped(selected.instanceId) &&
                    GUI.Button(new Rect(874, 382, 192, 42), "装备", button))
                    Game.EquipSelected(selected.instanceId);
                if (Game.IsEquipped(selected.instanceId) &&
                    GUI.Button(new Rect(874, 430, 192, 42), "卸下", button))
                    Game.UnequipSelected(selected.instanceId);
                if (definition.slot == "weapon" && selected.enhancement < 3 &&
                    GUI.Button(new Rect(874, 478, 192, 42), "送至工坊强化", button))
                    Game.EnhanceSelected(selected.instanceId);
            }
        }

        private void DrawInn()
        {
            Frame("旅馆与药铺 · 明确休整", 430);
            var open = Game.World.Facility("town.inn") == "open";
            Label(new Rect(206, 220, 820, 64),
                open ? "药炉与客房正在营业；休整会把生命与 MP 恢复到安全满值，下一次战斗从满状态开始。"
                    : "客房与药炉正在整理。提交一次休整后，营业窗灯会点亮，生命与 MP 恢复到安全满值。", body);
            if (GUI.Button(new Rect(206, 340, 260, 46), open ? "再次休整并恢复" : "休整并恢复", button))
                Game.RestAtInn();
            Label(new Rect(486, 348, 520, 32),
                open ? "地图状态：旅店营业窗灯已点亮" : "地图状态：整理 / 尚未营业", jadeText());
        }

        private GUIStyle jadeText()
        {
            var style = new GUIStyle(body);
            style.normal.textColor = jade;
            return style;
        }

        private void DrawDungeon()
        {
            var battle = Game.Session.Battle;
            if (battle == null) return;
            var build = battle.Build;
            Box(new Rect(24, 20, 410, 102), panelStyle);
            Label(new Rect(40, 28, 378, 32),
                $"Lv.{Game.Service.Profile.level}  {battle.CurrentRoomName}", heading);
            Label(new Rect(40, 64, 378, 48),
                $"HP {battle.Hp:0}/{battle.MaxHp:0}   MP {battle.Mp:0}/{battle.MaxMp:0}\n" +
                $"攻击 ×{build.attackScale:0.00}   冷却 ×{build.cooldownScale:0.00}", body);
            Box(new Rect(448, 20, 430, 78), panelStyle);
            Label(new Rect(462, 28, 400, 44), Game.Session.LastMessage, body);
            if (Game.Session.WorldBoss && Game.Session.BellAvailable)
                Label(new Rect(462, 66, 400, 24),
                    $"旧门铜铃：按 [{Game.Input.KeyLabel(InputActionId.Interact)}] 敲响一次", small);
            if (GUI.Button(new Rect(892, 28, 104, 42), "按键设置", button)) Game.OpenInputSettings();
            if (GUI.Button(new Rect(1004, 28, 250, 42), "保存并返回暮铃镇", button)) Game.LeaveDungeon();
            Box(new Rect(64, 656, 1152, 46), panelStyle);
            Label(new Rect(80, 664, 1120, 30), CombatHints(), small);
            bool overlay = Game.Paused || Game.Session.GateReached || Game.Session.Completed ||
                           Game.Session.RewardBlocked || battle.Phase == BattlePhase.Defeated;
            if (!overlay) return;
            Box(new Rect(384, 202, 512, 308), panelStyle);
            string titleText = "战斗暂停", detail = $"按 [{Game.Input.KeyLabel(InputActionId.Pause)}] 继续当前房间";
            if (Game.Session.Completed)
            {
                titleText = "路线首领已击败";
                detail = "首通与路线状态已保存；返回城镇后桥/钟、灯与传送点保持一致。";
            }
            else if (battle.Phase == BattlePhase.Defeated)
            {
                titleText = "本次挑战失败";
                detail = "只重练当前首领房，不清除修复选择、材料、装备或城镇变化。";
            }
            Label(new Rect(414, 230, 452, 40), titleText, title);
            Label(new Rect(424, 286, 432, 70), detail, body);
            if (GUI.Button(new Rect(424, 384, 210, 44),
                "只重练当前房 [" + Game.Input.KeyLabel(InputActionId.Retry) + "]", button))
                Game.RetryCurrentRoom();
            if (GUI.Button(new Rect(646, 384, 210, 44), "保存并返回城镇", button))
                Game.LeaveDungeon();
            if (Game.Session.RewardBlocked &&
                GUI.Button(new Rect(424, 438, 210, 44), "重试本次结算", button))
                Game.RetryReward();
        }

        private string CombatHints()
        {
            var input = Game.Input.Profile;
            string directions = InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveLeft)) +
                                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveUp)) +
                                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveDown)) +
                                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveRight));
            return "方向 [" + directions + "]  " +
                   KeyHint(input, InputActionId.BasicAttack, "普攻") +
                   KeyHint(input, InputActionId.Jump, "跳跃") +
                   KeyHint(input, InputActionId.Chase, "追斩") +
                   KeyHint(input, InputActionId.Break, "破势") +
                   KeyHint(input, InputActionId.Guard, "回风守") +
                   KeyHint(input, InputActionId.Retry, "重练") +
                   KeyHint(input, InputActionId.Pause, "暂停");
        }

        private static string KeyHint(InputProfile profile, InputActionId action, string label) =>
            "[" + InputKeyCatalog.DisplayName(profile.GetKey(action)) + "]" + label + "  ";

        private string ItemLabel(string instanceId)
        {
            if (string.IsNullOrEmpty(instanceId)) return "未装备";
            var item = Game.Find(instanceId);
            if (item == null) return "未装备";
            try { return Game.Service.Catalog.Item(item.itemId).name + (item.enhancement > 0 ? " +" + item.enhancement : ""); }
            catch { return item.itemId; }
        }

        private string FlagText(GameProfile profile, string flag) =>
            profile.unlockedFeatures.Contains(flag) ? "已达成" : "未达成";

        private static string Rarity(string value) =>
            value == "epic" ? "史诗" : value == "rare" ? "稀有" : "普通";

        private string Stats(ItemDefinition item)
        {
            var parts = new List<string>();
            foreach (var stat in item.baseStats)
                parts.Add(stat.stat == "MaxHp" ? "生命" + Signed(stat.value) :
                    stat.stat == "MaxMp" ? "MP" + Signed(stat.value) :
                    stat.stat == "Attack" ? "攻击" + Signed(stat.value) : "防御" + Signed(stat.value) + "%");
            return parts.Count == 0 ? "无数值属性" : string.Join(" ", parts);
        }

        private string EffectDescription(ItemDefinition item)
        {
            var parts = new List<string>();
            foreach (var id in item.effectIds)
            {
                var modifier = Game.Service.Catalog.Modifier(id);
                if (modifier.operation == "RestoreMp") parts.Add("普攻回蓝 +" + modifier.value);
                else if (modifier.operation == "RefundCooldownMs") parts.Add("追斩命中返冷却 " + modifier.value + "ms");
                else if (modifier.operation == "EmpowerNextBreakPercent") parts.Add("精准格挡后破势 +" + modifier.value + "%");
                else if (modifier.operation == "CooldownReductionPercent") parts.Add("冷却 -" + modifier.value + "%");
                else if (modifier.operation == "DamageTakenPercent") parts.Add("承伤 +" + modifier.value + "%");
            }
            return parts.Count == 0 ? "无额外规则效果" : string.Join("；", parts);
        }

        private static string Signed(float value) => (value >= 0 ? "+" : "") + value.ToString("0.##");

        private string CostText(MaterialCostData[] costs)
        {
            var parts = new List<string>();
            foreach (var cost in costs)
                parts.Add(Game.Service.Catalog.Item(cost.itemId).name + "×" + cost.quantity);
            return string.Join(" ", parts);
        }

        private string Materials(GameProfile profile)
        {
            var parts = new List<string>();
            foreach (var stack in profile.materials)
                parts.Add(Game.World.ItemName(stack.itemId) + "×" + stack.quantity);
            return parts.Count == 0 ? "无材料" : string.Join("  ", parts);
        }

        private static void Box(Rect rect, GUIStyle style) => GUI.Box(rect, "", style);
        private static void Box(Rect rect, Texture2D texture) => GUI.DrawTexture(rect, texture);
        private static void Label(Rect rect, string text, GUIStyle style) => GUI.Label(rect, text ?? "", style);

        private void OnDestroy()
        {
            if (font) Destroy(font);
            if (inkTexture) Destroy(inkTexture);
            if (panelTexture) Destroy(panelTexture);
            if (buttonTexture) Destroy(buttonTexture);
            if (brassTexture) Destroy(brassTexture);
        }
    }
}
