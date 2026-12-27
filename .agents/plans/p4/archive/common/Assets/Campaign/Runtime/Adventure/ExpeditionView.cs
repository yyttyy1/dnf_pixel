using System;
using System.IO;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Text;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // Only a recipient's own map ticket and pending award travel with the common combat frame.
    [Serializable]
    public sealed class ExpeditionView
    {
        public QuaySnapshot Quay;
        public RaidFrame Battle;
        public string Receipt, WorldId, Undelivered;
        public string[] Slots;
        public int Deliveries;

        public bool Send(ExpeditionLink link, QuayCommand command) => link.Request(
            ExpeditionJson<ExpeditionRequest>.Write(new ExpeditionRequest {
                Ticket = Quay.Ticket, Action = ExpeditionAction.Travel, Command = command }));

        public bool RepairBridge(ExpeditionLink link) => Send(link, ExpeditionAction.RepairBridge);

        public bool Recover(ExpeditionLink link, ProgressionService service, ExpeditionOwner owner, ExpeditionSession authority)
        {
            if (!link.Joined || link.WaitingRelease || Quay.Phase != QuayPhase.Lobby || Quay.Ticket.RoomId != link.RoomId ||
                Quay.Ticket.Seat != link.LocalSeat || Quay.Ticket.PlayerId != link.PlayerId || owner?.PlayerId != link.PlayerId) return false;
            var receipt = ExpeditionReceipt.Read(Undelivered);
            if (receipt == null || receipt.Owner.Key != owner.Key) return false;
            bool Check(ExpeditionOwner who, string ticket)
            {
                if (link.Host) return authority?.ConfirmsCarry(who, ticket) == true;
                var copy = FromGuest(link);
                return copy?.Undelivered == ticket && copy.Quay.Ticket.Equals(Quay.Ticket);
            }
            var result = ExpeditionSettlement.Resume(service,owner,Undelivered,Check);
            return ExpeditionSettlement.TryConfirm(service,link.PlayerId,receipt.RunId,Undelivered,result,out _) &&
                Send(link,ExpeditionAction.ConfirmCarry,Undelivered);
        }

        bool Send(ExpeditionLink link, ExpeditionAction action, string receipt = null)
        {
            var request = new ExpeditionRequest { Ticket = Quay.Ticket, Action = action, Receipt = receipt };
            if (action == ExpeditionAction.RepairBridge) request.WorldId = WorldId;
            return link.Request(ExpeditionJson<ExpeditionRequest>.Write(request));
        }

        public static ExpeditionView FromGuest(ExpeditionLink link)
        {
            if (link.Host || !link.Joined || !ExpeditionJson<ExpeditionView>.Read(link.Snapshot, out var v)) return null;
            var ticket = v.Quay.Ticket;
            if (ticket.Seat != link.LocalSeat || ticket.RoomId != link.RoomId || ticket.PlayerId != link.PlayerId ||
                v.Slots == null || v.Slots.Length > 3 || (v.Battle != null &&
                (v.Battle.Seats?.Length != 2 || v.Quay.RunId != link.RunId))) return null;
            return v;
        }

        // Only an accepted, current, recipient-specific host snapshot can be used. If the ACK
        // is lost the same operation is safe to repeat after reloading the local character.
        public ExpeditionClaim Claim(ExpeditionLink link, ProgressionService service, ExpeditionOwner owner,
            ExpeditionSession authority = null)
        {
            if (!link.Joined || link.RunId != Quay.RunId || Quay.Phase != QuayPhase.Settlement ||
                !Quay.Arrived || Quay.Ticket.Seat != link.LocalSeat || owner.PlayerId != link.PlayerId || Quay.Ticket.PlayerId != owner.PlayerId ||
                string.IsNullOrEmpty(Receipt)) return ExpeditionClaim.Rejected;
            var receipt = ExpeditionReceipt.Read(Receipt);
            if (receipt == null || receipt.RunId != link.RunId) return ExpeditionClaim.Rejected;
            return ExpeditionSettlement.Resume(service, owner, Receipt, (who, token) =>
                who.Key == owner.Key && token == Receipt && (link.Host
                    ? authority?.Confirms(who, token) == true : FromGuest(link)?.Receipt == token));
        }

        public bool Confirm(ExpeditionLink link, ProgressionService service, ExpeditionClaim result)
        {
            if (!link.Joined || Quay.Phase != QuayPhase.Settlement || !Quay.Arrived || Quay.Settled ||
                Quay.Ticket.Seat != link.LocalSeat || Quay.Ticket.PlayerId != link.PlayerId || Quay.RunId != link.RunId ||
                !ExpeditionSettlement.TryConfirm(service, link.PlayerId, link.RunId, Receipt, result, out bool first))
                return false;
            return Send(link, first ? ExpeditionAction.ConfirmFirst : ExpeditionAction.ConfirmAgain, Receipt);
        }

        public void Draw(ExpeditionLink link, RaidHudKeys keys, int width, int height, RaidHudCanvas canvas)
        {
            RaidHud.Render(RaidHudAdapter.Project(Battle, Quay.Ticket.Seat, keys, link), width, height, canvas);
        }
    }

    internal enum ExpeditionAction { None, Travel, ConfirmFirst, ConfirmAgain, RepairBridge, ConfirmCarry }

    [Serializable]
    internal sealed class ExpeditionRequest
    {
        public QuayTicket Ticket;
        public QuayCommand Command;
        public ExpeditionAction Action;
        public string Receipt, WorldId, BuildFingerprint;
    }

    internal static class ExpeditionJson<T> where T : class
    {
        static readonly DataContractJsonSerializer Codec = new DataContractJsonSerializer(typeof(T));
        public static string Write(T value)
        {
            using var bytes = new MemoryStream();
            Codec.WriteObject(bytes, value);
            return Encoding.UTF8.GetString(bytes.GetBuffer(), 0, (int)bytes.Length);
        }
        public static bool Read(string text, out T value)
        {
            value = null;
            if (string.IsNullOrEmpty(text)) return false;
            try
            {
                using var bytes = new MemoryStream(Encoding.UTF8.GetBytes(text));
                value = (T)Codec.ReadObject(bytes);
                return value != null;
            }
            catch (Exception ex) when (ex is SerializationException || ex is FormatException ||
                ex is ArgumentException || ex is System.Xml.XmlException || ex is OverflowException) { return false; }
        }
    }
}
