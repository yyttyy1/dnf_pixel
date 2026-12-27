using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A small projected shelf, never a save image. Only the next pending letter is
    // needed for single claims; the full mailbox remains on its owner's service.
    internal sealed class ExchangeCard
    {
        internal readonly ExchangeOp Op;
        internal readonly string Key, Item, Name, Seller, Reason;
        internal readonly int Count, Limit, Owned;
        internal readonly long Unit, MaxPrice;
        internal readonly bool Npc;

        internal ExchangeCard(ExchangeOp op, AuctionRow row)
        {
            Op = op; Key = row.Id; Item = row.ItemId; Name = row.Name; Seller = row.SellerName;
            Count = row.Count; Limit = row.Limit; Owned = row.Owned; Unit = row.Unit; MaxPrice = row.MaxPrice;
            Reason = row.Reason; Npc = row.NpcSeller;
        }

        internal ExchangeCard(MarketMail mail, string name)
        {
            Op = ExchangeOp.Claim; Key = mail.Id; Item = mail.ItemId; Name = name; Seller = mail.Buyer;
            Count = Limit = mail.Count; Unit = mail.Gold; Reason = "";
        }

        internal ExchangeCard(BinaryReader r)
        {
            Op = (ExchangeOp)r.ReadByte(); Key = r.ReadString(); Item = r.ReadString(); Name = r.ReadString();
            Seller = r.ReadString(); Reason = r.ReadString(); Count = r.ReadInt32(); Limit = r.ReadInt32();
            Owned = r.ReadInt32(); Unit = r.ReadInt64(); MaxPrice = r.ReadInt64(); Npc = r.ReadBoolean();
            if (Op > ExchangeOp.Claim || Count < 0 || Limit < 0 || Limit > Count || Unit <= 0) throw new InvalidDataException();
        }

        internal void Write(BinaryWriter w)
        {
            w.Write((byte)Op); w.Write(Key); w.Write(Item); w.Write(Name); w.Write(Seller); w.Write(Reason);
            w.Write(Count); w.Write(Limit); w.Write(Owned); w.Write(Unit); w.Write(MaxPrice); w.Write(Npc);
        }
    }

    internal sealed partial class ExchangeSeat
    {
        internal const string Request = "AX1:", Response = "AR1:";

        // Route only the matched frame in a lobby's receive loop. A reconnect must be
        // routed to the same preassigned seat; the sender cannot specify a seat index.
        internal bool Reply(string frame, out string response)
        {
            response = null;
            if (frame == null || !frame.StartsWith(Request, StringComparison.Ordinal) || frame.Length > Request.Length + 2048)
                return false;
            string packet = frame.Substring(Request.Length);
            ExchangeCommand command;
            try { command = packet.Length == 0 ? null : ExchangeCommand.Parse(packet); }
            catch (Exception ex) when (ex is IOException || ex is FormatException || ex is ArgumentException || ex is InvalidDataException)
            { return false; }
            lock (pair.Left)
            lock (pair.Right)
            {
                if (Status != null || command != null && command.Scope != Scope) return false;
                string message;
                bool ok = command == null ? Open(out message) : Apply(command, out message);
                var p = Service.Profile;
                var page = new AuctionBook(Service, this);
                var cards = new List<ExchangeCard>();
                if (page.IsOpen)
                {
                    foreach (var row in page.Shelf) cards.Add(new ExchangeCard(ExchangeOp.Buy, row));
                    foreach (var row in page.Materials) cards.Add(new ExchangeCard(ExchangeOp.Post, row));
                    foreach (var row in page.Orders.Where(x => x.SellerId == SellerId)) cards.Add(new ExchangeCard(ExchangeOp.Cancel, row));
                    var mail = p.market.Mails.Find(x => !x.Claimed);
                    if (mail != null) cards.Add(new ExchangeCard(mail, Service.Catalog.Item(mail.ItemId).name));
                }
                response = Response + ExchangeFormat.Write(w => {
                    w.Write(packet); w.Write(ok); w.Write(message ?? ""); w.Write(Scope); w.Write(SellerId);
                    w.Write(p.market.Revision); w.Write(peer.Profile.market.Revision); w.Write(p.gold);
                    w.Write(page.Round); w.Write(page.WinsLeft); w.Write(MarketMailBox.Pending(p));
                    w.Write(cards.Count);
                    foreach (var card in cards) card.Write(w);
                });
                return response.Length <= LanPeer.MaxBytes;
            }
        }
    }

    // One outstanding confirmed request. Preserve this object across disconnects or
    // restore Pending after a restart. Never reinterpret the request on a newer shelf.
    internal sealed class ExchangeGuest
    {
        public string Pending { get; private set; }
        public string Seller { get; private set; }
        public string Message { get; private set; }
        public bool Accepted { get; private set; }
        public long Gold { get; private set; }
        public long Round { get; private set; }
        public int WinsLeft { get; private set; }
        public int Unclaimed { get; private set; }
        internal IReadOnlyList<ExchangeCard> Cards { get; private set; } = Array.Empty<ExchangeCard>();
        string scope;
        long revision, peerRevision;

        internal ExchangeGuest(string pending = "")
        {
            Pending = pending;
            if (pending != "") scope = ExchangeCommand.Parse(pending).Scope;
        }

        internal bool Confirm(ExchangeCard card, int count, long unit)
        {
            if (Pending != "" || card == null || !Cards.Contains(card) || card.Reason != "" || count < 1 || count > card.Limit ||
                (card.Op == ExchangeOp.Post ? unit < 1 || unit > card.MaxPrice : unit != card.Unit) ||
                ((card.Op == ExchangeOp.Claim || card.Op == ExchangeOp.Cancel) && count != card.Count)) return false;
            Pending = new ExchangeCommand { Scope = scope, Revision = revision, PeerRevision = peerRevision, Op = card.Op,
                Key = card.Key, Item = card.Item, Count = count, Unit = unit }.Encode();
            Accepted = false;
            return true;
        }

        internal bool Retry(LanPeer connection) => connection.Send(ExchangeSeat.Request + Pending);

        internal bool Receive(string frame)
        {
            if (frame == null || frame.Length > LanPeer.MaxBytes || !frame.StartsWith(ExchangeSeat.Response, StringComparison.Ordinal))
                return false;
            try
            {
                var view = ExchangeFormat.Read(frame.Substring(ExchangeSeat.Response.Length), r => {
                    var x = new ExchangeGuest { Pending = r.ReadString(), Accepted = r.ReadBoolean(), Message = r.ReadString(),
                        scope = r.ReadString(), Seller = r.ReadString(), revision = r.ReadInt64(), peerRevision = r.ReadInt64(),
                        Gold = r.ReadInt64(), Round = r.ReadInt64(), WinsLeft = r.ReadInt32(), Unclaimed = r.ReadInt32() };
                    int count = r.ReadInt32();
                    if (count < 0 || count > 32) throw new InvalidDataException();
                    var cards = new ExchangeCard[count];
                    for (int i = 0; i < count; ++i) cards[i] = new ExchangeCard(r);
                    x.Cards = Array.AsReadOnly(cards);
                    return x;
                });
                if (view.Pending != Pending || scope != null && view.scope != scope || view.revision < revision ||
                    view.peerRevision < peerRevision) return false;
                scope = view.scope; Seller = view.Seller; Message = view.Message; Accepted = view.Accepted;
                revision = view.revision; peerRevision = view.peerRevision; Cards = view.Cards;
                Gold = view.Gold; Round = view.Round; WinsLeft = view.WinsLeft; Unclaimed = view.Unclaimed;
                Pending = "";
                return true;
            }
            catch (Exception ex) when (ex is IOException || ex is FormatException || ex is ArgumentException || ex is InvalidDataException)
            { return false; }
        }
    }
}
