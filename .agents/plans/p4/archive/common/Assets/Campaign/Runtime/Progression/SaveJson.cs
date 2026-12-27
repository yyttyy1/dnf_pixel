using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace DnfPixel.Progression
{
    // 小型严格 JSON 解析器，避免让规则模块依赖 Unity JsonUtility 或特定版本的第三方 JSON 库。
    internal static class SaveJson
    {
        public static object Parse(string text)
        {
            if (text == null) throw new ArgumentException("JSON is null");
            int index = 0;
            object value = ReadValue(text, ref index);
            Skip(text, ref index);
            if (index != text.Length) throw new ArgumentException($"Unexpected JSON tail at {index}");
            return value;
        }

        public static string Quote(string value)
        {
            var result = new StringBuilder("\"");
            foreach (char ch in value ?? "")
            {
                switch (ch)
                {
                    case '"': result.Append("\\\""); break;
                    case '\\': result.Append("\\\\"); break;
                    case '\b': result.Append("\\b"); break;
                    case '\f': result.Append("\\f"); break;
                    case '\n': result.Append("\\n"); break;
                    case '\r': result.Append("\\r"); break;
                    case '\t': result.Append("\\t"); break;
                    default:
                        if (ch < 32) result.Append("\\u").Append(((int)ch).ToString("x4"));
                        else result.Append(ch);
                        break;
                }
            }
            return result.Append('"').ToString();
        }

        public static string Number(long value) => value.ToString(CultureInfo.InvariantCulture);

        private static object ReadValue(string text, ref int index, int depth = 0)
        {
            if (depth > 32) throw new ArgumentException("存档嵌套层数异常");
            Skip(text, ref index);
            if (index >= text.Length) throw new ArgumentException("Unexpected end of JSON");
            char ch = text[index];
            if (ch == '{') return ReadObject(text, ref index, depth + 1);
            if (ch == '[') return ReadArray(text, ref index, depth + 1);
            if (ch == '"') return ReadString(text, ref index);
            if (ch == 't' && Match(text, ref index, "true")) return true;
            if (ch == 'f' && Match(text, ref index, "false")) return false;
            if (ch == 'n' && Match(text, ref index, "null")) return null;
            if (ch == '-' || char.IsDigit(ch)) return ReadNumber(text, ref index);
            throw new ArgumentException($"Unexpected JSON token at {index}");
        }

        private static Dictionary<string, object> ReadObject(string text, ref int index, int depth)
        {
            var result = new Dictionary<string, object>(StringComparer.Ordinal);
            index++;
            Skip(text, ref index);
            if (Peek(text, index) == '}') { index++; return result; }
            while (true)
            {
                Skip(text, ref index);
                if (Peek(text, index) != '"') throw new ArgumentException($"Expected key at {index}");
                string key = ReadString(text, ref index);
                Skip(text, ref index);
                if (Peek(text, index) != ':') throw new ArgumentException($"Expected ':' at {index}");
                index++;
                if (result.ContainsKey(key)) throw new ArgumentException($"Duplicate JSON key: {key}");
                result[key] = ReadValue(text, ref index, depth);
                Skip(text, ref index);
                char next = Peek(text, index++);
                if (next == '}') return result;
                if (next != ',') throw new ArgumentException($"Expected ',' at {index - 1}");
            }
        }

        private static List<object> ReadArray(string text, ref int index, int depth)
        {
            var result = new List<object>();
            index++;
            Skip(text, ref index);
            if (Peek(text, index) == ']') { index++; return result; }
            while (true)
            {
                result.Add(ReadValue(text, ref index, depth));
                Skip(text, ref index);
                char next = Peek(text, index++);
                if (next == ']') return result;
                if (next != ',') throw new ArgumentException($"Expected ',' at {index - 1}");
            }
        }

        private static string ReadString(string text, ref int index)
        {
            var result = new StringBuilder();
            index++;
            while (index < text.Length)
            {
                char ch = text[index++];
                if (ch == '"') return result.ToString();
                if (ch != '\\') { result.Append(ch); continue; }
                if (index >= text.Length) throw new ArgumentException("Incomplete JSON escape");
                char escaped = text[index++];
                if (escaped == '"' || escaped == '\\' || escaped == '/') result.Append(escaped);
                else if (escaped == 'b') result.Append('\b');
                else if (escaped == 'f') result.Append('\f');
                else if (escaped == 'n') result.Append('\n');
                else if (escaped == 'r') result.Append('\r');
                else if (escaped == 't') result.Append('\t');
                else if (escaped == 'u')
                {
                    if (index + 4 > text.Length) throw new ArgumentException("Incomplete unicode escape");
                    ushort code;
                    if (!ushort.TryParse(text.Substring(index, 4), NumberStyles.HexNumber,
                        CultureInfo.InvariantCulture, out code)) throw new ArgumentException("Invalid unicode escape");
                    result.Append((char)code);
                    index += 4;
                }
                else throw new ArgumentException($"Unknown JSON escape at {index - 1}");
            }
            throw new ArgumentException("Unterminated JSON string");
        }

        private static object ReadNumber(string text, ref int index)
        {
            int start = index;
            while (index < text.Length && "-+0123456789.eE".IndexOf(text[index]) >= 0) index++;
            // Integer save fields include 64-bit seeds and gold. Never round these through double.
            string token = text.Substring(start, index - start);
            int first = token[0] == '-' ? 1 : 0;
            if (token.Length > first + 1 && token[first] == '0' && char.IsDigit(token[first + 1]))
                throw new ArgumentException($"Invalid JSON number at {start}");
            if (long.TryParse(token, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out long exact))
                return exact;
            double value;
            if (!double.TryParse(token, NumberStyles.Float,
                CultureInfo.InvariantCulture, out value) || double.IsNaN(value) || double.IsInfinity(value))
                throw new ArgumentException($"Invalid JSON number at {start}");
            return value;
        }

        private static bool Match(string text, ref int index, string word)
        {
            if (index + word.Length > text.Length || text.Substring(index, word.Length) != word) return false;
            index += word.Length;
            return true;
        }

        private static void Skip(string text, ref int index)
        {
            while (index < text.Length && char.IsWhiteSpace(text[index])) index++;
        }

        private static char Peek(string text, int index) =>
            index < text.Length ? text[index] : '\0';
    }
}
