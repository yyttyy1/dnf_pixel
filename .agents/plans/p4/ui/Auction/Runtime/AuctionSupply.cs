using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal sealed partial class AuctionBook
    {
        const string RareSeat = "auction:rare";
        static readonly string[] Vendors = { "铃庭行商", "桥头货郎", "海风商队", "山道商队", "钟楼商行", "灯街货栈", "晨雾商队", "西巷行商" };

        static ulong Seed(long seed, long round) => unchecked((ulong)seed ^ 0x41554354494F4EUL ^
            ((ulong)round * 0x9E3779B97F4A7C15UL));

        public static int Target(long seed, long round)
        {
            ulong state = Seed(seed, round);
            int draw = DeterministicRng.Range(ref state, 4);
            return draw == 0 ? 6 : draw == 3 ? 8 : 7;
        }

        // Count live players once, at opening. A listing cannot replace another vendor mid-round.
        public static MarketGood[] Lots(long seed, long round, int chapter, int players, bool playerRare = false)
        {
            int size = Math.Max(0, Target(seed, round) - Math.Max(0, players));
            if (size == 0) return Array.Empty<MarketGood>();
            var goods = MarketEconomy.AuctionGoods(chapter);
            var staple = goods.Where(g => !g.Rare && !g.Equipment).ToArray();
            var rare = goods.Where(g => g.Rare).ToArray();
            var gear = goods.Where(g => g.Equipment && !g.Rare).ToArray();
            ulong state = Seed(seed, round) ^ 0x4C4F5453UL;
            int Draw(int n) => DeterministicRng.Range(ref state, n);
            int special = !playerRare && rare.Length > 0 && Draw(10) == 0 ? Draw(size) : -1;
            int equipment = -1;
            if (gear.Length > 0 && size >= 3 && Draw(100) < 35)
            {
                equipment = Draw(size - (special >= 0 ? 1 : 0));
                if (special >= 0 && equipment >= special) equipment++;
            }
            var lots = new MarketGood[size];
            // Each merchant has a small lot. Exhaust a shuffled bag of staples before repeating.
            int left = 0;
            for (int i = 0; i < size; i++)
            {
                if (i == special) lots[i] = rare[Draw(rare.Length)].WithStock(1);
                else if (i == equipment) lots[i] = gear[Draw(gear.Length)].WithStock(1);
                else
                {
                    if (left == 0) left = staple.Length;
                    int pick = Draw(left);
                    var good = staple[pick];
                    staple[pick] = staple[--left];
                    staple[left] = good;
                    lots[i] = good.WithStock(1 + Draw(good.Stock));
                }
            }
            return lots;
        }

        public static bool Open(ProgressionService service, IAuctionExchange exchange, out string message)
        {
            lock (service)
            {
                message = exchange?.Status;
                if (!string.IsNullOrEmpty(message)) return false;
                var book = MarketLedger.Read(service.Profile);
                if (book.AuctionSeats >= 0) return true;
                long version = exchange?.Revision ?? 0;
                var players = exchange == null ? Array.Empty<AuctionRow>() :
                    exchange.Listings(service).Concat(exchange.Posted(service)).Where(x => x.Count > 0).ToArray();
                if (exchange != null && (version != exchange.Revision || !string.IsNullOrEmpty(exchange.Status)))
                {
                    message = exchange.Status ?? "挂单已变化，请重新开市";
                    return false;
                }
                int seats = Math.Min(Vendors.Length, players.Length + book.Orders.Count);
                bool reserved = players.Any(p => MarketEconomy.IsRare(p.ItemId)) ||
                    book.Orders.Any(o => MarketEconomy.IsRare(o.ItemId));
                var quote = MarketLedger.Quote(service, draft => {
                    draft.Book.AuctionSeats = seats;
                    if (reserved) draft.Book.Stock[RareSeat] = 1;
                    return null;
                });
                if (!quote.Ok) { message = quote.Message; return false; }
                return MarketLedger.Commit(service, quote, out message);
            }
        }

        static IEnumerable<AuctionRow> VendorsFor(GameProfile p, MarketBook book)
        {
            if (book.AuctionSeats < 0) yield break;
            var lots = Lots(p.seed ^ p.weaponForge.salt, book.Round, book.Chapter, book.AuctionSeats, book.Stock.ContainsKey(RareSeat));
            long spare = Math.Max(0, p.gold - MarketEconomy.ReserveGold(p));
            for (int i = 0; i < lots.Length; i++)
            {
                var lot = lots[i];
                string id = "auction:" + i;
                book.Stock.TryGetValue(id, out int bought);
                int count = Math.Max(0, lot.Stock - bought);
                int owned = lot.Equipment ? p.inventory.Count(x => x.itemId == lot.ItemId) : Held(p, lot.ItemId);
                int space = lot.Equipment ? p.inventoryCapacity - p.inventory.Count - MarketEconomy.ReserveSlots(p)
                    : int.MaxValue - owned;
                int limit = (int)Math.Min(Math.Min(count, Math.Max(0, space)), spare / lot.UnitPrice);
                string reason = count == 0 ? "本轮已售罄" : space <= 0 ?
                    (lot.Equipment && p.inventory.Count < p.inventoryCapacity ? "剩余空间为首胜装备预留" : "背包已满，请先整理") :
                    limit == 0 ? p.gold < lot.UnitPrice ? "金币不足" : "需预留养成金币" : "";
                yield return new AuctionRow(id, lot.ItemId, lot.Name, "", Vendors[i], book.Revision, count,
                    owned, limit, lot.UnitPrice, MarketEconomy.ConsignUnit(lot.ItemId), reason, true, lot.Equipment);
            }
        }
    }
}
