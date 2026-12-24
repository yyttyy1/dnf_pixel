using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    internal sealed class CombatSliceHud : IDisposable
    {
        private const int Width = (int)BattleSimulation.Width, Height = (int)BattleSimulation.Height;
        private static readonly Color Ink = new Color32(25, 23, 35, 255);
        private static readonly Color Shadow = new Color32(10, 9, 18, 220);
        private static readonly Color Brass = new Color32(161, 112, 67, 255);
        private static readonly Color Gold = new Color32(255, 211, 126, 255);
        private static readonly Color Ivory = new Color32(255, 242, 215, 255);
        private static readonly Color Jade = new Color32(107, 225, 184, 255);
        private static readonly Color Sky = new Color32(100, 190, 255, 255);
        private static readonly Color Coral = new Color32(255, 112, 94, 255);
        private const int SkillCount = 4;

        private readonly GameObject canvas, result, resultRetry, bossGroup;
        private readonly Font font;
        private readonly RawImage hpFill, mpFill, bossFill;
        private readonly RawImage[] cooldownFill = new RawImage[SkillCount];
        private readonly RawImage[] cards = new RawImage[SkillCount];
        private readonly Text hpText, mpText, roomText, warningText, statusText, bossName;
        private readonly Text[] cooldownText = new Text[SkillCount];
        private readonly Text resultTitle, resultBody, soundText;
        private readonly Text[] skillKeyText = new Text[SkillCount];
        private readonly Text footerText, retryKeyText;

        public CombatSliceHud(Sprite portrait, Camera camera, InputProfile input)
        {
            font = Font.CreateDynamicFontFromOSFont(new[] {
                "Microsoft YaHei", "Microsoft YaHei UI", "SimHei", "PingFang SC", "Noto Sans CJK SC", "Arial"
            }, 24);
            canvas = new GameObject("Combat Slice HUD", typeof(RectTransform), typeof(Canvas));
            var surface = canvas.GetComponent<Canvas>();
            surface.renderMode = RenderMode.ScreenSpaceCamera;
            surface.worldCamera = camera;
            surface.planeDistance = 2;
            surface.sortingOrder = 1800;
            var scaler = canvas.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(Width, Height);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
            var stage = Box(canvas.transform, "Stage", 0, 0, Width, Height);
            stage.anchorMin = stage.anchorMax = stage.pivot = new Vector2(.5f, .5f);
            stage.anchoredPosition = Vector2.zero;

            Panel(stage, 20, 14, 310, 88);
            Fill(stage, 26, 20, 56, 56, Brass);
            Fill(stage, 29, 23, 50, 50, new Color32(55, 60, 79, 255));
            if (portrait)
            {
                var image = Fill(stage, 29, 23, 50, 50, Color.white);
                var src = portrait.rect;
                var tex = portrait.texture;
                image.texture = tex;
                image.uvRect = new Rect((src.x + src.width * .25f) / tex.width,
                    (src.y + src.height * .46875f) / tex.height, src.width * .5f / tex.width,
                    src.height * .5f / tex.height);
            }
            Label(stage, 94, 18, 120, 28, "剑士 · 试炼山道", 19, Ivory, true);
            Label(stage, 224, 20, 90, 25, "规则演示", 15, Gold, true);
            hpFill = Bar(stage, 94, 49, 218, 14, new Color32(77, 46, 55, 255), Coral);
            hpText = Label(stage, 98, 47, 206, 18, "", 14, Ivory, true);
            mpFill = Bar(stage, 94, 68, 218, 12, new Color32(37, 52, 70, 255), Sky);
            mpText = Label(stage, 98, 66, 206, 17, "", 13, Ivory, true);
            Label(stage, 25, 79, 67, 16, "动作占位", 12, new Color32(202, 190, 175, 255));

            Panel(stage, Width / 2 - 155, 12, 310, 60);
            roomText = Label(stage, Width / 2 - 143, 18, 276, 28, "", 21, Gold, true);
            warningText = Label(stage, Width / 2 - 143, 44, 276, 21, "", 15, Ivory);
            statusText = Label(stage, Width / 2 - 143, 66, 276, 23, "", 15, Jade, true);

            var bossRoot = Box(stage, "Boss", Width / 2 - 170, 82, 340, 38);
            bossGroup = bossRoot.gameObject;
            Panel(bossRoot, 0, 0, 340, 38);
            bossName = Label(bossRoot, 12, 4, 316, 18, "", 14, Ivory, true);
            bossFill = Bar(bossRoot, 12, 23, 316, 8, new Color32(67, 37, 42, 255), Coral);
            bossGroup.SetActive(false);

            var actions = new[] {
                InputActionId.BasicAttack, InputActionId.Chase, InputActionId.Break, InputActionId.Guard
            };
            string[] names = { "普攻", "追斩", "破势", "回风守" };
            string[] costs = { "命中 +8 MP", "20 MP · 4s", "25 MP · 8s", "格挡回蓝 · 5s" };
            for (int i = 0; i < SkillCount; i++)
            {
                int x = 245 + i * 132;
                Panel(stage, x, 574, 122, 69);
                cards[i] = Fill(stage, x + 6, 580, 110, 57, new Color32(42, 39, 56, 255));
                cooldownFill[i] = Fill(stage, x + 6, 580, 110, 57, new Color32(17, 16, 27, 205));
                skillKeyText[i] = Key(stage, x + 7, 584, 27,
                    InputKeyCatalog.DisplayName(input.GetKey(actions[i])));
                Label(stage, x + 37, 581, 78, 25, names[i], 17, Ivory, true);
                Label(stage, x + 36, 606, 81, 18, costs[i], 12, Gold);
                cooldownText[i] = Label(stage, x + 6, 584, 110, 43, "", 22, Ivory, true);
            }

            Fill(stage, 0, 646, Width, 26, Shadow);
            footerText = Label(stage, 36, 647, 1038, 24, "", 14, Ivory);
            soundText = Label(stage, 1078, 647, 96, 24, "", 13, Jade, true);

            var overlay = Fill(stage, 0, 0, Width, Height, new Color32(12, 10, 23, 178)).rectTransform;
            result = overlay.gameObject;
            Panel(overlay, Width / 2 - 224, 218, 448, 234);
            resultTitle = Label(overlay, Width / 2 - 175, 242, 350, 48, "", 32, Gold, true);
            resultBody = Label(overlay, Width / 2 - 170, 300, 340, 64, "", 19, Ivory);
            resultRetry = Box(overlay, "Retry current room", Width / 2 - 96, 386, 192, 34).gameObject;
            retryKeyText = Key(resultRetry.transform, 5, 3, 34, "");
            Label(resultRetry.transform, 43, 2, 140, 31, "重试 / 再开一局", 17, Ivory);
        }

        public void Dispose()
        {
            if (canvas) Object.Destroy(canvas);
            if (font) Object.Destroy(font);
        }

        public void Draw(BattleSimulation battle, bool paused, bool muted,
            InputProfile input, InputRouter router)
        {
            var actions = new[] {
                InputActionId.BasicAttack, InputActionId.Chase, InputActionId.Break, InputActionId.Guard
            };
            for (int i = 0; i < SkillCount; i++)
                skillKeyText[i].text = InputKeyCatalog.DisplayName(input.GetKey(actions[i]));
            footerText.text =
                $"{InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveLeft))}" +
                $"{InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveUp))}" +
                $"{InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveDown))}" +
                $"{InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveRight))} 走位   " +
                $"{router.KeyLabel(InputActionId.BasicAttack)} 普攻   " +
                $"{router.KeyLabel(InputActionId.Jump)} 跳跃   " +
                $"{router.KeyLabel(InputActionId.Chase)} 追斩   " +
                $"{router.KeyLabel(InputActionId.Break)} 破势   " +
                $"{router.KeyLabel(InputActionId.Guard)} 回风守   " +
                $"{router.KeyLabel(InputActionId.Retry)} 重练   {router.KeyLabel(InputActionId.Pause)} 暂停";

            hpFill.rectTransform.sizeDelta = new Vector2(218 * battle.Hp / BattleSimulation.PlayerMaxHp, 14);
            mpFill.rectTransform.sizeDelta = new Vector2(218 * battle.Mp / BattleSimulation.PlayerMaxMp, 12);
            hpText.text = $"生命 {Mathf.CeilToInt(battle.Hp)} / 100";
            mpText.text = $"MP {Mathf.CeilToInt(battle.Mp)} / 100";
            roomText.text = $"{battle.Room + 1} / {BattleSimulation.RoomCount}  {battle.CurrentRoomName}";

            CombatEnemy warning = null;
            foreach (var enemy in battle.Enemies)
                if (enemy.IsWarning) { warning = enemy; break; }
            warningText.text = warning == null ? "接近、锁定预警、处理后摇" :
                $"{warning.Definition.name}：{warning.CurrentAttack.name}";
            warningText.color = warning == null ? Ivory : Coral;
            statusText.text = battle.GuardActive
                ? battle.PerfectGuardActive ? "精准格挡窗口" : "基础格挡"
                : battle.IsJumping ? "跳跃中"
                : battle.Action == CombatAction.None ? "观察方向线与落点" : battle.Action.ToString();
            statusText.color = battle.PerfectGuardActive ? Gold : battle.GuardActive ? Sky : Jade;

            CombatEnemy boss = null;
            foreach (var enemy in battle.Enemies)
                if (enemy.IsAlive && enemy.Definition.kind == "boss") boss = enemy;
            bool showBoss = boss != null;
            bossGroup.SetActive(showBoss);
            if (showBoss)
            {
                bossName.text = $"双阶段守门人  {(boss.Phase == 2 ? "第二阶段" : "第一阶段")}  {Mathf.CeilToInt(boss.Health)} / 240";
                bossFill.rectTransform.sizeDelta = new Vector2(316 * boss.Health / boss.MaxHealth, 8);
            }

            DrawCooldown(0, battle.BasicCooldownMs, battle.Action == CombatAction.BasicAttack);
            DrawCooldown(1, battle.ChaseCooldownMs, battle.Action == CombatAction.Chase);
            DrawCooldown(2, battle.BreakCooldownMs, battle.Action == CombatAction.Break);
            DrawCooldown(3, battle.GuardCooldownMs, battle.Action == CombatAction.Guard);
            soundText.text = (muted ? router.KeyLabel(InputActionId.Mute) + " 音效 关" :
                router.KeyLabel(InputActionId.Mute) + " 音效 开");
            soundText.color = muted ? Coral : Jade;
            retryKeyText.text = router.KeyLabel(InputActionId.Retry);

            result.SetActive(paused || battle.Finished);
            if (!result.activeSelf) return;
            if (paused)
            {
                resultTitle.text = "战斗暂停";
                resultTitle.color = Gold;
                resultBody.text = $"按 {router.KeyLabel(InputActionId.Pause)} 继续，或点击「按键设置」\n当前房间不会推进";
            }
            else if (battle.Phase == BattlePhase.Completed)
            {
                resultTitle.text = "三房规则通过";
                resultTitle.color = Jade;
                resultBody.text = "巡山偶 / 抛石偶 / 双阶段守门人\n可按 R 从第一房重新开始";
            }
            else
            {
                resultTitle.text = "本房失败";
                resultTitle.color = Coral;
                resultBody.text = "按 R 只重试当前房\n生命、MP、冷却和敌人状态全部重置";
            }
        }

        private void DrawCooldown(int index, float ms, bool active)
        {
            cooldownFill[index].enabled = ms > 1;
            cards[index].color = active ? new Color32(83, 73, 91, 255) : new Color32(42, 39, 56, 255);
            cooldownText[index].text = ms > 1 ? $"{ms / 1000:0.0}s" : active ? "施放" : "";
        }

        private static RawImage Bar(Transform parent, int x, int y, int w, int h, Color track, Color fill)
        {
            Fill(parent, x, y, w, h, track);
            var image = Fill(parent, x, y, w, h, fill);
            image.rectTransform.pivot = new Vector2(0, 1);
            image.rectTransform.anchoredPosition = new Vector2(x, -y);
            return image;
        }

        private Text Key(Transform parent, int x, int y, int w, string key)
        {
            Fill(parent, x, y + 2, w, 25, Brass);
            Fill(parent, x + 2, y, w - 4, 24, Ivory);
            Fill(parent, x, y + 2, w, 20, Ivory);
            var text = Label(parent, x, y - 1, w, 25, key, 14, Ink, true);
            text.fontStyle = FontStyle.Bold;
            return text;
        }

        private static RectTransform Panel(Transform parent, int x, int y, int w, int h)
        {
            Fill(parent, x + 4, y + 4, w - 8, h, Shadow);
            Fill(parent, x + 4, y, w - 8, h, Brass);
            Fill(parent, x, y + 4, w, h - 8, Brass);
            Fill(parent, x + 6, y + 2, w - 12, h - 4, Ink);
            Fill(parent, x + 2, y + 6, w - 4, h - 12, Ink);
            return Fill(parent, x + 4, y, w - 8, 2, Gold).rectTransform;
        }

        private static RectTransform Box(Transform parent, string name, int x, int y, int w, int h)
        {
            var rect = new GameObject(name, typeof(RectTransform)).GetComponent<RectTransform>();
            rect.SetParent(parent, false);
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0, 1);
            rect.anchoredPosition = new Vector2(x, -y);
            rect.sizeDelta = new Vector2(w, h);
            return rect;
        }

        private static RawImage Fill(Transform parent, int x, int y, int w, int h, Color color)
        {
            var image = Box(parent, "Fill", x, y, w, h).gameObject.AddComponent<RawImage>();
            image.raycastTarget = false;
            image.color = color;
            return image;
        }

        private Text Label(Transform parent, int x, int y, int w, int h, string value, int size,
            Color color, bool bold = false)
        {
            var text = Box(parent, "Text", x, y, w, h).gameObject.AddComponent<Text>();
            text.raycastTarget = false;
            text.font = font;
            text.fontSize = size;
            text.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            text.alignment = TextAnchor.MiddleCenter;
            text.horizontalOverflow = HorizontalWrapMode.Overflow;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            text.color = color;
            text.text = value;
            return text;
        }
    }
}
