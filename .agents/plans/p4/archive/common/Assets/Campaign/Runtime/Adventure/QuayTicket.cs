using System;

namespace DnfPixel.Expedition
{
    public enum QuayPhase { Lobby, Loading, Committed, Quay, Battle, Settlement, Results, Closed }
    public enum QuayExit { None, Retry, Home, Leave }

    // Transfer identifies a map request; Epoch invalidates outstanding inputs without moving a character.
    [Serializable]
    public struct QuayTicket
    {
        public string RoomId, PlayerId;
        public int Seat;
        public long Transfer, Epoch;

        public QuayTicket(string roomId, string playerId, int seat, long transfer, long epoch)
        {
            RoomId = roomId; PlayerId = playerId; Seat = seat; Transfer = transfer; Epoch = epoch;
        }
    }

    // One recipient, no counterpart town, character details or rejection reasons.
    // Landing changes only on an actual placement. X/Y are that landing, never a walking correction.
    [Serializable]
    public struct QuaySnapshot
    {
        public QuayTicket Ticket;
        public QuayPhase Phase;
        public string MapId, TargetMap, RunId, Facing;
        public int X, Y;
        public long Revision, Landing;
        public bool Ready, PartnerReady, Connected, PartnerConnected, Loaded, Arrived, PartnerArrived;
        public bool InCircle, Confirmed, PartnerConfirmed, FirstWin, Settled, MustReturn;
        public QuayExit Vote;
    }
}
