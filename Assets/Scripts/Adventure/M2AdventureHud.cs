using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed class M2AdventureHud : MonoBehaviour
    {
        private const float W = 1280, H = 720;
        private readonly Color ink = new Color32(22, 21, 32, 245);
        private readonly Color panel = new Color32(39, 37, 53, 245);
        private readonly Color brass = new Color32(166, 118, 74, 255);
        private readonly Color gold = new Color32(255, 217, 136, 255);
        private readonly Color ivory = new Color32(250, 239, 214, 255);
        private readonly Color jade = new Color32(109, 226, 185, 255);
        private readonly Color coral = new Color32(255, 123, 105, 255);
        private Font font;
        private GUIStyle title, heading, body, small, footer, button, panelStyle, boxStyle, redButton;
        private Vector2 inventoryScroll, recipeScroll;
        private string selectedInstanceId;
        private bool deleteArmed;
        private Texture2D inkTexture, panelTexture, buttonTexture, brassTexture;

        public M2AdventureGame Game { get; set; }

        private void Awake()
        {
            font = Font.CreateDynamicFontFromOSFont(new[] {
                "Microsoft YaHei", "Microsoft YaHei UI", "SimHei", "PingFang SC", "Noto Sans CJK SC", "Arial"
            }, 22);
            inkTexture = Texture(ink);
            panelTexture = Texture(panel);
            buttonTexture = Texture(new Color32(66, 61, 83, 255));
            brassTexture = Texture(brass);
            title = Style(34, gold, FontStyle.Bold);
            heading = Style(22, ivory, FontStyle.Bold);
            body = Style(18, ivory, FontStyle.Normal);
            small = Style(15, new Color32(207, 197, 180, 255), FontStyle.Normal);
            footer = Style(14, new Color32(220, 210, 192, 255), FontStyle.Normal);
            footer.wordWrap = false;
            button = Style(18, ivory, FontStyle.Normal);
            button.normal.background = buttonTexture;
            button.hover.background = brassTexture;
            button.active.background = brassTexture;
            button.alignment = TextAnchor.MiddleCenter;
            button.padding = new RectOffset(10, 10, 6, 6);
            redButton = new GUIStyle(button);
            redButton.normal.textColor = coral;
            panelStyle = new GUIStyle();
            panelStyle.normal.background = panelTexture;
            boxStyle = new GUIStyle(panelStyle);
            boxStyle.normal.background = inkTexture;
        }

        private GUIStyle Style(int size, Color color, FontStyle fontStyle)
        {
            return new GUIStyle {
                font = font, fontSize = size, fontStyle = fontStyle, normal = { textColor = color },
                wordWrap = true, richText = false
            };
        }

        private static Texture2D Texture(Color color)
        {
            var texture = new Texture2D(1, 1, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point };
            texture.SetPixel(0, 0, color);
            texture.Apply(false, true);
            return texture;
        }

        private void OnGUI()
        {
            if (Game == null || Game.Service == null) return;
            float scale = Mathf.Min(Screen.width / W, Screen.height / H);
            float offsetX = (Screen.width - W * scale) * .5f;
            float offsetY = (Screen.height - H * scale) * .5f;
            GUI.matrix = Matrix4x4.TRS(new Vector3(offsetX, offsetY, 0), Quaternion.identity,
                new Vector3(scale, scale, 1));
            if (Game.Mode == M2GameMode.Town) DrawTown();
            else DrawCombat();
        }

        private void DrawTown()
        {
            var profile = Game.Service.Profile;
            var build = Game.Service.CreateBuild();
            Box(new Rect(0, 0, W, H), inkTexture);
            Label(new Rect(42, 24, 900, 48), "暮铃试炼 · 养成最小闭环", title);
            Label(new Rect(866, 34, 224, 30),
                Game.Input.KeyLabel(InputActionId.QuickSave) + " 保存 · 回镇与退出自动保存", small);
            if (GUI.Button(new Rect(1090, 24, 158, 36), "按键设置", button))
                Game.OpenInputSettings();

            Box(new Rect(32, 86, 390, 590), panelTexture);
            Label(new Rect(52, 100, 340, 36), $"剑士  Lv.{profile.level}  经验 {profile.experience}/{Game.Service.LevelData.expToNext}", heading);
            Label(new Rect(52, 142, 340, 82),
                $"生命 {build.maxHp:0}    MP {build.maxMp:0}    攻击 ×{build.attackScale:0.00}\n" +
                $"减伤 {build.damageReductionPercent:0}%    额外承伤 {build.damageTakenPercent:0}%    冷却 ×{build.cooldownScale:0.00}",
                body);
            Label(new Rect(52, 228, 340, 28), "四槽装备（M2 不显示未开放空槽）", heading);
            DrawPreset(profile, "build_a", 52, 264);
            DrawPreset(profile, "build_b", 204, 264);
            var active = CombatBuildFactory.ActivePreset(profile);
            DrawSlot("武器", active.weapon, 52, 330);
            DrawSlot("上衣", active.top, 52, 374);
            DrawSlot("鞋", active.boots, 52, 418);
            DrawSlot("饰品", active.accessory, 52, 462);
            Label(new Rect(52, 522, 340, 108),
                $"规则效果：普攻回蓝 +{build.basicHitMpBonus:0}；高血额外 +{build.basicHitHighHpBonus:0}\n" +
                $"追斩命中返冷却 {build.chaseHitCooldownRefundMs:0} ms\n" +
                $"精准格挡后破势 +{build.perfectBlockBreakBonusPercent:0}%", small);

            Box(new Rect(434, 86, 366, 590), panelTexture);
            Label(new Rect(454, 100, 326, 36), $"背包 {profile.inventory.Count}/{ProgressionService.InventoryCapacity}", heading);
            DrawInventory(profile);

            Box(new Rect(812, 86, 436, 590), panelTexture);
            Label(new Rect(832, 100, 396, 36), "制作与选层", heading);
            DrawRecipes();
            Label(new Rect(832, 360, 396, 28), "地下城入口", heading);
            for (int layer = 1; layer <= 3; layer++)
            {
                bool open = Game.Service.CanEnterLayer(layer, out string reason);
                var room = Game.Service.Catalog.Dungeon(layer);
                GUI.backgroundColor = open ? Color.white : new Color(.55f, .55f, .55f, 1);
                if (GUI.Button(new Rect(832, 395 + (layer - 1) * 48, 396, 38),
                    $"第 {layer} 层 · {room.name}  {(open ? "进入 [ " + layer + " ]" : reason)}", button) && open)
                    Game.EnterLayer(layer);
                GUI.backgroundColor = Color.white;
            }
            Label(new Rect(832, 548, 396, 24), "材料：" + Materials(profile), small);
            Label(new Rect(832, 574, 396, 20), "R 只重练战斗房；删档只在城镇单独确认", small);
            if (GUI.Button(new Rect(832, 598, 180, 38),
                Game.Input.KeyLabel(InputActionId.QuickSave) + " 保存进度", button)) Game.SaveNow();
            if (GUI.Button(new Rect(1022, 598, 206, 38), "保存并退出", button)) Game.SaveAndQuit();
            string deleteText = deleteArmed ? "再次点击：删除旧档并新建" : "删档（需再次确认）";
            if (GUI.Button(new Rect(832, 642, 396, 38), deleteText, redButton))
            {
                if (!deleteArmed) deleteArmed = true;
                else { Game.DeleteSave(); deleteArmed = false; selectedInstanceId = null; }
            }
            Box(new Rect(32, 686, 1216, 28), boxStyle);
            Label(new Rect(46, 688, 1188, 24), Game.Message ?? "", footer);
        }

        private void DrawPreset(GameProfile profile, string id, float x, float y)
        {
            string name = id == "build_a" ? "预设 A" : "预设 B";
            bool active = profile.activePresetId == id;
            if (GUI.Button(new Rect(x, y, 140, 42), (active ? "● " : "○ ") + name, button))
                Game.SwitchPreset(id);
        }

        private void DrawSlot(string label, string instanceId, float x, float y)
        {
            Box(new Rect(x, y, 340, 38), boxStyle);
            string value = "未装备";
            if (!string.IsNullOrEmpty(instanceId))
            {
                var item = Game.Find(instanceId);
                if (item != null) value = ItemName(item) + (item.enhancement > 0 ? " +" + item.enhancement : "");
            }
            Label(new Rect(x + 10, y + 4, 320, 30), label + "  " + value, body);
        }

        private void DrawInventory(GameProfile profile)
        {
            if (string.IsNullOrEmpty(selectedInstanceId) && profile.inventory.Count > 0)
                selectedInstanceId = profile.inventory[profile.inventory.Count - 1].instanceId;
            Rect view = new Rect(448, 142, 304, 386);
            var content = new Rect(0, 0, 286, profile.inventory.Count * 38 + 4);
            inventoryScroll = GUI.BeginScrollView(view, inventoryScroll, content);
            for (int i = 0; i < profile.inventory.Count; i++)
            {
                var item = profile.inventory[i];
                string prefix = item.instanceId == selectedInstanceId ? "▶ " : "";
                string suffix = Game.IsEquipped(item.instanceId) ? "  [已装备]" : "";
                if (GUI.Button(new Rect(2, i * 38, 280, 34), prefix + ItemName(item) +
                    (item.enhancement > 0 ? " +" + item.enhancement : "") + suffix, button))
                    selectedInstanceId = item.instanceId;
            }
            GUI.EndScrollView();
            var selected = Game.Find(selectedInstanceId);
            if (selected == null) return;
            var definition = Game.Service.Catalog.Item(selected.itemId);
            Label(new Rect(454, 536, 326, 48),
                definition.name + " · " + Rarity(definition.rarity) + " · " + Stats(definition) +
                "\n" + EffectDescription(definition), small);
            bool accessoryLocked = definition.slot == "accessory" &&
                                   !profile.unlockedFeatures.Contains("equipment.accessory");
            if (!Game.IsEquipped(selected.instanceId) && !accessoryLocked)
            {
                if (GUI.Button(new Rect(454, 588, 152, 34), "装备", button))
                    Game.EquipSelected(selected.instanceId);
            }
            if (Game.IsEquipped(selected.instanceId) &&
                GUI.Button(new Rect(612, 588, 152, 34), "卸下", button))
                Game.UnequipSelected(selected.instanceId);
            if (definition.slot == "weapon" && selected.enhancement < 3 &&
                GUI.Button(new Rect(454, 626, 310, 34),
                    selected.enhancement == 0 ? "强化 +0 → +1（必成）" : "强化 +" + selected.enhancement + " → +" + (selected.enhancement + 1), button))
                Game.EnhanceSelected(selected.instanceId);
        }

        private void DrawRecipes()
        {
            float y = 142;
            foreach (var recipe in Game.Service.Catalog.Config.recipes)
            {
                var output = Game.Service.Catalog.Item(recipe.outputItem);
                bool unlocked = string.IsNullOrEmpty(recipe.unlockFlag) ||
                                Game.Service.Profile.unlockedFeatures.Contains(recipe.unlockFlag);
                Box(new Rect(832, y, 396, 64), boxStyle);
                Label(new Rect(842, y + 4, 376, 27),
                    output.name + "  " + CostText(recipe.materialCosts), body);
                bool made = Game.Service.Profile.recipes.Exists(mark => mark.recipeId == recipe.id);
                if (GUI.Button(new Rect(1102, y + 30, 116, 28),
                    made && !recipe.repeatable ? "已制作" : unlocked ? "制作" : "未解锁", button) && unlocked && !made)
                    Game.Craft(recipe.id);
                y += 68;
            }
        }

        private void DrawCombat()
        {
            var battle = Game.Session.Battle;
            if (battle == null) return;
            var build = battle.Build;
            Box(new Rect(24, 20, 392, 102), panelStyle);
            Label(new Rect(40, 28, 360, 32),
                $"Lv.{Game.Service.Profile.level}  第 {battle.Room + 1}/3 层  {battle.CurrentRoomName}", heading);
            Label(new Rect(40, 66, 360, 44),
                $"HP {battle.Hp:0}/{battle.MaxHp:0}   MP {battle.Mp:0}/{battle.MaxMp:0}\n" +
                $"攻击 ×{build.attackScale:0.00}  冷却 ×{build.cooldownScale:0.00}", body);
            Box(new Rect(430, 20, 420, 70), panelStyle);
            Label(new Rect(446, 28, 390, 30), Game.Session.LastMessage, body);
            Label(new Rect(446, 58, 390, 24),
                $"追斩返还 {build.chaseHitCooldownRefundMs:0}ms  普攻回蓝 +{build.basicHitMpBonus:0}", small);
            if (GUI.Button(new Rect(978, 28, 100, 42), "按键设置", button)) Game.OpenInputSettings();
            if (GUI.Button(new Rect(1086, 28, 168, 42), "保存并返回城镇", button)) Game.LeaveDungeon();

            Box(new Rect(64, 660, 1152, 46), panelStyle);
            Label(new Rect(80, 668, 1120, 30), CombatHints(), small);

            bool overlay = Game.Paused || Game.Session.GateReached || Game.Session.Completed ||
                           Game.Session.RewardBlocked || battle.Phase == BattlePhase.Defeated;
            if (!overlay) return;
            Box(new Rect(390, 210, 500, 292), panelStyle);
            string titleText = "战斗暂停",
                detail = $"继续当前房间；按 {Game.Input.KeyLabel(InputActionId.Pause)} 恢复";
            if (Game.Session.Completed)
            {
                titleText = "三层试炼完成"; detail = "首通经验与材料已写档，可安全返回并退出重进";
            }
            else if (Game.Session.GateReached)
            {
                titleText = "深处石门尚未开启"; detail = "返回城镇制作并强化武器至 +1；奖励已保存";
            }
            else if (Game.Session.RewardBlocked)
            {
                titleText = "奖励尚未提交"; detail = Game.Session.LastMessage + "\n不会出现已扣材料或重复领取";
            }
            else if (battle.Phase == BattlePhase.Defeated)
            {
                titleText = "本次挑战失败"; detail = "R 只重练当前房，不删除等级、装备或材料";
            }
            Label(new Rect(420, 238, 440, 44), titleText, title);
            Label(new Rect(430, 294, 420, 68), detail, body);
            if (Game.Session.RewardBlocked &&
                GUI.Button(new Rect(430, 382, 190, 42), "重试本次结算", button))
                Game.RetryReward();
            if ((Game.Session.GateReached || Game.Session.Completed || battle.Phase == BattlePhase.Defeated ||
                 Game.Paused) && GUI.Button(new Rect(660, 382, 190, 42), "保存并返回城镇", button))
                Game.LeaveDungeon();
            if (!Game.Session.Completed && !Game.Session.GateReached &&
                GUI.Button(new Rect(430, 382, 190, 42),
                    "只重练当前房 [" + Game.Input.KeyLabel(InputActionId.Retry) + "]", button))
                Game.RetryCurrentRoom();
            if (GUI.Button(new Rect(660, 432, 190, 42), "按键设置", button))
                Game.OpenInputSettings();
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
                   KeyHint(input, InputActionId.Pause, "暂停") +
                   KeyHint(input, InputActionId.QuickSave, "保存");
        }

        private static string KeyHint(InputProfile profile, InputActionId action, string label) =>
            "[" + InputKeyCatalog.DisplayName(profile.GetKey(action)) + "]" + label + "  ";

        private string ItemName(ItemInstance item)
        {
            try { return Game.Service.Catalog.Item(item.itemId).name; }
            catch { return item.itemId; }
        }

        private static string Rarity(string value) =>
            value == "epic" ? "史诗" : value == "rare" ? "稀有" : "普通";

        private string Stats(ItemDefinition item)
        {
            var parts = new List<string>();
            foreach (var stat in item.baseStats)
                parts.Add(stat.stat == "MaxHp" ? "生命" + Signed(stat.value) :
                    stat.stat == "MaxMp" ? "MP" + Signed(stat.value) :
                    stat.stat == "Attack" ? "攻击" + Signed(stat.value) :
                    "防御" + Signed(stat.value) + "%");
            return string.Join(" ", parts);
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

        private static string Materials(GameProfile profile)
        {
            var names = new Dictionary<string, string> {
                { "iron_ore", "暮铁" }, { "ash_wood", "灰木" }, { "gate_shard", "门片" }
            };
            var parts = new List<string>();
            foreach (var stack in profile.materials)
                parts.Add((names.ContainsKey(stack.itemId) ? names[stack.itemId] : stack.itemId) + "×" + stack.quantity);
            return parts.Count == 0 ? "无" : string.Join("  ", parts);
        }

        private static void Box(Rect rect, GUIStyle style)
        {
            GUI.Box(rect, "", style);
        }

        private static void Box(Rect rect, Texture2D texture)
        {
            GUI.DrawTexture(rect, texture);
        }

        private static void Label(Rect rect, string text, GUIStyle style)
        {
            GUI.Label(rect, text ?? "", style);
        }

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
