using System;
using System.Globalization;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.P54;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace M4.SoloTrial
{
    public sealed partial class TrialGate
    {
        // Build returns clones; ownership must follow this exact ChapterStep instead.
        internal object P101Visit => Active ? visit : null;
    }
}

namespace DnfPixel.P101
{
    // Private authority outbox, never a peer packet. BattleSeed is the value passed to
    // the simulation. J30 reuses it across retries and even different solo visits.
    internal readonly struct WinStamp
    {
        internal readonly Request Share;
        internal readonly long BattleSeed;
        internal readonly string Ticket;

        internal WinStamp(ExpeditionOwner owner, string id, long seed, string ticket = null)
        {
            BattleSeed = seed;
            Ticket = ticket;
            bool echo = id.StartsWith("echo:", StringComparison.Ordinal);
            // Keep the original echo draw. Trial/party visits additionally bind their
            // unique run and permanent seat so a fixed world seed cannot pin the 4th roll.
            ulong state = unchecked((ulong)seed);
            if (!echo)
            {
                foreach (char c in id + "/" + owner.Key)
                {
                    state ^= c;
                    state = DeterministicRng.Next(ref state);
                }
            }
            Share = new Request {
                Id = id, Player = owner.PlayerId, Character = owner.CharacterId, Seed = unchecked((long)state),
                Kind = "win", EventId = Budget.Share, Source = echo ? "echo" : "raid", Cleared = true,
                Manual = true, Formal = true, Confirmed = true, AfterCutover = true
            };
        }

        internal static bool Current(ProgressionService service, ExpeditionOwner owner)
        {
            if (!owner.Matches(service)) return false;
            var disk = new ProfileStorage(service.StorageDescription).Load();
            return disk.Status == ProfileLoadStatus.Current &&
                ProfileCodec.Encode(disk.Profile) == ProfileCodec.Encode(service.Profile);
        }
    }

    // One wrapper per actual admission. An in-room Retry keeps this instance. Neither a
    // loaded completion flag nor a historical EchoLedger.Wins can open a new receipt.
    internal sealed class SoloRun
    {
        readonly Campaign game;
        readonly ExpeditionOwner owner;
        readonly EchoEncounter echo;
        readonly long nextEcho, worldSeed;
        readonly string id;
        readonly bool ended;
        readonly object visitToken;
        WinStamp? confirmed;

        SoloRun(Campaign game, ExpeditionOwner owner, Guid visit)
        {
            this.game = game;
            this.owner = owner;
            worldSeed = game.P.seed;
            ended = game.Ended;
            echo = game.Echo;
            visitToken = game.Trial.P101Visit;
            if (echo != null) nextEcho = checked(game.P.echo.Wins + 1);
            id = echo == null ? "trial:" + visit.ToString("N") : "echo:" + nextEcho.ToString(CultureInfo.InvariantCulture);
        }

        internal static SoloRun Enter(Campaign game, ExpeditionOwner owner, int? echoIndex,
            bool synthetic = false, Guid? testVisit = null)
        {
            if (!synthetic || game == null || owner == null || game.Pending || game.InRoom ||
                testVisit == Guid.Empty || !WinStamp.Current(game.Service, owner)) return null;
            if (!(echoIndex.HasValue ? game.EnterEcho(echoIndex.Value) : game.StartSoloTrial())) return null;
            return new SoloRun(game, owner, testVisit ?? Guid.NewGuid());
        }

        internal WinStamp? Confirm()
        {
            if (confirmed.HasValue) return confirmed;
            if (game.Service.ActiveAdventures != 1 || game.Practice != null || game.P.seed != worldSeed) return null;
            if (echo != null)
            {
                var r = echo.Victory;
                if (game.Echo != echo || !game.Cleared || game.EchoPending || r == null ||
                    r.Number != nextEcho || game.P.echo.Wins != nextEcho || r.Node != EchoLedger.Rooms[echo.Index] ||
                    r.Seed != EchoReceipt.SeedFor(game.P, nextEcho) || !WinStamp.Current(game.Service, owner)) return null;
                confirmed = new WinStamp(owner, id, r.Seed);
            }
            else
            {
                var t = game.Trial;
                if (t.State != TrialState.Cleared || t.BossHp != 0 || t.Step != 5 || t.P101Visit != visitToken ||
                    game.Ended != ended || (!ended && t.PendingEndingId == null)) return null;
                game.Confirm(); // FirstWin writes once; a rematch only returns to town.
                if (!game.Ended || game.InRoom || game.Pending || !WinStamp.Current(game.Service, owner)) return null;
                confirmed = new WinStamp(owner, id, worldSeed);
            }
            return confirmed;
        }
    }
}
