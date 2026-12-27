using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // Host-only state in the seller's v7 book. Ordinary auction settlement must never
    // buy these orders. Their material has already left the bag.
    internal sealed class ExchangeEscrow
    {
        internal string Last = "", Receipt = "";
        internal readonly List<MarketOrder> Orders = new List<MarketOrder>();

        internal string Encode() => ExchangeFormat.Write(w => {
            w.Write(Last);
            w.Write(Receipt);
            w.Write(Orders.Count);
            foreach (var o in Orders)
            {
                w.Write(o.Id);
                w.Write(o.ItemId);
                w.Write(o.Count);
                w.Write(o.UnitPrice);
            }
        });

        internal static ExchangeEscrow Load(MarketBook book)
        {
            if (book.Exchange.Length == 0) return new ExchangeEscrow();
            return ExchangeFormat.Read(book.Exchange, r => {
                var state = new ExchangeEscrow { Last = r.ReadString(), Receipt = r.ReadString() };
                if (state.Last.Length > 2048 || state.Receipt.Length > 180 || (state.Last == "") != (state.Receipt == ""))
                    throw new InvalidDataException("拍卖行回单无效");
                if (state.Last != "" && ExchangeCommand.Parse(state.Last).Revision >= book.Revision)
                    throw new InvalidDataException("拍卖行回单超前");
                int count = r.ReadInt32();
                if (count < 0 || count > AuctionBook.OrderLimit - book.Orders.Count)
                    throw new InvalidDataException("寄售栏数量无效");
                for (int i = 0; i < count; i++)
                {
                    var o = new MarketOrder { Id = r.ReadInt64(), ItemId = r.ReadString(), Count = r.ReadInt32(), UnitPrice = r.ReadInt64() };
                    if (o.Id < 1 || o.Id > book.Revision || state.Orders.Any(a => a.Id == o.Id) ||
                        o.Count < 1 || o.Count > 9999 || o.UnitPrice < 1 || o.UnitPrice > 2 * MarketEconomy.ConsignUnit(o.ItemId))
                        throw new InvalidDataException("联机托管单无效");
                    state.Orders.Add(o);
                }
                return state;
            });
        }
    }

    // Binary fields are length-delimited; no role name can become a command separator.
    internal static class ExchangeFormat
    {
        static readonly Encoding Utf8 = new UTF8Encoding(false, true);
        internal static string Write(Action<BinaryWriter> write)
        {
            using var bytes = new MemoryStream();
            using var writer = new BinaryWriter(bytes, Utf8, true);
            writer.Write((byte)1);
            write(writer);
            writer.Flush();
            return Convert.ToBase64String(bytes.ToArray());
        }

        internal static T Read<T>(string packet, Func<BinaryReader, T> read)
        {
            using var bytes = new MemoryStream(Convert.FromBase64String(packet), false);
            using var reader = new BinaryReader(bytes, Utf8);
            if (reader.ReadByte() != 1) throw new InvalidDataException("拍卖行版本不匹配");
            var result = read(reader);
            if (bytes.Position != bytes.Length) throw new InvalidDataException("拍卖行记录不完整");
            return result;
        }
    }

    internal enum ExchangeOp : byte { Post, Cancel, Buy, Claim }

    // Both displayed revisions must still match. A sequence is scoped to a role and
    // a particular pair of profiles, even if the same role names are reused later.
    internal sealed class ExchangeCommand
    {
        internal string Scope, Key, Item;
        internal long Revision, PeerRevision, Unit;
        internal ExchangeOp Op;
        internal int Count;

        internal string Encode() => ExchangeFormat.Write(w => {
            w.Write(Scope);
            w.Write(Revision);
            w.Write(PeerRevision);
            w.Write((byte)Op);
            w.Write(Key);
            w.Write(Item);
            w.Write(Count);
            w.Write(Unit);
        });

        internal static ExchangeCommand Parse(string packet)
        {
            if (string.IsNullOrEmpty(packet) || packet.Length > 2048) throw new InvalidDataException();
            var command = ExchangeFormat.Read(packet, r => new ExchangeCommand {
                Scope = r.ReadString(), Revision = r.ReadInt64(), PeerRevision = r.ReadInt64(),
                Op = (ExchangeOp)r.ReadByte(), Key = r.ReadString(), Item = r.ReadString(),
                Count = r.ReadInt32(), Unit = r.ReadInt64()
            });
            if (command.Encode() != packet || command.Op > ExchangeOp.Claim || command.Revision < 0 ||
                command.PeerRevision < 0 || command.Count < 1 || command.Count > 9999 || command.Unit < 1 ||
                command.Key.Length > 128 || command.Item.Length > 96) throw new InvalidDataException();
            return command;
        }
    }
}
