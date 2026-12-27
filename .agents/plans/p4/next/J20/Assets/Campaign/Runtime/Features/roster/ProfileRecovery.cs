using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A recovery offer belongs to one exact pair of files, including absent files.
    // The existing slot is never reset. Only a new roster slot may be published.
    internal sealed class ProfileRecovery
    {
        readonly ProfileStorage store;
        readonly byte[] main, backup;
        bool published;
        internal string ArchiveDirectory { get; private set; }

        ProfileRecovery(ProfileStorage store)
        {
            this.store = store;
            main = Read(store.SavePath);
            backup = Read(store.BackupPath);
        }

        // Preview is read-only. A locked file is not evidence of corruption.
        internal static ProfileRecovery Capture(string path, ProgressionCatalog catalog)
        {
            if (string.IsNullOrWhiteSpace(path)) throw new ArgumentException("缺少角色存档路径。");
            if (catalog == null) throw new ArgumentNullException(nameof(catalog));
            var offer = new ProfileRecovery(new ProfileStorage(path).WithCatalog(catalog));
            if (offer.main == null && offer.backup == null) return null;
            if (Newer(offer.main) || Newer(offer.backup) || offer.Readable()) return null;
            offer.VerifyOriginals();
            return offer;
        }

        static byte[] Read(string path)
        {
            try { return File.ReadAllBytes(path); }
            catch (FileNotFoundException) { return null; }
            catch (DirectoryNotFoundException) { return null; }
        }

        // Even an incomplete future envelope must be left to the newer build.
        static bool Newer(byte[] data)
        {
            if (data == null) return false;
            try
            {
                var envelope = SaveJson.Parse(Encoding.UTF8.GetString(data).TrimStart('\uFEFF')) as Dictionary<string, object>;
                if (envelope == null || !envelope.TryGetValue("version", out object version)) return false;
                return version is long n && n > SaveEnvelope.CurrentVersion ||
                    version is double d && d > SaveEnvelope.CurrentVersion;
            }
            catch (Exception e) when (e is ArgumentException || e is IndexOutOfRangeException) { return false; }
        }

        bool Readable() => store.Load().Profile != null;

        static bool Same(byte[] before, byte[] now) =>
            before == null ? now == null : now != null && before.SequenceEqual(now);

        void VerifyOriginals()
        {
            if (!Same(main, Read(store.SavePath)) || !Same(backup, Read(store.BackupPath)))
                throw new InvalidOperationException("原档或备份已改变，请重新检查。");
        }

        static void Archive(string directory, string source, byte[] snapshot)
        {
            if (snapshot == null) return;
            string copy = Path.Combine(directory, Path.GetFileName(source));
            File.Copy(source, copy, false);
            if (!snapshot.SequenceEqual(File.ReadAllBytes(copy)))
                throw new IOException("存档副本校验失败，原件仍在原处。");
        }

        // Keep the same writer lock as ProfileStorage through the roster commit. Never
        // remove an archive on callback failure: the original files remain untouched.
        internal void Confirm(Action publish)
        {
            if (publish == null) throw new ArgumentNullException(nameof(publish));
            using (new FileStream(store.SavePath + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose))
            {
                if (published) throw new InvalidOperationException("新角色已入册。");
                VerifyOriginals();
                if (Readable()) throw new InvalidOperationException("已有可读存档，请重新载入。");
                string directory = Path.Combine(Path.GetDirectoryName(store.SavePath),
                    "recovery-" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(directory);
                Archive(directory, store.SavePath, main);
                Archive(directory, store.BackupPath, backup);
                VerifyOriginals();
                ArchiveDirectory = directory;
                publish();
                published = true;
            }
        }
    }
}
