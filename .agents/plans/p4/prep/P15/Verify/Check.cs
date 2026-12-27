using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Expedition.ExpeditionClaim;

static class Check
{
    static int checks;
    static CombatConfig config;
    static readonly string journal = Path.GetFullPath("host");
    static readonly ExpeditionOwner a = new ExpeditionOwner("host", "default");
    static readonly ExpeditionOwner b = new ExpeditionOwner("guest", new string('b', 32));
    static readonly ExpeditionOwner c = new ExpeditionOwner("guest", new string('c', 32));
    static ProgressionService Seat(ExpeditionOwner owner, string test = "main") =>
        ExpeditionFixture.Open(config, Path.Combine(test, owner.PlayerId), owner, owner == b ? "summoner" : "swordsman");
    static string Disk(ProgressionService s) => File.ReadAllText(s.StorageDescription);
    static string Memory(ProgressionService s) => ProfileCodec.Encode(s.Profile);
    static void Need(bool test, string title)
    {
        if (!test) throw new Exception(title);
        checks++;
        File.AppendAllText("checks.tsv", checks + "\tPASS\t" + title + "\n");
    }
    static FileStream Block(string path) => new FileStream(path + ".writer", FileMode.CreateNew,
        FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose);
    static void Paid(ProgressionService s, GameProfile before, string run, ExpeditionOwner owner)
    {
        var expected = before.Clone();
        expected.world.worldFlags.Add(TrialGate.CompletionFlag);
        expected.world.claimedWorldRewards.Add("expedition.v1." + ExpeditionOwner.Encode(run) + "." +
            ExpeditionOwner.Encode(owner.PlayerId) + "." + TrialGate.CompletionFlag);
        var actual = SaveEnvelope.Decode(Disk(s), out int version, out _);
        Need(version == 6 && Memory(s) == ProfileCodec.Encode(expected) && Memory(s) == ProfileCodec.Encode(actual),
            "only receipt and ending may change");
    }
    public static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        using var cases = JsonDocument.Parse(File.ReadAllText("cases.json"));
        var rosters = cases.RootElement.GetProperty("rosters");
        foreach (var run in rosters.EnumerateObject())
        {
            ExpeditionOwner SeatId(string id) => id == "A" ? a : id == "B" ? b : id == "C" ? c : throw new Exception(id);
            var host = SeatId(run.Value.GetProperty("host").GetString());
            var guest = SeatId(run.Value.GetProperty("guest").GetString());
            switch (run.Name)
            {
                case "run1": Interrupted(run.Name, host, guest); break;
                case "run2": Rematch(run.Name, host, guest); break;
                case "run3": ChangedSeat(run.Name, host, guest); break;
                default: throw new Exception("unknown fixture");
            }
        }
        Delivery();
        Faults();
        RetryWindow();
        Console.WriteLine($"P15 PASS {checks} checks");
    }

    static void Interrupted(string run, ExpeditionOwner host, ExpeditionOwner guest)
    {
        var ledger = new ExpeditionLedger(journal);
        var sword = Seat(host);
        var mage = Seat(guest);
        var third = Seat(c);
        var basis = sword.Profile.Clone();
        string oldMage = Disk(mage), oldThird = Disk(third);
        Need(sword.Profile.level == 50 && mage.Profile.level == 50 && mage.Profile.classId == "summoner", "fixture");
        Need(!ledger.RecordVictory(run, true, true, host, guest) && !ledger.RecordVictory(run, false, false, host, guest)
            && !ledger.RecordVictory(run, false, true, guest, c) && !Directory.Exists(journal), "no practice/defeat/duplicate");
        Need(ledger.Pending(run, host) == null && ExpeditionPayout.Claim(sword, host, "fake", ledger.Confirms) == Rejected,
            "no victory on client");
        Need(ledger.RecordVictory(run, false, true, host, guest), "record victory");
        string one = ledger.Pending(run, host), two = ledger.Pending(run, guest);
        Need(one != null && two != null && one != two && !ledger.Acknowledge(host, two), "private tickets");
        Need(ledger.RecordVictory(run, false, true, guest, host) && one == ledger.Pending(run, host)
            && !ledger.RecordVictory(run, false, true, host, c) && ledger.Pending(run, c) == null, "locked roster");
        Need(ExpeditionPayout.Claim(mage, guest, one, ledger.Confirms) == Rejected &&
            ExpeditionPayout.Claim(third, guest, two, ledger.Confirms) == Rejected &&
            ExpeditionPayout.Claim(third, c, two, ledger.Confirms) == Rejected && Disk(third) == oldThird, "wrong character");
        string unissued = new ExpeditionReceipt(run, guest, Guid.NewGuid()).Ticket;
        Need(ExpeditionPayout.Claim(mage, guest, unissued, ledger.Confirms) == Rejected && !ledger.Acknowledge(guest, unissued),
            "plausible but uncommitted");
        Need(ExpeditionPayout.Claim(sword, host, one, ledger.Confirms) == FirstWin, "host first win");
        Paid(sword, basis, run, host);
        string paid = Disk(sword);
        var restored = new ExpeditionLedger(journal);
        sword = Seat(host);
        using (Block(sword.StorageDescription))
            Need(restored.Undelivered(host).Single() == one &&
                ExpeditionPayout.Claim(sword, host, one, restored.Confirms) == AlreadyCompleted && Disk(sword) == paid,
                "lost ACK: no re-save under lock");
        Need(restored.Acknowledge(host, one) && restored.Acknowledge(host, one) && restored.Pending(run, host) == null
            && !restored.Undelivered(host).Any(), "durable duplicate ACK");
        string memory = Memory(mage);
        using (Block(mage.StorageDescription))
            Need(ExpeditionPayout.Claim(mage, guest, two, restored.Confirms) == Retry && Disk(mage) == oldMage
                && Memory(mage) == memory && restored.Pending(run, guest) == two, "client lock: no partial claim");
        mage = Seat(guest);
        mage.SwitchPreset("build_b");
        Need(mage.Profile.activePresetId == "build_b", "new build");
        basis = mage.Profile.Clone();
        restored = new ExpeditionLedger(journal);
        var results = new ExpeditionClaim[2];
        Parallel.For(0, 2, i => results[i] = ExpeditionPayout.Claim(mage, guest, restored.Undelivered(guest).Single(), restored.Confirms));
        Need(results.Count(v => v == FirstWin) == 1 && results.Count(v => v == AlreadyCompleted) == 1, "concurrent personal claim");
        Paid(mage, basis, run, guest);
        Need(restored.Acknowledge(guest, two) && !new ExpeditionLedger(journal).Undelivered(guest).Any() &&
            Disk(Seat(c)) == oldThird && Disk(Seat(host)) == paid, "unwritten disconnect and reload");
        Console.WriteLine("run1: defeat/practice, role isolation, atomic client failure, ACK loss, disconnect, duplicate click, preset retained");
    }

    static void Rematch(string run, ExpeditionOwner host, ExpeditionOwner guest)
    {
        var ledger = new ExpeditionLedger(journal);
        Need(ledger.RecordVictory(run, false, true, guest, host), "host swap");
        foreach (var owner in new[] { host, guest })
        {
            var s = Seat(owner);
            string prior = Disk(s), ticket = ledger.Pending(run, owner);
            Need(ExpeditionPayout.Claim(s, owner, ticket, ledger.Confirms) == AlreadyCompleted &&
                ledger.Acknowledge(owner, ticket) && Disk(s) == prior && ledger.Pending(run, owner) == null,
                "subsequent victory: only acknowledge");
        }
        Console.WriteLine("run2: host swapped, both already completed, 0 extra grants");
    }

    static void ChangedSeat(string run, ExpeditionOwner host, ExpeditionOwner guest)
    {
        var ledger = new ExpeditionLedger(journal);
        string oldB = Disk(Seat(b));
        Need(ledger.RecordVictory(run, false, true, host, guest) && ledger.Pending(run, b) == null, "switched character");
        var s = Seat(guest);
        var before = s.Profile.Clone();
        string ticket = ledger.Pending(run, guest);
        Need(ExpeditionPayout.Claim(s, guest, ticket, ledger.Confirms) == FirstWin && Disk(Seat(b)) == oldB, "C independent");
        Paid(s, before, run, guest);
        Need(ledger.Acknowledge(guest, ticket), "new character ACK");
        Console.WriteLine("run3: guest B -> C, independent first win, B unchanged");
    }

    static void Delivery()
    {
        foreach (var owner in new[] { a, b })
        {
            string which = owner == a ? "bridge" : "clock";
            var other = owner == a ? b : a;
            var world = Seat(owner, which);
            var peer = Seat(other, which);
            string oldWorld = Disk(world), oldPeer = Disk(peer);
            var practice = new ExpeditionDelivery(world, owner, true, a, b);
            var delivery = new ExpeditionDelivery(world, owner, false, a, b);
            var id = delivery.WorldId;
            Need(practice.Submit(owner, id, which) == WorldCode.NotFound && delivery.Submit(c, id, which) == WorldCode.NotFound
                && delivery.Submit(owner, "wrong-world", which) == WorldCode.NotFound &&
                delivery.Submit(other, id, "drop") == WorldCode.NotFound && Disk(world) == oldWorld, "delivery authority");
            using (Block(world.StorageDescription))
                Need(delivery.Submit(other, id, which) == WorldCode.SaveFailed && Disk(world) == oldWorld &&
                    world.MaterialCount(WorldService.KeyMaterial) == 1, "delivery atomic rollback");
            var outcomes = new WorldCode[2];
            Parallel.Invoke(() => outcomes[0] = delivery.Submit(owner, id, which),
                () => outcomes[1] = delivery.Submit(other, id, which));
            Need(outcomes.Count(x => x == WorldCode.Ok) == 1 && outcomes.Count(x => x == WorldCode.DuplicateRequest) == 1,
                "simultaneous delivery");
            world = Seat(owner, which);
            Need(world.Profile.world.landmarkChoice == which && world.MaterialCount(WorldService.KeyMaterial) == 0 &&
                world.Profile.world.worldFlags.Contains("world.choice." + which) && Disk(peer) == oldPeer, "one cord only");
            Need(world.TryCommitAtomic(p => {
                p.processedRequestIds.Clear();
                p.processedRequestIds.AddRange(Enumerable.Range(1, 128).Select(i => "misc-" + i));
                return null;
            }, out _), "simulate recent request eviction");
            world = Seat(owner, which);
            string after = Disk(world);
            var next = new ExpeditionDelivery(world, owner, false, b, a);
            Need(next.Submit(other, id, which) == WorldCode.DuplicateRequest &&
                next.Submit(owner, id, which == "bridge" ? "clock" : "bridge") == WorldCode.ChoiceLocked &&
                Disk(world) == after && Disk(peer) == oldPeer, "durable world choice after eviction");
            Console.WriteLine($"{which}: 2 simultaneous requests, 1 debit on {owner.PlayerId}, peer 0, retry after cache eviction 0");
        }
    }

    static void Faults()
    {
        string folder = Path.GetFullPath("faults");
        var ledger = new ExpeditionLedger(folder);
        File.WriteAllText(folder, "occupied");
        Need(!ledger.RecordVictory("offline", false, true, a), "host cannot publish");
        File.Move(folder, folder + ".placeholder");
        Need(ledger.Pending("offline", a) == null && ledger.RecordVictory("offline", false, true, a), "host retry");
        var solo = Seat(a, "solo");
        string ticket = ledger.Pending("offline", a);
        Need(solo.TryCommitAtomic(p => { p.world.worldFlags.Add(TrialGate.CompletionFlag); return null; }, out _), "solo finish");
        string prior = Disk(solo);
        Need(ExpeditionPayout.Claim(solo, a, ticket, ledger.Confirms) == AlreadyCompleted && Disk(solo) == prior &&
            ledger.Acknowledge(a, ticket), "offline solo beat reconnect");
        var longest = new ExpeditionOwner(new string('x', 128), new string('e', 32));
        string run = new string('局', 42) + "..";
        Need(ledger.RecordVictory(run, false, true, longest, a) && ledger.Pending(run, longest).Length <= 460 &&
            !ledger.RecordVictory(run + "!", false, true, a), "UTF8 limit");
        string broken = Path.GetFullPath("broken");
        ledger = new ExpeditionLedger(broken);
        Need(ledger.RecordVictory("bad", false, true, b), "create corruption target");
        ticket = ledger.Pending("bad", b);
        string file = Directory.GetFiles(broken, "*.win").Single();
        File.WriteAllText(file, "truncated");
        bool blocked = false;
        try { ledger.Confirms(b, ticket); }
        catch (InvalidDataException) { blocked = true; }
        var mage = Seat(b, "corrupt");
        prior = Disk(mage);
        Need(blocked && !ledger.RecordVictory("bad", false, true, b) && !ledger.Acknowledge(b, ticket) &&
            ExpeditionPayout.Claim(mage, b, ticket, ledger.Confirms) == Retry && Disk(mage) == prior &&
            File.ReadAllText(file) == "truncated", "corruption fails closed");
        Console.WriteLine("faults: host unpublished/retry, solo before reconnect, max UTF8 ticket, damaged record preserved");
    }

    static void RetryWindow()
    {
        const string run = "新局.\n|";
        string dir = Directory.CreateDirectory("window").FullName;
        var service = Seat(b, "ack");
        var ledger = new ExpeditionLedger(dir);
        string Hash(string text) => Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
            System.Text.Encoding.UTF8.GetBytes(text)));
        string record = Path.Combine(dir, Hash(run) + ".win");
        using (Block(record))
            Need(!ledger.RecordVictory(run, false, true, b) && ledger.Pending(run, b) == null, "host writer locked");
        File.WriteAllText(record + ".tmp", "unfinished");
        Need(!ledger.Undelivered(b).Any() && ledger.RecordVictory(run, false, true, b), "ignore uncommitted tmp");
        string ticket = ledger.Pending(run, b);
        string ack = Path.Combine(dir, Hash(ticket) + ".ack");
        var stale = Seat(b, "ack");
        service.SwitchPreset("build_b");
        string prior = Disk(service);
        Need(ExpeditionPayout.Claim(stale, b, ticket, ledger.Confirms) == Retry && Disk(service) == prior,
            "stale copy cannot commit over a new build");
        var before = service.Profile.Clone();
        Need(ExpeditionPayout.Claim(service, b, ticket, ledger.Confirms) == FirstWin, "offline solo formal grant");
        Paid(service, before, run, b);
        prior = Disk(service);
        using (Block(ack))
            Need(!ledger.Acknowledge(b, ticket) && ledger.Pending(run, b) == ticket, "ACK locked remains pending");
        using (File.Open(service.StorageDescription, FileMode.Open, FileAccess.Read, FileShare.None))
            Need(ExpeditionPayout.Claim(service, b, ticket, ledger.Confirms) == Retry, "unreadable primary never ACKed");
        service = Seat(b, "ack");
        ledger = new ExpeditionLedger(dir);
        Need(ledger.Undelivered(b).Single() == ticket &&
            ExpeditionPayout.Claim(service, b, ticket, ledger.Confirms) == AlreadyCompleted &&
            ledger.Acknowledge(b, ticket) && ledger.Pending(run, b) == null && Disk(service) == prior,
            "restart after ACK lock, unchanged save");
        File.WriteAllText(ack, "damaged");
        bool blocked = false;
        try { ledger.Pending(run, b); }
        catch (InvalidDataException) { blocked = true; }
        Need(blocked && !ledger.Acknowledge(b, ticket) && File.ReadAllText(ack) == "damaged", "damaged ACK preserved");
        foreach (var missing in new[] { "level", "clear", "first", "close" })
        {
            var source = Seat(a, "gate-" + missing);
            Need(source.TryCommitAtomic(p => {
                if (missing == "level") p.level--;
                if (missing == "clear") p.world.worldFlags.Remove("clear:C4-04");
                if (missing == "first") p.claimedRewards.Remove("c4_c04_boss");
                if (missing == "close") p.claimedRewards.Remove("c4_q05_close");
                return null;
            }, out _), "fixture missing " + missing);
            string cold = Disk(source);
            Need(ledger.RecordVictory(missing, false, true, a) &&
                ExpeditionPayout.Claim(source, a, ledger.Pending(missing, a), ledger.Confirms) == Rejected &&
                Disk(source) == cold, "gate missing " + missing);
        }
        Console.WriteLine("recovery: two host writer locks, stale build, unreadable primary, damaged ACK, 4 incomplete gates");
    }
}
