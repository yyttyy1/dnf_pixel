using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;

sealed partial class Replay
{
    const string Commit = "J29:ExpeditionSettlement.CommitPair", Resume = "J29:ExpeditionSettlement.Resume",
        Confirm = "J29:ExpeditionSettlement.TryConfirm", Pending = "P15:ExpeditionLedger.Pending";
    static string Hash(string text) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    static FileStream Block(string file) => new FileStream(file, FileMode.CreateNew, FileAccess.Write,
        FileShare.None, 1, FileOptions.DeleteOnClose);

    // Comparing the remaining v6 payload also catches changes to equipment, money and world state.
    void VerifyFirst(int seat, string ticket, string before)
    {
        var p = SaveEnvelope.Decode(Disk(seat), out int version, out _);
        string key = ExpeditionReceipt.Read(ticket).ClaimKey;
        trace.Observe(seat, "reload", "single-first-and-ending", true, version == 6 &&
            p.world.claimedWorldRewards.Count(x => x.StartsWith("expedition.v1.", StringComparison.Ordinal)) == 1 &&
            p.world.claimedWorldRewards.Remove(key) && p.world.worldFlags.Remove(TrialGate.CompletionFlag) &&
            ProfileCodec.Encode(p) == before, "P15:ExpeditionPayout.Claim");
    }

    void Awards()
    {
        const string run = "first";
        string a = Disk(h), b = Disk(g);
        var before = profiles.Select(s => ProfileCodec.Encode(s.Profile)).ToArray();
        var book = new ExpeditionLedger(Journal);
        if (issue == "before-win")
        {
            using (Block(Journal))
            {
                bool won = ExpeditionSettlement.CommitPair(book, run, false, true, owners, out var result);
                trace.Observe(h, "commit", "write-locked", true, !won && result == null, Commit);
            }
            book = new ExpeditionLedger(Journal);
            trace.Observe(g, "restart", "no-invented-award", true, owners.All(o => !book.Undelivered(o).Any()) &&
                a == Disk(h) && b == Disk(g), Pending);
            // A new authoritative win is required after a restart without a durable record.
            trace.Observe(h, "restart", "loss-and-practice", true,
                !ExpeditionSettlement.CommitPair(book, run, false, false, owners, out _) &&
                !ExpeditionSettlement.CommitPair(book, run, true, true, owners, out _) && !Directory.Exists(Journal), Commit);
        }
        string current = issue == "before-win" ? "next" : run;
        trace.Observe(h, "commit", "pair", true, ExpeditionSettlement.CommitPair(book, current, false, true, owners, out var pair), Commit);
        var rows = File.ReadAllLines(Directory.GetFiles(Journal, "*.win").Single());
        trace.Observe(h, "commit", "durable-seat-order", true, rows.Length == 3 && rows[0] == pair[0] && rows[1] == pair[1] &&
            rows[2] == Hash(rows[0] + "\n" + rows[1]) && a == Disk(h) && b == Disk(g), Commit);
        if (issue == "owner")
        {
            trace.Observe(g, "claim", "peer-ticket", ExpeditionClaim.Rejected,
                ExpeditionSettlement.Resume(profiles[g], owners[g], pair[h], book.Confirms), Resume);
            trace.Observe(g, "claim", "peer-file", ExpeditionClaim.Rejected,
                ExpeditionSettlement.Resume(profiles[h], owners[g], pair[g], book.Confirms), Resume);
            trace.Observe(g, "ack", "before-save", false, ExpeditionSettlement.TryConfirm(profiles[g],
                owners[g].PlayerId, current, pair[g], ExpeditionClaim.AlreadyCompleted, out _), Confirm);
            trace.Observe(g, "ack", "peer-ticket", false, book.Acknowledge(owners[g], pair[h]), "P15:ExpeditionLedger.Acknowledge");
            trace.Observe(h, "claim", "unchanged", true, a == Disk(h) && b == Disk(g) &&
                !Directory.EnumerateFiles(Journal, "*.ack").Any(), Resume);
        }
        foreach (int i in new[] { h, g })
        {
            if (issue == "after-win" && i == g)
            {
                book = new ExpeditionLedger(Journal);
                profiles[g] = Reload(g);
                trace.Observe(g, "restart", "only-unconfirmed", true, !book.Undelivered(owners[h]).Any() &&
                    book.Undelivered(owners[g]).Single() == pair[g] && !ExpeditionSettlement.CommitPair(book, current,
                    false, true, owners, out var again) && again == null, Pending);
                using (Block(profiles[g].StorageDescription + ".writer"))
                    trace.Observe(g, "claim", "write-locked", ExpeditionClaim.Retry,
                        ExpeditionSettlement.Resume(profiles[g], owners[g], pair[g], book.Confirms), Resume);
                trace.Observe(g, "claim", "pending", true, b == Disk(g) && book.Pending(current, owners[g]) == pair[g], Pending);
            }
            var result = ExpeditionSettlement.Resume(profiles[i], owners[i], pair[i], book.Confirms);
            trace.Observe(i, "claim", "issued", ExpeditionClaim.FirstWin, result, Resume);
            VerifyFirst(i, pair[i], before[i]);
            if (issue == "after-save" && i == g)
            {
                string saved = Disk(g);
                using (Block(Path.Combine(Journal, Hash(pair[g]) + ".ack.writer")))
                    trace.Observe(g, "ack", "write-locked", false, book.Acknowledge(owners[g], pair[g]), "P15:ExpeditionLedger.Acknowledge");
                book = new ExpeditionLedger(Journal);
                profiles[g] = Reload(g);
                string ticket = book.Undelivered(owners[g]).Single();
                trace.Observe(g, "restart", "same-ticket", true, ticket == pair[g], Pending);
                result = ExpeditionSettlement.Resume(profiles[g], owners[g], ticket, book.Confirms);
                trace.Observe(g, "claim", "retransmit", ExpeditionClaim.AlreadyCompleted, result, Resume);
                trace.Observe(g, "claim", "no-rewrite", true, saved == Disk(g), Resume);
            }
            trace.Observe(i, "ack", "first-return", true, ExpeditionSettlement.TryConfirm(profiles[i], owners[i].PlayerId,
                current, pair[i], result, out bool first) && first && book.Acknowledge(owners[i], pair[i]), Confirm);
        }
        if (issue == "reopen")
        {
            book = new ExpeditionLedger(Journal);
            trace.Observe(h, "reopen", "new-run", true, ExpeditionSettlement.CommitPair(book, "again", false, true,
                owners, out var next), Commit);
            foreach (int i in new[] { h, g })
            {
                var s = Reload(i);
                string saved = Disk(i);
                trace.Observe(i, "reopen", "old-run-ack", false, ExpeditionSettlement.TryConfirm(s, owners[i].PlayerId,
                    "again", pair[i], ExpeditionClaim.FirstWin, out _), Confirm);
                var result = ExpeditionSettlement.Resume(s, owners[i], next[i], book.Confirms);
                trace.Observe(i, "reopen", "same-character", ExpeditionClaim.AlreadyCompleted, result, Resume);
                trace.Observe(i, "reopen", "next-return", true, ExpeditionSettlement.TryConfirm(s, owners[i].PlayerId,
                    "again", next[i], result, out bool first) && !first && book.Acknowledge(owners[i], next[i]) && Disk(i) == saved, Confirm);
                VerifyFirst(i, pair[i], before[i]);
            }
        }
        trace.Observe(h, "close", "acks", issue == "reopen" ? 4 : 2, Directory.GetFiles(Journal, "*.ack").Length, Pending);
        trace.Observe(g, "close", "outbox-empty", true, owners.All(o => !book.Undelivered(o).Any()), Pending);
    }
}
