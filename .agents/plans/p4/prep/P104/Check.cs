using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.P53;
using DnfPixel.P102;
using DnfPixel.P104;
using static DnfPixel.P104.BattleLock;

static class Check
{
    const string Sword = "swordsman", Summon = "summoner";
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions { IncludeFields = true });
    static readonly List<string> Rejections = new();
    static readonly List<string> Trace = new() {
        "pair\ttick\tseat\tcommand\tresult\tactive\tremaining\tmp\tbusyQ\tcdQ\tfrozenQ\tlastSequence\tevents(cast/preset/event@target)"
    };
    static readonly List<object> Cases = new();
    static int checks, resumes, comparisons;

    static void Need(bool ok, string label)
    {
        ++checks;
        if (!ok) throw new Exception(label);
    }
    static void Reject(string label, Action act)
    {
        try { act(); }
        catch (Exception e) when (e is InvalidOperationException || e is ArgumentException)
        { Rejections.Add(label); return; }
        throw new Exception("Accepted: " + label);
    }
    static string Text(Frame v) => JsonSerializer.Serialize(v);
    static Frame Copy(Frame v) => JsonSerializer.Deserialize<Frame>(Text(v));
    static void Same(Frame a, Frame b, string label) => Need(Text(a) == Text(b), label);

    static StoneStore Store(int seat, string job, int initial = 0)
    {
        // Same character label, distinct immutable player/seat bindings. No path = no disk access.
        var store = new StoneStore("owner-" + seat, "hero-1", job, samples: true);
        Need(store.SeedSamples() == "ok", "seed samples");
        var items = store.Read().Inventory;
        for (int r = 0; r < 2; r++)
        for (int c = 0; c < 3; c++)
            Need(store.TrySet(r, c, null, items[c == 0 ? r : c + 1].InstanceId) == "ok", "fill preset");
        if (initial != 0) Need(store.TrySwitch(initial) == "ok", "initial selection");
        Need(store.SetRoom(true) == "ok", "enter");
        var entry = store.Read();
        for (int r = 0; r < 2; r++)
        for (int c = 0; c < 3; c++)
            Need(store.TrySet(r, c, entry.Presets[r][c], null) == "locked", "frozen slot");
        Need(store.TrySwitch(initial ^ 1) == "locked" &&
            store.Transact(entry.Revision, draft => { draft.Sand = 0; return "ok"; }) == "locked", "locked store");
        return store;
    }

    // Run P53 against the J30 skill timeline before playback. Each pulse keeps its actual callbacks,
    // absolute stop and target IDs. Collision/HP live only in that disposable copy.
    static (Sample move, EchoBench.View[] views) Blade(bool handoff, int targets)
    {
        var profile = new GameProfile { level = 50 };
        profile.presets.Add(new EquipmentPreset { id = profile.activePresetId });
        profile.unlockedSkills.AddRange(Config.skills.Select(x => x.id));
        var build = new CombatBuildFactory(new ProgressionCatalog(Config)).Create(profile);
        build.maxMp = 100;
        var bench = new EchoBench(Config, build, new[] { EchoBench.Skill, null, null }, Sword, 50,
            new EchoBench.CastId("probe", 0, "hero-1", 1), handoff,
            Enumerable.Range(0, targets).Select(i => new EchoBench.Dummy("target-" + i, 370, 500, 24, 1000)),
            new EchoBench.Pose(280, 500, 1));
        var views = new EchoBench.View[121];
        for (int t = 0; t <= 120; t++)
        {
            if (t > 0) bench.Advance(TickQ);
            views[t] = bench.Capture();
        }
        var last = views.Last();
        var def = Config.Skill(EchoBench.Skill);
        Need(last.Pulses.Length == 3 && last.Hits.Length == 3 * targets && last.Mp == 40 &&
            last.Transfers == (handoff ? 1 : 0) && last.FreeQ.HasValue, "P53/J30 event source");
        var move = new Sample(EchoBench.Skill, handoff ? "entity:edge_storm_echo" : "actor",
            (int)def.mp, (int)(3000 * def.cooldown), last.FreeQ.Value,
            last.Pulses.Select(p => new Pulse(p.AtQ, p.StopQ, EchoBench.Segment, p.Event,
                last.Hits.Where(h => h.Id.Event == p.Event).Select(h => h.Id.Target).ToArray())).ToArray());
        return (move, views);
    }

    static void CompareToTimeline()
    {
        using var owner = Store(0, Sword);
        foreach (bool transfer in new[] { true, false })
        foreach (int count in new[] { 0, 1, 2 })
        {
            var (sample, oracle) = Blade(transfer, count);
            var room = Open("timeline", owner.Read(), samples: true);
            Need(room.Cast(0, 1, sample) == "ok", "start blade");
            int ready = (sample.FreeQ + TickQ - 1) / TickQ;
            for (int t = 0; t <= 120; t++)
            {
                if (t > 0) room.Advance(1);
                if (t == ready - 1) Need(room.TrySwitch(0, 1, 2) == "busy", "final busy frame");
                if (t == ready) Need(room.TrySwitch(0, 1, 3) == "ok", "first free boundary");
                var now = room.Capture();
                var source = oracle[t];
                var timer = now.Seats[0].Cooldowns.Single();
                Need(now.Seats[0].Mp == source.Mp && Math.Abs(timer.LeftQ - source.CooldownMs * 3) < .02 &&
                    timer.FrozenQ == source.FrozenQ && (now.Seats[0].BusyQ == 0) == source.FreeQ.HasValue &&
                    now.History.Select(x => (x.AtQ, x.Id.Event, x.Id.Target)).SequenceEqual(
                        source.Hits.Select(x => ((long)x.AtQ, x.Id.Event, x.Id.Target))), "P53 mismatch t=" + t);
                ++comparisons;
            }
            room.Close();
        }
    }

    // No summon segment permission exists. This is a made-up command trace, not a skill proposal.
    static readonly Sample Mock = new("mock_C", "mock_companion", 15, 18000, 1000, new[] {
        new Pulse(780, 75, "mock_order", 0, new[] { "target-0" }),
        new Pulse(1335, 75, "mock_order", 1, new[] { "target-0" }),
        new Pulse(1890, 135, "mock_order", 2, new[] { "target-0" })
    });
    static readonly Sample Follow = new("mock_follow", "actor", 5, 2100, 250, new[] {
        new Pulse(200, 0, "mock_strike", 0, new[] { "target-0" })
    });

    static void Pair(string pair, string first, string second)
    {
        using var a = Store(0, first);
        using var b = Store(1, second, 1);
        var entry = new[] { a.Read(), b.Read() };
        var blade = Blade(true, 1).move;
        var moves = new[] { first == Sword ? blade : Mock, second == Sword ? blade : Mock };
        var main = Open(pair, a.Read(), b.Read(), true);
        var restored = Open(pair, a.Read(), b.Read(), true);
        var starts = new[] { 56, 63 }; // seat 1 deliberately switches 7 ticks after seat 0
        int now = 0, count = 0;
        void Log(int seat, string cmd, string result)
        {
            var snap = main.Capture();
            var row = snap.Seats[seat];
            var cd = row.Cooldowns.SingleOrDefault(x => x.Skill == moves[seat].Skill);
            var hits = snap.History.Where(h => h.Id.Origin.Seat == seat).Select(h =>
                $"{h.Id.Origin.Cast}/{h.Id.Origin.Preset}/{h.Id.Event}@{h.Id.Target}");
            Trace.Add(string.Join("\t", pair, now, seat, cmd, result, row.Active, row.Remaining, row.Mp,
                row.BusyQ, cd?.LeftQ ?? 0, cd?.FrozenQ ?? 0, row.Sequence, string.Join(";", hits)));
        }
        void Run(int seat, string cmd, string expected, Func<BattleLock, string> act)
        {
            Need(act(main) == expected && act(restored) == expected, $"{pair}/{now}/{seat}/{cmd}");
            Same(main.Capture(), restored.Capture(), "after input");
            Log(seat, cmd, expected);
        }
        void To(int t)
        {
            // Uneven steps vs. per-tick playback, with real JSON checkpoint round trips.
            main.Advance(t - now);
            for (; now < t; ++now) restored.Advance(1);
            var view = main.Capture();
            Same(view, restored.Capture(), "before restore");
            var old = restored;
            var payload = Copy(old.Capture());
            restored = old.Resume(payload);
            payload.Seats[0] = null;
            if (payload.History.Length != 0) payload.History[0] = null;
            if (payload.Pending.Length != 0) payload.Pending[0] = null;
            Same(view, restored.Capture(), "after restore");
            Need(view.Tick == t, "restored tick");
            ++resumes;
            ++count;
            for (int seat = 0; seat < 2; seat++)
            {
                Need(restored.TrySwitch(seat, seat ^ 1, view.Seats[seat].Sequence) == "stale", "no repeated key");
                if (t > starts[seat] && t <= starts[seat] + SwitchTicks)
                    Need(restored.Remaining(seat) == SwitchTicks - t + starts[seat], "remaining");
                Log(seat, "resume", "ok");
            }
        }

        for (int s = 1; s >= 0; --s) // reverse issue order; tied contacts resolve by roster seat
        {
            Run(s, "cast", "ok", r => r.Cast(s, 1, moves[s]));
            Run(s, "switch", "busy", r => r.TrySwitch(s, s ^ 1, 2));
        }
        foreach (int t in new[] { 0, 26, 27, 31, 32, 34, 40, 53, 54, 55 }) To(t);
        void Switch(int s)
        {
            // The delayed tap from tick 0 cannot fire when the actor becomes free.
            Run(s, "retry-2", "stale", r => r.TrySwitch(s, s ^ 1, 2));
            var before = main.Capture().Seats[s];
            Run(s, "switch", "ok", r => r.TrySwitch(s, s ^ 1, 3));
            var after = main.Capture().Seats[s];
            Need(after.Remaining == 3600 && after.Active == (s ^ 1) && after.Mp == before.Mp &&
                after.Cooldowns.SequenceEqual(before.Cooldowns), "switch is free");
            Run(s, "old-skill", "skill_cd", r => r.Cast(s, 4, moves[s]));
            Run(s, "follow", "ok", r => r.Cast(s, 5, Follow));
        }
        To(56);
        Switch(0);
        To(57);
        Need(main.Active(1) == 1 && main.Remaining(1) == 0, "independent switch");
        To(63);
        Switch(1);
        foreach (int t in new[] { 64, 71, 75, 76, 77, 81, 86, 120, 176, 731, 1692, 3655 }) To(t);
        for (int s = 0; s < 2; s++)
        {
            var frame = restored.Capture();
            var hits = frame.History.Where(h => h.Id.Origin.Seat == s).ToArray();
            Need(hits.Select(h => (h.Id.Origin.Cast, h.Id.Event)).SequenceEqual(
                new[] { (1, 0), (1, 1), (2, 0), (1, 2) }), "interleaved order");
            Need(hits[3].AtQ == 1890 && hits[3].Id.Origin == hits[0].Id.Origin &&
                hits[3].Id.Origin.Carrier == moves[s].Carrier && hits[3].Id.Origin.Preset == s &&
                hits[2].Id.Origin.Preset == (s ^ 1) && hits[2].Id.Origin.Slots != hits[3].Id.Origin.Slots &&
                hits.All(h => h.Id.Origin.Player == entry[s].Player && h.Id.Origin.Character == entry[s].Character &&
                    h.Id.Origin.Run == pair && h.Id.Origin.Slots.Left.Instance ==
                        entry[s].Presets[h.Id.Origin.Preset][0]), "old/new owner and shape");
            Need(frame.Pending.Length == 0 && frame.Seats[s].Cooldowns.Length == 0 &&
                frame.Seats[s].Mp == 100 - moves[s].Cost - Follow.Cost, "ledger stable");
            Run(s, "switch-back", "cooling", r => r.TrySwitch(s, s, 6));
        }
        To(3656);
        Run(0, "retry-6", "stale", r => r.TrySwitch(0, 0, 6));
        Run(0, "switch-back", "ok", r => r.TrySwitch(0, 0, 7));
        To(3662);
        Run(1, "early", "cooling", r => r.TrySwitch(1, 1, 7));
        To(3663);
        Run(1, "switch-back", "ok", r => r.TrySwitch(1, 1, 8));
        var final = main.Capture();
        Need(final.History.Select(h => h.Id.Origin.Seat).SequenceEqual(new[] {0,1,0,1,0,1,0,1}) &&
            final.History.Distinct().Count() == 8 && main.Remaining(0) == 3593 && main.Remaining(1) == 3600,
            "deterministic dual-seat tie order");
        Cases.Add(new { pair, first, second, restores = count,
            history = final.History.Select(h => new { h.AtQ, h.Id.Origin.Seat, h.Id.Origin.Cast,
                h.Id.Origin.Preset, h.Id.Origin.Carrier, h.Id.Event }),
            finish = final.Seats.Select(row => new { row.Mp, row.Remaining, row.Active }) });
        main.Close();
        restored.Close();
        for (int s = 0; s < 2; s++)
        {
            var store = s == 0 ? a : b;
            Need(store.SetRoom(false) == "ok", "return");
            var back = store.Read();
            Need(!back.Locked && back.Revision == entry[s].Revision && back.Active == entry[s].Active &&
                back.Referenced.SequenceEqual(entry[s].Referenced) && back.Sand == entry[s].Sand &&
                back.Inventory.SequenceEqual(entry[s].Inventory), "town unchanged");
            Need(store.TrySet(1, 0, back.Presets[1][0], null) == "ok", "town editable");
        }
    }

    static void BadInputs()
    {
        using var a = Store(0, Sword);
        using var b = Store(1, Summon);
        using var empty = new StoneStore("empty", "hero", Sword, samples: true);
        Need(empty.SetRoom(true) == "ok", "empty inventory");
        var zero = Open("empty", empty.Read(), samples: true);
        Need(zero.Capture().Seats[0].Locked.A == new Row(null, null, null), "zero slots");
        Need(zero.TrySwitch(1, 0, 1) == "seat" && zero.TrySwitch(0, 2, 1) == "preset" &&
             zero.TrySwitch(0, 0, 2) == "same" && zero.Remaining(0) == 0, "denied without cooldown");
        zero.Close();
        Reject("default-off", () => Open("disabled", a.Read()));
        Reject("no-run", () => Open(" ", a.Read(), samples: true));
        Reject("duplicate-owner", () => Open("repeat", a.Read(), a.Read(), true));
        void BadRow(string name, Action<StoneState> edit)
        {
            var s = a.Read(); edit(s);
            Reject(name, () => Open("bad", s, samples: true));
        }
        BadRow("town", s => s.Locked = false);
        BadRow("row-width", s => s.Presets[1] = new string[4]);
        BadRow("unknown-item", s => s.Presets[1][1] = "foreign");
        BadRow("two-same-skill", s => s.Presets[1][1] = s.Presets[0][0]);
        BadRow("job", s => s.Job = Summon);
        BadRow("pool-order", s => Array.Reverse(s.Pool));
        BadRow("closed-pool", s => s.Pool = Array.Empty<string>());
        var sa = a.Read();
        var room = Open("bad", sa, b.Read(), true);
        var locked = room.Capture();
        sa.Presets[0][0] = null;
        sa.Presets[1][0] = null;
        sa.Inventory[0] = default;
        Same(locked, room.Capture(), "no aliases");
        var move = Blade(true, 1).move;
        var dup = new[] { move.Pulses[0], move.Pulses[1] with { Event = 0 } };
        var bad = new[] { move.Pulses[0] with { Targets = new[] { "target-0", "target-0" } } };
        Need(room.Cast(0, 1, move with { Pulses = dup }) == "invalid" &&
            room.Cast(0, 2, move with { Pulses = bad }) == "invalid" &&
            room.Cast(0, 3, move with { Cost = 101 }) == "mp" &&
            room.Capture().Seats[0].Mp == 100 && room.Capture().Pending.Length == 0, "reject invalid cast atomically");
        Need(room.Cast(0, 4, move) == "ok" && room.Cast(1, 1, Mock) == "ok", "two casts");
        var old = room.Capture();
        room.Advance(56);
        var atBoundary = room.Capture();
        Need(room.TrySwitch(0, 1, 5) == "ok", "switch before late contact");
        var good = room.Capture();
        void BadFrame(string name, Frame frame)
        {
            Reject(name, () => room.Resume(frame));
            Same(good, room.Capture(), "failure must not consume state");
        }
        void BadSeat(string name, SeatFrame row) => BadFrame(name, good with { Seats = new[] { row, good.Seats[1] } });
        var hero = good.Seats[0];
        var first = good.Pending[0];
        BadFrame("stale-tick", old);
        BadFrame("same-tick-before-switch", atBoundary);
        BadFrame("another-run", good with { Run = "other" });
        BadFrame("swapped-seats", good with { Seats = good.Seats.Reverse().ToArray() });
        BadFrame("missing-history", good with { History = Array.Empty<Hit>() });
        BadFrame("duplicate-hit", good with { History = good.History.Append(good.History[0]).ToArray() });
        BadFrame("reordered-hit", good with { History = good.History.Reverse().ToArray() });
        BadFrame("missing-late-hit", good with { Pending = Array.Empty<Due>() });
        BadFrame("new-preset-on-old-cast", good with { Pending = new[] {
            first with { Id = first.Id with { Origin = first.Id.Origin with { Preset = 1 } } }, good.Pending[1] } });
        BadSeat("player", hero with { Locked = hero.Locked with { Player = "owner-1" } });
        BadSeat("wrong-revision", hero with { Locked = hero.Locked with { Revision = 0 } });
        BadSeat("backup-edited", hero with { Locked = hero.Locked with { A = hero.Locked.B } });
        BadSeat("mp-reset", hero with { Mp = 100 });
        BadSeat("skill-cd-reset", hero with { Cooldowns = Array.Empty<Timer>() });
        BadSeat("switch-cd-reset", hero with { Remaining = 0 });
        BadSeat("sequence-reset", hero with { Sequence = 0 });
        BadSeat("cast-reuse", hero with { Casts = 0 });
        Reject("reverse-clock", () => room.Advance(-1));
        var next = room.Resume(Copy(good));
        Reject("old-instance", () => room.Resume(good));
        Reject("second-writer", () => room.Advance(100));
        var pending = next.Capture();
        next.Close();
        Reject("reopen-after-leave", () => next.Resume(pending));
        var retry = Open("retry", a.Read(), b.Read(), true);
        retry.Advance(100);
        Need(retry.Capture().History.Length == 0 && retry.Remaining(0) == 0 && retry.Active(0) == 0,
            "no pending from prior attempt");
        retry.Close();
    }

    public static void Main()
    {
        Need(Hz == ExpeditionLink.Hz && TickQ == EchoBench.TickQ && SwitchTicks == 3600,
            "J30/P53/P71 clock drift");
        CompareToTimeline();
        Pair("SS", Sword, Sword);
        Pair("SC", Sword, Summon);
        Pair("CC", Summon, Summon);
        BadInputs();
        var report = new { authorized = Authorized, defaultOn = !Rejections.Contains("default-off"), checks,
            pairedRestores = resumes, comparisons,
            rejected = Rejections, cases = Cases };
        File.WriteAllText("result.json", JsonSerializer.Serialize(report));
        File.WriteAllText("replay.tsv", string.Join("\n", Trace) + "\n");
        Console.WriteLine($"{checks} checks, {comparisons} P53 frames, {resumes} restores, {Rejections.Count} rejections");
    }
}
