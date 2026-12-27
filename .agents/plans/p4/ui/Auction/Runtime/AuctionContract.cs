using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // The optional two-seat provider owns remote escrow. The local NPC never buys its orders.
    internal interface IAuctionExchange
    {
        string Status { get; }
        string Receipt { get; }
        long Revision { get; }
        string SellerId { get; }
        void Retry();
        IEnumerable<AuctionRow> Listings(ProgressionService service);
        IEnumerable<AuctionRow> Posted(ProgressionService service);
        bool Confirm(ProgressionService service, AuctionQuote quote, out string message);
    }

    internal enum AuctionAction { Buy, Post, Cancel }

    internal sealed class AuctionRow
    {
        public readonly string Id, ItemId, Name, SellerId, SellerName, Reason;
        public readonly int Count, Owned, Limit;
        public readonly long Version, Unit, Bid, MinPrice, MaxPrice;
        public readonly bool NpcSeller, Equipment;
        public bool Sold => false; // Filled orders leave escrow and appear only as mail.

        internal AuctionRow(string id, string itemId, string name, string sellerId, string sellerName,
            long version, int count, int owned, int limit, long unit, long bid, string reason,
            bool npc = false, bool equipment = false)
        {
            Id = id; ItemId = itemId; Name = name; SellerId = sellerId; SellerName = sellerName;
            Version = version; Count = count; Owned = owned; Limit = limit; Unit = unit; Bid = bid;
            MinPrice = 1; MaxPrice = checked(bid * 2); Reason = reason ?? "";
            NpcSeller = npc; Equipment = equipment;
        }

        public static AuctionRow Player(string id, string itemId, string name, string sellerId,
            string sellerName, long version, int count, int owned, int limit, long unit, string reason = "") =>
            new AuctionRow(id, itemId, name, sellerId, sellerName, version, count, owned, limit,
                unit, MarketEconomy.ConsignUnit(itemId), reason);
    }

    internal sealed class AuctionQuote
    {
        public readonly AuctionAction Action;
        public readonly AuctionRow Row;
        public readonly int Count, OwnedAfter;
        public readonly long Unit, Gross, Net, GoldAfter;
        public long Fee => 0;
        public readonly string Reason;
        public bool Allowed => Reason.Length == 0;
        public bool WillSell => Allowed && Action == AuctionAction.Post && Exchange == null && Unit <= Row.Bid;
        internal readonly GameProfile Owner;
        internal readonly MarketQuote Draft;
        internal readonly IAuctionExchange Exchange;
        internal readonly long Revision;

        internal AuctionQuote(GameProfile owner, AuctionAction action, AuctionRow row, int count, long unit,
            string reason, MarketQuote draft = null, IAuctionExchange exchange = null, long revision = 0)
        {
            Owner = owner; Action = action; Row = row; Count = count; Unit = unit;
            Draft = draft; Exchange = exchange; Revision = revision; Reason = reason ?? "";
            GoldAfter = owner.gold; OwnedAfter = row?.Owned ?? 0;
            if (!Allowed) return;
            Gross = Net = action == AuctionAction.Cancel ? 0 : checked(count * unit);
            if (action == AuctionAction.Buy) GoldAfter -= Gross;
            OwnedAfter = checked(OwnedAfter + (action == AuctionAction.Post ? -count : count));
        }
    }
}
