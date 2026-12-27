using System;
using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.P54
{
    // A value copy of an upstream settlement, never taken from a UI or peer command.
    // For conversion Id is a request id, Target is an instance (grind) or a kind (select).
    public struct Request
    {
        public string Id, Player, Character, EventId, Kind, Source, Target;
        public long? Seed;
        public bool Cleared, Manual, Formal, Confirmed, AfterCutover;
    }

    public sealed class Bindings
    {
        public string[] Equipped = new string[3], References = Array.Empty<string>();
        public bool Locked;
    }

    // Offline projection of one character. Rebuild from committed requests after a
    // restart. There are deliberately no real stone ids, combat hooks or profile writes.
    public sealed class Budget
    {
        public const string Share = "stone:share", Convert = "stone:convert";
        readonly string player, character;
        readonly bool early;
        readonly string[] pool;
        readonly Dictionary<(string, string, string), Request> paid = new Dictionary<(string, string, string), Request>();
        readonly List<Stone> items = new List<Stone>();
        public int Progress { get; private set; }
        public int Sand { get; private set; }
        public int Receipts => paid.Count;
        public Stone[] Inventory => items.ToArray();

        public Budget(string playerId, string characterId, string job, bool early = true, bool mockPool = false)
        {
            if (string.IsNullOrWhiteSpace(playerId) || string.IsNullOrWhiteSpace(characterId))
                throw new ArgumentException("owner");
            player = playerId;
            character = characterId;
            this.early = early;
            pool = !mockPool ? Array.Empty<string>() : job switch
            {
                "swordsman" => new[] { "mock_A", "mock_B", "mock_A2" },
                "summoner" => new[] { "mock_C", "mock_D", "mock_C2" },
                _ => Array.Empty<string>()
            };
        }

        public ConversionView View(Bindings b) => new ConversionView(pool, Inventory, Sand,
            b?.Equipped, b?.References, b == null || b.Locked);

        public static int Step(int progress, int? percentile)
        {
            if (progress < 0 || progress > 5 || percentile < 0 || percentile >= 100)
                throw new ArgumentOutOfRangeException();
            int next = progress + 1;
            return next == 6 || (next >= 4 && percentile < 25) ? 0 : next;
        }

        // Only the storage owner may supply persist. Recheck references under its
        // write lock. A failure leaves both the receipt and the projection untouched.
        public string Apply(Request r, Bindings current, Func<Request, bool> persist)
        {
            if (r.Player != player || r.Character != character) return "wrong_owner";
            if (string.IsNullOrWhiteSpace(r.Id)) return "invalid";
            bool win = r.Kind == "win";
            if (win)
            {
                if (r.EventId != Share || (r.Source != "echo" && r.Source != "raid") || !r.Cleared ||
                    !r.Manual || !r.Formal || !r.Confirmed || !r.AfterCutover || !r.Seed.HasValue || r.Target != null)
                    return "ineligible";
            }
            else if (r.EventId != Convert || (r.Kind != "grind" && r.Kind != "select") || r.Source != null ||
                r.Seed.HasValue || r.Cleared || r.Manual || r.Formal || r.Confirmed || r.AfterCutover)
                return "invalid";

            var key = (r.Id, r.Player, r.EventId);
            if (paid.TryGetValue(key, out var original)) return r.Equals(original) ? "replay" : "mismatch";
            if (pool.Length == 0) return "pool_closed";
            int next = Progress;
            string target = null;
            if (win)
            {
                // Domain separate from EchoReceipt.Direct. No shared RNG stream across
                // wins. Use a separate draw for the kind; never seed from date or host.
                ulong state = unchecked((ulong)r.Seed.Value) ^ 0x53544F4E45000000UL;
                state = DeterministicRng.Next(ref state) ^ (uint)Progress;
                next = Step(Progress, early ? 25 * DeterministicRng.Range(ref state, 4) : (int?)null);
                if (next == 0) target = pool[DeterministicRng.Range(ref state, pool.Length)];
            }
            else
            {
                var view = View(current);
                var reason = r.Kind == "grind" ? view.PreviewSalvage(r.Target) : view.PreviewRedeem(r.Target);
                if (reason != "ok") return reason;
                if (r.Kind == "select") target = r.Target;
            }
            if (persist == null) return "preview";
            if (!persist(r)) return "write_locked";
            paid.Add(key, r);
            Progress = next;
            if (r.Kind == "grind") { items.RemoveAll(x => x.InstanceId == r.Target); Sand++; }
            if (r.Kind == "select") Sand--;
            if (target != null) items.Add(new Stone((win ? "drop:" : "select:") + r.Id, target));
            return "ok";
        }
    }
}
