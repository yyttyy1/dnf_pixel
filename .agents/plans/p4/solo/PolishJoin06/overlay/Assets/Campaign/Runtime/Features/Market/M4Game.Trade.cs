using System;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int TradePageRows = 6;
        TradeDesk tradeDesk;
        TradeSession.Seat tradeSeat;
        TradeSession.View tradeView;
        string tradeReviewShown;
        GUIStyle tradeFont;

        // Only a paired campaign may supply a seat. No roster lookup, solo import or guest simulation.
        internal bool BindTrade(TradeSession.Seat seat)
        {
            if (seat == null || seat.Service != game.Service || seat.Read().Closed || tradeSeat != null) return false;
            tradeSeat = seat;
            tradeDesk = new TradeDesk(seat.Service);
            tradeView = seat.Read();
            if (!tradeView.Mine.Empty) tradeDesk.Edit(tradeView.Mine);
            return true;
        }

        void CloseTrade()
        {
            tradeSeat?.Disconnect();
            tradeSeat = null;
            tradeView = default;
            tradeReviewShown = null;
            tradeDesk = null;
        }
        bool TradeBack() => false;

        bool TradeReady()
        {
            if (!game.Walking || world.AtQuay || world.Party != null || world.TravelOpen ||
                (tradeSeat != null && tradeSeat.Service != game.Service))
            {
                CloseTrade();
                return false;
            }
            if (tradeSeat != null)
            {
                var latest = tradeSeat.Read();
                if (latest.Ticket != tradeView.Ticket) tradeDesk.Note = null;
                tradeView = latest;
                return true;
            }
            if (tradeDesk == null || tradeDesk.Service != game.Service || tradeDesk.Owner != game.P)
                tradeDesk = new TradeDesk(game.Service);
            return true;
        }

        void TradeKeys()
        {
            if (!TradeReady()) return;
            var desk = tradeDesk;
            if (tradeView.Closed) return;
            if (tradeView.Review)
            {
                if (keys.IsPressed(BasicAttack)) TradeEdit(tradeView.Mine);
                else if (keys.IsPressed(Interact) && !tradeView.Confirmed) TradeConfirm();
                return;
            }
            if (keys.IsPressed(MoveUp)) desk.Select(desk.Index - 1);
            else if (keys.IsPressed(MoveDown)) desk.Select(desk.Index + 1);
            else if (keys.IsPressed(MoveLeft)) desk.Step(-1);
            else if (keys.IsPressed(MoveRight)) desk.Step(1);
            else if (keys.IsPressed(BasicAttack)) TradeEdit(default);
            else if (keys.IsPressed(Jump) && tradeSeat != null) TradeLock();
            else if (keys.IsPressed(Interact)) TradeAdd();
        }

        void TradeAdd()
        {
            if (tradeDesk.Current.Reason != null) { tradeDesk.Note = tradeDesk.Current.Reason; return; }
            TradeEdit(tradeDesk.Proposed);
        }

        void TradeEdit(TradeOffer next)
        {
            if (tradeSeat != null)
            {
                string issue = tradeSeat.Edit(tradeView.Ticket, next);
                if (issue != null) { tradeDesk.Note = issue; return; }
            }
            tradeDesk.Edit(next);
        }

        void TradeLock()
        {
            if (tradeView.Locked) TradeEdit(tradeView.Mine);
            else tradeDesk.Note = tradeSeat.Lock(tradeView.Ticket);
            Fence();
        }

        void TradeConfirm()
        {
            // Another seat may have locked between the last frame and this key event.
            // The same Interact that was meant to edit must never approve unseen terms.
            if (!tradeView.Review || tradeReviewShown != tradeView.Ticket) return;
            tradeDesk.Note = tradeSeat.Confirm(tradeView.Ticket);
            Fence();
        }

        void TradeText(int x, int y, int w, int h, string text, Color color, int size = 17, bool center = false)
        {
            tradeFont ??= Style(size, color);
            tradeFont.normal.textColor = color;
            tradeFont.fontSize = size;
            tradeFont.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            // Keep exact offers readable, even on a very large legacy balance.
            if (text != null && text.Length > 16 && text.IndexOf(',') >= 0)
            {
                var caption = new GUIContent(text);
                while (tradeFont.fontSize > 11 && tradeFont.CalcSize(caption).x > w) tradeFont.fontSize--;
            }
            Label(x, y, w, text, tradeFont, h);
        }

        bool TradeButton(int x, int y, int w, int h, string text, bool enabled = true, bool selected = false)
        {
            return TownAction(new Rect(x,y,w,h),text,selected,enabled);
        }

        void DrawTrade(Rect area)
        {
            ForgeFill(area, Ink);
            if (!TradeReady()) { Label(20, 180, 850, "请先回到镇上再准备交易。"); return; }
            TradeText(14, 0, 270, 52, "面对面交易  ·  准备报价", Gold, 21);
            if (tradeSeat == null)
                TradeText(297, 0, 582, 52, "单机 · 未连接对方。报价仅供预览，不扣款、不占用物品。", Ivory);
            else
            {
                TradeText(292, 0, 592, 52, "交易对象  ·  " + tradeView.Peer, Ivory);
                if (tradeView.Closed || tradeView.Review) { TradeReview(); return; }
            }
            Panel(6, 54, 284, 334);
            Panel(298, 54, 263, 334);
            Panel(569, 54, 325, 334);
            if (TradeList() || TradeAmount()) return;
            TradeSummary();
            string hint = $"{Key(MoveUp)} / {Key(MoveDown)} 选物    {Key(MoveLeft)} / {Key(MoveRight)} 调量    " +
                $"{Key(BasicAttack)} 清空";
            if (tradeSeat != null) hint = tradeView.Notice + $"    {Key(Jump)} 锁定 / 解锁    离页取消交易";
            TradeText(12, 390, 876, 56, tradeDesk.Note ?? hint, tradeDesk.Note == null ? Ivory : Jade, 17, true);
        }

        bool TradeList()
        {
            var desk = tradeDesk;
            int start = desk.Index / TradePageRows * TradePageRows;
            int last = Math.Min(start + TradePageRows, desk.Rows.Count);
            TradeText(18, 59, 255, 34, "我的背包                       可用", Gold, 18);
            for (int i = start; i < last; ++i)
            {
                var row = desk.Rows[i];
                bool selected = i == desk.Index;
                int y = 96 + (i - start) * 40;
                string count = row.Reason != null ? "锁定" : row.Money ? GoldText.Short(row.Available) :
                    row.Available > 99999 ? "99999+" : row.Available.ToString();
                if (TradeButton(14, y, 268, 37, "", true, selected)) { desk.Select(i); return true; }
                if (!row.Money) ForgeTile(row.Id, 20, y + 4, 29);
                int captionY = y - TownFrames.ButtonTextLift(16);
                TradeText(52, captionY, 155, 37, (selected ? "› " : "") + row.Name, selected ? Gold : Ivory, 16);
                TradeText(row.Money ? 173 : 206, captionY, row.Money ? 106 : 73, 37, count, row.Reason == null ? Jade : ForgeMuted, 16, true);
            }
            TradeText(99, 341 - TownFrames.ButtonTextLift(17), 98, 38, $"{1 + start / TradePageRows} / {1 + (desk.Rows.Count - 1) / TradePageRows}", Ivory, 17, true);
            if (TradeButton(15, 341, 84, 38, "上一页", start > 0)) { desk.Select(start - TradePageRows); return true; }
            if (TradeButton(197, 341, 84, 38, "下一页", last < desk.Rows.Count)) { desk.Select(last); return true; }
            return false;
        }

        bool TradeAmount()
        {
            var desk = tradeDesk;
            var row = desk.Current;
            string Quantity(long value) => row.Money ? GoldText.Format(value) : value.ToString();
            TradeText(313, 61, 233, 36, row.Name, Gold, 20);
            TradeText(313, 100, 233, 32, $"持有   {Quantity(row.Held)}", Ivory);
            TradeText(313, 132, 233, 32, $"可用   {Quantity(row.Available)}", Jade);
            if (row.Reason != null)
            {
                TradeText(313, 183, 233, 104, "锁定 · " + row.Reason, Gold);
                return false;
            }
            TradeText(313, 165, 233, 32, $"报价后余   {Quantity(row.Held - desk.Amount)}", Ivory);
            TradeText(313, 199, 233, 39, $"数量  {Quantity(desk.Amount)}", Jade, 18, true);
            int[] deltas = { -10, -1, 1, 10 };
            for (int i = 0; i < deltas.Length; ++i)
            {
                int d = deltas[i];
                int x = 306 + i * 63;
                bool enabled = d > 0 ? desk.Amount < row.Available : desk.Amount > 1;
                string change = row.Money ? GoldText.Signed(d) : (d > 0 ? "+" : "") + d;
                if (TradeButton(x, 241, 60, 36, "", enabled)) { desk.Step(d); return true; }
                TownFrames.ButtonText(new Rect(x, 241, 60, 36), change, font, 17, enabled ? Ivory : ForgeMuted,
                    TextAnchor.MiddleCenter, dark: !enabled);
            }
            if (TradeButton(309, 282, 117, 36, "最少")) { desk.Set(1); return true; }
            if (TradeButton(431, 282, 118, 36, "最大")) { desk.Set(row.Available); return true; }
            string verb = row.Money ? "设置金币" : desk.Offer.Item != null ? "替换材料报价" : "放入材料";
            if (TradeButton(309, 327, 240, 50, verb, true, true)) { TradeAdd(); return true; }
            return false;
        }

        void TradeSummary()
        {
            var desk = tradeDesk;
            var offer = desk.Offer;
            TradeText(582, 58, 298, 37, "我的报价  ·  一种材料和金币", Gold, 18);
            TradeText(583, 97, 215, 37, offer.Item == null ? "未放入材料" : $"{desk.ItemName(offer.Item)} ×{offer.Count}", Ivory);
            if (TradeButton(802, 97, 79, 37, "撤回", offer.Item != null)) { TradeEdit(new TradeOffer(null, 0, offer.Coins)); return; }
            TradeText(583, 141, 216, 37, $"金币  {GoldText.Format(offer.Coins)}", Jade);
            if (TradeButton(802, 141, 79, 37, "撤回", offer.Coins != 0)) { TradeEdit(new TradeOffer(offer.Item, offer.Count, 0)); return; }
            TradeText(583, 181, 298, 33, $"预计剩余  {GoldText.Format(desk.Owner.gold - offer.Coins)} 金币", Ivory);
            Panel(581, 220, 300, 101);
            if (tradeSeat == null)
            {
                TradeText(590, 226, 282, 35, "对方报价  ·  未连接", Gold, 18);
                TradeText(590, 264, 282, 49, "单机无法锁定或成交。\n离开本页自动清空报价。", Ivory, 16);
                if (TradeButton(581, 327, 300, 50, "清空我的报价", !offer.Empty)) TradeEdit(default);
                return;
            }
            TradeText(590, 225, 282, 30, tradeView.PeerLocked ? "对方已锁定" : "对方报价中", Gold, 18);
            TradeText(590, 255, 282, 60, TradeTerms(tradeView.Theirs), Ivory);
            if (TradeButton(581, 327, 126, 50, "清空", !offer.Empty)) { TradeEdit(default); return; }
            if (TradeButton(715, 327, 166, 50, tradeView.Locked ? "已锁定 · 解锁" : "锁定报价", !offer.Empty)) TradeLock();
        }

        string TradeTerms(TradeOffer offer) => (offer.Item == null ? "无材料" :
            $"{tradeDesk.ItemName(offer.Item)} ×{offer.Count}") + $"\n金币  {GoldText.Format(offer.Coins)}";

        void TradeReview()
        {
            var view = tradeView;
            if (view.Closed && !view.Paid)
            {
                TradeText(24, 144, 852, 90, view.Notice, Gold, 21, true);
                TradeText(24, 237, 852, 60, "请返回后重新发起交易。", Ivory, 18, true);
                return;
            }
            var mine = view.Mine;
            var theirs = view.Theirs;
            var before = tradeDesk.Owner;
            long net = theirs.Coins - mine.Coins;
            Panel(8, 58, 437, 135);
            Panel(455, 58, 437, 135);
            TradeText(26, 65, 395, 37, "我交出  ·  " + (view.Paid ? "已保存" : view.Confirmed ? "已确认" : "已锁定"), Gold, 19);
            TradeText(474, 65, 397, 37, "我收到  ·  " + (view.Paid ? "已保存" : view.PeerConfirmed ? "对方已确认" : "对方已锁定"), Gold, 19);
            TradeText(26, 106, 395, 72, TradeTerms(mine), Ivory, 20);
            TradeText(474, 106, 397, 72, TradeTerms(theirs), Ivory, 20);
            TradeText(24, 199, 850, 42, $"金币净变动  {GoldText.Signed(net)}    余额  {GoldText.Format(before.gold)} → {GoldText.Format(before.gold + net)}", Jade, 19);
            int y = 241;
            void Stack(string item)
            {
                if (item == null) return;
                int count = TradeDesk.Held(before, item);
                int next = count - (mine.Item == item ? mine.Count : 0) + (theirs.Item == item ? theirs.Count : 0);
                TradeText(24, y, 850, 32, $"{tradeDesk.ItemName(item)}    {count} → {next}", Jade);
                y += 32;
            }
            Stack(mine.Item);
            if (theirs.Item != mine.Item) Stack(theirs.Item);
            TradeText(24, 308, 850, 50, tradeDesk.Note ?? view.Notice, Gold, 19, true);
            if (view.Closed) return;
            if (Event.current.type == EventType.Repaint) tradeReviewShown = view.Ticket;
            if (TradeButton(129, 371, 264, 54, $"{Key(BasicAttack)}  修改并解锁")) { TradeEdit(mine); return; }
            if (TradeButton(413, 371, 350, 54, view.Confirmed ? "已确认，等待对方" : "确认交换", !view.Confirmed, true)) TradeConfirm();
        }
    }
}
