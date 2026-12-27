#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Expedition;
using DnfPixel.P102;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.V20Recover
{
    // Immutable, test-only intents. A staged intent without its matching original result is not payable.
    internal sealed record Intent(string Run, long Seed, string[] Seats, string Pending = null, string Granted = null,
        string Before = null, string Node = null, string Target = null, bool Counter = false);

    internal sealed class SampleJournal
    {
        readonly string root;
        internal string PathFor(string key) => Path.Combine(root, StoneCodec.Hash(key) + ".intent");
        internal static FileStream Lock(string file) => new FileStream(file + ".writer", FileMode.OpenOrCreate,
            FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose);
        internal static bool Failure(Exception e) => e is IOException || e is UnauthorizedAccessException ||
            e is InvalidDataException || e is JsonException;
        internal static string CheckRoot(string path)
        {
            var dir = new DirectoryInfo(path);
            var run = new DirectoryInfo(Environment.CurrentDirectory);
            if (run.Parent?.Name != "p4-game-v20recover" || run.Parent.Parent?.Name != "tmp" ||
                run.Parent.Parent.Parent?.Name != ".agents" || !run.Name.StartsWith("run-", StringComparison.Ordinal) ||
                !dir.FullName.StartsWith(Path.Combine(run.FullName, "Synthetic") + Path.DirectorySeparatorChar, StringComparison.Ordinal) ||
                File.ReadAllText(Path.Combine(run.FullName, "synthetic.txt")) != "V15/Fix:synthetic-only")
                throw new InvalidDataException("isolated synthetic run required");
            for (var d=dir; d!=null; d=d.Parent)
                if (d.Exists && (d.Attributes & FileAttributes.ReparsePoint)!=0) throw new InvalidDataException("reparse");
            return dir.FullName;
        }

        SampleJournal(string folder) { root = CheckRoot(folder); Directory.CreateDirectory(root); }
        internal static SampleJournal Open(string folder, bool synthetic=false) => synthetic ? new SampleJournal(folder) : null;

        static string Encode(Intent i)
        {
            string body = JsonSerializer.Serialize(i);
            return StoneCodec.Hash(body) + "\n" + body;
        }
        internal Intent Load(string file)
        {
            string text = File.ReadAllText(file);
            int pos = text.IndexOf('\n');
            if (pos != 64) throw new InvalidDataException("incomplete intent");
            var item = JsonSerializer.Deserialize<Intent>(text.Substring(pos+1));
            if (item?.Run == null || item.Seats == null || file != PathFor(item.Run) || Encode(item) != text)
                throw new InvalidDataException("unexpected intent");
            return item;
        }
        internal Intent[] All() => Directory.GetFiles(root, "*.intent").Select(Load).ToArray();
        internal bool Put(Intent item)
        {
            string file = PathFor(item.Run);
            try
            {
                using var gate = Lock(file);
                string data = Encode(item);
                if (!File.Exists(file))
                {
                    ProfileStorage.WriteComplete(file + ".tmp", StoneCodec.Utf8.GetBytes(data));
                    if (File.ReadAllText(file + ".tmp") != data) return false;
                    File.Move(file + ".tmp", file);
                }
                return Encode(Load(file)) == data;
            }
            catch (Exception ex) when (Failure(ex)) { return false; }
        }
    }
}

namespace DnfPixel.Expedition
{
    public sealed partial class ExpeditionSession
    {
        internal DnfPixel.V20Recover.SampleJournal Samples;
        // Private hook at the start of RecordBoth. V15 publishes the original ticket pair
        // only after the host seed and fixed seats have survived a verified rename.
        bool StageSamplePair() => Samples == null || (!ledger.IsMirror && host.RunId == Party.RunId &&
            Party.Phase == QuayPhase.Battle && Frame.State == TrialState.Cleared && Frame.Step == 5 &&
            Frame.BossHp == 0 && Samples.Put(new DnfPixel.V20Recover.Intent(host.RunId, unchecked((long)seed),
                owners.Select(o => o.Key).ToArray())));
    }
}
#endif
