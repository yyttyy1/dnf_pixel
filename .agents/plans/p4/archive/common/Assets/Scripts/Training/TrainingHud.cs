using System;
using DnfPixel.Input;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace DnfPixel.Training
{
    internal sealed class TrainingHud : IDisposable
    {
        private const int Width = (int)TrainingRoom.Width, Height = (int)TrainingRoom.Height, Center = Width / 2;
        private static readonly Color Ink = new Color32(28, 24, 42, 255);
        private static readonly Color Shadow = new Color32(15, 12, 26, 210);
        private static readonly Color Brass = new Color32(170, 112, 65, 255);
        private static readonly Color Gold = new Color32(255, 205, 125, 255);
        private static readonly Color Ivory = new Color32(255, 240, 207, 255);
        private static readonly Color Jade = new Color32(115, 225, 197, 255);
        private static readonly Color Coral = new Color32(255, 126, 101, 255);
        private static readonly string[] Waves = { "第一波", "第二波", "第三波" };

        private readonly GameObject canvas;
        private readonly Font font;
        private readonly GameObject[] hearts = new GameObject[3];
        private readonly RawImage[] bars = new RawImage[TrainingRoom.WaveCount];
        private readonly TargetInfo[] targets = new TargetInfo[2];
        private readonly GameObject intermission, warning, result, resume, retry;
        private readonly Text wave, timer, hits, pauseKey, soundKey, title, resultTime, resultHits;
        private readonly Text[] directionKeys = new Text[4];
        private readonly Text basicKey, pauseKeyBinding, retryKeyBinding, muteKeyBinding;
        private readonly Text resumeKeyBinding, resultRetryKeyBinding;
        private readonly RawImage accent;
        private int lastSecond = -1, lastHits = -1;

        public TrainingHud(Sprite portrait, Camera camera, InputProfile input)
        {
            font = Font.CreateDynamicFontFromOSFont(new[] {
                "Microsoft YaHei", "Microsoft YaHei UI", "SimHei", "PingFang SC", "Noto Sans CJK SC", "Arial"
            }, 24);
            canvas = new GameObject("Dojo HUD", typeof(RectTransform), typeof(Canvas));
            var surface = canvas.GetComponent<Canvas>();
            surface.renderMode = RenderMode.ScreenSpaceCamera;
            surface.worldCamera = camera;
            surface.planeDistance = 2;
            surface.sortingOrder = 1600;
            var scaler = canvas.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(Width, Height);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
            // Expand 取两个缩放比的较小值；在多出的宽/高内居中固定逻辑画布。
            var stage = Box(canvas.transform, "Stage", 0, 0, Width, Height);
            stage.anchorMin = stage.anchorMax = stage.pivot = new Vector2(.5f, .5f);
            stage.anchoredPosition = Vector2.zero;

            for (int i = 0; i < targets.Length; i++) targets[i] = new TargetInfo(this, stage);
            Panel(stage, 22, 14, 206, 76);
            Fill(stage, 27, 19, 66, 66, Brass);
            Fill(stage, 29, 21, 62, 62, new Color32(63, 64, 85, 255));
            if (portrait)
            {
                var image = Fill(stage, 29, 21, 62, 62, Color.white);
                var src = portrait.rect;
                var tex = portrait.texture;
                image.texture = tex;
                image.uvRect = new Rect((src.x + src.width * .25f) / tex.width,
                    (src.y + src.height * .46875f) / tex.height, src.width * .5f / tex.width, src.height * .5f / tex.height);
            }
            Label(stage, 103, 19, 48, 28, "剑士", 20, Ivory);
            Fill(stage, 158, 33, 51, 2, Brass);
            for (int i = 0; i < hearts.Length; i++)
            {
                int x = 108 + i * 37;
                Heart(stage, x, 53, false);
                var full = Box(stage, "Heart", x, 53, 27, 24);
                Heart(full, 0, 0, true);
                hearts[i] = full.gameObject;
            }

            Panel(stage, Width - 202, 14, 180, 76);
            Label(stage, 1004, 19, 52, 32, "用时", 18, Gold);
            timer = Label(stage, 1062, 19, 96, 32, "", 22, Ivory, true);
            Fill(stage, 1010, 51, 144, 2, Brass);
            Label(stage, 1004, 53, 52, 32, "命中", 18, Gold);
            hits = Label(stage, 1062, 53, 96, 32, "", 20, Jade);

            Panel(stage, Center - 110, -6, 220, 85);
            Label(stage, Center - 96, 5, 192, 37, "暮 铃 道 场", 26, Ivory, true);
            wave = Label(stage, Center - 85, 42, 68, 29, "", 18, Gold);
            for (int i = 0; i < bars.Length; i++) bars[i] = Fill(stage, Center - 3 + i * 29, 54, 24, 6, Brass);
            var notice = Box(stage, "Intermission", Center - 105, 92, 210, 44);
            intermission = notice.gameObject;
            Panel(notice, 0, 0, 210, 44);
            Label(notice, 0, 0, 210, 44, "本波已清场", 21, Jade);
            var hint = Fill(stage, Center - 80, 86, 160, 32, Shadow);
            warning = hint.gameObject;
            Label(hint.transform, 0, 0, 160, 32, "避开机关红圈", 18, Coral);

            Fill(stage, 0, 611, Width, 61, Shadow);
            Fill(stage, 0, 611, Width, 2, Brass);
            directionKeys[0] = Key(stage, 212, 626, 30,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveUp)));
            directionKeys[1] = Key(stage, 246, 626, 30,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveLeft)));
            directionKeys[2] = Key(stage, 280, 626, 30,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveDown)));
            directionKeys[3] = Key(stage, 314, 626, 30,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.MoveRight)));
            Label(stage, 350, 625, 51, 34, "走位", 19, Ivory);
            basicKey = Key(stage, 448, 626, 32,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.BasicAttack)));
            Label(stage, 486, 625, 51, 34, "出剑", 19, Ivory);
            pauseKeyBinding = Key(stage, 584, 626, 52,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.Pause)));
            pauseKey = Label(stage, 642, 625, 51, 34, "暂停", 19, Ivory);
            retryKeyBinding = Key(stage, 740, 626, 32,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.Retry)));
            Label(stage, 778, 625, 51, 34, "重练", 19, Ivory);
            muteKeyBinding = Key(stage, 876, 626, 32,
                InputKeyCatalog.DisplayName(input.GetKey(InputActionId.Mute)));
            soundKey = Label(stage, 914, 625, 79, 34, "音效 开", 19, Jade);

            var overlay = Fill(stage, 0, 0, Width, Height, new Color32(14, 11, 28, 165)).rectTransform;
            result = overlay.gameObject;
            Panel(overlay, Center - 219, 222, 438, 228);
            accent = Fill(overlay, Center - 70, 222, 140, 4, Gold);
            title = Label(overlay, Center - 175, 246, 350, 54, "", 36, Gold, true);
            resultTime = Label(overlay, Center - 158, 310, 152, 36, "", 20, Ivory);
            resultHits = Label(overlay, Center + 6, 310, 152, 36, "", 20, Ivory);
            Fill(overlay, Center - 164, 363, 328, 2, Brass);
            var continueBox = Box(overlay, "Resume", Center - 122, 390, 108, 34);
            resume = continueBox.gameObject;
            resumeKeyBinding = Key(continueBox, 0, 0, 52, "");
            Label(continueBox, 58, -1, 50, 34, "继续", 19, Ivory);
            var retryBox = Box(overlay, "Retry", Center - 45, 390, 90, 34);
            retry = retryBox.gameObject;
            resultRetryKeyBinding = Key(retryBox, 0, 0, 32, "");
            Label(retryBox, 38, -1, 50, 34, "重练", 19, Ivory);
        }

        public void Dispose()
        {
            if (canvas) Object.Destroy(canvas);
            if (font) Object.Destroy(font);
        }

        public void Draw(TrainingRoom room, bool paused, bool muted,
            InputProfile input, InputRouter router)
        {
            directionKeys[0].text = router.KeyLabel(InputActionId.MoveUp);
            directionKeys[1].text = router.KeyLabel(InputActionId.MoveLeft);
            directionKeys[2].text = router.KeyLabel(InputActionId.MoveDown);
            directionKeys[3].text = router.KeyLabel(InputActionId.MoveRight);
            basicKey.text = router.KeyLabel(InputActionId.BasicAttack);
            pauseKeyBinding.text = router.KeyLabel(InputActionId.Pause);
            retryKeyBinding.text = router.KeyLabel(InputActionId.Retry);
            muteKeyBinding.text = router.KeyLabel(InputActionId.Mute);
            resumeKeyBinding.text = router.KeyLabel(InputActionId.Pause);
            resultRetryKeyBinding.text = router.KeyLabel(InputActionId.Retry);

            for (int i = 0; i < targets.Length; i++) targets[i].Draw(i < room.Targets.Length ? room.Targets[i] : null);
            for (int i = 0; i < hearts.Length; i++) hearts[i].SetActive(i < room.Hearts);
            int seconds = (int)(room.ElapsedMs / 1000);
            if (lastSecond != seconds)
            {
                timer.text = $"{seconds / 60:00}:{seconds % 60:00}";
                resultTime.text = "用时  " + timer.text;
                lastSecond = seconds;
            }
            if (lastHits != room.Hits)
            {
                hits.text = $"{room.Hits} 次";
                resultHits.text = "命中  " + hits.text;
                lastHits = room.Hits;
            }

            wave.text = Waves[room.Wave - 1];
            bool cleared = room.Phase == RoomPhase.Cleared;
            bool between = room.Phase == RoomPhase.Intermission;
            for (int i = 0; i < bars.Length; i++)
            {
                bool done = i + 1 < room.Wave || cleared || (between && i + 1 == room.Wave);
                bars[i].color = done ? Jade : i + 1 == room.Wave ? Gold : Brass;
            }
            intermission.SetActive(between);
            warning.SetActive(room.Phase == RoomPhase.Fighting && room.Wave > 1);
            pauseKey.text = paused ? "继续" : "暂停";
            soundKey.text = muted ? "音效 关" : "音效 开";
            soundKey.color = muted ? Coral : Jade;
            result.SetActive(paused || room.Finished);
            if (!result.activeSelf) return;
            title.text = paused ? "修习暂停" : cleared ? "三波尽破" : "修习未成";
            title.color = accent.color = paused ? Gold : cleared ? Jade : Coral;
            resume.SetActive(paused);
            ((RectTransform)retry.transform).anchoredPosition = new Vector2(paused ? Center + 31 : Center - 45, -390);
        }

        private sealed class TargetInfo
        {
            private readonly RectTransform bar, health;
            private readonly Text damage;
            private float lastDamage = -1;

            public TargetInfo(TrainingHud hud, Transform parent)
            {
                bar = Fill(parent, 0, 0, 76, 10, new Color32(35, 20, 39, 255)).rectTransform;
                health = Fill(bar, 2, 2, 72, 6, new Color32(255, 103, 71, 255)).rectTransform;
                damage = hud.Label(parent, 0, 0, 80, 36, "", 26, new Color32(255, 230, 131, 255), true);
                var shadow = damage.gameObject.AddComponent<UnityEngine.UI.Shadow>();
                shadow.effectColor = Color.black;
                shadow.effectDistance = new Vector2(0, -2);
            }

            public void Draw(TrainingTarget target)
            {
                bool alive = target != null && target.Health > 0;
                bar.gameObject.SetActive(alive);
                if (alive)
                {
                    bar.anchoredPosition = new Vector2(target.X - 38, 105 - target.Y);
                    health.sizeDelta = new Vector2(72 * target.Health / target.MaxHealth, 6);
                }
                bool show = target != null && target.FlashMs > 0;
                damage.gameObject.SetActive(show);
                if (!show) return;
                if (target.Damage != lastDamage)
                {
                    damage.text = target.Damage.ToString("0.#");
                    lastDamage = target.Damage;
                }
                damage.rectTransform.anchoredPosition = new Vector2(target.X - 40, 177 - target.Y - target.FlashMs / 13);
            }
        }

        private static void Heart(Transform parent, int x, int y, bool full)
        {
            Color color = full ? new Color32(241, 75, 74, 255) : new Color32(75, 66, 85, 255);
            Fill(parent, x + 3, y, 9, 3, color);
            Fill(parent, x + 15, y, 9, 3, color);
            Fill(parent, x, y + 3, 27, 9, color);
            for (int i = 1; i <= 4; i++) Fill(parent, x + i * 3, y + 9 + i * 3, 27 - i * 6, 3, color);
            if (full) Fill(parent, x + 4, y + 4, 6, 3, Ivory);
        }

        private Text Key(Transform parent, int x, int y, int w, string key)
        {
            Fill(parent, x, y + 2, w, 30, Brass);
            Fill(parent, x + 2, y, w - 4, 29, Ivory);
            Fill(parent, x, y + 2, w, 25, Ivory);
            return Label(parent, x, y - 1, w, 30, key, 17, Ink, true);
        }

        private static void Panel(Transform parent, int x, int y, int w, int h)
        {
            Fill(parent, x + 4, y + 4, w - 8, h, Shadow);
            Fill(parent, x + 4, y, w - 8, h, Brass);
            Fill(parent, x, y + 4, w, h - 8, Brass);
            Fill(parent, x + 6, y + 2, w - 12, h - 4, Ink);
            Fill(parent, x + 2, y + 6, w - 4, h - 12, Ink);
            Fill(parent, x + 4, y, w - 8, 2, Gold);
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

        private Text Label(Transform parent, int x, int y, int w, int h, string value, int size, Color color, bool bold = false)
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
