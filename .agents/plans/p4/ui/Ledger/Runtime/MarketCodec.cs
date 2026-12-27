using System;
using System.Collections.Generic;
using System.Linq;
using static DnfPixel.Progression.SaveJson;

namespace DnfPixel.Progression
{
    public static partial class ProfileCodec
    {
        private static string EncodeMarket(MarketBook b)
        {
            string Flag(bool yes) => yes ? "true" : "false";
            var stock = b.Stock.OrderBy(x => x.Key, StringComparer.Ordinal).Select(x =>
                "{\"key\":" + Quote(x.Key) + ",\"count\":" + Number(x.Value) + "}");
            var orders = b.Orders.Select(o => "{\"id\":" + Number(o.Id) + ",\"item\":" + Quote(o.ItemId)
                + ",\"count\":" + Number(o.Count) + ",\"unit\":" + Number(o.UnitPrice)
                + ",\"round\":" + Number(o.PostedRound) + ",\"proceeds\":" + Number(o.Proceeds)
                + ",\"sold\":" + Flag(o.Sold) + "}");
            var mails = b.Mails.Select(m => "{\"id\":" + Quote(m.Id) + ",\"item\":" + Quote(m.ItemId)
                + ",\"count\":" + Number(m.Count) + ",\"gold\":" + Number(m.Gold) + ",\"buyer\":" + Quote(m.Buyer)
                + ",\"round\":" + Number(m.Round) + ",\"read\":" + Flag(m.Read) + ",\"claimed\":" + Flag(m.Claimed) + "}");
            return "{\"revision\":" + Number(b.Revision) + ",\"round\":" + Number(b.Round)
                + ",\"chapter\":" + Number(b.Chapter) + ",\"seats\":" + Number(b.AuctionSeats)
                + ",\"exchange\":" + Quote(b.Exchange) + ",\"stock\":[" + string.Join(",", stock)
                + "],\"orders\":[" + string.Join(",", orders) + "],\"mails\":[" + string.Join(",", mails) + "]}";
        }

        private static MarketBook RequiredMarket(Dictionary<string, object> root)
        {
            Dictionary<string, object> Strict(object value, int fields)
            {
                var row = Object(value, "market");
                if (row.Count != fields) throw new ArgumentException("交易档字段不兼容");
                return row;
            }
            bool Flag(Dictionary<string, object> row, string key) => Required(row, key) is bool b
                ? b : throw new ArgumentException("交易档状态异常：" + key);
            var data = Strict(Required(root, "market"), 8);
            var book = new MarketBook {
                Revision = RequiredLong(data, "revision"), Round = RequiredLong(data, "round"),
                Chapter = RequiredInt(data, "chapter"), AuctionSeats = RequiredInt(data, "seats"),
                Exchange = RequiredString(data, "exchange")
            };
            foreach (var raw in Array(data, "stock"))
            {
                var x = Strict(raw, 2);
                book.Stock.Add(RequiredString(x, "key"), RequiredInt(x, "count"));
            }
            foreach (var raw in Array(data, "orders"))
            {
                var x = Strict(raw, 7);
                book.Orders.Add(new MarketOrder {
                    Id = RequiredLong(x, "id"), ItemId = RequiredString(x, "item"), Count = RequiredInt(x, "count"),
                    UnitPrice = RequiredLong(x, "unit"), PostedRound = RequiredLong(x, "round"),
                    Proceeds = RequiredLong(x, "proceeds"), Sold = Flag(x, "sold")
                });
            }
            foreach (var raw in Array(data, "mails"))
            {
                var x = Strict(raw, 8);
                book.Mails.Add(new MarketMail {
                    Id = RequiredString(x, "id"), ItemId = RequiredString(x, "item"), Count = RequiredInt(x, "count"),
                    Gold = RequiredLong(x, "gold"), Buyer = RequiredString(x, "buyer"), Round = RequiredLong(x, "round"),
                    Read = Flag(x, "read"), Claimed = Flag(x, "claimed")
                });
            }
            return book;
        }
    }
}
