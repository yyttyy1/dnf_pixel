#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P102;
using DnfPixel.P54;

namespace DnfPixel.V20Recover
{
    // Keep the exact P54 draw history, independently of workshop edits to items, sand or presets.
    // Reconstruct only the draw cursor: replaying an old win must never recreate a salvaged item.
    internal static class SampleBudget
    {
        const string Prefix = "v20.share.";
        internal static string Key(string run) => Prefix + StoneCodec.Hash(run);
        static string Code(int index, WinStamp w) => FormattableString.Invariant(
            $"{index:D10}|{w.Share.Id}|{w.BattleSeed}|{w.Share.Seed}|{StoneCodec.Hash(w.Ticket ?? "")}");

        internal static Budget Read(StoneState s)
        {
            var owner = new ExpeditionOwner(s.Player, s.Character);
            var budget = new Budget(s.Player, s.Character, s.Job, early:true, mockPool:true);
            foreach (var row in s.Receipts.Where(p => p.Key.StartsWith(Prefix, StringComparison.Ordinal))
                .OrderBy(p => p.Value, StringComparer.Ordinal))
            {
                string[] split = row.Value.Split('|');
                if (split.Length != 5 || !long.TryParse(split[2], NumberStyles.Integer, CultureInfo.InvariantCulture,
                    out long seed) || row.Key != Key(split[1]) || split[4].Length != 64)
                    throw new InvalidDataException("sample receipt");
                var w = new WinStamp(owner, split[1], seed);
                if (!Code(budget.Receipts, w).Split('|').Take(4).SequenceEqual(split.Take(4)) ||
                    budget.Apply(w.Share, null, _ => true) != "ok") throw new InvalidDataException("sample order/seed");
            }
            if (budget.Progress != s.Progress) throw new InvalidDataException("sample progress");
            return budget;
        }

        internal static string Apply(StoneStore store, WinStamp win)
        {
            string key = Key(win.Share.Id);
            string result = store.Transact(store.Read().Revision, s => {
                var b = Read(s);
                if (s.Receipts.TryGetValue(key, out string prior))
                {
                    int index = int.Parse(prior.Split('|')[0], CultureInfo.InvariantCulture);
                    if (prior != Code(index, win)) return "mismatch";
                    // A committed primary with a missing mirror needs repair before host retirement.
                    return store.Status == "current" ? "replay" : "ok";
                }
                string status = b.Apply(win.Share, null, _ => true);
                if (status != "ok") return status;
                s.Receipts.Add(key, Code(b.Receipts - 1, win));
                s.Progress = b.Progress;
                if (b.Progress == 0) s.Inventory = s.Inventory.Append(b.Inventory.Last()).ToArray();
                return "ok";
            });
            if (result != "ok" && result != "replay") return result;
            var disk = store.Read();
            return !disk.Locked && store.Status == "current" && disk.Receipts.ContainsKey(key) ? result : "retry";
        }
    }
}
#endif
