using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;

namespace DnfPixel.Progression
{
    internal sealed class MarketOrder
    {
        internal long Id, UnitPrice, PostedRound, Proceeds;
        internal string ItemId;
        internal int Count;
        internal bool Sold;
        internal MarketOrder Clone() => (MarketOrder)MemberwiseClone();
    }

    internal sealed class MarketMail
    {
        internal string Id, ItemId, Buyer;
        internal long Gold, Round;
        internal int Count;
        internal bool Read, Claimed;
        internal MarketMail Clone() => (MarketMail)MemberwiseClone();
    }

    // One book belongs to one profile. No shared inventory, wallet, clock or file.
    internal sealed class MarketBook
    {
        internal long Revision, Round;
        internal int Chapter = 1, AuctionSeats = -1;
        internal string Exchange = "";
        internal readonly Dictionary<string, int> Stock = new Dictionary<string, int>(StringComparer.Ordinal);
        internal readonly List<MarketOrder> Orders = new List<MarketOrder>();
        internal readonly List<MarketMail> Mails = new List<MarketMail>();

        internal static MarketBook Start(GameProfile p) => new MarketBook {
            Chapter = MarketEconomy.Chapter(p), Round = MarketLedger.Wins(p) / 3
        };

        internal MarketBook Clone()
        {
            var b = new MarketBook { Revision = Revision, Round = Round, Chapter = Chapter,
                AuctionSeats = AuctionSeats, Exchange = Exchange };
            foreach (var row in Stock) b.Stock.Add(row.Key, row.Value);
            foreach (var x in Orders) b.Orders.Add(x.Clone());
            foreach (var x in Mails) b.Mails.Add(x.Clone());
            return b;
        }

        static bool Text(string s, int limit) => !string.IsNullOrWhiteSpace(s) && s.Length <= limit &&
            !s.Any(char.IsControl);

        internal void Validate(GameProfile p)
        {
            if (Revision < 0 || Round < 0 || Round != MarketLedger.Wins(p) / 3 || Chapter < 1 || Chapter > 4 ||
                AuctionSeats < -1 || AuctionSeats > 8 || Orders.Count > 32 || Stock.Count > 256)
                throw new ArgumentException("市场轮次、货架或订单数量异常");
            if (Exchange == null || Exchange.Length > 65536 ||
                (Exchange.Length != 0 && Convert.ToBase64String(Convert.FromBase64String(Exchange)) != Exchange))
                throw new ArgumentException("联机托管记录异常");
            foreach (var x in Stock)
            {
                bool shop = x.Key.StartsWith("shop:", StringComparison.Ordinal) && x.Key.Length > 5;
                bool stall = x.Key.StartsWith("auction:", StringComparison.Ordinal) && x.Key.Length > 8;
                if ((!shop && !stall) || !Text(x.Key, 128) || x.Value < 1 || x.Value > 9999)
                    throw new ArgumentException("市场库存记录异常");
            }
            var ids = new HashSet<long>();
            foreach (var o in Orders)
                if (o == null || o.Id < 1 || o.Id > Revision || !ids.Add(o.Id) || !Text(o.ItemId, 96) ||
                    MarketEconomy.ConsignUnit(o.ItemId) <= 0 || o.Count < 1 || o.Count > 9999 ||
                    o.PostedRound < 0 || o.PostedRound > Round || o.UnitPrice <= 0 ||
                    o.Proceeds != checked(o.UnitPrice * o.Count))
                    throw new ArgumentException("寄售物、金额或订单号异常");
            var receipts = new HashSet<string>(StringComparer.Ordinal);
            foreach (var m in Mails)
                if (m == null || !Text(m.Id, 128) || !receipts.Add(m.Id) || !Text(m.ItemId, 96) ||
                    m.Count < 1 || m.Count > 9999 || !Text(m.Buyer, 64) || m.Gold <= 0 || m.Round < 0)
                    throw new ArgumentException("成交邮件内容或交易号异常");
        }
    }
}
