using System;
using System.Linq;
using DnfPixel.P102;
using DnfPixel.P54;

namespace DnfPixel.P103
{
    // A read-only offer, never the source of a new balance or an inventory item.
    public sealed class ExchangeQuote
    {
        public string Code { get; }
        public bool Ready => Code == "ok";
        public string Action { get; }
        public string RequestId { get; }
        public string InstanceId { get; }
        public string StoneId { get; }
        public long Revision { get; }
        public int SandBefore { get; }
        public int SandAfter { get; }
        internal readonly string Player, Character, Job;
        internal string Target => Action == "grind" ? InstanceId : StoneId;

        internal ExchangeQuote(StoneState state, string action, string requestId,
            string instanceId, string stoneId, string code)
        {
            Player = state.Player;
            Character = state.Character;
            Job = state.Job;
            Revision = state.Revision;
            Action = action;
            RequestId = requestId;
            InstanceId = instanceId;
            StoneId = stoneId;
            Code = code;
            SandBefore = state.Sand;
            SandAfter = !Ready ? SandBefore : checked(SandBefore + (action == "grind" ? 1 : -1));
        }
    }

    public sealed class StoneExchange
    {
        readonly StoneStore store;
        readonly bool samples;

        public StoneExchange(StoneStore store, bool samples = false)
        {
            this.store = store ?? throw new ArgumentNullException(nameof(store));
            this.samples = samples;
        }

        public bool IsFor(StoneStore store) => ReferenceEquals(this.store, store);

        public ExchangeQuote PreviewSalvage(string instanceId, string requestId = null) =>
            Quote(store.Read(), "grind", instanceId, requestId ?? Guid.NewGuid().ToString("N"));

        public ExchangeQuote PreviewRedeem(string stoneId, string requestId = null) =>
            Quote(store.Read(), "select", stoneId, requestId ?? Guid.NewGuid().ToString("N"));

        // P71's fourth kind is for the loadout desk only. Intersect with the
        // character's P102 pool, never with a list provided by the caller.
        static string[] Allowed(StoneState s)
        {
            string[] model = s.Job switch
            {
                "swordsman" => new[] { "mock_A", "mock_B", "mock_A2" },
                "summoner" => new[] { "mock_C", "mock_D", "mock_C2" },
                _ => Array.Empty<string>()
            };
            return model.Intersect(s.Pool, StringComparer.Ordinal).ToArray();
        }

        // Scoped to one character by StoneStore. The fixed action prefix and the
        // entire target (instance or kind) bind an id even after the item is gone.
        static string Key(string id) => "stone:convert:" + id;
        static string Receipt(string action, string target) => action + ":" + target;

        ExchangeQuote Quote(StoneState s, string action, string target, string id)
        {
            bool grind = action == "grind";
            string instance = grind ? target : "select:" + id;
            string kind = grind ? s.Inventory.FirstOrDefault(x => x.InstanceId == target).StoneId : target;
            ExchangeQuote Result(string code) => new ExchangeQuote(s, action, id, instance, kind, code);
            if (!samples) return Result("pool_closed");
            string[] pool = Allowed(s);
            if (pool.Length == 0) return Result("pool_closed");
            if ((!grind && action != "select") || string.IsNullOrWhiteSpace(id) || id.Length > 128 ||
                id.Any(c => char.IsControl(c) || char.IsSurrogate(c))) return Result("invalid");
            if (s.Receipts.TryGetValue(Key(id), out var paid))
                return Result(paid == Receipt(action, target) ? "replay" : "mismatch");

            var view = new ConversionView(pool, s.Inventory, s.Sand, s.Equipped, s.Referenced, s.Locked);
            string code = grind ? view.PreviewSalvage(target) : view.PreviewRedeem(target);
            if (!grind && code == "ok" && (s.Inventory.Length >= 4096 ||
                s.Inventory.Any(x => x.InstanceId == instance))) code = "invalid";
            return Result(code);
        }

        string Validate(StoneState s, ExchangeQuote offer, out ExchangeQuote current)
        {
            current = null;
            if (s.Player != offer.Player || s.Character != offer.Character || s.Job != offer.Job)
                return "wrong_owner";
            current = Quote(s, offer.Action, offer.Target, offer.RequestId);
            // An acknowledged or redelivered operation is terminal even if its
            // success changed the revision, balance and presence of the target.
            if (!current.Ready) return current.Code;
            return current.Revision == offer.Revision && current.SandBefore == offer.SandBefore &&
                current.InstanceId == offer.InstanceId && current.StoneId == offer.StoneId ? "ok" : "stale";
        }

        public string Confirm(ExchangeQuote quote)
        {
            if (!samples) return "pool_closed";
            if (quote == null) return "invalid";
            if (!quote.Ready) return quote.Code;
            string status = Validate(store.Read(), quote, out _);
            if (status != "ok") return status;

            // This second check and all three writes share P102's transaction.
            // No receipt is retained on a failed persist, so the offer can retry.
            return store.Transact(quote.Revision, state =>
            {
                string code = Validate(state, quote, out var fresh);
                if (code != "ok") return code;
                state.Inventory = fresh.Action == "grind"
                    ? state.Inventory.Where(x => x.InstanceId != fresh.InstanceId).ToArray()
                    : state.Inventory.Append(new Stone(fresh.InstanceId, fresh.StoneId)).ToArray();
                state.Sand = fresh.SandAfter;
                state.Receipts.Add(Key(fresh.RequestId), Receipt(fresh.Action, fresh.Target));
                return "ok";
            });
        }
    }
}
