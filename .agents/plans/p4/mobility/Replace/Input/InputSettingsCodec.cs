using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace DnfPixel.Input
{
    public static class InputSettingsCodec
    {
        public const int CurrentVersion = 1;
        public const string Format = "dnf_pixel_input";

        public static string Encode(InputProfile profile)
        {
            if (profile == null) throw new ArgumentNullException(nameof(profile));
            profile.Validate();
            var rows = new List<string>();
            foreach (var definition in InputActionCatalog.All)
            {
                rows.Add("{\"action\":" + Json.Quote(definition.StringId)
                    + ",\"key\":" + Json.Quote(profile.GetKey(definition.Id).ToString()) + "}");
            }
            return "{\"format\":" + Json.Quote(Format)
                + ",\"version\":" + CurrentVersion.ToString(CultureInfo.InvariantCulture)
                + ",\"bindings\":[" + string.Join(",", rows) + "]}";
        }

        public static InputProfile Decode(string text)
        {
            var root = Json.Parse(text) as Dictionary<string, object>;
            if (root == null) throw new ArgumentException("Input settings root must be an object");
            if (RequiredString(root, "format") != Format) throw new ArgumentException("Unknown input settings format");
            int version = RequiredInt(root, "version");
            if (version != CurrentVersion)
                throw new ArgumentException("Unsupported input settings version: " + version);
            var rows = RequiredArray(root, "bindings");
            var values = new Dictionary<InputActionId, InputKey>();
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var value in rows)
            {
                var row = value as Dictionary<string, object>;
                if (row == null) throw new ArgumentException("Input binding must be an object");
                string id = RequiredString(row, "action");
                string keyName = RequiredString(row, "key");
                if (!seen.Add(id)) throw new ArgumentException("Duplicate input action: " + id);
                InputActionDefinition definition;
                if (!InputActionCatalog.TryGet(id, out definition))
                    throw new ArgumentException("Unknown input action: " + id);
                InputKey key;
                if (keyName == InputKey.None.ToString()) key = InputKey.None;
                else if (!InputKeyCatalog.TryParse(keyName, out key))
                    throw new ArgumentException("Unknown input key: " + keyName);
                values.Add(definition.Id, key);
            }
            // 同一 v1 格式的旧角色：两项都不存在时才补齐，绝不覆盖玩家已改的 Q、E。
            if (!values.ContainsKey(InputActionId.Updraft) && !values.ContainsKey(InputActionId.Traverse))
            {
                AddMobilityBinding(values, InputActionId.Updraft);
                AddMobilityBinding(values, InputActionId.Traverse);
            }
            if (values.Count != InputActionCatalog.All.Count())
                throw new ArgumentException("Input settings do not cover the full action table");
            return InputProfile.FromBindings(values);
        }

        private static void AddMobilityBinding(Dictionary<InputActionId, InputKey> values, InputActionId id)
        {
            var key = InputActionCatalog.Get(id).DefaultKey;
            if (values.ContainsValue(key))
            {
                key = InputKey.None;
                foreach (var candidate in new[] { InputKey.W, InputKey.V, InputKey.B, InputKey.T, InputKey.Y,
                    InputKey.U, InputKey.I, InputKey.O, InputKey.P, InputKey.J, InputKey.K, InputKey.L,
                    InputKey.N, InputKey.Space, InputKey.LeftShift, InputKey.LeftControl, InputKey.RightShift,
                    InputKey.RightControl, InputKey.Tab, InputKey.Backspace })
                {
                    if (!values.ContainsValue(candidate)) { key = candidate; break; }
                }
            }
            values.Add(id, key);
        }

        private static int Count(this IEnumerable<InputActionDefinition> definitions)
        {
            int count = 0;
            foreach (var _ in definitions) count++;
            return count;
        }

        private static string RequiredString(Dictionary<string, object> root, string name)
        {
            object value;
            if (!root.TryGetValue(name, out value) || !(value is string))
                throw new ArgumentException("Missing string field: " + name);
            return (string)value;
        }

        private static int RequiredInt(Dictionary<string, object> root, string name)
        {
            object value;
            if (!root.TryGetValue(name, out value) || !(value is double) ||
                Math.Floor((double)value) != (double)value)
                throw new ArgumentException("Missing integer field: " + name);
            return checked((int)(double)value);
        }

        private static List<object> RequiredArray(Dictionary<string, object> root, string name)
        {
            object value;
            if (!root.TryGetValue(name, out value) || !(value is List<object>))
                throw new ArgumentException("Missing array field: " + name);
            return (List<object>)value;
        }
    }

    internal static class Json
    {
        public static object Parse(string text)
        {
            if (text == null) throw new ArgumentException("JSON is null");
            int index = 0;
            object value = ReadValue(text, ref index);
            Skip(text, ref index);
            if (index != text.Length) throw new ArgumentException("Unexpected JSON tail at " + index);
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

        private static object ReadValue(string text, ref int index)
        {
            Skip(text, ref index);
            if (index >= text.Length) throw new ArgumentException("Unexpected end of JSON");
            char ch = text[index];
            if (ch == '{') return ReadObject(text, ref index);
            if (ch == '[') return ReadArray(text, ref index);
            if (ch == '"') return ReadString(text, ref index);
            if (ch == 't' && Match(text, ref index, "true")) return true;
            if (ch == 'f' && Match(text, ref index, "false")) return false;
            if (ch == 'n' && Match(text, ref index, "null")) return null;
            if (ch == '-' || char.IsDigit(ch)) return ReadNumber(text, ref index);
            throw new ArgumentException("Unexpected JSON token at " + index);
        }

        private static Dictionary<string, object> ReadObject(string text, ref int index)
        {
            var result = new Dictionary<string, object>(StringComparer.Ordinal);
            index++;
            Skip(text, ref index);
            if (Peek(text, index) == '}') { index++; return result; }
            while (true)
            {
                Skip(text, ref index);
                if (Peek(text, index) != '"') throw new ArgumentException("Expected JSON key at " + index);
                string key = ReadString(text, ref index);
                Skip(text, ref index);
                if (Peek(text, index) != ':') throw new ArgumentException("Expected ':' at " + index);
                index++;
                if (result.ContainsKey(key)) throw new ArgumentException("Duplicate JSON key");
                result[key] = ReadValue(text, ref index);
                Skip(text, ref index);
                char next = Peek(text, index++);
                if (next == '}') return result;
                if (next != ',') throw new ArgumentException("Expected ',' at " + (index - 1));
            }
        }

        private static List<object> ReadArray(string text, ref int index)
        {
            var result = new List<object>();
            index++;
            Skip(text, ref index);
            if (Peek(text, index) == ']') { index++; return result; }
            while (true)
            {
                result.Add(ReadValue(text, ref index));
                Skip(text, ref index);
                char next = Peek(text, index++);
                if (next == ']') return result;
                if (next != ',') throw new ArgumentException("Expected ',' at " + (index - 1));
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
                    ushort code;
                    if (index + 4 > text.Length ||
                        !ushort.TryParse(text.Substring(index, 4), NumberStyles.HexNumber,
                            CultureInfo.InvariantCulture, out code))
                        throw new ArgumentException("Invalid JSON unicode escape");
                    result.Append((char)code);
                    index += 4;
                }
                else throw new ArgumentException("Unknown JSON escape");
            }
            throw new ArgumentException("Unterminated JSON string");
        }

        private static double ReadNumber(string text, ref int index)
        {
            int start = index;
            while (index < text.Length && "-+0123456789.eE".IndexOf(text[index]) >= 0) index++;
            double value;
            if (!double.TryParse(text.Substring(start, index - start), NumberStyles.Float,
                    CultureInfo.InvariantCulture, out value) || double.IsNaN(value) || double.IsInfinity(value))
                throw new ArgumentException("Invalid JSON number");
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

        private static char Peek(string text, int index) => index < text.Length ? text[index] : '\0';
    }
}
