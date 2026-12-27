using System;
using System.Collections.Generic;
using System.Linq;

namespace DnfPixel.Progression
{
    public static partial class ProfileCodec
    {
        private static string EncodeEcho(EchoLedger e)
        {
            var rows = e.Faces.OrderBy(row => row.Key, StringComparer.Ordinal)
                .Select(row => "{\"preset\":" + SaveJson.Quote(row.Key) + ",\"items\":" + Strings(row.Value) + "}");
            var r = e.Pending;
            var pending = r == null ? "[]" : "[{\"number\":" + SaveJson.Number(r.Number)
                + ",\"seed\":" + SaveJson.Number(r.Seed) + ",\"node\":" + SaveJson.Quote(r.Node)
                + ",\"target\":" + SaveJson.Quote(r.Target) + ",\"counter\":" + (r.Counter ? "true" : "false") + "}]";
            return "{\"wins\":" + SaveJson.Number(e.Wins) + ",\"rewarded\":" + SaveJson.Number(e.Rewarded)
                + ",\"target\":" + SaveJson.Quote(e.Target) + ",\"found\":" + Strings(e.Found)
                + ",\"bought\":" + Strings(e.Bought) + ",\"counters\":" + Strings(e.Counters)
                + ",\"faces\":[" + string.Join(",", rows) + "],\"pending\":" + pending + "}";
        }

        private static EchoLedger RequiredEcho(Dictionary<string, object> root)
        {
            var row = Object(Required(root, "echo"), "echo");
            var e = new EchoLedger {
                Wins = RequiredLong(row, "wins"), Rewarded = RequiredLong(row, "rewarded"),
                Target = RequiredString(row, "target"), Found = RequiredStrings(row, "found"),
                Bought = RequiredStrings(row, "bought"), Counters = RequiredStrings(row, "counters")
            };
            foreach (var raw in Array(row, "faces"))
            {
                var face = Object(raw, "faces");
                e.Faces.Add(RequiredString(face, "preset"), RequiredStrings(face, "items"));
            }
            foreach (var raw in Array(row, "pending"))
            {
                var r = Object(raw, "pending");
                if (e.Pending != null || !(Required(r, "counter") is bool counter)) throw new ArgumentException("回响凭据异常");
                e.Pending = new EchoReceipt(RequiredLong(r, "number"), RequiredLong(r, "seed"),
                    RequiredString(r, "node"), RequiredString(r, "target"), counter);
            }
            return e;
        }
    }
}
