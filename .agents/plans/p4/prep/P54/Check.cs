using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using DnfPixel.P54;
using DnfPixel.Progression;
using DnfPixel.Expedition;
using DnfPixel.SideAdventures;

static class Check
{
    static readonly List<string> Log = new List<string> { "case\tinput\tresult\tshares\tstones\tsand\treceipts" };
    static readonly Bindings Empty = new Bindings();
    static void Need(bool ok, string message) { if (!ok) throw new Exception(message); }
    static Request Win(string id, string source = "echo", long seed = 10) => new Request {
        Player = "p1", Character = "default", Id = id, Kind = "win", Source = source, Seed = seed,
        EventId = Budget.Share, Manual = true, Formal = true, Confirmed = true, Cleared = true, AfterCutover = true
    };
    static Request Convert(string id, string kind, string target) => new Request {
        Player = "p1", Character = "default", Id = id, Kind = kind, Target = target, EventId = Budget.Convert
    };
    static Budget Mock(bool early = false) => new Budget("p1", "default", "swordsman", early, true);
    static string Snap(Budget b) => $"{b.Progress}\t{b.Inventory.Length}\t{b.Sand}\t{b.Receipts}";
    static string State(Budget b) => Snap(b) + string.Join(";", b.Inventory.Select(s => s.InstanceId + "=" + s.StoneId));
    static void Test(string label, Budget b, Request r, string expected, Bindings bind = null,
        Func<Request, bool> write = null)
    {
        var before = State(b);
        int calls = 0;
        bool Save(Request input) { calls++; return write == null || write(input); }
        string actual = b.Apply(r, bind ?? Empty, expected == "preview" ? null : Save);
        Need(expected == actual && (actual == "ok" || before == State(b)) &&
            calls == (actual == "ok" || actual == "write_locked" ? 1 : 0), $"{label}:{r.Id}: {expected} vs {actual}");
        Log.Add($"{label}\t{r.Player}/{r.Id}/{r.Source ?? r.Kind}/{r.Target}\t{actual}\t{Snap(b)}");
    }
    static void Probability(JsonElement p)
    {
        int[] first = new int[7];
        for (int a = 0; a < 100; a++) for (int b = 0; b < 100; b++)
        {
            int n = 0;
            foreach (var r in new[] { 0, 0, 0, a, b, 99 })
            {
                int step = Budget.Step(n, r);
                if (step == 0) { first[n + 1]++; break; }
                n = step;
            }
        }
        long[] triple = new long[19];
        foreach (var item in p.GetProperty("firstOutOf10000").EnumerateObject())
            Need(first[int.Parse(item.Name)] == item.Value.GetInt32(), "probability " + item.Name);
        for (int a = 4; a <= 6; a++) for (int b = 4; b <= 6; b++) for (int c = 4; c <= 6; c++)
            triple[a+b+c] += (long)first[a] * first[b] * first[c];
        foreach (var item in p.GetProperty("threeOutOf1e12").EnumerateObject())
            Need(triple[int.Parse(item.Name)] == item.Value.GetInt64(), "three " + item.Name);
        Need(first.Sum() == 10000 && triple.Sum() == 1000000000000L, "total");
        Console.WriteLine($"PASS 10000 rolls: {first[4]}/{first[5]}/{first[6]}, three stones 12..18");
    }
    static void P29(JsonElement p)
    {
        var b = Mock();
        var rows = p.GetProperty("boundaries").GetProperty("transactions");
        foreach (var row in rows.EnumerateArray())
        {
            int i = row.GetArrayLength() - 4;
            string id = row[0].GetString(), kind = row[1].GetString();
            var r = i == 2 ? Win(id, kind) : Convert(id, kind,
                (kind == "grind" ? "drop:" : "") + row[2].GetString());
            var bind = new Bindings();
            if (b.Inventory.Length >= 2)
            {
                bind.Equipped[0] = "drop:run6/p1/stone";
                bind.References = new[] { "drop:run12/p1/stone" };
            }
            var expected = row[i].GetString() switch {
                "bound" => id == "g1" ? "equipped" : "referenced", "insufficient" => "no_sand",
                "wrong-pool" => "incompatible", "preview-or-abort" => "preview", var s => s
            };
            Test("P29", b, r, expected, bind);
            Need(b.Progress == row[i+1].GetInt32() && b.Inventory.Length == row[i+2].GetInt32() &&
                b.Sand == row[i+3].GetInt32(), "P29: " + id);
        }
        Need(rows.GetArrayLength() == 46 && b.Inventory.Last().StoneId == "mock_B", "P29 totals");
        var effects = File.ReadLines("conflicts.csv").Skip(1).Select(line => line.Split(',')).ToArray();
        var preview = new ConversionView(new[] { "mock_A" }, Array.Empty<Stone>(), 1,
            Array.Empty<string>(), Array.Empty<string>(), false);
        Need(effects.Length == 68, "effects table");
        foreach (var row in effects)
        {
            foreach (var target in new[] { row[2], row[4], row[7] }.Where(t => t != ""))
                Need(preview.PreviewRedeem(target) == "incompatible", "equipment leaked: " + target);
        }
        Console.WriteLine("PASS P29 46 transactions and 68 gear rows (exchange exclusion)");
    }
    static void Echo()
    {
        var echo = new EchoLedger { Wins = 7, Rewarded = 7, Found = EchoPattern.All.Select(p => p.Item).ToList() };
        var b = Mock();
        Need(echo.Full && b.Progress == 0 && Empty.Equipped.All(s => s == null), "legacy");
        for (int i = 1; i <= 6; i++)
        {
            var item = new EchoReceipt(echo.Wins + 1, 900 + i, "C1-04", "", false);
            Need(echo.Record(item) == null, "echo record");
            var r = Win("echo:" + item.Number, "echo", item.Seed);
            r.Confirmed = false;
            Test("pending", b, r, "ineligible");
            echo = echo.Clone();
            Need(echo.Grant(item.Number) == null && echo.Grant(item.Number) != null, "echo pay");
            r.Confirmed = true;
            Test("full", b, r, "ok");
            Test("full", b, r, "replay");
        }
        Need(echo.Wins == 13 && echo.Pieces == 7 && b.Inventory.Length == 1, "echo totals");
        Console.WriteLine("PASS J26 EchoLedger full 7/7: 6 new wins, +0 pieces, 1 stone");
    }
    static void Pairs()
    {
        var seats = new[] { new ExpeditionOwner("player0", "default"), new ExpeditionOwner("player1", "default") };
        int rooms = 0;
        foreach (var pair in File.ReadLines("balances.csv").Skip(1).Select(line => line.Split(',')).GroupBy(r => r[0].Split('-')[0]))
        {
            var first = new string[2];
            var books = seats.Select((s,i) => new Budget(s.PlayerId, s.CharacterId,
                pair.Key[i] == 'S' ? "swordsman" : "summoner", false, true)).ToArray();
            var ledger = new ExpeditionLedger(pair.Key);
            foreach (var match in pair.GroupBy(r => r[5]))
            {
                rooms++;
                string run = match.Key;
                Need(!ExpeditionSettlement.CommitPair(ledger, run, true, true, seats, out _), "practice");
                Need(!ExpeditionSettlement.CommitPair(ledger, run, false, false, seats, out _), "failed");
                Need(ExpeditionSettlement.CommitPair(ledger, run, false, true, seats, out var tickets), "formal");
                foreach (var row in match)
                {
                    int i = int.Parse(row[1]);
                    var receipt = ExpeditionReceipt.Read(tickets[i]);
                    Need(receipt.Owner.PlayerId == row[3] && receipt.RunId == run && ledger.Confirms(seats[i], tickets[i]), "owner");
                    if (row[6] == "FirstWin") first[i] = receipt.ClaimKey;
                    else Need(row[6] == "AlreadyCompleted" && first[i] != receipt.ClaimKey, "rematch");
                    Need(row[7] == first[i], "old ending");
                    var r = Win(receipt.RunId, "raid", 2000 + rooms);
                    r.Player = receipt.Owner.PlayerId;
                    string label = row[0] + ":" + row[6];
                    Test(label, books[1-i], r, "wrong_owner");
                    Test(label, books[i], r, "ok");
                    ledger = new ExpeditionLedger(pair.Key);
                    Need(ledger.Pending(run, seats[i]) == tickets[i], "ticket on restart");
                    Test(label, books[i], r, "replay");
                    Need(ledger.Acknowledge(seats[i], tickets[i]) && !ledger.Undelivered(seats[i]).Any(), "clear");
                }
            }
            Need(books.All(x => x.Progress == 2), "two distinct wins per owner");
        }
        Need(rooms == 6, "pair total");
        Console.WriteLine("PASS J29 6 rooms / 12 claims, 6 rematches, 12 replays");
    }
    static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields = true };
    const string Book = "合成角色.json", Writer = "合成角色.writer", Pending = "待领.json";
    static FileStream Hold() => File.Open(Writer, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
    static List<Request> Rows() => File.Exists(Book) ? JsonSerializer.Deserialize<List<Request>>(File.ReadAllText(Book), Json)
        : new List<Request>();
    static Budget Recover()
    {
        var b = Mock(true);
        foreach (var r in Rows()) Need(b.Apply(r, Empty, _ => true) == "ok", "journal replay");
        return b;
    }
    // Synthetic owner journal only. Compare the full committed prefix again under
    // the lock so two readers cannot spend the same sand or reorder two claims.
    static bool Save(Budget b, Request r)
    {
        try
        {
            using var writer = Hold();
            var rows = Rows();
            if (rows.Count != b.Receipts) return false;
            rows.Add(r);
            var data = JsonSerializer.SerializeToUtf8Bytes(rows, Json);
            ProfileStorage.WriteComplete(Book + ".tmp", data);
            Need(data.SequenceEqual(File.ReadAllBytes(Book + ".tmp")), "readback");
            if (File.Exists(Book)) File.Replace(Book + ".tmp", Book, Book + ".bak");
            else File.Move(Book + ".tmp", Book);
            return true;
        }
        catch (IOException) { return false; }
    }
    static void Blocked(string label, Budget b, Request r)
    {
        var before = File.ReadAllBytes(Book);
        using (Hold()) Test(label, b, r, "write_locked", write: x => Save(b, x));
        Need(before.SequenceEqual(File.ReadAllBytes(Book)) && State(Recover()) == State(b), "locked disk changed");
    }
    static void Recovery()
    {
        var b = Recover();
        var baseline = Mock(true);
        for (int n = 1; n <= 6; n++)
        {
            var r = Win("win:" + n, n % 2 == 0 ? "raid" : "echo", 300 + n);
            Need(baseline.Apply(r, Empty, _ => true) == "ok", "no-fault control");
            if (n == 4)
            {
                File.WriteAllText(Pending, JsonSerializer.Serialize(r, Json));
                Blocked("2026-12-31T23:59+08", b, r);
                b = Recover();
                var original = JsonSerializer.Deserialize<Request>(File.ReadAllText(Pending), Json);
                Need(original.Equals(r), "changed outbox");
                r = original;
            }
            Test(n < 4 ? "2026-12-31" : "2027-01-01", b, r, "ok", write:x => Save(b, x));
            Need(State(b) == State(baseline) && State(Recover()) == State(b), "roll changed");
            if (n == 4)
            {
                b = Recover();
                Test("lost-ack", b, r, "replay");
                r.Seed++;
                Test("reroll", b, r, "mismatch");
            }
        }
        var stone = b.Inventory.Single();
        var grind = Convert("g", "grind", stone.InstanceId);
        Test("before-bind", b, grind, "preview");
        Test("after-bind", b, grind, "referenced", new Bindings { References = new[] { stone.InstanceId } });
        Test("room", b, grind, "locked", new Bindings { Locked = true });
        Blocked("grind", b, grind);
        Test("grind", b, grind, "ok", write:x => Save(b, x));
        b = Recover();
        Test("grind", b, grind, "replay");
        var select = Convert("s", "select", "mock_B");
        Blocked("select", b, select);
        var stale = Recover();
        Test("select", b, select, "ok", write:x => Save(b, x));
        var other = Convert("t", "select", "mock_A");
        Test("stale", stale, other, "write_locked", write:x => Save(stale, x));
        b = Recover();
        Test("select", b, select, "replay");
        Test("retry", b, other, "no_sand");
        Need(b.Inventory.Single().StoneId == "mock_B" && b.Sand == 0 && b.Progress == baseline.Progress, "balance");
        Console.WriteLine("PASS 3 file locks, year boundary, stale writer, lost ACK and replay");
    }
    static void Exclusions()
    {
        var b = Mock();
        for (int n = 1; n <= 5; n++) Test("prepare", b, Win(n.ToString()), "ok");
        string run = "12345678901234567890123456789012";
        foreach (SideActivity s in Enum.GetValues(typeof(SideActivity)))
        {
            Need(SideRequest.Valid(s, run, (int)s), "side fixture");
            Test("V" + (int)s, b, Win(run, s.ToString()), "ineligible");
        }
        string ticket = "mirror.v1." + ExpeditionOwner.Encode(run) + "." + ExpeditionOwner.Encode("p1") +
            ".badge.default.00000000000000000000000000000001";
        Need(SideRequest.MirrorTicket(run, "default", ticket) && ExpeditionReceipt.Read(ticket) == null, "mirror boundary");
        Test("V15-pair", b, Win(run, "mirror"), "ineligible");
        foreach (string source in new[] { "elite_1", "elite_2", "elite_3", "elite_4", "login", "rest", "unknown" })
            Test("excluded", b, Win(run, source), "ineligible");
        var win = Win(run, "raid");
        foreach (var field in new[] { "Cleared", "Formal", "Manual", "Confirmed", "AfterCutover", "Seed", "EventId" })
        {
            object bad = win;
            typeof(Request).GetField(field).SetValue(bad, null);
            Test(field, b, (Request)bad, "ineligible");
        }
        var wrong = win;
        wrong.Character = "other";
        Test("character", b, wrong, "wrong_owner");
        Test("next-formal", b, win, "ok");
        Need(b.Progress == 0 && b.Receipts == 6 && b.Inventory.Length == 1, "pity after side trips");
        foreach (string job in new[] { "swordsman", "summoner" })
        {
            var shut = new Budget("p1", "default", job);
            Test(job, shut, win, "pool_closed");
            Test(job, shut, Convert("s", "select", "edge_storm_echo"), "pool_closed");
        }
        Test("cross-job", b, Convert("s", "select", "mock_C"), "incompatible");
        Test("no-grant", b, Convert("s", "select", "edge_storm_echo"), "incompatible");
        Console.WriteLine("PASS P57 V13/V14/V15 + mirror pair, exclusions at 5, both pools closed by default");
    }
    static void Main()
    {
        using var json = JsonDocument.Parse(File.ReadAllBytes("report.json"));
        var p = json.RootElement.GetProperty("budget");
        Probability(p);
        P29(p);
        Echo();
        Pairs();
        Exclusions();
        Recovery();
        File.WriteAllText("trace.tsv", string.Join("\n", Log) + "\n");
    }
}
