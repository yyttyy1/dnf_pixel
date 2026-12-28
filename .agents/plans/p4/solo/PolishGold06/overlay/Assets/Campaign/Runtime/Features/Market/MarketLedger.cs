using System;
using System.Linq;
using DnfPixel.Adventure;

namespace DnfPixel.Progression
{
    internal sealed class MarketQuote
    {
        readonly ProgressionService owner;
        readonly GameProfile source, offer;
        readonly string before;
        internal string Message { get; }
        internal bool Ok => offer != null;
        internal GameProfile After => offer?.Clone();

        internal MarketQuote(string failure) { Message = failure; }

        internal MarketQuote(ProgressionService service, GameProfile original, string snapshot, GameProfile candidate)
        {
            owner = service;
            source = original;
            before = snapshot;
            // Neither the callback's draft nor the UI preview may mutate the sealed offer.
            offer = candidate.Clone();
            Message = "请核对数量和余额";
        }

        internal string Apply(ProgressionService service, GameProfile candidate)
        {
            if (!Ok) return Message;
            if (owner != service || source != service.Profile || ProfileCodec.Encode(candidate) != before)
                return "角色或进度已变更，请重新确认";
            var next = offer.Clone();
            candidate.gold = next.gold;
            candidate.materials = next.materials;
            candidate.inventory = next.inventory;
            candidate.itemSequence = next.itemSequence;
            candidate.market = next.market;
            return null;
        }
    }

    internal static partial class MarketLedger
    {
        internal static long Wins(GameProfile p) => checked(p.encounterCounter + p.echo.Wins);
        internal static MarketBook Read(GameProfile p) => p.market.Clone();

        // Called within ChapterClaims.Pay, after the clear event, rewards and progression have been validated.
        internal static long PayChapter(GameProfile before, GameProfile next)
        {
            if (next.encounterCounter != checked(before.encounterCounter + 1))
                throw new ArgumentException("章节胜场异常");
            string flag = next.world.worldFlags.Single(f => f.StartsWith("clear:", StringComparison.Ordinal)
                && !before.world.worldFlags.Contains(f));
            return PayWin(next, flag.Substring("clear:".Length));
        }

        internal static long PayWin(GameProfile next, string node)
        {
            long coins = MarketEconomy.WinGold(node);
            if (coins <= 0) throw new ArgumentException("未知胜场：" + node);
            // Pending echo wins block spending. A full wallet must not strand that receipt.
            // Clamp only newly minted winnings; mail, sales and trades still settle in full.
            coins = Math.Min(coins, checked(long.MaxValue - next.gold));
            next.gold = checked(next.gold + coins);
            var book = next.market;
            long round = Wins(next) / 3;
            if (book.Round != round)
            {
                if (book.Round + 1 != round) throw new ArgumentException("市场轮次不连续");
                book.Round = round;
                book.Chapter = MarketEconomy.Chapter(next);
                book.AuctionSeats = -1;
                book.Stock.Clear();
                AuctionBook.Settle(next, book);
            }
            book.Revision = checked(book.Revision + 1);
            return coins;
        }

        static string Blocked(ProgressionService service) => service.ActiveAdventures != 0
            ? "战斗中不能交易，请先回镇" : service.Profile.echo.Pending != null ? "请先完成回响结算" : null;

        internal static MarketQuote Quote(ProgressionService service, Func<MarketDraft, string> apply)
        {
            if (service == null || apply == null) return new MarketQuote("角色或订单不存在");
            lock (service)
            {
                try
                {
                    string error = Blocked(service);
                    if (error != null) return new MarketQuote(error);
                    var source = service.Profile;
                    string before = ProfileCodec.Encode(source);
                    var next = source.Clone();
                    error = apply(new MarketDraft(service, next));
                    if (error != null) return new MarketQuote(string.IsNullOrWhiteSpace(error) ? "交易条件不符" : error);
                    if (next.market.Revision != source.market.Revision || next.market.Round != source.market.Round ||
                        next.market.Chapter != source.market.Chapter)
                        return new MarketQuote("本轮市场记录异常");
                    next.market.Revision = checked(source.market.Revision + 1);
                    LegacyForge.Reconcile(next, service.Catalog);
                    ProfileCodec.Validate(next);
                    service.Catalog.ValidateProgress(next);
                    return new MarketQuote(service, source, before, next);
                }
                catch (OverflowException) { return new MarketQuote("金币、物品或交易数量超出上限"); }
                catch (Exception ex) { return new MarketQuote("交易未通过：" + ex.Message); }
            }
        }

        internal static bool Commit(ProgressionService service, MarketQuote quote, out string message)
        {
            if (service == null || quote == null || !quote.Ok)
            {
                message = quote?.Message ?? "请先选择交易";
                return false;
            }
            // TryCommitAtomic serializes all writers and swaps Profile only after a successful save.
            // A successful quote or sibling preview cannot be replayed; a blocked write can be retried.
            bool ok = service.TryCommitAtomic(next => Blocked(service) ?? quote.Apply(service, next), out message);
            if (ok && string.IsNullOrEmpty(message)) message = "交易已保存";
            return ok;
        }
    }
}
