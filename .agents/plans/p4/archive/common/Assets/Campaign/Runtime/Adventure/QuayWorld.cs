using System;
using DnfPixel.Expedition;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class QuayWalk
    {
        internal void LandPair(int seat, int y)
        {
            // QuayWalk.Flood has already indexed the connected component of the six doors.
            foreach (int row in new[] { 224, 140 })
                for (int x = 296; x <= 344; x += 48)
                    if (parent[row*640 + x] == 0) throw new ArgumentException("双人落点未连通");
            if ((uint)seat > 1 || (y != 140 && y != 224)) throw new ArgumentException("席位或落点不符");
            X = 296 + 48*seat; Y = y; Heading = "north";
            PointTo(y == 224 ? QuayMap.Summit : -1);
        }
    }

    internal sealed partial class TownCanvas
    {
        internal sealed class Preview : IDisposable
        {
            internal Texture2D[] Images;
            internal TownWalkV02 Town;
            internal QuayWalk Quay;
            public void Dispose() { Discard(Images); Images = null; }
        }
        Preview staging;

        internal Preview PreloadParty(string map, int seat, bool first)
        {
            if (staging != null) throw new InvalidOperationException();
            staging = new Preview();
            try
            {
                if (map == QuayParty.Pier)
                {
                    staging.Quay = PrepareQuay();
                    staging.Quay.LandPair(seat,224);
                }
                else if (map == QuayParty.Town)
                {
                    staging.Town = PrepareTown(first);
                    staging.Town.ValidateRing();
                }
                else throw new ArgumentException("未知集结地点");
                return staging;
            }
            catch { staging.Dispose(); throw; }
            finally { staging = null; }
        }

        internal void PublishParty(Preview next)
        {
            Discard(pier);
            pier = null;
            if (next.Quay != null) pier = next.Images;
            else { Discard(maps); Array.Copy(next.Images,maps,maps.Length); }
            next.Images = null;
        }
    }

    internal sealed partial class WorldDriver
    {
        internal QuayEndpoint Party { get; private set; }
        internal bool PartyEligible => Free && !game.Pending && game.ReadSummit().Ready;

        internal QuayEndpoint BindParty(TownCanvas canvas, QuayTicket t, Action<QuayTicket,QuayCommand> send)
        {
            if (Party != null || !Free || TravelOpen || AtQuay || game.Pending) return null;
            return Party = new QuayEndpoint(this,canvas,t,send);
        }
        internal void FlushParty()
        {
            Prompt = departure = -1;
            Freeze(); BlockTravelInput();
        }
        internal void PlaceParty(TownCanvas.Preview next, QuaySnapshot snap)
        {
            if (next != null)
            {
                Quay = next.Quay;
                if (next.Town != null) Nav = next.Town;
            }
            if (AtQuay) Quay.LandPair(snap.Ticket.Seat,snap.Y);
            Destination = AtQuay && snap.Y == 224 ? QuayMap.Summit : -1;
            entered = -1; elapsed = 0; arrived = snap.Y == 224 || snap.Y == 602;
            game.StopTracking(); FlushParty(); FaceLanding(snap.Facing == "west" ? -1 : 1);
            game.Message = AtQuay ? "走到北院，两人分别确认开战。" : "已回暮铃镇。";
            if (!AtQuay && snap.FirstWin && game.Ended) SouthGate?.Invoke(true);
        }
        internal void UnbindParty()
        {
            Party = null;
            FlushParty(); UnmarkDoor();
            game.Message = AtQuay ? "队伍已解散。可从南栈桥回镇，或暂停后脱困。" : "已离开队伍。";
        }
    }

    public sealed partial class M4Game
    {
        // Called by the formal session after its own handshake; never reuse a live J22 practice connection.
        internal QuayEndpoint JoinExpedition(QuayTicket t, Action<QuayTicket,QuayCommand> send)
        {
            // F1 may cover a connection already in progress. Keep the local menu open and inputs fenced.
            bool connectedLobby = atlas == AtlasPage.Lobby && expedition?.Active == true && expedition.Seat != null;
            if (atlas != AtlasPage.Closed && atlas != AtlasPage.Lobby || visitPage != VisitPage.Closed ||
                (settingsOpen && !connectedLobby) || PracticeActive || world.Party != null) return null;
            var endpoint = world.BindParty(canvas,t,send);
            if (endpoint != null && atlas == AtlasPage.Lobby) SetAtlas(AtlasPage.Closed);
            return endpoint;
        }
    }
}
