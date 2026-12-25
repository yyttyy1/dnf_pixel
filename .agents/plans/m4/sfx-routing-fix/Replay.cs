using System.Text.Json;
using static DnfPixel.M4AudioJoin.Assertions;
using static DnfPixel.M4AudioJoin.SfxKind;

namespace DnfPixel.M4AudioJoin;

public static class Replay
{
    private static readonly AudioMix On = new(.4, .6);
    private static readonly MusicScene Field = MusicScene.Field;
    private static SfxEvent E(long step, SfxKind kind, string detail = "") => new(1, step, "actor", kind, detail);
    private static void Gain(SfxOutput o, double expected) => True(Math.Abs(o.MusicGain - expected) < 1e-9,
        $"music gain {o.MusicGain} != {expected}");

    private static void More(Action<string, Action<SfxOutput>> check)
    {
        check("focus-device-mute-pause-scene", o => {
            True(!o.Push(E(0, Warning)), "silent before first mix");
            o.Update(0, On, Field, device: false);
            True(!o.Push(E(1, Warning)), "no device"); Gain(o, 0);
            o.Update(10, On, Field);
            True(!o.Push(E(1, Warning)), "no catch-up");
            True(o.Push(E(2, Warning)), "new cue"); Gain(o, .24);
            o.Update(20, On, Field, focused: false); Gain(o, 0);
            Equal(o.Active.Count, 0, "focus cleared");
            o.Update(30, On, Field); Gain(o, .4);
            True(o.Push(E(3, Warning)), "device loss test");
            o.Update(40, On, Field, device: false);
            Equal(o.Active.Count, 0, "device cleared"); Gain(o, 0);
            o.Update(50, On, Field); Gain(o, .4);
            True(o.Push(E(4, Warning)), "pause test");
            o.Update(60, On, Field, paused: true); Gain(o, .14);
            True(!o.Push(E(5, Warning)) && o.Push(E(6, UiCancel)), "only UI on pause");
            o.Update(70, On, Field); Gain(o, .4);
            True(o.Push(E(7, Warning)), "scene change test");
            o.Update(80, On, MusicScene.Town); Gain(o, .4);
            Equal(o.Active.Count, 0, "scene tails cleared");
            o.Update(90, new AudioMix(0, .6), Field);
            True(o.Push(E(8, TrialOpen)), "SFX still active"); Gain(o, 0);
            o.Update(100, On, Field); Gain(o, .4);
            True(o.Push(E(9, Warning)), "mute test"); Gain(o, .24);
            o.Update(110, new AudioMix(.4, 0), Field); Gain(o, .4);
            True(!o.Push(E(10, Warning)) && o.Active.Count == 0, "muted");
            o.Update(120, On, Field); Gain(o, .4);
            True(!o.Push(E(9, Warning)) && !o.Push(E(10, Warning)), "no stale warnings");
        });
        foreach (var op in Enum.GetValues<Transaction>()) check($"{op}-failure-cancel-retry", o => {
            o.Update(0, On, MusicScene.Town);
            var success = Enum.Parse<SfxKind>(op + "Success");
            True(!o.Push(E(1, success)), "cannot bypass receipt");
            True(o.Result(1, 2, op, "A", 1, Outcome.Failed), "failure");
            Equal(o.Active.Single().Cue.Id, "UiError", "failure tone");
            True(!o.Result(1, 3, op, "A", 1, Outcome.Committed), "same failed attempt");
            True(o.Result(1, 4, op, "B", 1, Outcome.Cancelled), "cancel");
            True(!o.Result(1, 5, op, "B", 1, Outcome.Committed), "same cancelled attempt");
            True(o.Played.Select(p => p.Event.Kind).SequenceEqual(new[] { Enum.Parse<SfxKind>(op + "Failed"), UiCancel }),
                "no success before retry");
            True(o.Result(1, 6, op, "A", 2, Outcome.Committed), "new attempt succeeds");
            o.BeginRound();
            True(!o.Result(2, 1, op, "A", 3, Outcome.Committed), "once per request");
            o.Update(1, On, MusicScene.Town, device: false);
            True(!o.Result(2, 2, op, "C", 1, Outcome.Committed), "committed while unavailable");
            o.Update(2, On, MusicScene.Town);
            True(!o.Result(2, 3, op, "C", 2, Outcome.Committed), "cannot replay muted receipt");
            Equal(o.Played.Count(p => p.Event.Kind == success), 1, "only committed retry audible");
        });
    }

    public static int Main(string[] args)
    {
        if (Program.Main() != 0) return 1;
        var bank = JsonDocument.Parse(File.ReadAllText(args[0])).RootElement;
        var cues = bank.GetProperty("cues").EnumerateArray().ToDictionary(c => c.GetProperty("id").GetString()!);
        var join = bank.GetProperty("join");
        var details = bank.GetProperty("detail");
        var before = JsonSerializer.Deserialize<Dictionary<string, string>>(
            File.ReadAllText(Path.Combine(args[1], "baseline.json")))!;
        var after = Probe.Measure();
        Equal(after.Count, 24, "candidate count");
        Equal(join.EnumerateObject().Count(), 24, "bank count");
        var changed = after.Keys.Where(k => after[k] != before[k]).ToArray();
        True(changed.ToHashSet().SetEquals(bank.GetProperty("joinPriorityDToB").EnumerateArray().Select(x => x.GetString()!))
            && changed.Length == 7 && changed.All(k => before[k] == "D" && after[k] == "B"), "unexpected routing change");
        Cue Resolve(SfxEvent e)
        {
            var kind = e.Kind.ToString();
            var id = (details.TryGetProperty(kind, out var map) && map.TryGetProperty(e.Detail, out var match)
                ? match : join.GetProperty(kind)).GetString()!;
            var cue = cues[id];
            Equal(cue.GetProperty("priority").GetString(), after[kind], $"bank priority {kind} => {id}");
            return new Cue(id, cue.GetProperty("ms").GetInt32());
        }
        var routes = after.Select(k => new { kind = k.Key, was = before[k.Key], priority = k.Value,
            cue = Resolve(E(1, Enum.Parse<SfxKind>(k.Key))).Id }).ToArray();
        var detailCount = 0;
        foreach (var map in details.EnumerateObject())
            foreach (var item in map.Value.EnumerateObject())
            {
                var e = E(1, Enum.Parse<SfxKind>(map.Name), item.Name);
                Equal(Resolve(e).Id, item.Value.GetString(), map.Name);
                detailCount++;
            }
        Equal(detailCount, 22, "18 attacks and four transaction variants");
        var tests = new List<string>();
        void Check(string id, Action<SfxOutput> replay)
        {
            replay(new SfxOutput(Resolve));
            tests.Add(id);
            Console.WriteLine("PASS " + id);
        }
        Check("six-voices-and-impact-order", o => {
            o.Update(0, On, Field);
            foreach (var kind in new[] { Swing, Hit, UiConfirm, Hurt }) True(o.Push(E(1, kind)), "fill");
            True(o.Push(E(2, BreakFailed)), "break beats D");
            True(!o.Active.Any(v => v.Sound.Event.Kind == Swing), "oldest D out");
            True(o.Push(E(3, Perfect)), "perfect beats D");
            True(!o.Push(E(4, UiCancel)), "no D over C/B");
            True(o.Push(E(5, Warning, "rift_flash"), 30), "flash");
            True(o.Push(E(6, TrialPulseWarning), 40), "pulse");
            True(!o.Push(E(7, TrialOpen), 60), "late warning suppressed");
            True(o.Push(E(8, Warning, "court_arc"), 20), "early warning replaces late");
            Equal(o.Active.Count, 6, "separate pools");
            True(o.Active.Select(v => v.Cue.Id).ToHashSet().SetEquals(new[] {
                "Hit", "Hurt", "BreakFailed", "Perfect", "WarningFlash", "WarningArc" }), "six surviving cues");
            o.Update(116, On, Field);
            Equal(o.Active.Count, 5, "flash expired at actual duration");
            True(!o.Push(E(7, TrialOpen), 60), "no delayed replay after refusal");
            True(o.Push(E(9, RoomClear)), "round end");
            Equal(o.Active.Single().Cue.Id, "RoomClear", "combat tails gone");
            Gain(o, .4);
        });
        Check("only-admitted-warnings-duck", o => {
            o.Update(0, On, Field);
            True(o.Push(E(1, Hit)), "hit"); Gain(o, .4);
            True(o.Push(E(2, Warning), 40), "first"); Gain(o, .24);
            o.Update(80, On, Field);
            True(o.Push(E(3, TrialOpen), 50), "extend"); Gain(o, .24);
            o.Update(120, On, Field);
            True(!o.Push(E(4, TrialPulseWarning), 70), "not admitted");
            o.Update(320, On, Field); Gain(o, .24);
            True(!o.Push(E(3, TrialOpen), 50), "duplicate");
            o.Update(381, On, Field); Gain(o, .4);
        });
        More(Check);
        var result = new { status = "PASS", routes, changed, detailCount, tests,
            unitySceneWiring = false, realDeviceListening = false };
        File.WriteAllText(Path.Combine(args[1], "routing.json"),
            JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }));
        Console.WriteLine($"PASS {routes.Length} priorities, {detailCount} variants, {tests.Count} output replays");
        return 0;
    }
}
