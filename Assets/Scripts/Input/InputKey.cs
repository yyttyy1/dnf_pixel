using System;

namespace DnfPixel.Input
{
    // 键盘键位的稳定逻辑标识。Unity KeyCode 只在平台适配层出现。
    public enum InputKey
    {
        None = 0,
        A = 1, B = 2, C = 3, D = 4, E = 5, F = 6, G = 7, H = 8,
        I = 9, J = 10, K = 11, L = 12, M = 13, N = 14, O = 15, P = 16,
        Q = 17, R = 18, S = 19, T = 20, U = 21, V = 22, W = 23, X = 24,
        Y = 25, Z = 26,
        Digit0 = 27, Digit1 = 28, Digit2 = 29, Digit3 = 30, Digit4 = 31,
        Digit5 = 32, Digit6 = 33, Digit7 = 34, Digit8 = 35, Digit9 = 36,
        UpArrow = 40, DownArrow = 41, LeftArrow = 42, RightArrow = 43,
        Escape = 44, Space = 45, Enter = 46, Tab = 47, Backspace = 48,
        Delete = 49, Insert = 50, Home = 51, End = 52, PageUp = 53, PageDown = 54,
        LeftShift = 60, RightShift = 61, LeftControl = 62, RightControl = 63,
        LeftAlt = 64, RightAlt = 65,
        F1 = 70, F2 = 71, F3 = 72, F4 = 73, F5 = 74, F6 = 75,
        F7 = 76, F8 = 77, F9 = 78, F10 = 79, F11 = 80, F12 = 81,
        Minus = 90, Equals = 91, Comma = 92, Period = 93, Slash = 94,
        BackQuote = 95, LeftBracket = 96, RightBracket = 97, Backslash = 98,
        Semicolon = 99, Quote = 100
    }

    public static class InputKeyCatalog
    {
        public static readonly InputKey[] All = {
            InputKey.A, InputKey.B, InputKey.C, InputKey.D, InputKey.E, InputKey.F,
            InputKey.G, InputKey.H, InputKey.I, InputKey.J, InputKey.K, InputKey.L,
            InputKey.M, InputKey.N, InputKey.O, InputKey.P, InputKey.Q, InputKey.R,
            InputKey.S, InputKey.T, InputKey.U, InputKey.V, InputKey.W, InputKey.X,
            InputKey.Y, InputKey.Z,
            InputKey.Digit0, InputKey.Digit1, InputKey.Digit2, InputKey.Digit3,
            InputKey.Digit4, InputKey.Digit5, InputKey.Digit6, InputKey.Digit7,
            InputKey.Digit8, InputKey.Digit9,
            InputKey.UpArrow, InputKey.DownArrow, InputKey.LeftArrow, InputKey.RightArrow,
            InputKey.Escape, InputKey.Space, InputKey.Enter, InputKey.Tab, InputKey.Backspace,
            InputKey.Delete, InputKey.Insert, InputKey.Home, InputKey.End,
            InputKey.PageUp, InputKey.PageDown,
            InputKey.LeftShift, InputKey.RightShift, InputKey.LeftControl, InputKey.RightControl,
            InputKey.LeftAlt, InputKey.RightAlt,
            InputKey.F1, InputKey.F2, InputKey.F3, InputKey.F4, InputKey.F5, InputKey.F6,
            InputKey.F7, InputKey.F8, InputKey.F9, InputKey.F10, InputKey.F11, InputKey.F12,
            InputKey.Minus, InputKey.Equals, InputKey.Comma, InputKey.Period, InputKey.Slash,
            InputKey.BackQuote, InputKey.LeftBracket, InputKey.RightBracket, InputKey.Backslash,
            InputKey.Semicolon, InputKey.Quote
        };

        public static bool IsSupported(InputKey key)
        {
            if (key == InputKey.None) return false;
            foreach (var item in All)
                if (item == key) return true;
            return false;
        }

        public static bool TryParse(string value, out InputKey key)
        {
            key = InputKey.None;
            if (string.IsNullOrEmpty(value)) return false;
            foreach (var item in All)
            {
                if (!string.Equals(item.ToString(), value, StringComparison.Ordinal)) continue;
                key = item;
                return true;
            }
            return false;
        }

        // 这三格留给未来技能，数字 1–6 留给未来消耗品。当前动作不可占用。
        public static bool IsReserved(InputKey key) =>
            key == InputKey.F || key == InputKey.G || key == InputKey.H ||
            (key >= InputKey.Digit1 && key <= InputKey.Digit6);

        public static string DisplayName(InputKey key)
        {
            switch (key)
            {
                case InputKey.None: return "未绑定";
                case InputKey.UpArrow: return "↑";
                case InputKey.DownArrow: return "↓";
                case InputKey.LeftArrow: return "←";
                case InputKey.RightArrow: return "→";
                case InputKey.Escape: return "Esc";
                case InputKey.Space: return "空格";
                case InputKey.Enter: return "Enter";
                case InputKey.Tab: return "Tab";
                case InputKey.Backspace: return "退格";
                case InputKey.Delete: return "Del";
                case InputKey.Insert: return "Ins";
                case InputKey.Home: return "Home";
                case InputKey.End: return "End";
                case InputKey.PageUp: return "PgUp";
                case InputKey.PageDown: return "PgDn";
                case InputKey.LeftShift: return "左Shift";
                case InputKey.RightShift: return "右Shift";
                case InputKey.LeftControl: return "左Ctrl";
                case InputKey.RightControl: return "右Ctrl";
                case InputKey.LeftAlt: return "左Alt";
                case InputKey.RightAlt: return "右Alt";
                case InputKey.Minus: return "-";
                case InputKey.Equals: return "=";
                case InputKey.Comma: return ",";
                case InputKey.Period: return ".";
                case InputKey.Slash: return "/";
                case InputKey.BackQuote: return "`";
                case InputKey.LeftBracket: return "[";
                case InputKey.RightBracket: return "]";
                case InputKey.Backslash: return "\\";
                case InputKey.Semicolon: return ";";
                case InputKey.Quote: return "'";
            }
            if (key >= InputKey.Digit0 && key <= InputKey.Digit9)
                return ((int)key - (int)InputKey.Digit0).ToString();
            return key.ToString();
        }
    }
}
