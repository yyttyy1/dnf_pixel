using System;
using System.IO;
using System.Linq;
using System.Text;

namespace DnfPixel.Progression
{
    // One immutable archive per existing slot, separate from the rotating .bak. Only the
    // profile writer holds this object; the roster's read-only preview never creates files.
    internal sealed class LegacyOriginal
    {
        readonly string source, archive;
        readonly byte[] snapshot;

        internal LegacyOriginal(string slot, bool recovered, int expectedVersion, string observedPayload)
        {
            source = recovered ? slot + ".bak" : slot;
            archive = slot + ".v" + expectedVersion.ToString(System.Globalization.CultureInfo.InvariantCulture) + ".original";
            snapshot = File.ReadAllBytes(source);
            SaveEnvelope.Decode(Encoding.UTF8.GetString(snapshot), out int version, out string payload);
            if (version != expectedVersion || payload != observedPayload)
                throw new IOException("旧席位在读取期间发生变化，请重新进入。");
            if (!File.Exists(archive)) Publish();
        }

        void Publish()
        {
            string draft = archive + ".tmp-" + Guid.NewGuid().ToString("N");
            bool created = false;
            try
            {
                using (var stream = new FileStream(draft, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    created = true;
                    stream.Write(snapshot, 0, snapshot.Length);
                    stream.Flush(true);
                }
                if (!snapshot.SequenceEqual(File.ReadAllBytes(draft))) throw new IOException("旧席位副本校验失败。");
                File.SetAttributes(draft, File.GetAttributes(draft) | FileAttributes.ReadOnly);
                File.Move(draft, archive); // no overwrite even if another file appeared after the check
                created = false;
            }
            finally
            {
                if (created && File.Exists(draft))
                {
                    File.SetAttributes(draft, FileAttributes.Normal);
                    File.Delete(draft);
                }
            }
        }

        internal void Verify()
        {
            const FileAttributes mask = FileAttributes.ReadOnly | FileAttributes.ReparsePoint | FileAttributes.Directory;
            if ((File.GetAttributes(archive) & mask) != FileAttributes.ReadOnly ||
                !snapshot.SequenceEqual(File.ReadAllBytes(archive)) || !snapshot.SequenceEqual(File.ReadAllBytes(source)))
                throw new IOException("旧席位与只读原件不一致。已保留两份文件，请核对后再进入。");
        }

        internal GameProfile WorkingCopy()
        {
            Verify();
            return SaveEnvelope.Decode(Encoding.UTF8.GetString(snapshot), out _, out _);
        }
    }
}
