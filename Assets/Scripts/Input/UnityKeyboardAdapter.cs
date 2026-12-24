using UnityEngine;

namespace DnfPixel.Input
{
    // 这是唯一把逻辑 InputKey 转成 UnityEngine.KeyCode 的文件。
    public static class UnityKeyboardAdapter
    {
        public static bool IsDown(InputKey key) =>
            key != InputKey.None && UnityEngine.Input.GetKeyDown(ToKeyCode(key));

        public static bool IsHeld(InputKey key) =>
            key != InputKey.None && UnityEngine.Input.GetKey(ToKeyCode(key));

        public static KeyCode ToKeyCode(InputKey key)
        {
            if (key >= InputKey.A && key <= InputKey.Z)
                return (KeyCode)((int)KeyCode.A + ((int)key - (int)InputKey.A));
            if (key >= InputKey.Digit0 && key <= InputKey.Digit9)
                return (KeyCode)((int)KeyCode.Alpha0 + ((int)key - (int)InputKey.Digit0));
            if (key >= InputKey.F1 && key <= InputKey.F12)
                return (KeyCode)((int)KeyCode.F1 + ((int)key - (int)InputKey.F1));
            switch (key)
            {
                case InputKey.UpArrow: return KeyCode.UpArrow;
                case InputKey.DownArrow: return KeyCode.DownArrow;
                case InputKey.LeftArrow: return KeyCode.LeftArrow;
                case InputKey.RightArrow: return KeyCode.RightArrow;
                case InputKey.Escape: return KeyCode.Escape;
                case InputKey.Space: return KeyCode.Space;
                case InputKey.Enter: return KeyCode.Return;
                case InputKey.Tab: return KeyCode.Tab;
                case InputKey.Backspace: return KeyCode.Backspace;
                case InputKey.Delete: return KeyCode.Delete;
                case InputKey.Insert: return KeyCode.Insert;
                case InputKey.Home: return KeyCode.Home;
                case InputKey.End: return KeyCode.End;
                case InputKey.PageUp: return KeyCode.PageUp;
                case InputKey.PageDown: return KeyCode.PageDown;
                case InputKey.LeftShift: return KeyCode.LeftShift;
                case InputKey.RightShift: return KeyCode.RightShift;
                case InputKey.LeftControl: return KeyCode.LeftControl;
                case InputKey.RightControl: return KeyCode.RightControl;
                case InputKey.LeftAlt: return KeyCode.LeftAlt;
                case InputKey.RightAlt: return KeyCode.RightAlt;
                case InputKey.Minus: return KeyCode.Minus;
                case InputKey.Equals: return KeyCode.Equals;
                case InputKey.Comma: return KeyCode.Comma;
                case InputKey.Period: return KeyCode.Period;
                case InputKey.Slash: return KeyCode.Slash;
                case InputKey.BackQuote: return KeyCode.BackQuote;
                case InputKey.LeftBracket: return KeyCode.LeftBracket;
                case InputKey.RightBracket: return KeyCode.RightBracket;
                case InputKey.Backslash: return KeyCode.Backslash;
                case InputKey.Semicolon: return KeyCode.Semicolon;
                case InputKey.Quote: return KeyCode.Quote;
                default: return KeyCode.None;
            }
        }

        public static InputKey FromKeyCode(KeyCode key)
        {
            foreach (var candidate in InputKeyCatalog.All)
                if (ToKeyCode(candidate) == key) return candidate;
            return InputKey.None;
        }
    }
}
