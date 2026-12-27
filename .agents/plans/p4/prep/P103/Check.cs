using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.P54;
using DnfPixel.P102;
using DnfPixel.P103;

static class Check
{
    const string Player = "p1", Character = "default";
    static readonly List<string> Trace = new List<string> {
        "job\tcase\tresult\trevision\tprogress\tstock\tsand\treceipts"
    };
    static readonly JsonSerializerOptions Fields = new JsonSerializerOptions { IncludeFields = true };
    static string Snapshot(StoneStore store) => JsonSerializer.Serialize(store.Read(), Fields);
    static void Need(bool test, string name) { if (!test) throw new Exception(name); }
    static void Eq(string actual, string expected, string name) =>
        Need(actual == expected, $"{name}: expected {expected}, got {actual}");
    static void Report(StoneStore store, string name, string reason)
    {
        var s = store.Read();
        Trace.Add($"{s.Job}\t{name}\t{reason}\t{s.Revision}\t{s.Progress}\t{s.Inventory.Length}\t{s.Sand}\t{s.Receipts.Count}");
    }
    static void Edit(StoneStore store, Action<StoneState> action) =>
        Eq(store.Transact(store.Read().Revision, s => { action(s); return "ok"; }), "ok", "fixture edit");

    static void Try(StoneStore store, StoneExchange exchange, ExchangeQuote quote, string expected, string name)
    {
        string before = Snapshot(store);
        string result = exchange.Confirm(quote);
        Eq(result, expected, name);
        if (result != "ok") Eq(Snapshot(store), before, name + " mutation");
        Report(store, name, result);
    }

    static void Model(string job, string[] kinds)
    {
        var budget = new Budget(Player, Character, job, early: false, mockPool: true);
        var bindings = new Bindings();
        for (int i = 1; i <= 23; i++)
        {
            var win = new Request {
                Player = Player, Character = Character, Id = "win" + i, EventId = Budget.Share,
                Seed = 105 + i, Kind = "win", Source = i % 2 == 1 ? "echo" : "raid",
                Cleared = true, Manual = true, Formal = true, Confirmed = true, AfterCutover = true
            };
            Eq(budget.Apply(win, bindings, _ => true), "ok", "fixture budget");
        }
        var store = new StoneStore(Player, Character, job, samples: true);
        Edit(store, s => {
            s.Inventory = budget.Inventory;
            s.Progress = budget.Progress;
            s.Receipts.Add("stone:share:win6", "old");
        });
        var exchange = new StoneExchange(store, samples: true);
        void Step(string id, string action, string target, string expected)
        {
            string before = Snapshot(store);
            var offer = action == "grind" ? exchange.PreviewSalvage(target, id) : exchange.PreviewRedeem(target, id);
            Eq(Snapshot(store), before, "preview changed state");
            Eq(offer.Code, expected, id + " preview");
            Need(offer.SandBefore == budget.Sand && (expected == "ok" || offer.SandAfter == offer.SandBefore), id);
            var r = new Request { Player = Player, Character = Character, Id = id, EventId = Budget.Convert,
                Kind = action, Target = target };
            string model = budget.Apply(r, bindings, _ => true);
            Eq(model, expected, id + " model");
            Try(store, exchange, offer, model, "P54:" + action + ":" + target);
            var s = store.Read();
            Need(s.Progress == 5 && s.Sand == offer.SandAfter && s.Sand == budget.Sand &&
                s.Inventory.SequenceEqual(budget.Inventory) && s.Receipts["stone:share:win6"] == "old" &&
                s.Receipts.Count == budget.Receipts - 23 + 1, "P54 diverged: " + id);
        }
        Step("empty", "select", kinds[0], "no_sand");
        for (int i = 0; i < kinds.Length; i++)
        {
            var drop = "win" + ((i + 1) * 6);
            Step(drop, "grind", "drop:" + drop, "ok");
            Step(drop, "grind", "drop:" + drop, "replay");
            Step(drop, "select", kinds[i], "mismatch");
            Step("pick" + i, "select", kinds[i], "ok");
            Step("pick" + i, "select", kinds[i], "replay");
            Step("pick" + i, "select", kinds[(i + 1) % kinds.Length], "mismatch");
        }
    }

    static void References(string job, string kind)
    {
        var store = new StoneStore(Player, Character, job, samples: true);
        var ex = new StoneExchange(store, samples: true);
        Edit(store, s => {
            s.Sand = 1;
            s.Inventory = new[] { new Stone("held", kind), new Stone("spare", kind) };
        });
        var offer = ex.PreviewSalvage("held");
        Edit(store, s => s.Presets[0][2] = "held");
        Try(store, ex, offer, "equipped", "equip after preview");
        Eq(ex.PreviewSalvage("held").Code, "equipped", "active preset");
        Edit(store, s => s.Presets[1][1] = "held");
        Edit(store, s => s.Presets[0][2] = null);
        Try(store, ex, offer, "referenced", "backup still refers");
        Eq(ex.PreviewSalvage("held").Code, "referenced", "inactive preset");
        var spare = ex.PreviewSalvage("spare");
        Try(store, ex, spare, "ok", "same kind different instance");
        Need(store.Read().Inventory.Single().InstanceId == "held", "kept wrong instance");
        Edit(store, s => s.Presets[1][1] = null);
        Try(store, ex, offer, "stale", "unreferencing requires new preview");
        var unlocked = ex.PreviewSalvage("held");
        var pick = ex.PreviewRedeem(kind);
        Eq(store.SetRoom(true), "ok", "enter");
        Try(store, ex, unlocked, "locked", "enter during grind");
        Try(store, ex, pick, "locked", "enter during redeem");
        var blocked = ex.PreviewRedeem(kind);
        Eq(blocked.Code, "locked", "locked preview");
        Eq(store.SetRoom(false), "ok", "exit");
        Try(store, ex, blocked, "locked", "denied offer cannot revive");
        Try(store, ex, pick, "stale", "return during redeem");
        Try(store, ex, unlocked, "stale", "return during grind");
        var changed = ex.PreviewSalvage("held");
        var first = ex.PreviewRedeem(kind);
        var second = ex.PreviewRedeem(kind);
        Try(store, ex, first, "ok", "first valid redeem");
        Try(store, ex, second, "stale", "another request spent sand");
        Try(store, ex, changed, "stale", "balance changed before grind");
        Try(store, ex, ex.PreviewRedeem(kind), "ok", "last sand");
        Try(store, ex, second, "no_sand", "spent after preview");
        var alt = ex.PreviewSalvage("held");
        Try(store, ex, ex.PreviewSalvage("held"), "ok", "grind once");
        Try(store, ex, alt, "missing", "already removed");
    }

    static void Exclusions(string job, string kind, string other, string extra)
    {
        var off = new StoneStore(Player, Character, job);
        var store = new StoneStore(Player, Character, job, samples: true);
        Eq(store.SeedSamples(), "ok", "seed P71");
        var ex = new StoneExchange(store, samples: true);
        Need(ex.IsFor(store) && !ex.IsFor(off), "store binding");
        var sample = store.Read().Inventory.Single(x => x.StoneId == extra);
        Try(store, ex, ex.PreviewSalvage(sample.InstanceId), "incompatible", "fourth kind grind");
        Try(store, ex, ex.PreviewRedeem(extra), "incompatible", "fourth kind redeem");
        Try(store, ex, ex.PreviewRedeem(other), "incompatible", "wrong job");
        var offer = ex.PreviewRedeem(kind);
        Try(store, new StoneExchange(store), offer, "pool_closed", "default exchange");
        Try(off, new StoneExchange(off, true), offer, "pool_closed", "default store");
        foreach (var owner in new[] { new StoneStore("p2", Character, job, true),
            new StoneStore(Player, "hero2", job, true),
            new StoneStore(Player, Character, job == "summoner" ? "swordsman" : "summoner", true) })
            Try(owner, new StoneExchange(owner, true), offer, "wrong_owner", "foreign quote");
        string before = Snapshot(store);
        var tokens = File.ReadAllLines("blocked.txt");
        foreach (var token in tokens)
        {
            Eq(ex.Confirm(ex.PreviewRedeem(token)), "incompatible", token);
            Eq(ex.Confirm(ex.PreviewSalvage(token)), "missing", token);
        }
        Eq(Snapshot(store), before, "legacy items");
        Report(store, $"legacy & forbidden tokens x{tokens.Length} both ways", "rejected");
        Try(store, ex, null, "invalid", "null");
        foreach (var bad in new[] { "", "  ", "a\nb", new string('a', 129) })
            Try(store, ex, ex.PreviewRedeem(kind, bad), "invalid", "invalid id");
        Edit(store, s => { s.Inventory = new[] { new Stone("select:taken", kind) }; s.Sand = int.MaxValue; });
        Try(store, ex, ex.PreviewSalvage("select:taken"), "invalid", "overflow");
        Try(store, ex, ex.PreviewRedeem(kind, "taken"), "invalid", "new id collision");
        Edit(store, s => s.Inventory = Enumerable.Range(0, 4096).Select(i => new Stone("item:" + i, kind)).ToArray());
        Try(store, ex, ex.PreviewRedeem(kind), "invalid", "inventory full");
    }

    static void Disk(string job, string kind)
    {
        StoneStore Open() => new StoneStore(Player, Character, job, true, Path.Combine("合成档", job));
        using var a = Open();
        Eq(a.SeedSamples(0), "ok", "init file");
        using var b = Open();
        var ex = new StoneExchange(a, true);
        var peer = new StoneExchange(b, true);
        string item = a.Read().Inventory[0].InstanceId;
        var old = ex.PreviewSalvage(item, "early");
        Eq(b.TrySet(1, 2, null, item), "ok", "peer equip");
        Try(a, ex, old, "referenced", "other writer changed backup preset");
        Eq(b.TrySet(1, 2, item, null), "ok", "peer release");
        Eq(b.SetRoom(true), "ok", "peer enter");
        Try(a, ex, old, "locked", "other writer entered");
        Eq(b.SetRoom(false), "ok", "peer exit");
        Try(a, ex, old, "stale", "identical values later revision");

        void Block(ExchangeQuote offer)
        {
            byte[] primary = File.ReadAllBytes(a.SavePath);
            byte[] backup = File.ReadAllBytes(a.SavePath + ".bak");
            using (new FileStream(a.LockPath, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
                Try(a, ex, offer, "write_failed", "locked writer " + offer.Action);
            Need(primary.SequenceEqual(File.ReadAllBytes(a.SavePath)) &&
                backup.SequenceEqual(File.ReadAllBytes(a.SavePath + ".bak")), "changed locked file");
        }
        var grind = ex.PreviewSalvage(item, "once");
        Block(grind);
        Try(b, peer, grind, "ok", "retry grind on another handle");
        Try(a, ex, grind, "replay", "lost acknowledgement");
        var pick = ex.PreviewRedeem(kind, "chosen");
        Block(pick);
        using var reopen = Open();
        var restart = new StoneExchange(reopen, true);
        Try(reopen, restart, pick, "ok", "retry redeem after reopen");
        Try(a, ex, pick, "replay", "lost redeem acknowledgement");
        Need(a.Read().Sand == 0 && a.Read().Inventory.Single(i => i.InstanceId == pick.InstanceId).StoneId == kind,
            "wrong recovered item");

        // Force a fresh handle to recover the already committed item AND receipt.
        File.WriteAllText(a.SavePath, "{");
        using var mirror = Open();
        Eq(mirror.Status, "recovered", "recover backup");
        var after = new StoneExchange(mirror, true);
        Try(mirror, after, pick, "replay", "backup keeps original receipt");
        string target = pick.InstanceId;
        for (int i = 0; i < 65; i++)
        {
            Eq(after.Confirm(after.PreviewSalvage(target, "g" + i)), "ok", "cycle grind");
            var next = after.PreviewRedeem(kind, "s" + i);
            Eq(after.Confirm(next), "ok", "cycle select");
            target = next.InstanceId;
        }
        using var last = Open();
        var final = new StoneExchange(last, true);
        Try(last, final, grind, "replay", "first receipt beyond 128");
        Try(last, final, pick, "replay", "consumed instance remains consumed");
        Eq(final.PreviewRedeem(kind, "once").Code, "mismatch", "immutable request id");
        var s = last.Read();
        Need(s.Inventory.Length == 5 && s.Receipts.Count == 132 && s.Sand == 0 &&
            s.Inventory.Count(x => x.InstanceId == target) == 1 && s.Inventory.All(x => x.InstanceId != pick.InstanceId),
            "receipt conservation");
    }

    static void Main()
    {
        foreach (string job in new[] { "swordsman", "summoner" })
        {
            bool sword = job == "swordsman";
            string[] kinds = sword ? new[] { "mock_A", "mock_A2", "mock_B" } : new[] { "mock_C", "mock_C2", "mock_D" };
            Model(job, kinds);
            References(job, kinds[0]);
            Exclusions(job, kinds[0], sword ? "mock_C" : "mock_A", sword ? "sample_sword_3" : "sample_summon_3");
            Disk(job, kinds[1]);
        }
        File.WriteAllText("trace.tsv", string.Join("\n", Trace) + "\n");
        Console.WriteLine($"P103 PASS: {Trace.Count - 1} checks/groups, 2 jobs, 0 real authorizations.");
    }
}
