using System;
using DnfPixel.Adventure;
using UnityEngine;

namespace DnfPixel.Input
{
    [DefaultExecutionOrder(900)]
    public sealed partial class KeyBindingOverlay : MonoBehaviour
    {
        private const float W = 1280, H = 720;
        private readonly Color ink = new Color32(18, 17, 28, 248);
        private readonly Color panel = new Color32(40, 38, 55, 250);
        private readonly Color brass = new Color32(166, 118, 74, 255);
        private readonly Color gold = new Color32(255, 217, 136, 255);
        private readonly Color ivory = new Color32(250, 239, 214, 255);
        private readonly Color jade = new Color32(109, 226, 185, 255);
        private readonly Color coral = new Color32(255, 123, 105, 255);
        private Font font;
        private Texture2D inkTexture, panelTexture, buttonTexture, brassTexture, goldTexture;
        private GUIStyle title, heading, body, small, button, dangerButton, actionName, boundKey;
        private InputActionId captureAction = InputActionId.None;
        private InputActionId conflictAction = InputActionId.None;
        private InputActionId pendingConflict = InputActionId.None;
        private InputKey pendingKey;
        private string message = "";

        public InputRouter Router { get; private set; }
        public bool IsOpen { get; private set; }
        public bool ShowPauseLauncher { get; set; }
        public event Action Opened;

        public void Initialize(InputRouter router)
        {
            Router = router;
            font = UiCaption.CreateFont(22);
            inkTexture = Texture(ink);
            panelTexture = Texture(panel);
            buttonTexture = Texture(new Color32(66, 61, 83, 255));
            brassTexture = Texture(brass);
            goldTexture = Texture(gold);
            title = Style(32, gold, FontStyle.Bold);
            heading = Style(21, ivory, FontStyle.Bold);
            body = Style(18, ivory, FontStyle.Normal);
            small = Style(15, new Color32(207, 197, 180, 255), FontStyle.Normal);
            button = Style(17, ivory, FontStyle.Normal);
            button.normal.background = buttonTexture;
            button.hover.background = brassTexture;
            button.active.background = brassTexture;
            button.alignment = TextAnchor.MiddleCenter;
            button.wordWrap = false;
            button.padding = new RectOffset(8, 8, 4, 4);
            dangerButton = new GUIStyle(button);
            dangerButton.normal.textColor = coral;
            actionName = Style(17, ivory, FontStyle.Normal);
            actionName.wordWrap = false;
            actionName.alignment = TextAnchor.MiddleLeft;
            actionName.clipping = TextClipping.Clip;
            boundKey = new GUIStyle(actionName) { alignment = TextAnchor.MiddleRight };
            message = Router.StatusMessage;
        }

        public void OpenSettings()
        {
            if (IsOpen || Router == null) return;
            IsOpen = true; releaseKey=true;
            captureAction = InputActionId.None;
            conflictAction = InputActionId.None;
            pendingConflict = InputActionId.None;
            message = Router.StatusMessage;
            if (Opened != null) Opened();
        }

        public void CloseSettings()
        {
            IsOpen = false;
            captureAction = InputActionId.None;
            conflictAction = InputActionId.None;
        }

        private void OnGUI()
        {
            if (Router == null || !IsOpen)
            {
                if (!ShowPauseLauncher || Router == null) return;
                float scale = Mathf.Min(Screen.width / W, Screen.height / H);
                float offsetX = (Screen.width - W * scale) * .5f;
                float offsetY = (Screen.height - H * scale) * .5f;
                GUI.matrix = Matrix4x4.TRS(new Vector3(offsetX, offsetY, 0), Quaternion.identity,
                    new Vector3(scale, scale, 1));
                if (UiCaption.Button(new Rect(542, 508, 200, 42), "按键设置", button)) OpenSettings();
                return;
            }

            float uiScale = Mathf.Min(Screen.width / W, Screen.height / H);
            float uiOffsetX = (Screen.width - W * uiScale) * .5f;
            float uiOffsetY = (Screen.height - H * uiScale) * .5f;
            GUI.matrix = Matrix4x4.TRS(new Vector3(uiOffsetX, uiOffsetY, 0), Quaternion.identity,
                new Vector3(uiScale, uiScale, 1));
            DrawSettings();
        }

        // The shortcut is a separate column, not padding in a translated name.
        private bool BindingRow(Rect rect, int index, string action, string key)
        {
            bool hit = GUI.Button(rect, GUIContent.none, button);
            if (Event.current.type != EventType.Repaint) return hit;
            string binding = "[" + key + "]";
            float keyWidth = Mathf.Clamp(Mathf.Ceil(TownFrames.MeasureText(binding,font,17)) + 4, 84, 172);
            var nameRect = new Rect(rect.x+18, rect.y, rect.width-keyWidth-48, rect.height);
            var keyRect = new Rect(rect.xMax-keyWidth-18, rect.y, keyWidth, rect.height);
            BindingText(nameRect, Mark(index,action), actionName);
            BindingText(keyRect, binding, boundKey);
            return hit;
        }

        private void BindingText(Rect rect, string value, GUIStyle style)
        {
            string fitted = TownFrames.FitText(rect, value, font, 17, out int size);
            style.fontSize = size;
            // The 37 px row rounds down one extra pixel for bracketed key names.
            rect.y -= TownFrames.ButtonTextLift(size) + 1;
            GUI.Label(rect, fitted, style);
        }

        private void DrawSettings()
        {
            Event current = Event.current;
            if (releaseKey && current.type==EventType.KeyDown) { current.Use(); return; }
            if (conflictAction!=InputActionId.None)
            {
                bool active=GUI.enabled;
                GUI.enabled=active && !releaseKey;
                try { DrawConflict(); } finally { GUI.enabled=active; }
                return;
            }
            if (captureAction != InputActionId.None && current.type == EventType.KeyDown)
            {
                InputKey key = UnityKeyboardAdapter.FromKeyCode(current.keyCode);
                current.Use();
                HandleCapturedKey(key);
                return;
            }
            GUI.DrawTexture(new Rect(0, 0, W, H), inkTexture);
            GUI.DrawTexture(new Rect(120, 44, 1040, 632), panelTexture);
            GUI.DrawTexture(new Rect(120, 44, 1040, 4), goldTexture);
            GUI.Label(new Rect(152, 62, 620, 44), "按键设置 · DNF 键位", title);
            UiCaption.Label(new Rect(152, 106, 976, 28),
                "点击动作后按新键。Esc 只取消本次录入，不会退出设置。F/G/H 为章节技能槽，1–6 保留。", small);

            bool enabled=GUI.enabled;
            GUI.enabled=enabled && captureAction==InputActionId.None && !releaseKey;
            int index = 0;
            foreach (var definition in InputActionCatalog.All)
            {
                if (!definition.Listed) continue;
                int column = index / 10;
                int row = index % 10;
                float x = 152 + column * 486;
                float y = 144 + row * 41;
                string key = InputKeyCatalog.DisplayName(Router.Profile.GetKey(definition.Id));
                if (BindingRow(new Rect(x, y, 462, 37), index, definition.DisplayName, key))
                { selection=index; BeginCapture(definition.Id); }
                index++;
            }

            string status = captureAction == InputActionId.None ? message :
                $"正在录入「{InputActionCatalog.Get(captureAction).DisplayName}」：请按新键，Esc 取消本次录入";
            UiCaption.Label(new Rect(152, 564, 976, 30), status, captureAction == InputActionId.None ? small : heading);
            if (UiCaption.Button(new Rect(152, 612, 180, 42), Mark(rows.Length,"恢复默认"), button))
            {
                captureAction = InputActionId.None;
                conflictAction = InputActionId.None;
                bool saved = Router.RestoreDefaults();
                message = saved ? "已恢复默认键位" : Router.StatusMessage;
            }
            GUI.enabled=enabled && !releaseKey;
            if (captureAction!=InputActionId.None)
            {
                if (UiCaption.Button(new Rect(968,612,160,42),"取消录入",button)) CancelCapture("已取消本次录入");
            }
            else if (UiCaption.Button(new Rect(968, 612, 160, 42), Mark(rows.Length+1,"返回设置"), button)) CloseSettings();

            GUI.enabled=enabled;
            UiCaption.Label(new Rect(345,612,598,42), MenuKeys.Rescue(Router)?"导航键未绑定：方向键、Enter、Esc":"修改按键后自动保存。",small);
        }

        private void BeginCapture(InputActionId action)
        {
            releaseKey=true; captureAction = action;
            conflictAction = InputActionId.None;
            pendingConflict = InputActionId.None;
            message = "";
        }

        private void HandleCapturedKey(InputKey key)
        {
            if (captureAction == InputActionId.None) return;
            releaseKey = true;
            KeyCaptureDecision decision = KeyBindingCapturePolicy.Decide(key);
            if (decision == KeyCaptureDecision.Cancel)
            {
                CancelCapture("已取消本次录入；已保存键位未改变");
                return;
            }
            if (decision == KeyCaptureDecision.Unsupported)
            {
                message = "这个键不受支持，请重新点击动作后再录入";
                captureAction = InputActionId.None;
                return;
            }
            if (decision == KeyCaptureDecision.Reserved)
            {
                message = "1–6 为道具槽保留，不能绑定到当前动作";
                captureAction = InputActionId.None;
                return;
            }

            var result = Router.Assign(captureAction, key);
            if (result.NeedsConflictChoice)
            {
                choice=2; releaseKey=true; pendingConflict = result.Action;
                pendingKey = result.Key;
                conflictAction = result.ConflictingAction;
                captureAction = InputActionId.None;
                return;
            }
            FinishAssignment(result, null);
        }

        private void FinishAssignment(BindingAttemptResult result, BindingConflictResolution? resolution)
        {
            if (result.Status == BindingAttemptStatus.Conflict || result.Status == BindingAttemptStatus.Cancelled)
            {
                captureAction = InputActionId.None;
                conflictAction = InputActionId.None;
                message = "已取消本次录入；已保存键位未改变";
                return;
            }
            if (result.Status == BindingAttemptStatus.Unchanged)
                message = "该动作已经使用此键，键位未改变";
            else if (result.Status == BindingAttemptStatus.Assigned)
            {
                string actionName = InputActionCatalog.Get(result.Action).DisplayName;
                string conflictText = "";
                if (result.ConflictingAction != InputActionId.None)
                {
                    var other = InputActionCatalog.Get(result.ConflictingAction).DisplayName;
                    conflictText = resolution == BindingConflictResolution.Swap
                        ? $"；已与「{other}」交换" : $"；已覆盖「{other}」，旧动作变为未绑定";
                }
                message = $"「{actionName}」已改为 {InputKeyCatalog.DisplayName(result.Key)}{conflictText}。{Router.StatusMessage}";
            }
            else message = "键位未改变";
            captureAction = InputActionId.None;
            conflictAction = InputActionId.None;
            pendingConflict = InputActionId.None;
        }

        private void DrawConflict()
        {
            GUI.DrawTexture(new Rect(0, 0, W, H), inkTexture);
            GUI.DrawTexture(new Rect(300, 190, 680, 330), panelTexture);
            GUI.DrawTexture(new Rect(300, 190, 680, 4), goldTexture);
            GUI.Label(new Rect(332, 210, 616, 42), "新键已被占用", title);
            string action = InputActionCatalog.Get(pendingConflict).DisplayName;
            string owner = InputActionCatalog.Get(conflictAction).DisplayName;
            GUI.Label(new Rect(334, 264, 612, 70),
                $"「{InputKeyCatalog.DisplayName(pendingKey)}」当前属于「{owner}」。\n请明确选择交换、覆盖或取消，不会静默生成同键双绑定。",
                body);
            if (UiCaption.Button(new Rect(332, 350, 180, 44), choice==0?"› 交换":"交换", button))
                ResolveConflict(BindingConflictResolution.Swap);
            if (UiCaption.Button(new Rect(550, 350, 180, 44), choice==1?"› 覆盖":"覆盖", dangerButton))
                ResolveConflict(BindingConflictResolution.Overwrite);
            if (UiCaption.Button(new Rect(768, 350, 180, 44), choice==2?"› 取消":"取消", button))
                CancelCapture("已取消本次录入；已保存键位未改变");
            GUI.Label(new Rect(334, 430, 612, 48),
                $"交换：把「{action}」原来的键交给「{owner}」。\n覆盖：把「{owner}」清为未绑定。", small);
        }

        private void ResolveConflict(BindingConflictResolution resolution)
        {
            if (pendingConflict == InputActionId.None || conflictAction == InputActionId.None) return;
            releaseKey = true;
            var result = Router.Assign(pendingConflict, pendingKey, resolution);
            FinishAssignment(result, resolution);
        }

        private void CancelCapture(string text)
        {
            releaseKey = true;
            captureAction = InputActionId.None;
            conflictAction = InputActionId.None;
            pendingConflict = InputActionId.None;
            message = text;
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

        private void OnDestroy()
        {
            if (font) Destroy(font);
            foreach (var texture in new[] { inkTexture, panelTexture, buttonTexture, brassTexture, goldTexture })
                if (texture) Destroy(texture);
        }
    }
}
