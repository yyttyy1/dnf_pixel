using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using DnfPixel.Progression;
using Pair = DnfPixel.Progression.ProgressionService.TradePair;

namespace DnfPixel.Adventure
{
    // The room owner assigns the seat. Neither a packet nor a UI caller chooses whose
    // wallet to spend. Fixed lock order matches TradeSession and TradePair.Settle.
    internal sealed partial class ExchangeSeat : IAuctionExchange
    {
        readonly Pair pair;
        readonly ProgressionService peer;
        readonly string peerId;
        readonly long salt, peerSalt;
        internal readonly ProgressionService Service;
        internal readonly string Scope;

        internal ExchangeSeat(Pair pair, ProgressionService service)
        {
            this.pair = pair ?? throw new ArgumentNullException(nameof(pair));
            if (service != pair.Left && service != pair.Right) throw new ArgumentException("角色不在本双人档");
            Service = service;
            bool left = service == pair.Left;
            peer = left ? pair.Right : pair.Left;
            peerId = left ? pair.RightId : pair.LeftId;
            SellerId = left ? pair.LeftId : pair.RightId;
            if (SellerId.Any(char.IsControl) || peerId.Any(char.IsControl)) throw new ArgumentException("角色名无效");
            salt = Service.Profile.weaponForge.salt;
            peerSalt = peer.Profile.weaponForge.salt;
            using var sha = SHA256.Create();
            Scope = Convert.ToBase64String(sha.ComputeHash(Convert.FromBase64String(ExchangeFormat.Write(w => {
                w.Write(SellerId); w.Write(peerId); w.Write(salt); w.Write(peerSalt);
            }))));
            // Reject an incompatible book instead of silently replacing a seller's stock.
            var mine = ExchangeEscrow.Load(Service.Profile.market);
            if (mine.Last != "" && ExchangeCommand.Parse(mine.Last).Scope != Scope)
                throw new InvalidDataException("角色与拍卖记录不匹配");
            ExchangeEscrow.Load(peer.Profile.market);
        }

        public string SellerId { get; }
        public string Status => Service.Profile.weaponForge.salt != salt || peer.Profile.weaponForge.salt != peerSalt ?
            "角色已更换，请重新进入拍卖行" : null;
        public string Receipt => ExchangeEscrow.Load(Service.Profile.market).Receipt;
        public long Revision => unchecked(Service.Profile.market.Revision + peer.Profile.market.Revision);
        public void Retry() { /* Host reads the durable book directly; only wire clients resend. */ }

        // AuctionBook.Open may already hold the caller's service lock. Never take the
        // other lock here. Published profiles are replaced, not mutated, on commit.
        public IEnumerable<AuctionRow> Listings(ProgressionService service) => Rows(service, false);
        public IEnumerable<AuctionRow> Posted(ProgressionService service) => Rows(service, true);
        static string Key(long id) => "duo:" + id.ToString(CultureInfo.InvariantCulture);

        AuctionRow[] Rows(ProgressionService viewer, bool mine)
        {
            if (viewer != Service || Status != null) return Array.Empty<AuctionRow>();
            var p = Service.Profile;
            var seller = mine ? p : peer.Profile;
            string id = mine ? SellerId : peerId;
            var goods = MarketEconomy.ConsignGoods(p);
            return ExchangeEscrow.Load(seller.market).Orders.Select(order => {
                int owned = p.materials.Find(m => m.itemId == order.ItemId)?.quantity ?? 0;
                int space = int.MaxValue - owned;
                long spare = Math.Max(0, p.gold - MarketEconomy.ReserveGold(p));
                int limit = mine ? order.Count : (int)Math.Min(Math.Min(order.Count, space), spare / order.UnitPrice);
                string reason = mine ? (space < order.Count ? "请先腾出足够的材料空间" : "") :
                    !goods.Any(g => g.ItemId == order.ItemId) ? "尚未开放这种材料" : space == 0 ? "材料已满" :
                    limit == 0 ? "可用金币不足" : "";
                return AuctionRow.Player(Key(order.Id), order.ItemId, Service.Catalog.Item(order.ItemId).name,
                    id, mine ? "本人" : id, seller.market.Revision, order.Count, owned, reason == "" ? limit : 0,
                    order.UnitPrice, reason);
            }).ToArray();
        }

        internal bool Open(out string message)
        {
            lock (pair.Left)
            lock (pair.Right) return AuctionBook.Open(Service, this, out message);
        }

        public bool Confirm(ProgressionService service, AuctionQuote quote, out string message)
        {
            lock (pair.Left)
            lock (pair.Right)
            {
                message = "角色或货单已变化，请重新核对";
                if (service != Service || quote?.Exchange != this || !quote.Allowed || quote.Owner != Service.Profile ||
                    quote.Revision != Revision || quote.Row == null || quote.Row.NpcSeller ||
                    quote.Row.SellerId != (quote.Action == AuctionAction.Buy ? peerId : SellerId)) return false;
                var command = new ExchangeCommand {
                    Scope = Scope, Revision = Service.Profile.market.Revision, PeerRevision = peer.Profile.market.Revision,
                    Op = quote.Action == AuctionAction.Buy ? ExchangeOp.Buy : quote.Action == AuctionAction.Post ? ExchangeOp.Post : ExchangeOp.Cancel,
                    Key = quote.Row.Id, Item = quote.Row.ItemId, Count = quote.Count, Unit = quote.Unit
                };
                return Apply(command, out message);
            }
        }

        // Resolve from the current shelf again. A client can never supply an entitlement,
        // inventory delta, mail recipient, NPC flag or payout amount.
        internal bool Apply(ExchangeCommand command, out string message)
        {
            lock (pair.Left)
            lock (pair.Right)
            {
                message = "货单已变更，请重新核对";
                if (Status != null || command.Scope != Scope) return false;
                var book = Service.Profile.market;
                var mine = ExchangeEscrow.Load(book);
                string request = command.Encode();
                if (request == mine.Last) { message = mine.Receipt; return true; }
                if (command.Revision != book.Revision || command.PeerRevision != peer.Profile.market.Revision ||
                    command.Count < 1 || command.Count > 9999 || command.Unit < 1) return false;
                var page = new AuctionBook(Service, this);
                if (!page.IsOpen) return false;
                bool Save(MarketQuote draft, string receipt, out string result)
                {
                    if (!draft.Ok) { result = draft.Message; return false; }
                    mine.Last = request;
                    mine.Receipt = receipt;
                    // Apply an existing sealed ledger quote and stamp its acknowledgement
                    // within the very same save, including NPC purchases and mail claims.
                    if (!Service.TryCommitAtomic(next => {
                        string error = draft.Apply(Service, next);
                        if (error == null) next.market.Exchange = mine.Encode();
                        return error;
                    }, out result)) return false;
                    result = receipt;
                    return true;
                }
                if (command.Op == ExchangeOp.Claim)
                {
                    var m = book.Mails.Find(x => x.Id == command.Key);
                    if (m == null || m.ItemId != command.Item || m.Gold != command.Unit || m.Count != command.Count) return false;
                    return Save(MarketMailBox.Claim(Service, m.Id), $"已领取 {m.Gold} 金币", out message);
                }
                var source = command.Op == ExchangeOp.Post ? page.Materials : command.Op == ExchangeOp.Cancel ? page.Orders : page.Shelf;
                var row = source.FirstOrDefault(r => r.Id == command.Key && r.ItemId == command.Item);
                if (row == null || command.Op != ExchangeOp.Post && row.Unit != command.Unit) return false;
                var q = command.Op == ExchangeOp.Post ? page.Post(row, command.Count, command.Unit) :
                    command.Op == ExchangeOp.Cancel ? page.Cancel(row) : page.Buy(row, command.Count);
                if (!q.Allowed) { message = q.Reason; return false; }
                if (q.Count != command.Count) return false;
                if (command.Op == ExchangeOp.Post)
                {
                    mine.Orders.Add(new MarketOrder { Id = checked(book.Revision + 1), ItemId = row.ItemId,
                        Count = q.Count, UnitPrice = q.Unit });
                    return Save(MarketLedger.Quote(Service, d => { d.Material(row.ItemId, -q.Count); return null; }),
                        $"已寄售 {row.Name} ×{q.Count}，成交后请查收邮件", out message);
                }
                if (command.Op == ExchangeOp.Cancel)
                {
                    if (row.SellerId != SellerId || mine.Orders.RemoveAll(o => Key(o.Id) == row.Id) != 1) return false;
                    return Save(MarketLedger.Quote(Service, d => { d.Material(row.ItemId, q.Count); return null; }),
                        $"已取回 {row.Name} ×{q.Count}", out message);
                }
                if (command.Op != ExchangeOp.Buy) return false;
                string paid = $"已买入 {row.Name} ×{q.Count}，支付 {q.Net} 金币";
                if (row.NpcSeller) return Save(q.Draft, paid, out message);
                if (row.SellerId != peerId || q.Exchange != this) return false;
                mine.Last = request;
                mine.Receipt = paid;
                return Purchase(mine, q, out message);
            }
        }

        bool Purchase(ExchangeEscrow mine, AuctionQuote q, out string message)
        {
            var buying = MarketLedger.Quote(Service, d => {
                d.Gold(-q.Net);
                d.Material(q.Row.ItemId, q.Count);
                d.Book.Exchange = mine.Encode();
                return null;
            });
            if (!buying.Ok) { message = buying.Message; return false; }
            string receipt = Guid.NewGuid().ToString("N");
            var selling = MarketLedger.Quote(peer, d => {
                var stock = ExchangeEscrow.Load(d.Book);
                var o = stock.Orders.Find(x => Key(x.Id) == q.Row.Id);
                if (o == null || o.Count < q.Count || o.UnitPrice != q.Unit || o.ItemId != q.Row.ItemId)
                    return "这笔寄售已售出或已撤回";
                o.Count -= q.Count;
                if (o.Count == 0) stock.Orders.Remove(o);
                d.Book.Exchange = stock.Encode();
                return MarketMailBox.Deliver(d.Book, "duo:" + receipt, o.ItemId, q.Count, q.Net, SellerId);
            });
            if (!selling.Ok) { message = selling.Message; return false; }
            try
            {
                if (Service == pair.Left) pair.Settle(receipt, buying, selling);
                else pair.Settle(receipt, selling, buying);
            }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException || ex is OverflowException)
            {
                message = "双人档已变更或暂时无法保存，请重新载入后核对";
                return false;
            }
            message = mine.Receipt;
            return true;
        }
    }

    public sealed partial class M4Game
    {
        internal bool BindAuction(ExchangeSeat seat)
        {
            if (seat != null && (game == null || game.Service != seat.Service || seat.Status != null)) return false;
            CloseAuction();
            AuctionExchange = seat;
            return true;
        }
    }
}
