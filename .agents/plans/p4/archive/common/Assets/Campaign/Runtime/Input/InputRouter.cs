using System;

namespace DnfPixel.Input
{
    // 每个可玩场景创建自己的路由，避免静态按键状态在切场景后串键。
    public sealed class InputRouter
    {
        private readonly InputSettingsStore store;
        private readonly ActionInputBuffer pressed = new ActionInputBuffer();

        public InputProfile Profile { get; private set; }
        public InputSettingsStore Store => store;
        public string StatusMessage { get; private set; }
        public string FilePath => store.FilePath;
        public bool RecoveredFromInvalid { get; private set; }
        internal bool Unsaved { get; private set; }
        public event Action Changed;

        public InputRouter(InputSettingsStore settingsStore = null)
        {
            store = settingsStore ?? new InputSettingsStore();
            var loaded = store.Load();
            Profile = loaded.Profile;
            StatusMessage = loaded.Message;
            RecoveredFromInvalid = loaded.Status == InputSettingsLoadStatus.RecoveredFromInvalid;
        }

        public void Poll()
        {
            foreach (var definition in InputActionCatalog.All)
            {
                if (!definition.Listed) continue;
                InputKey key = Profile.GetKey(definition.Id);
                if (UnityKeyboardAdapter.IsDown(key)) pressed.Press(definition.Id);
            }
        }

        public bool IsHeld(InputActionId action) =>
            UnityKeyboardAdapter.IsHeld(Profile.GetKey(action));

        public bool IsPressed(InputActionId action) => pressed.IsPressed(action);

        public void Consume(InputActionId action) => pressed.Consume(action);

        public void ClearUnconsumed() => pressed.Clear();

        public int Axis(InputActionId negative, InputActionId positive) =>
            (IsHeld(positive) ? 1 : 0) - (IsHeld(negative) ? 1 : 0);

        public BindingAttemptResult Assign(InputActionId action, InputKey key,
            BindingConflictResolution resolution = BindingConflictResolution.None)
        {
            var result = Profile.Assign(action, key, resolution);
            if (!result.Changed) return result;
            SaveChanged();
            return result;
        }

        public bool RestoreDefaults()
        {
            Profile.RestoreDefaults();
            return SaveChanged();
        }

        private bool SaveChanged()
        {
            ClearUnconsumed();
            bool saved = RetrySave();
            Changed?.Invoke();
            return saved;
        }

        internal bool RetrySave()
        {
            bool saved = store.Save(Profile);
            Unsaved = !saved;
            StatusMessage = saved ? "键位已生效并保存到本机配置" :
                "键位仅本局生效。请检查设置文件是否可写后重试。";
            return saved;
        }

        public string KeyLabel(InputActionId action) =>
            InputKeyCatalog.DisplayName(Profile.GetKey(action));
    }
}
