using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.P54;
using DnfPixel.Progression;
using Map = System.Collections.Generic.Dictionary<string, object>;
using Row = System.Collections.Generic.List<object>;

namespace DnfPixel.P102
{
    // Closed schema. Unknown fields on EITHER copy fence the writer, even with a valid older backup.
    internal static class StoneCodec
    {
        internal static readonly Encoding Utf8 = new UTF8Encoding(false, true);
        internal static string Hash(string text)
        {
            using var sha = SHA256.Create();
            return BitConverter.ToString(sha.ComputeHash(Utf8.GetBytes(text))).Replace("-", "").ToLowerInvariant();
        }

        static string Q(string s) => s == null ? "null" : SaveJson.Quote(s);
        static string ArrayText(IEnumerable<string> values) => "[" + string.Join(",", values) + "]";
        internal static string Wrap(string payload) => "{\"format\":\"p102.samples\",\"version\":1,\"checksum\":" +
            Q(Hash(payload)) + ",\"payload\":" + Q(payload) + "}";

        internal static string Encode(StoneState s)
        {
            string inventory = ArrayText(s.Inventory.Select(x => ArrayText(new[] {Q(x.InstanceId), Q(x.StoneId)})));
            string receipts = ArrayText(s.Receipts.OrderBy(x => x.Key, StringComparer.Ordinal)
                .Select(x => ArrayText(new[] {Q(x.Key), Q(x.Value)})));
            string rows = ArrayText(s.Presets.Select(row => ArrayText(row.Select(Q))));
            return Wrap("{\"player\":" + Q(s.Player) + ",\"character\":" + Q(s.Character) + ",\"job\":" + Q(s.Job) +
                ",\"revision\":" + SaveJson.Number(s.Revision) + ",\"active\":" + SaveJson.Number(s.Active) +
                ",\"progress\":" + SaveJson.Number(s.Progress) + ",\"sand\":" + SaveJson.Number(s.Sand) +
                ",\"inventory\":" + inventory + ",\"presets\":" + rows + ",\"receipts\":" + receipts + "}");
        }

        static Map Fields(string text, params string[] names)
        {
            if (!(SaveJson.Parse(text) is Map map)) throw new InvalidDataException();
            if (map.Keys.Except(names).Any()) throw new NotSupportedException("unknown_field");
            if (map.Count != names.Length) throw new InvalidDataException();
            return map;
        }

        static Row List(object item, int? size = null)
        {
            if (!(item is Row row)) throw new InvalidDataException();
            if (size.HasValue && row.Count != size) throw new NotSupportedException("unknown_row");
            return row;
        }

        static long Number(object item) => item is long n ? n : throw new InvalidDataException();
        static string Text(object item) => item as string ?? throw new InvalidDataException();

        internal static StoneState Decode(string text, StoneState owner)
        {
            var root = Fields(text, "format", "version", "checksum", "payload");
            if (Text(root["format"]) != "p102.samples" || Number(root["version"]) != 1)
                throw new NotSupportedException("unsupported_version");
            string body = Text(root["payload"]);
            var fields = Fields(body, "player", "character", "job", "revision", "active", "progress", "sand",
                "inventory", "presets", "receipts");
            if (Text(fields["player"]) != owner.Player || Text(fields["character"]) != owner.Character ||
                Text(fields["job"]) != owner.Job) throw new NotSupportedException("wrong_owner");
            if (Hash(body) != Text(root["checksum"])) throw new InvalidDataException();
            var data = new StoneState {
                Player = owner.Player, Character = owner.Character, Job = owner.Job, Pool = StoneState.Samples(owner.Job),
                Revision = Number(fields["revision"]), Active = checked((int)Number(fields["active"])),
                Sand = checked((int)Number(fields["sand"])), Progress = checked((int)Number(fields["progress"])),
                Inventory = List(fields["inventory"]).Select(x => List(x, 2))
                    .Select(x => new Stone(Text(x[0]), Text(x[1]))).ToArray(),
                Presets = List(fields["presets"], StoneState.PresetCount).Select(x => List(x, StoneState.Width)
                    .Select(v => v == null ? null : Text(v)).ToArray()).ToArray()
            };
            foreach (object pair in List(fields["receipts"]))
            {
                Row row = List(pair, 2);
                data.Receipts.Add(Text(row[0]), Text(row[1]));
            }
            if (data.Validate() != "ok" || Encode(data) != text) throw new InvalidDataException();
            return data;
        }
    }
}
