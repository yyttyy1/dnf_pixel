namespace DnfPixel.M4AudioJoin;

public readonly record struct Cue(string Id, int Milliseconds);
public readonly record struct Voice(PlayedSfx Sound, Cue Cue, long EndMs, long ImpactStep);
public enum Transaction { Repair, Delivery, Craft }
public enum Outcome { Cancelled, Failed, Committed }

// Presentation only. The caller supplies a monotonic audio timestamp, not battle time.
public sealed class SfxOutput
{
    private readonly SfxRouter router = new();
    private readonly BgmStateMachine bgm = new();
    private readonly List<Voice> active = new(6);
    private readonly HashSet<(Transaction, string)> completed = new();
    private readonly HashSet<(Transaction, string, int)> attempts = new();
    private readonly Func<SfxEvent, Cue> resolve;
    private long now;
    private AudioMix mix;
    public SfxOutput(Func<SfxEvent, Cue> resolve) => this.resolve = resolve;
    public IReadOnlyList<Voice> Active => active;
    public IReadOnlyList<PlayedSfx> Played => router.Played;
    public double MusicGain => bgm.Gain;
    public double SfxGain => router.Focused && router.DeviceAvailable ? mix.SfxGain : 0;

    public void Update(long audioMs, AudioMix levels, MusicScene scene,
                       bool paused = false, bool focused = true, bool device = true)
    {
        if (audioMs < now) throw new ArgumentOutOfRangeException(nameof(audioMs));
        var elapsed = (audioMs - now) / 1000d;
        now = audioMs;
        mix = levels;
        var changed = scene != bgm.Current;
        router.Focused = bgm.Focused = focused;
        router.DeviceAvailable = bgm.DeviceAvailable = device;
        router.ApplyMix(mix);
        if (changed || SfxGain <= 0) active.Clear();
        active.RemoveAll(v => v.EndMs <= now || (paused && !Menu(v.Sound.Event.Kind)));
        if (changed || paused || SfxGain <= 0 || levels.MusicGain <= 0) bgm.CancelWarning();
        bgm.SetScene(scene);
        bgm.SetPaused(paused);
        bgm.Tick(elapsed, levels.MusicGain, now / 1000d);
    }

    public void BeginRound()
    {
        active.Clear();
        router.Clear();
        bgm.CancelWarning();
        bgm.Tick(0, mix.MusicGain, now / 1000d);
    }

    private static bool Menu(SfxKind kind) => kind is SfxKind.UiConfirm or SfxKind.UiCancel or SfxKind.UiError;

    public bool Push(SfxEvent e, long impactStep = long.MaxValue)
    {
        if (e.Kind is SfxKind.RepairSuccess or SfxKind.RepairFailed or SfxKind.DeliverySuccess
            or SfxKind.DeliveryFailed or SfxKind.CraftSuccess or SfxKind.CraftFailed) return false;
        return Route(e, impactStep);
    }

    // Bound to an authoritative result. One attempt cannot both fail and succeed.
    public bool Result(long round, long step, Transaction op, string request, int attempt,
                       Outcome outcome, string detail = "")
    {
        if (string.IsNullOrWhiteSpace(request) || attempt < 1 || !Enum.IsDefined(op) || !Enum.IsDefined(outcome)
            || completed.Contains((op, request)) || !attempts.Add((op, request, attempt))) return false;
        var success = outcome == Outcome.Committed;
        if (success) completed.Add((op, request));
        var kind = outcome == Outcome.Cancelled ? SfxKind.UiCancel : op switch
        {
            Transaction.Repair => success ? SfxKind.RepairSuccess : SfxKind.RepairFailed,
            Transaction.Delivery => success ? SfxKind.DeliverySuccess : SfxKind.DeliveryFailed,
            _ => success ? SfxKind.CraftSuccess : SfxKind.CraftFailed
        };
        return Route(new SfxEvent(round, step, $"{op}:{request}:{attempt}", kind, detail), long.MaxValue);
    }

    private bool Route(SfxEvent e, long impactStep) => router.Push(e, sound =>
    {
        if (bgm.Paused && !Menu(e.Kind)) return false;
        var cue = resolve(e);
        if (cue.Milliseconds <= 0 || string.IsNullOrEmpty(cue.Id)) return false;
        if (e.Kind is SfxKind.RoomClear or SfxKind.Defeat or SfxKind.TrialVictory or SfxKind.TrialFailure)
        {
            active.Clear();
            bgm.CancelWarning();
        }
        var warning = sound.Priority == SfxPriority.A;
        var count = 0;
        var victim = -1;
        for (var i = 0; i < active.Count; ++i)
        {
            var v = active[i];
            if ((v.Sound.Priority == SfxPriority.A) != warning) continue;
            count++;
            // A: latest landing loses. Others: lowest priority, oldest at equal priority.
            if (victim < 0 || (warning ? v.ImpactStep >= active[victim].ImpactStep
                                       : v.Sound.Priority > active[victim].Sound.Priority)) victim = i;
        }
        if (count >= (warning ? 2 : 4))
        {
            var tail = active[victim];
            if (warning ? impactStep >= tail.ImpactStep : sound.Priority > tail.Sound.Priority) return false;
            active.RemoveAt(victim);
        }
        active.Add(new Voice(sound, cue, now + cue.Milliseconds, impactStep));
        if (warning && mix.MusicGain > 0 && bgm.Current != MusicScene.None) bgm.NotifyWarning(now / 1000d);
        bgm.Tick(0, mix.MusicGain, now / 1000d);
        return true;
    });
}
