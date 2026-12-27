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
        internal string LegacyPayload;
        internal int LegacyVersion;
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
        private ProgressionCatalog catalog;
        // Services opened on the same file must not overwrite a newer grant on save/quit.
        private string observed;
        private bool unreadable;
        private string CurrentFile() => File.Exists(SavePath) ? File.ReadAllText(SavePath, Utf8) : null;

        // 正式档、备份和临时档必须使用同一张经验表校验，才能安全回退。
        internal ProfileStorage WithCatalog(ProgressionCatalog levels) =>
            new ProfileStorage(SavePath) { catalog = levels };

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
            if (catalog == null) return ReadCurrent();
            observed = CurrentFile();
            var loaded = ReadCurrent();
            if (observed != CurrentFile()) throw new IOException("存档正在变化，请重新载入");
            unreadable = loaded.Status == ProfileLoadStatus.New && (observed != null || File.Exists(BackupPath));
            return loaded;
        }

        private LegacyOriginal pendingOriginal;

        internal ProfileLoad LoadForPlay()
        {
            var result = Load();
            if (unreadable) throw new IOException("正式档与备份均不可用，已保留原件。");
            if (result.LegacyPayload == null) return result;
            using (AcquireWriter())
            {
                pendingOriginal = new LegacyOriginal(SavePath, result.Status == ProfileLoadStatus.RecoveredBackup,
                    result.LegacyVersion, result.LegacyPayload);
                result.Profile = pendingOriginal.WorkingCopy();
                if (result.LegacyVersion <= 2) catalog?.BackfillLegacySlots(result.Profile);
            }
            return result;
        }

        private ProfileLoad ReadCurrent()
        {
            int version;
            string payload, error;
            GameProfile profile;
            if (TryRead(SavePath, out profile, out version, out payload, out error))
            {
                return new ProfileLoad {
                    Status = ProfileLoadStatus.Current,
                    Profile = profile,
                    LegacyVersion = version, LegacyPayload = version < SaveEnvelope.CurrentVersion ? payload : null,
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
                    LegacyVersion = version, LegacyPayload = version < SaveEnvelope.CurrentVersion ? payload : null,
                    Message = "正式档不可用，已回退上一份可用备份：" + formalError
                };
            }
            return new ProfileLoad {
                Status = ProfileLoadStatus.New,
                Profile = null,
                Message = File.Exists(SavePath) || File.Exists(BackupPath)
                    ? "正式档与备份均不可用，已保留原件。"
                    : "新档"
            };
        }

        public void Save(GameProfile profile)
        {
            if (unreadable) throw new IOException("原档与备份均无效，已保留原件，请先恢复或显式新建");
            using (AcquireWriter())
            {
                SaveCurrent(profile);
                pendingOriginal = null;
            }
        }

        private IDisposable AcquireWriter()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(SavePath));
            var writer = new FileStream(SavePath + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose);
            try
            {
                if (catalog != null && observed != CurrentFile())
                    throw new IOException("进度已在其他会话改变，请重新载入");
                return writer;
            }
            catch { writer.Dispose(); throw; }
        }

        private void SaveCurrent(GameProfile profile)
        {
            ProfileCodec.Validate(profile);
            catalog?.ValidateProgress(profile);
            string payload = ProfileCodec.Encode(profile);
            string envelope = SaveEnvelope.Create(payload, SaveEnvelope.CurrentVersion);
            bool formalValid = TryRead(SavePath, out _, out int oldVersion, out _, out _);
            bool backupValid = TryRead(BackupPath, out _, out int backupVersion, out _, out _);
            if (oldVersion > SaveEnvelope.CurrentVersion || backupVersion > SaveEnvelope.CurrentVersion)
                throw new IOException("主档或备份来自较新版本，禁止覆盖");
            WriteComplete(TempPath, Utf8.GetBytes(envelope));

            int version;
            string verifiedPayload, error;
            GameProfile verified;
            if (!TryRead(TempPath, out verified, out version, out verifiedPayload, out error))
                throw new IOException("临时存档校验失败: " + error);

            pendingOriginal?.Verify();
            if (!File.Exists(SavePath))
            {
                File.Move(TempPath, SavePath);
                observed = envelope;
                return;
            }

            string rejected = SavePath + ".rejected-" + Guid.NewGuid().ToString("N");
            // A damaged backup would otherwise be overwritten by the valid formal file.
            if (formalValid && !backupValid && File.Exists(BackupPath)) File.Copy(BackupPath, rejected);
            File.Replace(TempPath, SavePath, formalValid ? BackupPath : rejected, true);
            // File.Replace committed. Retain malformed originals; no fallible cleanup after commit.
            observed = envelope;
        }

        public void MoveToTrash()
        {
            using (AcquireWriter())
            {
                RetireFiles();
                observed = null;
                unreadable = false;
            }
        }

        private void RetireFiles()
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

        private bool TryRead(string path, out GameProfile profile, out int version,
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
                if (version <= 2) catalog?.BackfillLegacySlots(profile);
                catalog?.ValidateProgress(profile);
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
