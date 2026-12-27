using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // Host outbox: a single immutable commit contains the whole roster. ACKs are immutable
    // companion records. An interruption before rename leaves only a non-publishable .tmp.
    public sealed class ExpeditionLedger
    {
        readonly string folder;

        public ExpeditionLedger(string journalDirectory)
        {
            if (string.IsNullOrWhiteSpace(journalDirectory)) throw new ArgumentException(nameof(journalDirectory));
            folder = Path.GetFullPath(journalDirectory);
        }

        static string Hash(string value)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(ExpeditionOwner.Utf8.GetBytes(value))).Replace("-", "");
        }
        string FileFor(string run) => Path.Combine(folder, Hash(run) + ".win");
        string AckFor(string ticket) => Path.Combine(folder, Hash(ticket) + ".ack");

        static void Publish(string file, string value)
        {
            byte[] bytes = ExpeditionOwner.Utf8.GetBytes(value + "\n" + Hash(value));
            string temp = file + ".tmp";
            ProfileStorage.WriteComplete(temp, bytes);
            if (!bytes.SequenceEqual(File.ReadAllBytes(temp))) throw new IOException("结算凭据写入不完整");
            File.Move(temp, file);
        }

        static string Read(string file)
        {
            byte[] bytes;
            try
            {
                using (var stream = File.OpenRead(file))
                {
                    if (stream.Length > 1024) throw new InvalidDataException("结算凭据过长");
                    using (var reader = new BinaryReader(stream)) bytes = reader.ReadBytes((int)stream.Length);
                }
            }
            catch (FileNotFoundException) { return null; }
            catch (DirectoryNotFoundException) { return null; }
            if (bytes.Any(b => b > 127)) throw new InvalidDataException("结算凭据格式不符");
            string content = ExpeditionOwner.Utf8.GetString(bytes);
            int split = content.LastIndexOf('\n');
            if (split <= 0 || Hash(content.Substring(0, split)) != content.Substring(split + 1))
                throw new InvalidDataException("结算凭据损坏，已保留原件");
            return content.Substring(0, split);
        }

        ExpeditionReceipt[] Load(string file)
        {
            string data = Read(file);
            if (data == null) return Array.Empty<ExpeditionReceipt>();
            var rows = data.Split('\n').Select(ExpeditionReceipt.Read).ToArray();
            if (rows.Any(r => r == null || FileFor(r.RunId) != file) ||
                !ExpeditionOwner.ValidParty(rows.Select(r => r.Owner).ToArray()))
                throw new InvalidDataException("胜利记录与局号或席位不符");
            return rows;
        }

        // Validate only published outbox records. No ACK, identity allocation or claim on import.
        internal void ValidateMigration()
        {
            if (!Directory.Exists(folder)) return;
            var confirmed = new HashSet<string>(StringComparer.Ordinal);
            foreach (string file in Directory.GetFiles(folder, "*.win"))
                foreach (var row in Load(file))
                    if (Unconfirmed(row) == null) confirmed.Add(AckFor(row.Ticket));
            foreach (string file in Directory.GetFiles(folder, "*.ack"))
                if (!confirmed.Contains(file))
                    throw new InvalidDataException("远征回执缺少对应的胜利记录，请恢复完整旧档。");
        }

        bool Write(string file, Func<bool> action)
        {
            try
            {
                Directory.CreateDirectory(folder);
                using (new FileStream(file + ".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite,
                    FileShare.None, 1, FileOptions.DeleteOnClose)) return action();
            }
            catch (InvalidDataException) { return false; }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
        }

        // Only the authoritative terminal state calls this, never an input or client victory request.
        public bool RecordVictory(string runId, bool practice, bool cleared, params ExpeditionOwner[] seats)
        {
            if (practice || !cleared || !ExpeditionOwner.Valid(runId) || seats == null) return false;
            var party = (ExpeditionOwner[])seats.Clone();
            if (!ExpeditionOwner.ValidParty(party)) return false;
            string file = FileFor(runId);
            return Write(file, () => {
                var existing = Load(file);
                if (existing.Length != 0) return existing.Length == party.Length &&
                    existing.All(r => r.RunId == runId && party.Any(p => p.Key == r.Owner.Key));
                Publish(file, string.Join("\n", party.Select(p => new ExpeditionReceipt(runId, p, Guid.NewGuid()).Ticket)));
                return true;
            });
        }

        string Unconfirmed(ExpeditionReceipt row)
        {
            if (row == null) return null;
            string ack = Read(AckFor(row.Ticket));
            if (ack != null && ack != row.Ticket) throw new InvalidDataException("回执与凭据不符");
            return ack == null ? row.Ticket : null;
        }

        public string Pending(string runId, ExpeditionOwner owner) => !ExpeditionOwner.Valid(runId) || owner == null
            ? null : Unconfirmed(Load(FileFor(runId)).SingleOrDefault(r => r.RunId == runId && r.Owner.Key == owner.Key));

        // Recovery after the room has gone away. A failed read is a retryable error, not an ACK.
        public IEnumerable<string> Undelivered(ExpeditionOwner owner)
        {
            if (owner == null) yield break;
            string[] records;
            try { records = Directory.GetFiles(folder, "*.win"); }
            catch (DirectoryNotFoundException) { yield break; }
            foreach (string file in records)
                foreach (var row in Load(file))
                    if (row.Owner.Key == owner.Key && Unconfirmed(row) != null) yield return row.Ticket;
        }

        public bool Confirms(ExpeditionOwner owner, string committedTicket)
        {
            var row = ExpeditionReceipt.Read(committedTicket);
            return row != null && row.Owner.Key == owner?.Key &&
                Load(FileFor(row.RunId)).Any(r => r.Ticket == committedTicket);
        }

        public bool Acknowledge(ExpeditionOwner owner, string committedTicket)
        {
            if (owner == null || ExpeditionReceipt.Read(committedTicket) == null) return false;
            string file = AckFor(committedTicket);
            return Write(file, () => {
                if (!Confirms(owner, committedTicket)) return false;
                string ack = Read(file);
                if (ack != null) return ack == committedTicket;
                Publish(file, committedTicket);
                return true;
            });
        }
    }
}
