using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;

// Test-only additions to the E2 loopback driver. All command attempts travel over its original link.
sealed partial class Driver
{
    static string Hash(string text) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    static string Disk(ProgressionService s) => File.ReadAllText(s.StorageDescription);
    static FileStream Block(string file) => new FileStream(file + ".writer", FileMode.CreateNew,
        FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose);

    static void RestartChecks()
    {
        static void Assert(bool ok)
        {
            if (!ok) throw new InvalidDataException("restart or practice");
        }
        var a = new ExpeditionOwner("s0", "default");
        var b = new ExpeditionOwner("s1", new string('f', 32));
        var seats = new[] { a, b };
        var first = ExpeditionFixture.Open(config, "resume/a", a, "swordsman");
        var next = ExpeditionFixture.Open(config, "resume/b", b, "summoner");
        var outbox = new ExpeditionLedger("resume/book");
        string original = Disk(first), other = Disk(next);
        Assert(!ExpeditionSettlement.CommitPair(outbox, "practice", true, true, seats, out _) &&
            !ExpeditionSettlement.CommitPair(outbox, "loss", false, false, seats, out _) &&
            !Directory.Exists("resume/book") && Disk(first) == original && Disk(next) == other);
        Assert(ExpeditionSettlement.CommitPair(outbox, "end", false, true, seats, out var pair));
        Assert(ExpeditionSettlement.Resume(first, a, pair[0], outbox.Confirms) == ExpeditionClaim.FirstWin &&
            outbox.Acknowledge(a, pair[0]));
        outbox = new ExpeditionLedger("resume/book");
        Assert(!outbox.Undelivered(a).Any() && outbox.Undelivered(b).Single() == pair[1] &&
            !ExpeditionSettlement.CommitPair(outbox, "end", false, true, seats, out var both) && both == null);
        next = ExpeditionFixture.Reload(config, "resume/b", b, "summoner");
        next.SwitchPreset("build_b");
        next.SetBattleActive(true);
        Assert(ExpeditionSettlement.Resume(next, b, pair[1], outbox.Confirms) == ExpeditionClaim.Retry);
        next.SetBattleActive(false);
        Assert(ExpeditionSettlement.Resume(next, b, pair[1], outbox.Confirms) == ExpeditionClaim.FirstWin &&
            next.Profile.activePresetId == "build_b" && !ExpeditionSettlement.TryConfirm(first, b.PlayerId,
                "end", pair[1], ExpeditionClaim.FirstWin, out _));
        next = ExpeditionFixture.Reload(config, "resume/b", b, "summoner");
        Assert(ExpeditionSettlement.TryConfirm(next, b.PlayerId, "end", pair[1], ExpeditionClaim.AlreadyCompleted,
            out bool firstWin) && firstWin && outbox.Acknowledge(b, pair[1]) && !outbox.Undelivered(b).Any());
        Console.WriteLine("PASS restart after one ACK, no active fight payout, preset retained, practice/loss empty");
    }

    void ProbeDelivery()
    {
        string before = Disk(services[0]), peer = Disk(services[1]);
        using (Block(services[0].StorageDescription))
        {
            Check(guest.RepairBridge(G), "enqueue repair under write lock");
            Wait(() => room.Rejected == 3, "blocked world delivery");
            Check(room.SharedRequests == 1 && room.Accepted == 0 && guest.Deliveries == 0 &&
                before == Disk(services[0]) && peer == Disk(services[1]) &&
                services[0].MaterialCount(WorldService.KeyMaterial) == 1, "locked world changed");
        }
        Log("world-lock", 0, "retry");
    }

    void ProbePair(bool initial)
    {
        var rows = File.ReadAllLines(Directory.GetFiles(Journal, "*.win").Single());
        Check(rows.Length == 3 && rows[0] == V(hostSeat).Receipt && rows[1] == V(1-hostSeat).Receipt &&
            rows[2] == Hash(rows[0] + "\n" + rows[1]), "fixed seat order in win");
        Check(owners.All(o => ledger.Pending(H.RunId, o) != null) &&
            !ledger.Acknowledge(owners[0], guest.Receipt) &&
            !guest.Confirm(G, services[0], ExpeditionClaim.AlreadyCompleted) &&
            !guest.Confirm(G, services[1], ExpeditionClaim.FirstWin), "cross-seat or unpersisted ACK");
        if (initial) Check(!guest.Confirm(G, services[1], ExpeditionClaim.AlreadyCompleted), "invented replay ACK");
        for (int i = 0; i < 2; ++i) Log("durable-pair", i, "published");
    }

    void ProbeLocal(int i, bool initial)
    {
        var s = services[i];
        string original = Disk(s), memory = ProfileCodec.Encode(s.Profile);
        using (Block(s.StorageDescription))
        {
            var result = V(i).Claim(links[i], s, owners[i], i == 0 ? room : null);
            Check(result == (initial ? ExpeditionClaim.Retry : ExpeditionClaim.AlreadyCompleted) &&
                Disk(s) == original && ProfileCodec.Encode(s.Profile) == memory &&
                ledger.Pending(H.RunId, owners[i]) == V(i).Receipt && !V(i).Confirm(links[i], s, ExpeditionClaim.Retry),
                "personal locked disk");
            Log("personal-lock", i, result.ToString());
        }
    }

    void VerifySave(int i, string before, string ticket, bool initial)
    {
        var s = services[i];
        var p = SaveEnvelope.Decode(Disk(s), out int v, out _);
        Check(v == 6 && ProfileCodec.Encode(p) == ProfileCodec.Encode(s.Profile), "disk/memory mismatch");
        if (initial)
        {
            Check(p.world.claimedWorldRewards.Remove(ExpeditionReceipt.Read(ticket).ClaimKey) &&
                p.world.worldFlags.Remove(TrialGate.CompletionFlag), "missing first");
        }
        Check(ProfileCodec.Encode(p) == before, "unexpected side effect on build, XP, materials or echo");
    }

    void ProbeAck(string ticket, ExpeditionClaim result)
    {
        string file = Path.Combine(Journal, Hash(ticket) + ".ack"), before = Disk(services[1]);
        using (Block(file))
        {
            Check(guest.Confirm(G, services[1], result), "enqueue locked ACK");
            Wait(() => room.Rejected == 4, "host ACK writer");
            Check(!File.Exists(file) && room.Party.Phase == QuayPhase.Settlement &&
                ledger.Pending(G.RunId, owners[1]) == ticket && guest.Receipt == ticket &&
                Disk(services[1]) == before && !guest.Quay.Settled, "locked ACK lost receipt");
            Log("ack-lock", 1, "retry");
        }
    }
}
