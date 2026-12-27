using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using DnfPixel.Progression;
using Map = System.Collections.Generic.Dictionary<string, object>;
using Row = System.Collections.Generic.List<object>;

namespace DnfPixel.P102
{
    // Read-only projection of P89's synthetic v6 saves after the regular archive and roster gates.
    // The source is immutable text. No roster, inventory, reward or sidecar is reserialized here.
    public static class StoneMigration
    {
        static bool Stable(string id) => Guid.TryParseExact(id, "N", out var guid) && guid != Guid.Empty &&
            guid.ToString("N") == id;

        static Map Envelope(string text, bool roster)
        {
            if (!(SaveJson.Parse(text) is Map obj) || !obj.TryGetValue("version", out var version) ||
                !Equals(version, roster ? 2L : 6L) || !obj.TryGetValue("payload", out var data) || !(data is string body) ||
                !obj.TryGetValue("checksum", out var checksum) || !roster &&
                (!obj.TryGetValue("format", out var format) || !Equals(format, "dnf_pixel_save")))
                throw new InvalidDataException("version_or_format");
            using var sha = SHA256.Create();
            string hash = roster ? Convert.ToBase64String(sha.ComputeHash(StoneCodec.Utf8.GetBytes(body))) : StoneCodec.Hash(body);
            if (!Equals(checksum, hash) || !(SaveJson.Parse(body) is Map fields)) throw new InvalidDataException("checksum");
            return fields;
        }

        public static StoneStore FromLegacy(string rosterText, string character, string player, string profileText,
            bool samples = false, string directory = null)
        {
            if (!Stable(player) || (character != "default" && !Stable(character))) throw new InvalidDataException("owner");
            var roster = Envelope(rosterText, true);
            if (!roster.TryGetValue("slots", out var slots) || !(slots is Row rows) ||
                !roster.TryGetValue("selected", out var active) || !(active is string selected))
                throw new InvalidDataException("roster");
            var seen = new HashSet<string>(StringComparer.Ordinal);
            var jobs = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (object item in rows)
            {
                if (!(item is Row row) || row.Count != 4 || !(row[0] is string id) || !seen.Add(id) ||
                    (id != "default" && !Stable(id)) || !(row[2] is bool archived) || !(row[3] is string job) ||
                    (job != "swordsman" && job != "summoner")) throw new InvalidDataException("slot");
                if (!archived) jobs.Add(id, job);
            }
            if (!jobs.TryGetValue("default", out var original) || original != "swordsman" || jobs.Count > 6 ||
                !jobs.ContainsKey(selected) || !jobs.TryGetValue(character, out var expected))
                throw new InvalidDataException("inactive");
            var profile = Envelope(profileText, false);
            if (!profile.TryGetValue("classId", out var actual) || !Equals(actual, expected) ||
                !profile.TryGetValue("world", out var value) || !(value is Map world) ||
                !world.TryGetValue("claimedWorldRewards", out var entries) || !(entries is Row claims))
                throw new InvalidDataException("profile");
            string encoded = Convert.ToBase64String(StoneCodec.Utf8.GetBytes(player));
            foreach (object entry in claims)
            {
                if (!(entry is string claim)) throw new InvalidDataException("claim");
                if (!claim.StartsWith("expedition.v1.", StringComparison.Ordinal)) continue;
                string[] parts = claim.Split('.');
                if (parts.Length != 5 || parts[3] != encoded) throw new InvalidDataException("wrong_owner");
            }
            return new StoneStore(player, character, expected, samples, directory);
        }
    }
}
