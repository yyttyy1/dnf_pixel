using System;
using System.IO;
using System.Text;

namespace DnfPixel.Input
{
    public enum InputSettingsLoadStatus
    {
        Loaded,
        MissingDefaultsCreated,
        RecoveredFromInvalid
    }

    public sealed class InputSettingsLoadResult
    {
        public readonly InputProfile Profile;
        public readonly InputSettingsLoadStatus Status;
        public readonly string Message;
        public readonly bool UsedDefaults;

        public InputSettingsLoadResult(InputProfile profile, InputSettingsLoadStatus status,
            string message, bool usedDefaults)
        {
            Profile = profile;
            Status = status;
            Message = message;
            UsedDefaults = usedDefaults;
        }
    }

    public sealed class InputSettingsStore
    {
        public string FilePath { get; private set; }
        public string LogPath => Path.ChangeExtension(FilePath, ".log");
        public string LastError { get; private set; }

        public InputSettingsStore(string filePath = null)
        {
            FilePath = string.IsNullOrWhiteSpace(filePath) ? DefaultFilePath() : Path.GetFullPath(filePath);
        }

        public static string DefaultFilePath()
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            return Path.Combine(local, "DnfPixel", "settings", "input.json");
        }

        public InputSettingsLoadResult Load()
        {
            LastError = null;
            var defaults = InputProfile.CreateDefault();
            if (!File.Exists(FilePath))
            {
                bool saved = Save(defaults);
                return new InputSettingsLoadResult(defaults, InputSettingsLoadStatus.MissingDefaultsCreated,
                    saved ? "未找到键位配置，已创建 DNF 默认键位"
                        : "未找到键位配置，本次使用 DNF 默认键位；配置暂时无法写入",
                    true);
            }

            try
            {
                string text = File.ReadAllText(FilePath, Encoding.UTF8);
                InputProfile loaded = InputSettingsCodec.Decode(text);
                return new InputSettingsLoadResult(loaded, InputSettingsLoadStatus.Loaded,
                    "已读取本机键位配置", false);
            }
            catch (Exception exception)
            {
                string reason = SafeReason(exception);
                LogSafe("invalid_settings reason=" + reason);
                // Do not overwrite an inaccessible original or a previous recovery copy.
                bool saved = false;
                if (exception is ArgumentException) saved = Save(defaults);
                string message = "键位配置无法读取，已保留原件，" + (saved ? "已恢复默认键位。" : "本次使用默认键位。");
                return new InputSettingsLoadResult(defaults, InputSettingsLoadStatus.RecoveredFromInvalid,
                    message, true);
            }
        }

        public bool Save(InputProfile profile)
        {
            LastError = null;
            string temporary = FilePath + ".tmp." + Guid.NewGuid().ToString("N");
            bool owned = false;
            try
            {
                if (profile == null) throw new ArgumentNullException(nameof(profile));
                string text = InputSettingsCodec.Encode(profile);
                string directory = Path.GetDirectoryName(FilePath);
                if (!string.IsNullOrEmpty(directory)) Directory.CreateDirectory(directory);
                using (var f = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    owned = true;
                    var bytes = Encoding.UTF8.GetBytes(text);
                    f.Write(bytes, 0, bytes.Length);
                    f.Flush(true);
                }
                if (InputSettingsCodec.Encode(InputSettingsCodec.Decode(File.ReadAllText(temporary, Encoding.UTF8))) != text)
                    throw new InvalidDataException();
                if (!File.Exists(FilePath)) File.Move(temporary, FilePath);
                else
                {
                    string backup = FilePath + ".bak";
                    string previous = File.ReadAllText(FilePath, Encoding.UTF8);
                    try { InputSettingsCodec.Decode(previous); }
                    catch (ArgumentException)
                    {
                        backup = FilePath + ".invalid";
                        if (File.Exists(backup)) backup += "." + Guid.NewGuid().ToString("N");
                    }
                    File.Replace(temporary, FilePath, backup);
                }
                owned = false;
                return true;
            }
            catch (Exception exception)
            {
                LastError = SafeReason(exception);
                LogSafe("save_failed reason=" + LastError);
                return false;
            }
            finally { if (owned) try { File.Delete(temporary); } catch (Exception) { } }
        }

        private void LogSafe(string detail)
        {
            try
            {
                string directory = Path.GetDirectoryName(FilePath);
                if (!string.IsNullOrEmpty(directory)) Directory.CreateDirectory(directory);
                string line = DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ") + " " + detail + Environment.NewLine;
                File.AppendAllText(LogPath, line, new UTF8Encoding(false));
            }
            catch
            {
                // 诊断日志写入失败也不能阻止游戏使用内存中的 DNF 默认键位启动。
            }
        }

        private static string SafeReason(Exception exception)
        {
            // 不写文件原文、按键录入内容或用户路径；日志只保留异常类型与短原因。
            string message = exception is IOException ? "io_error" :
                exception is ArgumentException ? "invalid_json_or_schema" : exception.GetType().Name;
            return message.Replace('\r', '_').Replace('\n', '_');
        }
    }
}
