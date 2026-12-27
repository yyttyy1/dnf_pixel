using System;
using System.Linq;

namespace DnfPixel.Progression
{
    // Each seller has a separate book. A claimed letter is also the permanent receipt for its sale.
    internal static class MarketMailBox
    {
        internal static int Pending(GameProfile profile) => Pending(profile?.market);
        internal static int Pending(MarketBook book) => book?.Mails.Count(m => !m.Claimed) ?? 0;

        static bool Valid(string text, int limit) => !string.IsNullOrWhiteSpace(text) &&
            text.Length <= limit && !text.Any(char.IsControl);

        // Called on the seller's draft, in the same transaction that closes the order.
        // A replay with no explicit round keeps the original round even after a market refresh.
        internal static string Deliver(MarketBook book, string id, string itemId, int count,
            long gold, string buyer, long round = -1)
        {
            if (book == null || !Valid(id, 128) || !Valid(itemId, 96) || !Valid(buyer, 64) ||
                count < 1 || count > 9999 || gold <= 0 || round < -1)
                return "收件人或成交信息有误，无法投递。";
            var prior = book.Mails.Find(m => m.Id == id);
            if (prior != null)
                return prior.ItemId == itemId && prior.Count == count && prior.Gold == gold &&
                    prior.Buyer == buyer && (round < 0 || prior.Round == round)
                    ? null : "成交单号重复，金额或成交信息不一致。";

            book.Mails.Add(new MarketMail { Id = id, ItemId = itemId, Count = count, Gold = gold,
                Buyer = buyer, Round = round < 0 ? book.Round : round });
            return null;
        }

        internal static bool Open(ProgressionService service, string id, out string message)
        {
            var quote = MarketLedger.Quote(service, draft => {
                var letter = draft.Book.Mails.Find(m => m.Id == id);
                if (letter == null) return "未找到这封邮件。";
                if (letter.Read) return "已读过这封邮件。";
                letter.Read = true;
                return null;
            });
            if (quote.Ok) return MarketLedger.Commit(service, quote, out message);
            message = quote.Message;
            return false;
        }

        internal static MarketQuote Claim(ProgressionService service, string id) =>
            Prepare(service, id, false);

        internal static MarketQuote ClaimAll(ProgressionService service) => Prepare(service, null, true);

        // Single and bulk claims have the same commit boundary. Never persist a read/claimed bit
        // separately from a payout, and never pay only part of an overflowing batch.
        static MarketQuote Prepare(ProgressionService service, string id, bool all) =>
            MarketLedger.Quote(service, draft => {
                long total = 0;
                foreach (var letter in draft.Book.Mails)
                {
                    if (!all && letter.Id != id) continue;
                    if (letter.Claimed)
                    {
                        if (!all) return "这笔金币已经领取。";
                        continue;
                    }
                    if (letter.Gold > long.MaxValue - draft.Profile.gold - total)
                        return "领取后会超过金币上限，请先花费部分金币或分笔领取。";
                    total += letter.Gold;
                    letter.Read = letter.Claimed = true;
                }
                if (total == 0) return all ? "没有待领取的金币。" : "未找到这封邮件。";
                draft.Gold(total);
                return null;
            });
    }
}
