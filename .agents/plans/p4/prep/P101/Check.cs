using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P54;
using DnfPixel.Progression;

static partial class Check
{
    static CombatConfig config;
    static readonly List<string> log = new List<string> {
        "suite\tseat\tjob\twin\tcase\tdate+08\ttick\tid\tbattleSeed\tshareSeed\tresult\tpaid\tprogress\tmockItems"
    };
    static int checks;
    static void Need(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException(reason);
        ++checks;
    }
    static Guid Id(int suite, int n, int seat = 9) => Guid.ParseExact($"{suite:x8}{n:x16}{seat:x8}", "N");

    sealed class Seat
    {
        internal readonly int Index, Suite;
        internal readonly string Name, Job, Root;
        internal readonly ExpeditionOwner Owner;
        internal readonly Budget Control;
        internal Campaign Game;
        internal Projection Book;
        DateTime day = new DateTime(2026,12,31);
        internal int Wins => Book.Budget.Receipts;
        internal string Path => Game.Service.StorageDescription;
        internal Seat(int suite, string team, int i, int seed, bool early)
        {
            Suite = suite;
            Name = team;
            Index = i;
            Job = team[i] == 'S' ? "swordsman" : "summoner";
            Owner = new ExpeditionOwner(team + i, i == 0 ? "default" : Id(suite, 0, i).ToString("N"));
            Root = team + "/seat" + i;
            var profile = RaidProfiles.Create(new ProgressionCatalog(config), Job, "C");
            profile.seed = seed;
            profile.echo.Wins = profile.echo.Rewarded = 7;
            profile.echo.Found = EchoPattern.All.Select(x => x.Item).ToList();
            var service = ExpeditionFixture.Open(config, Root, Owner, Job, profile);
            Game = new Campaign(config, service.StorageDescription, Job);
            Control = new Budget(Owner.PlayerId, Owner.CharacterId, Job, early, true);
            Book = new Projection(Root + "/mock", Owner, Job, early);
            Need(Game.P.echo.Full && Game.P.echo.Pieces == 7 && Wins == 0 && !Game.Ended, "legacy");
        }
        internal void Reload()
        {
            Game = new Campaign(config, Path, Job);
            var old = Book.State;
            Book = Book.Restart();
            Need(Book.State == old && WinStamp.Current(Game.Service, Owner), "disk replay");
        }
        internal void Log(int n, string label, string result, WinStamp? stamp = null, int tick = 0)
        {
            var b = Book.Budget;
            string date = day.ToString("yyyy-MM-dd");
            log.Add($"{Name}\t{Index}\t{Job}\t{n}\t{label}\t{date}\t{tick}\t{stamp?.Share.Id}\t{stamp?.BattleSeed}\t" +
                $"{stamp?.Share.Seed}\t{result}\t{Wins}\t{b.Progress}\t{string.Join(',',b.Inventory.Select(x=>x.StoneId))}");
        }
        internal void Pay(int n, WinStamp stamp, string source, int ticks, bool fault, ExpeditionLedger authority = null)
        {
            var oldProfile = File.ReadAllBytes(Path);
            Need(Wins == n - 1 && Book.Retain(stamp), "owner or retained stamp");
            var request = stamp.Share;
            var shut = new Budget(Owner.PlayerId, Owner.CharacterId, Job);
            Need(shut.Apply(request, null, _ => throw new Exception()) == "pool_closed" && shut.Receipts == 0, "live pool");
            Need(Control.Apply(request, null, _ => true) == "ok", "control");
            var other = new WinStamp(Owner, request.Id, stamp.BattleSeed + 1, stamp.Ticket);
            Need(!Book.Retain(other) && Book.Apply(other) == "mismatch", "changed seed before payout");
            if (fault)
            {
                var old = Book.State;
                using (Book.Hold()) Need(Book.Apply(stamp, authority, Game.Service) == "write_locked", "must keep pending");
                Log(n, source, "write_locked", stamp, ticks);
                day = day.AddDays(1);
                Reload();
                Need(Book.State == old, "lock changed state");
                var recovered = Book.Restore(request.Id);
                Need(recovered.Equals(stamp), "authority recovery");
                stamp = recovered;
            }
            Need(Book.Apply(stamp, authority, Game.Service) == "ok" && Wins == n, "single apply");
            Log(n, source, "ok", stamp, ticks);
            var previous = Book.State;
            Book = Book.Restart();
            Need(Book.Apply(Book.Restore(request.Id)) == "replay" && previous == Book.State, "lost ACK");
            var b = Book.Budget;
            Need(Control.Progress == b.Progress && Control.Receipts == b.Receipts &&
                Control.Inventory.SequenceEqual(b.Inventory) && b.Sand == 0, "roll vs no-fault control");
            Need(oldProfile.SequenceEqual(File.ReadAllBytes(Path)), "mock projection touched v6");
            Log(n, source, "replay", stamp, ticks);
        }
    }

    static void Solo(Seat seat, int n, int? index)
    {
        var g = seat.Game;
        var visit = Id(seat.Suite, n, seat.Index);
        bool first = !g.Ended, echo = index.HasValue;
        var old = File.ReadAllBytes(seat.Path);
        Need(SoloRun.Enter(g, seat.Owner, index) == null && g.Walking, "closed default");
        var run = SoloRun.Enter(g, seat.Owner, index, true, visit);
        Need(run != null && !run.Confirm().HasValue, "admission");
        if (n < 4)
        {
            for (int t = 0; t < 30000 && g.Running; t++) g.Tick(default);
            Need(g.Defeated && !run.Confirm().HasValue && old.SequenceEqual(File.ReadAllBytes(seat.Path)), "idle failure");
            seat.Log(n, echo ? "echo" : "trial", "failed");
            g.Retry();
            Need(g.Running && !run.Confirm().HasValue, "retry");
        }
        int ticks = 0, stages = 0;
        var pilot = new EchoPilot();
        void Play()
        {
            while (g.Running && ticks < 30000)
            {
                if (echo) g.Tick(pilot.Read(g, ticks));
                else
                {
                    stages |= 1 << g.Trial.Step;
                    g.Tick(RaidPilot.Next(g.Trial.Sample, 0).Combat);
                }
                ticks++;
            }
        }
        if (echo && n == 4)
        {
            using (Projection.Block(seat.Path)) Play();
            var receipt = g.Echo.Victory;
            Need(g.EchoPending && receipt != null && !run.Confirm().HasValue && old.SequenceEqual(File.ReadAllBytes(seat.Path)),
                "blocked echo");
            seat.Log(n, "echo", "profile_locked", tick:ticks);
            g.Confirm();
            Need(g.Echo.Victory == receipt && g.P.echo.Wins == receipt.Number, "echo rerolled");
        }
        else Play();
        Need(g.Cleared && (echo || stages == 63), $"{seat.Name}/{seat.Index}/{n} {ticks}: {g.Message}");
        if (!echo && first)
        {
            var key = g.Trial.PendingEndingId;
            using (Projection.Block(seat.Path)) Need(!run.Confirm().HasValue, "blocked trial");
            Need(g.Pending && !g.Ended && key != null && g.Trial.PendingEndingId == key, "ending retry");
            seat.Log(n, "trial", "profile_locked", tick:ticks);
        }
        if (!echo && !first) Need(g.Trial.PendingEndingId == null, "no second first win");
        var stamp = run.Confirm();
        Need(stamp.HasValue && run.Confirm().Equals(stamp), "confirmed once");
        if (echo)
        {
            Need(g.P.echo.Pieces == 7 && g.Echo.Victory.Seed == stamp.Value.Share.Seed, "full patterns");
            g.Confirm();
        }
        else Need(g.Ended && (first || old.SequenceEqual(File.ReadAllBytes(seat.Path))), "trial profile");
        Need(g.Walking, "return");
        seat.Pay(n, stamp.Value, echo ? "echo:" + index : first ? "trial:first" : "trial:again", ticks, n >= 4);
        seat.Reload();
    }
}
