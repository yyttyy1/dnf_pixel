using System;
using System.IO;
using System.Text;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    // Player ids come from the locked roster, never from names or an input packet's body.
    public sealed class ExpeditionOwner
    {
        internal static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        public readonly string PlayerId, CharacterId;
        internal string Key => Encode(PlayerId) + "." + CharacterId;

        public ExpeditionOwner(string playerId, string characterId)
        {
            if (!Valid(playerId)) throw new ArgumentException(nameof(playerId));
            if (characterId != "default" && (!Guid.TryParseExact(characterId, "N", out Guid id) ||
                id.ToString("N") != characterId)) throw new ArgumentException(nameof(characterId));
            PlayerId = playerId;
            CharacterId = characterId;
        }

        internal static bool Valid(string value)
        {
            try { return !string.IsNullOrEmpty(value) && Utf8.GetByteCount(value) <= 128; }
            catch (EncoderFallbackException) { return false; }
        }

        internal static string Encode(string id) => Convert.ToBase64String(Utf8.GetBytes(id));

        internal bool Matches(ProgressionService service)
        {
            string path = service?.StorageDescription;
            if (string.IsNullOrEmpty(path) || !Path.IsPathRooted(path) || Path.GetFileName(path) != "save.json")
                return false;
            var dir = Directory.GetParent(path);
            return dir?.Parent?.Name == "Characters" ? dir.Name == CharacterId : CharacterId == "default";
        }

        internal static bool ValidParty(ExpeditionOwner[] seats) => seats != null &&
            (seats.Length == 1 || seats.Length == 2) && seats[0] != null &&
            (seats.Length == 1 || (seats[1] != null && seats[0].PlayerId != seats[1].PlayerId));
    }

    // The random handle is allocated once for the committed match. It is not part of the idempotency key.
    internal sealed class ExpeditionReceipt
    {
        internal readonly string RunId, Ticket;
        internal readonly ExpeditionOwner Owner;
        internal string ClaimKey => "expedition.v1." + ExpeditionOwner.Encode(RunId) + "." +
            ExpeditionOwner.Encode(Owner.PlayerId) + "." + TrialGate.CompletionFlag;

        internal ExpeditionReceipt(string run, ExpeditionOwner owner, Guid handle)
        {
            RunId = run;
            Owner = owner;
            Ticket = ClaimKey + "." + owner.CharacterId + "." + handle.ToString("N");
        }

        internal static ExpeditionReceipt Read(string ticket)
        {
            if (string.IsNullOrEmpty(ticket) || ticket.Length > 460) return null;
            var f = ticket.Split('.');
            if (f.Length != 7 || !Guid.TryParseExact(f[6], "N", out var handle)) return null;
            try
            {
                string Decode(string field) => ExpeditionOwner.Utf8.GetString(Convert.FromBase64String(field));
                string run = Decode(f[2]);
                if (!ExpeditionOwner.Valid(run)) return null;
                var row = new ExpeditionReceipt(run, new ExpeditionOwner(Decode(f[3]), f[5]), handle);
                return row.Ticket == ticket ? row : null;
            }
            catch (FormatException) { return null; }
            catch (ArgumentException) { return null; }
        }
    }
}
