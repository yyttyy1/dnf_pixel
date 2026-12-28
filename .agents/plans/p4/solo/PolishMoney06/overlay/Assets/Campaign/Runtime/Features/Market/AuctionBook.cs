using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal sealed partial class AuctionBook
    {
        public const int OrderLimit = 8;
        public readonly IReadOnlyList<AuctionRow> Shelf, Materials, Orders;
        public readonly int WinsLeft;
        public readonly long Round;
        public long Gold => owner.gold;
        public readonly bool IsOpen;
        readonly ProgressionService service;
        readonly GameProfile owner;
        readonly IAuctionExchange exchange;
        readonly long revision;

        static int Held(GameProfile p, string item) => p.materials.Find(m => m.itemId == item)?.quantity ?? 0;
        static string Key(MarketOrder order) => order.Id.ToString(CultureInfo.InvariantCulture);

        public AuctionBook(ProgressionService service, IAuctionExchange exchange = null)
        {
            this.service = service;
            this.exchange = exchange;
            owner = service.Profile;
            revision = exchange?.Revision ?? 0;
            var book = MarketLedger.Read(owner);
            Round = book.Round + 1;
            WinsLeft = 3 - (int)(MarketLedger.Wins(owner) % 3);
            IsOpen = book.AuctionSeats >= 0 && string.IsNullOrEmpty(exchange?.Status);
            if (!IsOpen) { Shelf = Materials = Orders = Array.Empty<AuctionRow>(); return; }
            var shelf = new List<AuctionRow>();
            var orders = new List<AuctionRow>();
            if (exchange != null)
            {
                shelf.AddRange(exchange.Listings(service));
                orders.AddRange(exchange.Posted(service));
            }
            shelf.AddRange(VendorsFor(owner, book));
            foreach (var o in book.Orders)
            {
                int owned = Held(owner, o.ItemId);
                string reason = o.Count > int.MaxValue - owned ? "材料已满，腾出空间再撤单" : "";
                orders.Add(new AuctionRow(Key(o), o.ItemId, service.Catalog.Item(o.ItemId).name, "", "本人",
                    book.Revision, o.Count, owned, o.Count, o.UnitPrice, MarketEconomy.ConsignUnit(o.ItemId), reason));
            }
            Shelf = shelf.AsReadOnly();
            Orders = orders.AsReadOnly();
            Materials = MarketEconomy.ConsignGoods(owner).Select(g => {
                long bid = MarketEconomy.ConsignUnit(g.ItemId);
                int owned = Held(owner, g.ItemId);
                int limit = Orders.Count >= OrderLimit ? 0 : Math.Min(9999, MarketEconomy.Sellable(owner, g.ItemId));
                string reason = Orders.Count >= OrderLimit ? "寄售栏已满" : owned == 0 ? "背包暂无此材料" :
                    limit == 0 ? "为任务和养成保留，暂无余量" : "";
                return new AuctionRow(g.ItemId, g.ItemId, g.Name, exchange?.SellerId ?? "", "本人", book.Revision,
                    owned, owned, limit, bid, bid, reason);
            }).ToList().AsReadOnly();
        }

        public AuctionQuote Buy(AuctionRow row, int count) => Preview(AuctionAction.Buy, row, count, row?.Unit ?? 0);
        public AuctionQuote Post(AuctionRow row, int count, long unit) => Preview(AuctionAction.Post, row, count, unit);
        public AuctionQuote Cancel(AuctionRow row) => Preview(AuctionAction.Cancel, row, row?.Count ?? 0, row?.Unit ?? 0);

        AuctionQuote Preview(AuctionAction action, AuctionRow row, int count, long unit)
        {
            AuctionQuote No(string why) => new AuctionQuote(owner, action, row, count, unit, why);
            var source = action == AuctionAction.Buy ? Shelf : action == AuctionAction.Post ? Materials : Orders;
            if (!IsOpen || row == null || !source.Contains(row) || service.Profile != owner)
                return No("货单已变化，请重新选择");
            if (!string.IsNullOrEmpty(row.Reason)) return No(row.Reason);
            if (count <= 0 || count > 9999 || count > row.Count || (action != AuctionAction.Cancel && count > row.Limit))
                return No("数量超出可用范围");
            if (unit <= 0 || unit > long.MaxValue / count ||
                (action == AuctionAction.Post && (unit < row.MinPrice || unit > row.MaxPrice)))
                return No("单价超出挂牌范围");
            if (action != AuctionAction.Post && count > int.MaxValue - row.Owned) return No("持有数量已达上限");
            if (action == AuctionAction.Buy && unit * count > Gold - MarketEconomy.ReserveGold(owner))
                return No("金币不足或需预留养成金币");
            bool remote = action == AuctionAction.Buy ? !row.NpcSeller :
                action == AuctionAction.Post ? exchange != null : !string.IsNullOrEmpty(row.SellerId);
            if (remote)
            {
                if (exchange == null || revision != exchange.Revision || !string.IsNullOrEmpty(exchange.Status))
                    return No(exchange?.Status ?? "挂单已变化，请重新选择");
                if (action == AuctionAction.Buy && (row.SellerId == exchange.SellerId || string.IsNullOrEmpty(row.SellerId)))
                    return No("不能购买自己的寄售");
                return new AuctionQuote(owner, action, row, count, unit, null, null, exchange, revision);
            }
            var draft = MarketLedger.Quote(service, d => {
                if (service.Profile != owner || d.Book.Revision != row.Version) return "报价已过期";
                if (action == AuctionAction.Buy)
                {
                    d.Book.Stock.TryGetValue(row.Id, out int sold);
                    d.Book.Stock[row.Id] = checked(sold + count);
                    d.Gold(-checked(unit * count));
                    if (row.Equipment) d.Grant(row.ItemId);
                    else d.Material(row.ItemId, count);
                }
                else if (action == AuctionAction.Post)
                {
                    d.Material(row.ItemId, -count);
                    d.Book.Orders.Add(new MarketOrder { Id = checked(d.Book.Revision + 1), ItemId = row.ItemId,
                        Count = count, PostedRound = d.Book.Round, UnitPrice = unit, Proceeds = checked(unit * count) });
                }
                else
                {
                    var order = d.Book.Orders.Find(o => Key(o) == row.Id);
                    if (order == null) return "这笔寄售已不在架上";
                    d.Book.Orders.Remove(order);
                    d.Material(order.ItemId, order.Count);
                }
                return null;
            });
            return draft.Ok ? new AuctionQuote(owner, action, row, count, unit, null, draft) : No(draft.Message);
        }

        public static bool Confirm(ProgressionService service, AuctionQuote quote, out string message)
        {
            if (quote == null || !quote.Allowed || quote.Owner != service.Profile)
            {
                message = quote != null && !quote.Allowed ? quote.Reason : "角色或货单已变化，请重新确认";
                return false;
            }
            var exchange = quote.Exchange;
            if (exchange != null)
            {
                if (exchange.Revision != quote.Revision || !string.IsNullOrEmpty(exchange.Status))
                {
                    message = exchange.Status ?? "挂单已变化，请重新确认";
                    return false;
                }
                return exchange.Confirm(service, quote, out message);
            }
            if (!MarketLedger.Commit(service, quote.Draft, out message)) return false;
            message = quote.Action == AuctionAction.Buy ? $"已买入 {quote.Row.Name} ×{quote.Count}，支付 {GoldText.Format(quote.Net)} 金币" :
                quote.Action == AuctionAction.Cancel ? $"已取回 {quote.Row.Name} ×{quote.Count}" :
                quote.WillSell ? "已寄售，下轮成交后请查收金币邮件" : "已寄售，超过商会收购价，可撤单调价";
            return true;
        }

        // Called only inside the atomic win settlement. If delivery fails, the order stays in escrow.
        internal static void Settle(GameProfile next, MarketBook book)
        {
            if (book.Round != MarketLedger.Wins(next) / 3) throw new InvalidOperationException("市场轮次不一致");
            foreach (var order in book.Orders.ToArray())
            {
                long bid = MarketEconomy.ConsignUnit(order.ItemId);
                if (order.PostedRound >= book.Round || order.UnitPrice > bid || bid <= 0) continue;
                if (MarketMailBox.Deliver(book, "auction:" + Key(order), order.ItemId, order.Count,
                    order.Proceeds, "暮铃镇商会") == null) book.Orders.Remove(order);
            }
        }
    }
}
