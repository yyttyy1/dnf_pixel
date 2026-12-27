using System;
using System.IO;
using System.Linq;
using DnfPixel.P54;
using DnfPixel.Progression;

namespace DnfPixel.P102
{
    // One handle per owner. No implicit data directory and no access to a production save.
    public sealed class StoneStore : IDisposable
    {
        readonly object gate = new object();
        readonly bool samples;
        StoneState state;
        FileStream room;
        bool entered, changing, disposed;
        public string SavePath { get; }
        public string LockPath => SavePath == null ? null : SavePath + ".lock";
        public string Status { get; private set; }

        public StoneStore(string player, string character, string job, bool samples = false, string directory = null)
        {
            if (!StoneState.ValidId(player) || !StoneState.ValidId(character) || StoneState.Samples(job).Length == 0)
                throw new ArgumentException("owner");
            this.samples = samples;
            state = new StoneState {Player = player, Character = character, Job = job};
            Status = samples ? "new" : "pool_closed";
            if (!samples) return;
            state.Pool = StoneState.Samples(job);
            if (directory == null) return;
            if (string.IsNullOrWhiteSpace(directory)) throw new ArgumentException(nameof(directory));
            string key = StoneCodec.Hash(SaveJson.Quote(player) + ":" + SaveJson.Quote(character));
            string folder = Path.GetFullPath(directory);
            Directory.CreateDirectory(folder);
            SavePath = Path.Combine(folder, "p102-" + key + ".samples.json");
            Read();
        }

        static FileStream Lease(string path) => new FileStream(path, FileMode.OpenOrCreate,
            FileAccess.ReadWrite, FileShare.None);

        bool RoomLocked()
        {
            if (entered || SavePath == null) return entered;
            try { using var probe = Lease(SavePath + ".room"); return false; }
            catch (IOException) { return true; }
        }

        public StoneState Read()
        {
            lock (gate)
            {
                if (disposed) throw new ObjectDisposedException(nameof(StoneStore));
                bool blocked = entered;
                if (SavePath != null && !changing)
                {
                    try
                    {
                        using var writer = Lease(LockPath);
                        blocked = !Load() || RoomLocked();
                    }
                    catch (Exception ex) when (Io(ex)) { Status = "write_failed"; }
                }
                var copy = state.Copy();
                copy.Locked = blocked;
                return copy;
            }
        }

        public string SeedSamples(int sand = 1) => Transact(0, s => {
            if (sand < 0) return "invalid";
            s.Sand = sand;
            s.Inventory = s.Pool.Append(s.Pool[0]).Select((kind, i) =>
                new Stone(s.Job + ":sample:" + SaveJson.Number(i), kind)).ToArray();
            return "ok";
        });

        public string TrySet(int preset, int slot, string expected, string next) => Transact(Read().Revision, s => {
            if ((uint)preset >= StoneState.PresetCount || (uint)slot >= StoneState.Width) return "invalid";
            if (s.Presets[preset][slot] != expected) return "stale";
            if (next == expected) return "unchanged";
            s.Presets[preset][slot] = next;
            return "ok";
        });

        public string TrySwitch(int preset) => Transact(Read().Revision, s => {
            if ((uint)preset >= StoneState.PresetCount) return "invalid";
            if (preset == s.Active) return "unchanged";
            s.Active = preset;
            return "ok";
        });

        // Enter invalidates outstanding quotes. The OS lease dies with the room owner;
        // neither the transient combat preset nor a stale lock flag is persisted.
        public string SetRoom(bool enter)
        {
            lock (gate)
            {
                if (disposed) throw new ObjectDisposedException(nameof(StoneStore));
                if (!samples) return "pool_closed";
                if (changing) return "locked";
                if (!enter)
                {
                    if (!entered) return Read().Locked ? "locked" : "unchanged";
                    room?.Dispose(); room = null; entered = false;
                    return "ok";
                }
                if (entered) return "unchanged";
                return Commit(Read().Revision, s => "ok", true);
            }
        }

        public string Transact(long expectedRevision, Func<StoneState, string> change) =>
            Commit(expectedRevision, change, false);

        string Commit(long expected, Func<StoneState, string> change, bool entering)
        {
            lock (gate)
            {
                if (disposed) throw new ObjectDisposedException(nameof(StoneStore));
                if (!samples) return "pool_closed";
                if (entered || changing) return "locked";
                if (change == null) return "invalid";
                changing = true;
                try
                {
                    using var writer = SavePath == null ? null : Lease(LockPath);
                    if (SavePath != null && !Load()) return Status;
                    if (RoomLocked()) return "locked";
                    if (state.Revision != expected) return "stale";
                    if (expected == long.MaxValue) return "invalid";
                    StoneState next = state.Copy();
                    string code = change(next);
                    if (code != "ok") return code ?? "invalid";
                    if (next.Player != state.Player || next.Character != state.Character || next.Job != state.Job)
                        return "wrong_owner";
                    if (next.Revision != expected) return "invalid";
                    code = next.Validate();
                    if (code != "ok") return code;
                    next = next.Copy(); // caller may retain or replace any mutable collection
                    if (state.Receipts.Any(pair => !next.Receipts.TryGetValue(pair.Key, out var v) || v != pair.Value))
                        return "mismatch";
                    next.Revision++;
                    if (entering && SavePath != null) room = Lease(SavePath + ".room");
                    if (SavePath != null) Save(next);
                    else Status = "current";
                    state = next;
                    entered = entering;
                    return "ok";
                }
                catch (Exception ex) when (Io(ex)) { return Status = "write_failed"; }
                finally
                {
                    if (!entered) { room?.Dispose(); room = null; }
                    changing = false;
                }
            }
        }

        static bool Io(Exception ex) => ex is IOException || ex is UnauthorizedAccessException;

        StoneState LoadCopy(string path, out bool exists)
        {
            exists = true;
            try { return StoneCodec.Decode(StoneCodec.Utf8.GetString(File.ReadAllBytes(path)), state); }
            catch (FileNotFoundException) { exists = false; return null; }
            catch (Exception ex) when (ex is InvalidDataException || ex is ArgumentException || ex is OverflowException)
            { return null; }
        }

        bool Load()
        {
            try
            {
                var primary = LoadCopy(SavePath, out bool hasPrimary);
                var backup = LoadCopy(SavePath + ".bak", out bool hasBackup);
                if (!hasPrimary && !hasBackup && state.Revision == 0) { Status = "new"; return true; }
                StoneState latest = primary ?? backup;
                if (latest == null || latest.Revision < state.Revision ||
                    (primary != null && backup != null && (backup.Revision > primary.Revision ||
                     backup.Revision == primary.Revision && StoneCodec.Encode(primary) != StoneCodec.Encode(backup))))
                { Status = "corrupt"; return false; }
                state = latest;
                Status = primary == null ? "recovered" : backup?.Revision == primary.Revision ? "current" : "single_copy";
                return true;
            }
            catch (NotSupportedException ex) { Status = ex.Message; return false; }
        }

        void Stage(string path, string text)
        {
            using (var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                byte[] bytes = StoneCodec.Utf8.GetBytes(text);
                stream.Write(bytes, 0, bytes.Length);
                stream.Flush(true);
            }
            StoneState check = LoadCopy(path, out _);
            if (check == null || StoneCodec.Encode(check) != text) throw new IOException("verify");
        }

        void Save(StoneState next)
        {
            string text = StoneCodec.Encode(next);
            string stage = SavePath + "." + Guid.NewGuid().ToString("N") + ".tmp";
            string mirror = stage + ".bak";
            try
            {
                Stage(stage, text);
                Stage(mirror, text);
                if (!File.Exists(SavePath)) File.Move(stage, SavePath);
                else File.Replace(stage, SavePath, Status == "recovered" ? stage + ".rejected" : null);
                // Primary rename is the commit point. If the mirror cannot refresh, never
                // report a failed transaction after the primary has already committed.
                Status = "single_copy";
                try
                {
                    if (File.Exists(SavePath + ".bak")) File.Replace(mirror, SavePath + ".bak", null);
                    else File.Move(mirror, SavePath + ".bak");
                    Status = "current";
                }
                catch (Exception ex) when (Io(ex)) { }
            }
            finally
            {
                foreach (string path in new[] {stage, mirror})
                    try { File.Delete(path); } catch (Exception ex) when (Io(ex)) { }
            }
        }

        public void Dispose()
        {
            lock (gate)
            {
                if (changing) throw new InvalidOperationException("transaction in progress");
                room?.Dispose(); room = null; entered = false; disposed = true;
            }
        }
    }
}
