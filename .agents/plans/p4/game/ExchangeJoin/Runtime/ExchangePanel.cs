using System;
using System.Linq;

namespace DnfPixel.Adventure
{
    // Shared host/guest UI model. Cards are never carried over across replies, even
    // when a newly published lot occupies exactly the same row as the previous one.
    internal sealed class ExchangePanel
    {
        internal readonly ExchangeRoom Room;
        internal ExchangeOp Tab { get; private set; } = ExchangeOp.Buy;
        internal ExchangeCard[] Rows { get; private set; } = Array.Empty<ExchangeCard>();
        internal int Index { get; private set; }
        internal int Count { get; private set; }
        internal long Unit { get; private set; }
        internal string Note { get; private set; }
        int version = -1;
        ExchangeCard confirmation;
        internal bool Reviewing => confirmation != null;
        internal ExchangeCard Current => Rows.Length == 0 ? null : Rows[Index];
        internal long Total => Current == null || Tab == ExchangeOp.Cancel ? 0 : Tab == ExchangeOp.Claim ? Unit : checked(Unit * Count);
        internal long Balance => checked(Room.View.Gold + (Tab == ExchangeOp.Claim ? Total : Tab == ExchangeOp.Buy ? -Total : 0));
        internal bool CanSubmit => Room.Ready && !Room.Waiting && Room.Version == version && Current != null &&
            Current.Reason == "" && Count >= 1 && Count <= Current.Limit && (Tab != ExchangeOp.Claim || Room.View.Gold <= long.MaxValue - Unit);

        internal ExchangePanel(ExchangeRoom room) { Room = room; }
        internal void Update()
        {
            if (version == Room.Version) return;
            bool reviewed = Reviewing;
            version = Room.Version;
            Select(Tab, Index);
            Note = reviewed ? "货架已变化，请重新核对。" : Room.Message;
        }
        internal void Select(ExchangeOp op, int index)
        {
            Tab = op;
            Rows = !Room.Ready ? Array.Empty<ExchangeCard>() : Room.View.Cards.Where(c => c.Op == Tab).ToArray();
            Index = Math.Max(0, Math.Min(index, Rows.Length - 1));
            Count = Current == null ? 0 : Tab == ExchangeOp.Cancel || Tab == ExchangeOp.Claim ? Current.Count : 1;
            Unit = Current?.Unit ?? 0;
            confirmation = null;
            Note = null;
        }
        internal void Step(int delta, bool price = false)
        {
            if (Reviewing || Current == null || Current.Limit <= 0) return;
            if (price && Tab == ExchangeOp.Post) Unit = Math.Max(1, Math.Min(Current.MaxPrice, Unit + delta));
            if (!price && (Tab == ExchangeOp.Buy || Tab == ExchangeOp.Post)) Count = Math.Max(1, Math.Min(Current.Limit, Count + delta));
        }
        internal bool Review()
        {
            if (!CanSubmit || Reviewing) return false;
            confirmation = Current;
            return true;
        }
        internal void Back() { confirmation = null; }
        internal bool Confirm()
        {
            var card = confirmation;
            confirmation = null;
            if (!CanSubmit || card != Current) return false;
            bool sent = Room.Submit(card, Count, Unit);
            Update();
            return sent;
        }
    }
}
