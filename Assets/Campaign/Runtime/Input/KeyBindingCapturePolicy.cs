namespace DnfPixel.Input
{
    public enum KeyCaptureDecision
    {
        Ready,
        Cancel,
        Unsupported,
        Reserved
    }

    public static class KeyBindingCapturePolicy
    {
        // Esc 在录入态固定表示取消，因此不会在 UI 中误当作新键或退出整个设置页。
        public static KeyCaptureDecision Decide(InputKey key)
        {
            if (key == InputKey.Escape) return KeyCaptureDecision.Cancel;
            if (!InputKeyCatalog.IsSupported(key)) return KeyCaptureDecision.Unsupported;
            if (InputKeyCatalog.IsReserved(key)) return KeyCaptureDecision.Reserved;
            return KeyCaptureDecision.Ready;
        }
    }
}
