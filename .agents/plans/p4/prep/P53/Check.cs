using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.P53;
using static DnfPixel.P53.EchoBench;

static class Check
{
    static readonly JsonSerializerOptions Json = new() { IncludeFields = true };
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"), Json);
    static readonly CastId Id = new("room-1", 0, "hero-a", 7);
    static readonly Pose Start = new(280, 500, 1);
    static readonly string[] Slots = { Skill, null, null };
    static readonly Dummy Near = new("watcher-1", 370, 500, 24, 1000);
    static readonly Dummy Far = Near with { X = 760 };
    static readonly List<string> Rejected = new();
    static int replayCount, duplicateCount, ticksChecked;
    static CombatBuild Build;
    const int Duration = 120;

    static void Need(bool ok, string label)
    {
        if (!ok) throw new Exception(label);
    }
    static void Reject(string label, Action act)
    {
        try { act(); }
        catch (Exception e) when (e is InvalidOperationException || e is ArgumentException)
        { Rejected.Add(label); return; }
        throw new Exception("Accepted: " + label);
    }
    static void Same(View a, View b, string label) =>
        Need(JsonSerializer.Serialize(a) == JsonSerializer.Serialize(b), label);

    static CombatBuild Profile(int level)
    {
        var p = new GameProfile { level = level };
        p.presets.Add(new EquipmentPreset { id = p.activePresetId });
        p.unlockedSkills.AddRange(Config.skills.Select(s => s.id));
        return new CombatBuildFactory(new ProgressionCatalog(Config)).Create(p);
    }

    static EchoBench New(bool sim, Dummy[] targets, CombatBuild build = null, CastId id = null,
        string[] slots = null, int level = 50, string job = "swordsman") => new(Config, build ?? Build, slots ?? Slots, job,
            level, id ?? Id, sim, targets, Start);

    static CombatCommand Input(string test, int tick) => new(
        horizontal: test == "turn" && tick >= 57 && tick < 77 ? -1 : 0,
        depth: test == "walk" && tick >= 56 && tick < 77 ? 1 : 0,
        basicAttack: test == "basic" && tick == 57,
        equippedSkillId: tick == 1 ? Skill : null);

    // Compare the control lane to real unmodified J26 battle input, frame by frame.
    static void Compare(BattleSimulation original, View control, string test, int tick)
    {
        original.Tick(Input(test, tick));
        Need(Math.Abs(original.X - control.Actor.X) < .002f && Math.Abs(original.Y - control.Actor.Y) < .002f &&
            original.Facing == control.Actor.Facing && original.Mp == control.Mp &&
            Math.Abs(original.GetSkillCooldownMs(Skill) - control.CooldownMs) < .01f &&
            original.Enemies[0].Health == control.Targets[0].Hp && original.SegmentId == control.Phase &&
            (original.Action == CombatAction.BasicAttack) == control.BasicTick.HasValue,
            "J26 frame: " + test + "/" + tick);
        ticksChecked++;
    }

    static void Replay(EchoBench bench, Func<EchoBench> seed, Func<int, CombatCommand> input, int count)
    {
        var checkpoint = JsonSerializer.Deserialize<View>(JsonSerializer.Serialize(bench.Capture()));
        var restored = Reconnect(checkpoint, () => {
            var fromLog = seed();
            for (int i = 1; i <= count; i++) fromLog.Tick(input(i));
            return fromLog;
        }, count * TickQ);
        foreach (var h in checkpoint.Hits)
        {
            Need(!restored.TrySettle(h.Id), "replayed settled hit");
            duplicateCount++;
        }
        Need(!restored.TryTransfer(Id), "duplicate transfer");
        Same(checkpoint, restored.Capture(), "immediate restore");
        var expected = seed();
        for (int i = 1; i <= Duration; i++)
        {
            expected.Tick(input(i));
            if (i > count) restored.Tick(input(i));
        }
        Same(expected.Capture(), restored.Capture(), "resume to end");
        replayCount++;
    }

    static View Play(string test, bool sim)
    {
        var dummy = test == "allMiss" ? Far : Near;
        EchoBench Seed() => New(sim, new[] { dummy });
        var bench = Seed();
        var real = new BattleSimulation(Config, false, Build, Slots);
        var target = real.Enemies[0];
        target.X = dummy.X;
        target.Health = dummy.Hp;
        Need(real.X == Start.X && real.Y == Start.Y && target.Y == dummy.Y && target.Radius == dummy.Radius &&
            target.InstanceId == dummy.Id && real.Mp == Build.maxMp, "J26 fixture");
        for (int i = 1; i <= Duration; ++i)
        {
            bench.Tick(Input(test, i));
            if (!sim) Compare(real, bench.Capture(), test, i);
            if (i == 26 || i == 27 || i == 32 || i == 54 || i == 57 || i == 76 || i == 86)
                Replay(bench, Seed, tick => Input(test, tick), i);
        }
        var result = bench.Capture();
        Need(result.Mp == 371 && result.Transfers == (sim ? 1 : 0) && result.Pulses.Length == 3 &&
            result.Hits.All(h => h.Id.Source == Id && h.SourceSkill == Skill && h.Id.Segment == Segment) &&
            result.CooldownMs == 13000 + result.Pulses.Sum(p => p.StopQ) / 3 &&
            (sim ? result.ReleaseQ == 660 && result.FreeQ == 1380 : result.ReleaseQ == null), test);
        return result;
    }

    static View Interrupt(bool sim, int atQ)
    {
        EchoBench Seed()
        {
            var run = New(sim, new[] { Near });
            run.Advance(atQ);
            run.Hurt();
            return run;
        }
        var uninterruptedLog = Seed();
        var restored = Reconnect(uninterruptedLog.Capture(), Seed, atQ);
        restored.Advance(3000 - atQ);
        uninterruptedLog.Advance(3000 - atQ);
        Same(restored.Capture(), uninterruptedLog.Capture(), "resume interrupted");
        replayCount++;
        return restored.Capture();
    }

    static object Summary(View v) => new {
        v.Transfers, v.ReleaseQ, v.FreeQ, v.WaveEndQ,
        firstInputTick = v.FreeQ.HasValue ? (v.FreeQ + TickQ - 1) / TickQ + 1 : null,
        v.FirstWalkTick, v.BasicTick, v.Actor,
        callbacksQ = v.Pulses.Select(p => p.AtQ), stopsQ = v.Pulses.Select(p => p.StopQ),
        hits = v.Hits.Select(h => h.Id.Event), damage = v.Hits.Sum(h => h.Damage),
        v.Mp, v.CooldownMs
    };

    static void RejectSnapshots()
    {
        EchoBench Seed()
        {
            var bench = New(true, new[] { Near });
            bench.Advance(810); // 270 ms: 10 ms into first 25 ms stop
            return bench;
        }
        var current = Seed().Capture();
        Need(current.FrozenQ == 45 && current.Hits.Length == 1 &&
            current.Remaining.SequenceEqual(new[] { 1, 2 }), "mid-stop state");
        void Bad(string label, View bad) => Reject(label, () => Reconnect(bad, Seed, current.WallQ));
        Bad("stale", current with { WallQ = 809 });
        Bad("run", current with { Source = Id with { RunId = "room-0" } });
        Bad("seat", current with { Source = Id with { Seat = 1 } });
        Bad("owner", current with { Source = Id with { Owner = "hero-b" } });
        Bad("cast", current with { Source = Id with { Cast = 6 } });
        Bad("switch shape", current with { Simulated = false });
        Bad("reverse", current with { Origin = Start with { Facing = -1 } });
        Bad("duplicate event", current with { Remaining = new[] { 0, 1, 2 } });
        Bad("no stop", current with { FrozenQ = 0 });
        Bad("reset mp", current with { Mp = Build.maxMp });
        Bad("reset cd", current with { CooldownMs = 0 });
        Bad("missing hit", current with { Hits = Array.Empty<Contact>() });
        Bad("double hit", current with { Hits = current.Hits.Concat(current.Hits).ToArray() });
        Bad("heal target", current with { Targets = new[] { Near } });
        Bad("extra damage", current with { Hits = new[] { current.Hits[0] with { Damage = 999 } } });
    }

    static void ClosedRuns()
    {
        foreach (string reason in new[] { "defeat", "leave", "retry" })
        foreach (bool sim in new[] { false, true })
        {
            var run = New(sim, new[] { Near });
            run.Advance(810);
            var old = run.Capture();
            run.Clear(reason);
            var end = run.Capture();
            run.Advance(3000);
            Need(end.Remaining.Length == 0 && end.Hits.Length == 1 && end.FrozenQ == 0 &&
                !run.TrySettle(old.Hits[0].Id) && !run.TryTransfer(Id), reason);
            Same(end, run.Capture(), "terminal " + reason);
            Reject(reason + "/" + sim, () => Reconnect(old, () => run, 810));
            var next = New(sim, new[] { Near }, id: Id with { RunId = "room-2" });
            Need(!next.TrySettle(old.Hits[0].Id), "late packet");
            next.Advance(3000);
            Need(next.Capture().Hits.All(h => h.Id.Source.RunId == "room-2") &&
                next.Capture().Hits.Length == 3, "retry ownership");
        }
    }

    static View Crowd(bool reverse)
    {
        var group = new[] { Near, Near with { Id = "a", Hp = 150, Y = 532 },
            Near with { Id = "off-depth", Y = 533 }, Near with { Id = "b", X = 352 } };
        if (reverse) Array.Reverse(group);
        var run = New(true, group);
        run.Advance(660);
        Need(run.Capture().Transfers == 1 && !run.TryTransfer(Id), "transfer exactly once");
        run.Advance(120);
        var first = run.Capture();
        foreach (var h in first.Hits)
        {
            Need(!run.TrySettle(h.Id) && !run.TrySettle(h.Id with { Event = 1 }) &&
                 !run.TrySettle(h.Id with { Target = "off-depth" }), "forged contact");
        }
        Same(first, run.Capture(), "duplicate state");
        run.Advance(2220);
        var v = run.Capture();
        Need(v.Hits.Select(h => h.Id.Target).SequenceEqual(new[] { "a", "b", "watcher-1",
            "a", "b", "watcher-1", "b", "watcher-1" }) && v.Hits[3].Damage == 18 &&
            v.Pulses.Sum(p => p.StopQ) == 285 && v.Hits.Sum(h => h.Damage) == 1110, "crowd");
        return v;
    }

    static object Gear(int cd)
    {
        var build = Build.Clone();
        build.cooldownScale = cd / 14000f;
        build.basicHitMpBonus = 8;
        build.chaseHitCooldownRefundMs = 1200;
        View Run(bool sim)
        {
            var bench = New(sim, new[] { Near }, build);
            for (int tick = 1; tick <= Duration; tick++) bench.Tick(Input("basic", tick));
            return bench.Capture();
        }
        var control = Run(false);
        var echo = Run(true);
        Need(echo.BasicTick == 57 && control.BasicTick == null && echo.Mp == control.Mp && echo.Mp == 371
            && Math.Abs(echo.CooldownMs - (cd - 905)) < .01f && echo.CooldownMs == control.CooldownMs
            && echo.Hits.SequenceEqual(control.Hits), "equipment " + cd);
        return new { initialMs = cd, echo.CooldownMs, echo.Mp };
    }

    static void Main()
    {
        Build = Profile(50);
        var before = JsonSerializer.Serialize(Config, Json);
        var sample = new[] { Near };
        Reject("wrong job", () => New(true, sample, job: "summoner"));
        Reject("level 43", () => New(true, sample, level: 43));
        Reject("unlearned", () => New(true, sample, Profile(43)));
        Reject("unequipped", () => New(true, sample, slots: new string[3]));
        Reject("duplicate skill", () => New(true, sample, slots: new[] { Skill, Skill, null }));
        Reject("wrong skill", () => New(true, sample, slots: new[] { Skill, "summoner_drive", null }));
        Reject("four slots", () => New(true, sample, slots: new[] { Skill, null, null, null }));
        foreach (int index in new[] { 0, 1, 2 })
        {
            var choice = new string[3];
            choice[index] = Skill;
            var run = New(true, sample, Profile(44), slots: choice, level: 44);
            run.Advance(3000);
            Need(run.Capture().Hits.Length == 3 && run.Capture().Mp == 328, "Lv44 slots");
        }
        var rows = new Dictionary<string, object>();
        foreach (var test in new[] { "allMiss", "allHit", "turn", "walk", "basic" })
        {
            var control = Play(test, false);
            var echo = Play(test, true);
            rows[test] = new { original = Summary(control), simulation = Summary(echo) };
            Need(echo.Hits.Length == (test == "allMiss" ? 0 : 3), "released hit count");
            if (test == "turn") Need(control.Hits.Length == 2 && echo.Actor.Facing == -1 &&
                echo.Pulses[2].Facing == 1 && echo.Actor.X < Start.X && control.Actor.X == Start.X, "anchor");
            else Need(control.Hits.SequenceEqual(echo.Hits), "contact mismatch");
            if (test == "walk") Need(control.FirstWalkTick == null && echo.FirstWalkTick == 56 &&
                echo.Actor.Y > Start.Y && echo.Pulses.Last().Depth == Start.Y, "movement window");
            if (test == "basic") Need(control.BasicTick == null && echo.BasicTick == 57 &&
                echo.Pulses.Last().AtQ > 57 * TickQ, "basic window");
        }
        foreach (var q in new[] { 659, 660, 661, 810, 1350 })
        {
            var control = Interrupt(false, q);
            var echo = Interrupt(true, q);
            rows["hurtQ" + q] = new { original = Summary(control), simulation = Summary(echo) };
            Need(control.Hits.Length == (q < 780 ? 0 : q < 1335 ? 1 : 2) &&
                echo.Hits.Length == (q < 660 ? 0 : 3) && echo.Transfers == (q < 660 ? 0 : 1) &&
                control.Mp == 371 && echo.Mp == 371 && control.FreeQ == q + 1080 && echo.FreeQ == q + 1080,
                "interruption " + q);
        }
        RejectSnapshots();
        ClosedRuns();
        var crowd = Crowd(false);
        Same(crowd, Crowd(true), "deterministic targeting");
        Need(JsonSerializer.Serialize(Config, Json) == before, "J26 config mutation");
        using var p29 = JsonDocument.Parse(File.ReadAllText("report.json"));
        var gear = p29.RootElement.GetProperty("equipment").GetProperty("G09").GetProperty("derivedSwordCdMs")
            .EnumerateArray().Select(x => Gear(x.GetInt32())).ToArray();
        var report = new { authorized = Authorized, Id, rows, crowd = crowd.Hits, gear,
            ticksChecked, replayCount, duplicateCount, Rejected };
        File.WriteAllText("comparison.json", JsonSerializer.Serialize(report));
        Console.WriteLine($"PASS J26 {ticksChecked} frames, {replayCount} resumes, {duplicateCount} duplicate tickets");
    }
}
