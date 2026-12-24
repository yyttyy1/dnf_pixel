using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace DnfPixel.Progression
{
    public interface IProfileStore
    {
        ProfileLoad Load();
        void Save(GameProfile profile);
        void MoveToTrash();
        string Description { get; }
    }

    public enum ProfileLoadStatus { New, Current, RecoveredBackup }

    public sealed class ProfileLoad
    {
        public ProfileLoadStatus Status;
        public GameProfile Profile;
        public string Message;
    }

    public sealed class ProfileStorage : IProfileStore
    {
        private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false);
        public string SavePath { get; }
        public string BackupPath => SavePath + ".bak";
        public string TempPath => SavePath + ".tmp";
        public string Description => SavePath;

        public ProfileStorage(string explicitPath = null)
        {
            if (!string.IsNullOrEmpty(explicitPath))
            {
                SavePath = Path.GetFullPath(explicitPath);
            }
            else
            {
                string root = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                if (string.IsNullOrEmpty(root)) throw new InvalidOperationException("Local user data directory is unavailable");
                SavePath = Path.Combine(root, "DnfPixel", "profiles", "save.json");
            }
        }

        public ProfileLoad Load()
        {
            int version;
            string payload, error;
            GameProfile profile;
            if (TryRead(SavePath, out profile, out version, out payload, out error))
            {
                return new ProfileLoad {
                    Status = version == 0 ? ProfileLoadStatus.Current : ProfileLoadStatus.Current,
                    Profile = profile,
                    Message = version < SaveEnvelope.CurrentVersion
                        ? $"已从 v{version} 存档迁移到 v{SaveEnvelope.CurrentVersion}（下次写档落盘）"
                        : "已读取存档"
                };
            }
            string formalError = error;
            if (TryRead(BackupPath, out profile, out version, out payload, out error))
            {
                return new ProfileLoad {
                    Status = ProfileLoadStatus.RecoveredBackup,
                    Profile = profile,
                    Message = "正式档不可用，已回退上一份可用备份：" + formalError
                };
            }
            return new ProfileLoad {
                Status = ProfileLoadStatus.New,
                Profile = null,
                Message = File.Exists(SavePath) || File.Exists(BackupPath)
                    ? "正式档与备份均不可用，已打开新档（旧文件未覆盖）"
                    : "新档"
            };
        }

        public void Save(GameProfile profile)
        {
            ProfileCodec.Validate(profile);
            string payload = ProfileCodec.Encode(profile);
            string envelope = SaveEnvelope.Create(payload, SaveEnvelope.CurrentVersion);
            string directory = Path.GetDirectoryName(SavePath);
            Directory.CreateDirectory(directory);
            WriteComplete(TempPath, Utf8.GetBytes(envelope));

            int version;
            string verifiedPayload, error;
            GameProfile verified;
            if (!TryRead(TempPath, out verified, out version, out verifiedPayload, out error))
                throw new IOException("临时存档校验失败: " + error);

            if (!File.Exists(SavePath))
            {
                File.Move(TempPath, SavePath);
                return;
            }

            GameProfile oldProfile;
            int oldVersion;
            string oldPayload, oldError;
            bool formalValid = TryRead(SavePath, out oldProfile, out oldVersion, out oldPayload, out oldError);
            GameProfile backupProfile;
            int backupVersion;
            string backupPayload, backupError;
            bool backupValid = TryRead(BackupPath, out backupProfile, out backupVersion, out backupPayload, out backupError);
            string rejected = SavePath + ".rejected-" + Guid.NewGuid().ToString("N");
            if (formalValid || !backupValid)
            {
                // 正式档有效时 File.Replace 原子保留它为上一份；正式档损坏且没有备份时，
                // 用新档替换并把损坏档留在 rejected 便于诊断。
                File.Replace(TempPath, SavePath, formalValid ? BackupPath : rejected, true);
                if (!formalValid) File.Delete(rejected);
            }
            else
            {
                // 正式档损坏但有可用备份：File.Replace 不会覆盖 BackupPath。
                File.Replace(TempPath, SavePath, rejected, true);
                File.Delete(rejected);
            }
        }

        public void MoveToTrash()
        {
            string suffix = ".deleted-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff") + "-" + Guid.NewGuid().ToString("N");
            if (File.Exists(SavePath)) File.Move(SavePath, SavePath + suffix);
            if (File.Exists(BackupPath)) File.Move(BackupPath, BackupPath + suffix);
            if (File.Exists(TempPath)) File.Move(TempPath, TempPath + suffix);
        }

        public static void WriteComplete(string path, byte[] bytes)
        {
            using (var stream = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None))
            {
                stream.Write(bytes, 0, bytes.Length);
                stream.Flush(true);
            }
        }

        private static bool TryRead(string path, out GameProfile profile, out int version,
            out string payload, out string error)
        {
            profile = null;
            version = 0;
            payload = null;
            error = null;
            if (!File.Exists(path)) { error = "文件不存在"; return false; }
            try
            {
                string text = Utf8.GetString(File.ReadAllBytes(path));
                profile = SaveEnvelope.Decode(text, out version, out payload);
                return true;
            }
            catch (Exception exception)
            {
                error = exception.Message;
                return false;
            }
        }
    }
}
