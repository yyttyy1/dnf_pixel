using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using DnfPixel.P54;
using DnfPixel.P71;
using DnfPixel.P102;
using DnfPixel.Progression;

static class Check
{
    static int checks;
    static readonly List<string> trace = new List<string>();
    static void Need(bool ok, string note)
    {
        if (!ok) throw new InvalidOperationException(note);
        checks++;
    }
    static void Eq(string result, string expected, string note) =>
        Need(result == expected, $"{note}: {result} != {expected}");
    static void Rejected(Action test, string note)
    {
        try { test(); }
        catch (InvalidDataException) { checks++; return; }
        throw new InvalidOperationException(note);
    }
    static void Record(string test, string result) => trace.Add($"{test}\t{result}\t{checks}");
    static string Text(string path) => File.ReadAllText(path, StoneCodec.Utf8);
    static string Snap(StoneStore store) => StoneCodec.Encode(store.Read());
    static StoneStore Open(string folder, string slot = "default", string job = "swordsman") =>
        new StoneStore("owner", slot, job, true, folder);

    static void Zero(StoneState s)
    {
        Need(s.Revision == 0 && s.Active == 0 && s.Sand == 0 && s.Progress == 0 && s.Inventory.Length == 0 &&
            s.Receipts.Count == 0 && !s.Locked && s.Presets.Length == 2 && s.Presets.All(row =>
            row.Length == 3 && row.All(x => x == null)), "nonempty legacy initialization");
    }

    static void Migrate(string version, bool reopen)
    {
        string source = Path.Combine("legacy", version, "CampaignProfile");
        string roster = Text(Path.Combine(source, "characters.json"));
        string dest = Path.Combine("合成档", version);
        string second = Directory.GetDirectories(Path.Combine(source, "Characters")).Single();
        var paths = new[] {source, second};
        var ids = new[] {"default", Path.GetFileName(second)};
        var players = paths.Select(d => Text(Path.Combine(d, "expedition.id"))).ToArray();
        var profiles = paths.Select(d => Text(Path.Combine(d, "save.json"))).ToArray();
        StoneStore Load(int i) => StoneMigration.FromLegacy(roster, ids[i], players[i], profiles[i], true, dest);
        foreach (int i in reopen ? new[] {1, 0} : new[] {0, 1})
        {
            using var store = Load(i);
            var read = store.Read();
            Need(read.Player == players[i] && read.Character == ids[i] && read.Job ==
                (i == 0 ? "swordsman" : "summoner"), "roster identity");
            if (!reopen)
            {
                Zero(read);
                Need(!File.Exists(store.SavePath), "migration wrote unsolicited file");
                Eq(store.SeedSamples(2 + i), "ok", "first sample fixture");
                string instance = store.Read().Inventory[i].InstanceId;
                Eq(store.TrySet(i, 2, null, instance), "ok", "migration equip");
                if (i == 1) Eq(store.TrySwitch(i), "ok", "set alternate");
                using var repeat = Load(i);
                Eq(Snap(repeat), Snap(store), "repeat migration");
                Eq(repeat.SeedSamples(), "stale", "repeat grant");
            }
            else
            {
                Need(read.Active == i && read.Inventory.Length == 5 && read.Sand == 2 + i &&
                    read.Equipped[2] == read.Inventory[i].InstanceId && read.Progress == 0 &&
                    read.Receipts.Count == 0 && read.Revision == 2 + i, "restart switch");
            }
        }
        if (!reopen)
        {
            Rejected(() => StoneMigration.FromLegacy(roster, ids[0], players[0], profiles[1]), "job mismatch");
            Rejected(() => StoneMigration.FromLegacy(roster, ids[0], players[1], profiles[0]), "claim owner");
            Rejected(() => StoneMigration.FromLegacy(roster, ids[0], players[0],
                profiles[0].Replace("\"version\":6", "\"version\":7")), "newer save");
            Rejected(() => StoneMigration.FromLegacy(roster.Replace("暮潮", "异名"), ids[0], players[0], profiles[0]),
                "roster checksum");
            string body = (string)((Dictionary<string, object>)SaveJson.Parse(profiles[0]))["payload"];
            body = "{\"opaque\":{\"wins\":999,\"future\":[1,2]}," + body.Substring(1);
            string synthetic = "{\"format\":\"dnf_pixel_save\",\"version\":6,\"checksum\":\"" + StoneCodec.Hash(body) +
                "\",\"payload\":" + SaveJson.Quote(body) + "}";
            using var opaque = StoneMigration.FromLegacy(roster, ids[0], players[0], synthetic, true);
            Zero(opaque.Read());
        }
        Record(version, reopen ? "cold reopen both characters reversed" : "two zero imports; no historical credit");
    }

    static void Loadout(string job)
    {
        using var closed = new StoneStore("p", "c", job, directory: "disabled");
        Zero(closed.Read());
        Need(closed.Read().Pool.Length == 0 && !Directory.Exists("disabled"), "default closed");
        Eq(closed.SeedSamples(), "pool_closed", "default seed");
        Eq(closed.SetRoom(true), "pool_closed", "default enter");
        Eq(closed.TrySwitch(1), "pool_closed", "default switch");
        Eq(closed.Transact(0, s => throw new Exception()), "pool_closed", "no callback");

        using var store = new StoneStore("p", "c", job, true);
        var desk = StoneDesk.Rehearse(job);
        Eq(store.SeedSamples(), "ok", "desk");
        Need(store.Read().Inventory.SequenceEqual(desk.Inventory), "P71 inventory");
        var ids = desk.Inventory.Select(x => x.InstanceId).ToArray();
        string Id(int index) => index < 0 ? null : ids[index];
        void Set(int row, int col, int was, int change, string expected)
        {
            string before = Snap(store);
            string code = store.TrySet(row, col, Id(was), Id(change));
            Eq(code, desk.TrySet(row, col, Id(was), Id(change)), "P71 alignment");
            Eq(code, expected, "slot reason");
            if (code != "ok") Eq(Snap(store), before, "rejected edit");
        }
        Set(0, 0, -1, 0, "ok"); Set(0, 1, -1, 0, "duplicate"); Set(0, 1, -1, 1, "same_skill");
        Set(0, 1, -1, 4, "same_skill"); Set(0, 1, -1, 2, "ok"); Set(0, 2, -1, 3, "ok");
        Set(1, 0, -1, 1, "ok"); Set(1, 1, -1, 2, "ok"); Set(1, 1, -1, 3, "stale");
        Set(1, 1, 2, 2, "unchanged"); Set(1, 1, 2, -1, "ok"); Set(2, 2, -1, 0, "invalid");
        Set(0, -1, -1, 0, "invalid");
        Eq(store.TrySet(1, 1, null, "not_owned"), "missing", "unknown instance");
        Eq(store.TrySwitch(1), "ok", "town switch");
        Need(store.Read().Equipped.SequenceEqual(desk.Slots(1)) && store.Read().Presets[0].SequenceEqual(desk.Slots(0)),
            "both presets");
        string recorded = Snap(store);
        var copy = store.Read(); copy.Inventory[0] = default; copy.Pool[0] = null; copy.Presets[0][0] = null;
        copy.Receipts.Add("tamper", "attempt");
        Eq(Snap(store), recorded, "view alias");
        void Reject(Action<StoneState> edit, string reason)
        {
            Eq(store.Transact(store.Read().Revision, s => {edit(s); return "ok";}), reason, "transaction");
            Eq(Snap(store), recorded, "aborted transaction");
        }
        Reject(s => s.Character = "swapped", "wrong_owner");
        Reject(s => s.Pool[0] = "forbidden", "invalid");
        Reject(s => s.Inventory[0] = new Stone(ids[0], "iron_ore"), "incompatible");
        Reject(s => s.Inventory[0] = s.Inventory[1], "duplicate");
        Reject(s => s.Inventory = Array.Empty<Stone>(), "missing");
        Reject(s => s.Presets[1] = new string[2], "invalid");
        Reject(s => s.Progress = 6, "invalid"); Reject(s => s.Sand = -1, "invalid");
        Reject(s => s.Revision++, "invalid"); Reject(s => s.Locked = true, "invalid");
        Reject(s => s.Receipts.Add("duplicate\nline", "x"), "invalid");
        StoneState leaked = null;
        Eq(store.Transact(store.Read().Revision, s => {
            leaked = s;
            Eq(store.TrySwitch(0), "locked", "nested transaction");
            s.Receipts.Add("history", "first"); return "ok";
        }), "ok", "commit");
        recorded = Snap(store);
        leaked.Receipts.Clear(); leaked.Presets[0][0] = null;
        Eq(Snap(store), recorded, "commit alias");
        Reject(s => s.Receipts.Clear(), "mismatch");
        Reject(s => s.Receipts["history"] = "changed", "mismatch");
        Record(job, "P71 row parity, malformed edits, alias/receipt protection");
    }

    static void Storage()
    {
        using var a = Open("storage");
        using var b = Open("storage");
        using var other = Open("storage", "same-job");
        using var third = new StoneStore("other", "default", "swordsman", true, "storage");
        Eq(a.SeedSamples(), "ok", "initial");
        string instance = a.Read().Inventory[0].InstanceId;
        Eq(b.TrySet(1, 1, null, instance), "ok", "second writer sees first");
        Zero(other.Read()); Zero(third.Read());
        string snapshot = Snap(a), first = Text(a.SavePath), backup = Text(a.SavePath + ".bak");
        long version = a.Read().Revision;
        string RecordReceipt() => a.Transact(version, s => {
            s.Sand--; s.Progress = 5; s.Receipts.Add("stone:convert:1", "select:mock_A"); return "ok";
        });
        foreach (string path in new[] {a.LockPath, a.SavePath, a.SavePath + ".bak"})
        {
            using (new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
                Eq(RecordReceipt(), "write_failed", "exclusive lock");
            Eq(Snap(a), snapshot, "write failure changed memory");
            Eq(Text(a.SavePath), first, "main changed"); Eq(Text(a.SavePath + ".bak"), backup, "backup changed");
        }
        using (new FileStream(a.SavePath, FileMode.Open, FileAccess.Read, FileShare.Read))
            Eq(RecordReceipt(), "write_failed", "replace denied");
        Eq(Text(a.SavePath), first, "failed replacement");
        Need(!Directory.GetFiles("storage", "*.tmp*").Any(), "temp residue");
        Eq(RecordReceipt(), "ok", "retry");
        Eq(RecordReceipt(), "stale", "repeat");
        Need(b.Read().Progress == 5 && b.Read().Receipts.Count == 1 && b.Read().Sand == 0, "one commit");
        Eq(Text(a.SavePath), Text(a.SavePath + ".bak"), "backup parity");
        long before = a.Read().Revision;
        Eq(a.SetRoom(true), "ok", "enter");
        Need(a.Read().Locked && b.Read().Locked, "room lock");
        Eq(b.SetRoom(false), "locked", "foreign release");
        Eq(b.SetRoom(true), "locked", "foreign enter");
        Eq(b.TrySet(1, 1, instance, null), "locked", "secondary locked");
        Eq(a.TrySwitch(1), "locked", "town selection locked");
        Eq(a.TrySet(0, 0, null, instance), "locked", "primary locked");
        Eq(other.SeedSamples(), "ok", "different owner independent");
        Eq(a.SetRoom(false), "ok", "exit");
        Eq(b.Transact(before, s => "ok"), "stale", "pre-room quote");
        Eq(b.SetRoom(true), "ok", "other handle can acquire");
        b.Dispose();
        Need(!a.Read().Locked, "disposed lease");
        using var rival = Open("storage");
        long prior = a.Read().Revision;
        string[] codes = new string[2];
        Parallel.Invoke(() => codes[0] = a.Transact(prior, s => {s.Sand++; return "ok";}),
                        () => codes[1] = rival.Transact(prior, s => {s.Sand++; return "ok";}));
        Need(codes.Count(x => x == "ok") == 1 && codes.Count(x => x == "stale" || x == "write_failed") == 1,
            "two contenders");
        Need(a.Read().Revision == prior + 1 && a.Read().Sand == 1, "at most one write");
        Record("storage", "3 exclusive locks, replace denial, retry once, lease exclusion, two contenders");
    }

    static void Recovery()
    {
        using var a = Open("recovery");
        Eq(a.SeedSamples(), "ok", "seed");
        Eq(a.Transact(1, s => {
            s.Sand = 0; s.Progress = 4; s.Receipts.Add("grind:0", "paid");
            s.Presets[1][1] = s.Inventory[3].InstanceId; return "ok";
        }), "ok", "receipt");
        string file = a.SavePath, mirror = file + ".bak", clean = Text(file);
        string payload = (string)((Dictionary<string, object>)SaveJson.Parse(clean))["payload"];
        foreach (string path in new[] {file, mirror})
        {
            foreach (var pair in new[] {
                ("{\"opaque\":{\"new\":true}," + clean.Substring(1), "unknown_field"),
                (StoneCodec.Wrap("{\"future\":7," + payload.Substring(1)), "unknown_field"),
                (clean.Replace("\"version\":1", "\"version\":2"), "unsupported_version"),
                (StoneCodec.Wrap(payload.Replace("\"default\"", "\"elsewhere\"")), "wrong_owner"),
                (StoneCodec.Wrap(payload.Replace("[\"grind:0\",\"paid\"]", "[\"grind:0\",\"paid\",123]")), "unknown_row")})
            {
                File.WriteAllText(path, pair.Item1);
                using var fenced = Open("recovery");
                Need(fenced.Read().Locked, "not fenced");
                Eq(fenced.Status, pair.Item2, "fence cause");
                Eq(a.TrySwitch(1), pair.Item2, "open writer protection");
                Eq(fenced.SeedSamples(), pair.Item2, "no implicit reset");
                Eq(Text(path), pair.Item1, "unknown data overwritten");
                File.WriteAllText(path, clean);
            }
        }
        using var wrong = Open("recovery", "default", "summoner");
        Eq(wrong.Status, "wrong_owner", "job mismatch");
        File.WriteAllText(file, "{truncated");
        using var recovered = Open("recovery");
        Eq(recovered.Status, "recovered", "use backup");
        Eq(Snap(recovered), clean, "recover receipts");
        Eq(recovered.TrySwitch(1), "ok", "repair");
        Eq(Text(file), Text(mirror), "repair backup");
        Eq(Text(Directory.GetFiles("recovery", "*.rejected").Single()), "{truncated", "preserve rejected");
        File.WriteAllText(file, "{bad"); File.WriteAllText(mirror, "{bad2");
        using var bad = Open("recovery");
        Eq(bad.Status, "corrupt", "both damaged");
        Eq(bad.SeedSamples(), "corrupt", "no regrant");
        Eq(Text(file), "{bad", "preserve bad main"); Eq(Text(mirror), "{bad2", "preserve bad backup");
        Record("recovery", "10 forward/identity fences, one-copy recovery, two-copy refusal");
    }

    public static void Main(string[] args)
    {
        bool reopen = args.Length == 1 && args[0] == "reopen";
        if (!reopen)
        {
            trace.Add("case\tresult\tprocess_assertions");
            Loadout("swordsman"); Loadout("summoner"); Storage(); Recovery();
        }
        foreach (string version in new[] {"V11", "V12", "V13", "V14", "V15", "Jump15"}) Migrate(version, reopen);
        if (reopen)
        {
            using var after = Open("storage");
            var s = after.Read();
            Need(!s.Locked && s.Receipts["stone:convert:1"] == "select:mock_A" && s.Progress == 5 &&
                s.Presets[1][1] == s.Inventory[0].InstanceId && s.Sand == 1, "cold recovery");
            Record("storage", "process restart retained receipt, progress and references");
        }
        File.AppendAllText("trace.tsv", string.Join("\n", trace) + "\n", StoneCodec.Utf8);
        Console.WriteLine($"P102 {(reopen ? "restart" : "initial")}: {checks} assertions passed");
    }
}
