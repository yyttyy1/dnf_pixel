using System;
using System.IO;
using System.Linq;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.Progression;
using M4.SoloTrial;

static partial class Check
{
    static void Pair(Seat[] team, int n)
    {
        const string version = "J30";
        int host = (n - 1) % 2;
        var owners = team.Select(x => x.Owner).ToArray();
        var run = Id(team[0].Suite, n);
        string id = run.ToString("N"), root = team[host].Root + "/host";
        // Alternate hosts; reuse each host's battle seed across distinct runs.
        ulong seed = 0x8100000000000000UL + (uint)(team[0].Suite * 2 + host);
        var ledger = new ExpeditionLedger(root);
        var roster = new RaidBuildSeat[2];
        var old = team.Select(s => File.ReadAllBytes(s.Path)).ToArray();
        var first = team.Select(s => !s.Game.Ended).ToArray();
        WinStamp[] stamps;
        int tick;
        using (var gate = new RaidBuildLock(new ProgressionCatalog(config), version, id))
        {
            foreach (int i in new[]{host, 1-host})
            {
                Need(gate.TryEnter(i, owners[i].PlayerId, version, team[i].Game.P, out roster[i], out var why), why);
                Need(gate.BindLocal(i, team[i].Game.Service), "bind");
            }
            Need(gate.Seal(2), "freeze");
            if (n == 1)
            {
                var failed = new PairRun(config, Id(team[0].Suite, 888), seed, owners, roster);
                for (int t = 0; t < 6000 && failed.Frame.State == TrialState.Fighting; t++) failed.Step(default, default);
                Need(failed.Frame.State == TrialState.Failed && failed.Publish(ledger, true) == null, "idle loss");
                foreach (var s in team) s.Log(0, "pair:idle", "no_stamp");
            }
            var pair = new PairRun(config, run, seed, owners, roster);
            var practice = n == 1 ? new PairRun(config, Id(team[0].Suite, 999), seed, owners, roster, practice:true) : null;
            Need(pair.Publish(ledger, true) == null, "no active payout");
            int seen = 0;
            var f = pair.Frame;
            while (f.State == TrialState.Fighting && f.Elapsed < 8000)
            {
                seen |= 1 << f.Step;
                var a = RaidPilot.Next(f,0);
                var b = RaidPilot.Next(f,1);
                pair.Step(a, b);
                practice?.Step(a, b);
                f = pair.Frame;
            }
            tick = f.Elapsed;
            Need(seen == 63 && f.State == TrialState.Cleared && f.Seats.All(x => x.CoreDamage > 0),
                $"{team[0].Name}/{n} raid failure {seen} {f.Failure}");
            if (practice != null)
            {
                Need(practice.Frame.State == TrialState.Cleared && practice.Publish(ledger,true) == null &&
                    !Directory.Exists(root), "practice victory must not publish");
                foreach (var s in team) s.Log(0, "pair:practice", "no_stamp", tick:tick);
            }
            Need(pair.Publish(ledger) == null, "pair default open");
            stamps = pair.Publish(ledger, true);
            Need(stamps != null && stamps.SequenceEqual(pair.Publish(ledger, true)), "two durable tickets");
            Need(stamps[0].Share.Seed != stamps[1].Share.Seed && stamps.All(s => s.Share.Id == id &&
                s.BattleSeed == unchecked((long)seed)), "seed binding");
            for (int i = 0; i < 2; ++i)
            {
                var s = team[i];
                Need(s.Book.Retain(stamps[i]) && !s.Book.Retain(stamps[1-i]), "pair stamp");
                Need(s.Book.Apply(stamps[i], ledger, s.Game.Service) == "unconfirmed" && s.Wins == n-1, "premature share");
                Need(!PairRun.Confirm(stamps[i], ledger, owners[i], s.Game.Service, stamps[i].Ticket, out var blocked) &&
                    blocked == ExpeditionClaim.Retry, "active service");
            }
        }
        foreach (int i in new[]{host, 1-host})
        {
            var s = team[i];
            ledger = new ExpeditionLedger(root);
            s.Reload();
            var stamp = s.Book.Restore(id);
            var ticket = ledger.Pending(id, owners[i]);
            Need(ticket == stamp.Ticket && stamp.Equals(stamps[i]), "restored pending");
            bool Resume(string supplied, out ExpeditionClaim result) => PairRun.Confirm(stamp, ledger, s.Owner,
                s.Game.Service, supplied, out result);
            Need(!Resume(stamps[1-i].Ticket, out _) && !ledger.Acknowledge(s.Owner, stamps[1-i].Ticket), "wrong owner");
            if (n > 1 && (n != 6 || s.Name.EndsWith("-pair")))
            {
                var previous = s.Book.Restore(Id(s.Suite, n-1).ToString("N"));
                Need(!Resume(previous.Ticket, out _) && s.Book.Apply(previous) == "replay", "late run");
            }
            if (first[i])
            {
                using (Projection.Block(s.Path)) Need(!Resume(ticket, out var wait) && wait == ExpeditionClaim.Retry,
                    "blocked personal claim");
                Need(ledger.Pending(id,s.Owner) == ticket && old[i].SequenceEqual(File.ReadAllBytes(s.Path)), "lost ticket");
                s.Log(n, "pair:first", "profile_locked", stamp, tick);
            }
            Need(Resume(ticket, out var claim) && claim == (first[i] ? ExpeditionClaim.FirstWin : ExpeditionClaim.AlreadyCompleted),
                "claim outcome");
            if (!first[i]) Need(old[i].SequenceEqual(File.ReadAllBytes(s.Path)), "reissued first win");
            var keys = s.Game.P.world.claimedWorldRewards.Where(k => k.StartsWith("expedition.v1.")).ToArray();
            Need(s.Game.Ended && (s.Name.EndsWith("-pair") ? keys.Length == 1 : keys.Length == 0), "ending key");
            s.Pay(n, stamp, $"pair:h{host}:{claim}", tick, i != host || n % 6 == 0, ledger);
            ledger = new ExpeditionLedger(root);
            Need(ledger.Pending(id, s.Owner) == ticket && Resume(ticket, out var replay) && replay == ExpeditionClaim.AlreadyCompleted &&
                s.Book.Apply(stamp) == "replay", "restart before ACK");
            Need(ledger.Acknowledge(s.Owner, ticket) && !ledger.Undelivered(s.Owner).Any(), "ack");
            if (i == host) Need(ledger.Pending(id, owners[1-i]) == stamps[1-i].Ticket, "guest lost after host ack");
        }
    }
}
