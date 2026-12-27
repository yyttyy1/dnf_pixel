#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P102;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal DnfPixel.V20Recover.Recipient SampleRecipient;
    }
}

namespace DnfPixel.V20Recover
{
    internal sealed class Recipient
    {
        readonly string data, roster, file, samples;
        internal readonly ExpeditionOwner Owner;
        internal readonly Campaign Game;
        internal readonly SampleJournal Solo;
        internal Recipient(string root, ExpeditionOwner owner, Campaign game, SampleJournal journal)
        {
            data = SampleJournal.CheckRoot(root);
            Owner = owner;
            Game = game;
            Solo = journal ?? throw new ArgumentNullException(nameof(journal));
            roster = Path.Combine(data, "characters.json");
            file = SampleJournal.CheckRoot(new CharacterRoster(data).SavePath(owner.CharacterId));
            samples = SampleJournal.CheckRoot(Path.Combine(data, "Samples"));
            if (game.SampleRecipient != null || game.InRoom) throw new InvalidOperationException("attach before entry");
            game.SampleRecipient = this;
        }

        internal StoneStore Open() => StoneMigration.FromLegacy(File.ReadAllText(roster), Owner.CharacterId,
            Owner.PlayerId, File.ReadAllText(file), samples:true, directory:samples);

        bool Selected()
        {
            var r = new CharacterRoster(data);
            return !r.Locked && r.Notice == null && r.Selected == Owner.CharacterId &&
                r.Get(r.Selected).ClassId == Game.P.classId && file == Game.Service.StorageDescription &&
                File.ReadAllText(Path.Combine(Path.GetDirectoryName(file), "expedition.id")) == Owner.PlayerId &&
                WinStamp.Current(Game.Service, Owner);
        }

        static string Digest(GameProfile p) => StoneCodec.Hash(ProfileCodec.Encode(p));
        internal bool StageEcho()
        {
            var r = Game.Echo?.Victory;
            if (r == null || EchoRecovery.Capture(Game, Owner, true) == null || !Selected()) return false;
            var p = Game.P.Clone();
            if (p.echo.Record(r) != null) return false;
            string pending = Digest(p);
            return p.echo.Grant(r.Number) == null && Solo.Put(new Intent(FormattableString.Invariant($"echo:{r.Number}"),
                r.Seed, new[] {Owner.Key}, pending, Digest(p), Digest(Game.P), r.Node, r.Target, r.Counter));
        }

        SoloRun trial;
        Guid visit;
        object token;
        internal bool EnterTrial()
        {
            if (!Selected() || Game.InRoom) return false;
            visit = Guid.NewGuid();
            trial = SoloRun.Enter(Game, Owner, null, true, visit);
            token = Game.Trial.P101Visit;
            return trial != null;
        }
        internal bool ConfirmTrial()
        {
            if (!Selected() || Game.Trial.Step != 5 || Game.Trial.BossHp != 0 || !Game.Cleared ||
                !Game.InTrial || visit == Guid.Empty || token == null || Game.Trial.P101Visit != token ||
                (!Game.Ended && Game.Trial.PendingEndingId == null)) return false;
            var p = Game.P.Clone();
            if (!Game.Ended) p.world.worldFlags.Add(M4.SoloTrial.TrialGate.CompletionFlag);
            string id = "trial:" + visit.ToString("N");
            if (!Solo.Put(new Intent(id, p.seed, new[] {Owner.Key}, null, Digest(p)))) return false;
            var stamp = trial.Confirm();
            return stamp.HasValue && stamp.Value.Equals(new WinStamp(Owner, id, p.seed));
        }

        string WithOwner(Func<StoneStore,string> action)
        {
            try
            {
                using var chosen = SampleJournal.Lock(roster);
                if (!Selected()) return "inactive";
                if (Game.InRoom || Game.Service.ActiveAdventures != 0) return "busy";
                using var store = Open();
                return action(store);
            }
            catch (Exception e) when (SampleJournal.Failure(e)) { return "retry"; }
        }

        internal string RecoverSolo(bool settleSamples=true) => WithOwner(store => {
            var state = store.Read();
            // P102 may return a detached empty snapshot if a different process holds the writer.
            // It is not evidence that all of this character's historical intents are unclaimed.
            if (!(store.Status is "new" or "current" or "single_copy" or "recovered")) return store.Status;
            if (state.Locked) return "locked";
            var available = Solo.All().Where(w => w.Seats.SequenceEqual(new[]{Owner.Key}) &&
                !state.Receipts.ContainsKey(SampleBudget.Key(w.Run))).ToArray();
            if (available.Length == 0) return "empty";
            if (available.Length != 1) return "conflict";
            Intent win = available[0];
            if (win.Pending != null && win.Before == Digest(Game.P))
            {
                long number = checked(Game.P.echo.Wins+1);
                if (win.Run != FormattableString.Invariant($"echo:{number}") || win.Seed != EchoReceipt.SeedFor(Game.P, number))
                    return "mismatch";
                var r = new EchoReceipt(number,win.Seed,win.Node,win.Target,win.Counter);
                if (!Game.Service.TryCommitAtomic(p=>p.echo.Record(r)==null && Digest(p)==win.Pending
                    ? null : "unexpected pending",out _)) return "unconfirmed";
            }
            if (Game.P.echo.Pending != null && win.Pending == Digest(Game.P)) Game.Confirm();
            if (Game.EchoPending || win.Granted != Digest(Game.P) || !Selected()) return "unconfirmed";
            if (win.Pending != null ? win.Run != FormattableString.Invariant($"echo:{Game.P.echo.Wins}") ||
                win.Seed != EchoReceipt.SeedFor(Game.P, Game.P.echo.Wins) :
                !win.Run.StartsWith("trial:", StringComparison.Ordinal) || !Game.Ended || win.Seed != Game.P.seed)
                return "mismatch";
            return settleSamples ? SampleBudget.Apply(store, new WinStamp(Owner, win.Run, win.Seed)) : "granted";
        });

        // In this loopback fixture the host outbox is available locally. No new client wire field.
        internal string Carry(ExpeditionSeat seat, ExpeditionLedger host, SampleJournal authority, bool ack=true)
            => WithOwner(store => {
                var view = seat.View;
                string ticket = view?.Undelivered;
                var r = ExpeditionReceipt.Read(ticket);
                if (r == null || r.Owner.Key != Owner.Key || view.Quay.Phase != QuayPhase.Lobby ||
                    !seat.Link.Joined || seat.Link.WaitingRelease || host.IsMirror ||
                    host.Pending(r.RunId, Owner) != ticket) return "unconfirmed";
                var win = authority.Load(authority.PathFor(r.RunId));
                if (win.Seats.Length != 2 || win.Seats[seat.Link.LocalSeat] != Owner.Key) return "mismatch";
                var local = Game.Service;
                var result = ExpeditionSettlement.Resume(local, Owner, ticket, host.Confirms);
                if (!ExpeditionSettlement.TryConfirm(local, Owner.PlayerId, r.RunId, ticket, result, out _))
                    return "unconfirmed";
                string code = SampleBudget.Apply(store, new WinStamp(Owner, r.RunId, win.Seed, ticket));
                if (ack && (code == "ok" || code == "replay") &&
                    !view.Recover(seat.Link, local, Owner, seat.Authority)) return "retry";
                return code;
            });
    }
}
#endif
