using System;
using System.IO;
using System.Linq;
using DnfPixel.Progression;
using Pair = DnfPixel.Progression.ProgressionService.TradePair;

namespace DnfPixel.Adventure
{
    // Host state, with one capability per participant. Commands must carry the exact displayed
    // session and offer revision. The connection owner calls Disconnect for either lost seat.
    internal sealed class TradeSession
    {
        internal readonly struct View
        {
            internal readonly string Ticket, Peer, Notice;
            internal readonly bool Closed, Paid, Locked, PeerLocked, Confirmed, PeerConfirmed;
            internal readonly TradeOffer Mine, Theirs;
            internal bool Review => !Closed && Locked && PeerLocked;
            internal View(TradeSession trade, int i)
            {
                Ticket = trade.ticket;
                Peer = i == 0 ? trade.pair.RightId : trade.pair.LeftId;
                Notice = trade.notice;
                Closed = trade.closed;
                Paid = trade.paid;
                Locked = trade.locked[i];
                PeerLocked = trade.locked[1-i];
                Confirmed = trade.confirmed[i];
                PeerConfirmed = trade.confirmed[1-i];
                Mine = trade.offers[i];
                Theirs = trade.offers[1-i];
            }
        }

        internal sealed class Seat
        {
            readonly TradeSession session;
            readonly int index;
            internal ProgressionService Service => index == 0 ? session.pair.Left : session.pair.Right;
            internal Seat(TradeSession owner, int i) { session = owner; index = i; }
            internal View Read() { lock (session.gate) return new View(session, index); }
            internal string Edit(string ticket, TradeOffer next) => session.Change(index, ticket, Step.Edit, next);
            internal string Lock(string ticket) => session.Change(index, ticket, Step.Lock);
            internal string Confirm(string ticket) => session.Change(index, ticket, Step.Confirm);
            internal void Disconnect()
            {
                lock (session.gate) if (!session.closed) session.End(false, "交易已取消，双方钱物未变");
            }
        }

        enum Step { Edit, Lock, Confirm }
        readonly Pair pair;
        readonly object gate = new object();
        readonly string receipt = Guid.NewGuid().ToString("N");
        readonly GameProfile[] original;
        readonly bool[] locked = new bool[2], confirmed = new bool[2];
        readonly TradeOffer[] offers = new TradeOffer[2];
        string ticket = Guid.NewGuid().ToString("N"), notice = "双方分别报价后锁定，再核对并确认";
        bool closed, paid;
        internal readonly Seat Left, Right;

        internal TradeSession(Pair pair)
        {
            this.pair = pair ?? throw new ArgumentNullException(nameof(pair));
            Left = new Seat(this, 0);
            Right = new Seat(this, 1);
            original = new[] { pair.Left.Profile, pair.Right.Profile };
        }

        void Reset(string message)
        {
            locked[0] = locked[1] = confirmed[0] = confirmed[1] = false;
            ticket = Guid.NewGuid().ToString("N");
            notice = message;
        }

        string End(bool success, string message)
        {
            closed = true;
            paid = success;
            if (!success) offers[0] = offers[1] = default;
            Reset(message);
            return success ? null : message;
        }

        MarketQuote Quote(int index)
        {
            var give = offers[index];
            var take = offers[1-index];
            return MarketLedger.Quote(index == 0 ? pair.Left : pair.Right, draft => {
                string reason = give.Check(draft.Profile);
                if (reason != null) return reason;
                if (take.Item != null && !MarketEconomy.ConsignGoods(draft.Profile).Any(g => g.ItemId == take.Item))
                    return "接收方尚未开放这种材料";
                draft.Gold(-give.Coins);
                draft.Gold(take.Coins);
                if (give.Item != null) draft.Material(give.Item, -give.Count);
                if (take.Item != null) draft.Material(take.Item, take.Count);
                return null;
            });
        }

        string Change(int index, string displayed, Step step, TradeOffer next = default)
        {
            lock (gate)
            lock (pair.Left)
            lock (pair.Right)
            {
                if (closed) return "本次交易已结束";
                if (displayed != ticket) return "报价已更新，请重新核对";
                if (pair.Left.Profile != original[0] || pair.Right.Profile != original[1])
                    return End(false, "一方进度已变，交易已取消");
                if (step == Step.Edit)
                {
                    string reason = next.Check(original[index]);
                    if (reason != null) return reason;
                    offers[index] = next;
                    Reset("报价已修改，双方需重新锁定");
                    return null;
                }
                if (offers[0].Empty || offers[1].Empty) return "双方都需放入材料或金币";
                if (offers[0].Equals(offers[1])) return "双方报价完全一致，无需交换";
                if (step == Step.Confirm && (!locked[0] || !locked[1])) return "请先等待双方锁定";
                if (step == Step.Lock && locked[index]) return "已经锁定";
                if (step == Step.Confirm && confirmed[index]) return "已确认，正在等待对方";
                var a = Quote(0);
                var b = Quote(1);
                if (!a.Ok || !b.Ok)
                {
                    Reset(!a.Ok ? a.Message : b.Message);
                    return notice;
                }
                if (step == Step.Lock)
                {
                    locked[index] = true;
                    notice = "等待对方锁定";
                    if (locked[0] && locked[1])
                    {
                        ticket = Guid.NewGuid().ToString("N");
                        notice = "双方已锁定，请核对后确认";
                    }
                    return null;
                }
                confirmed[index] = true;
                if (!confirmed[1-index]) { notice = "等待另一方确认"; return null; }
                try { pair.Settle(receipt, a, b); }
                catch (IOException) { return End(false, "双人档被占用、已更新或写入失败，请重新载入"); }
                catch (UnauthorizedAccessException) { return End(false, "无法写入双人档，请检查目录权限"); }
                return End(true, "交换已完成，双方已保存");
            }
        }
    }
}
