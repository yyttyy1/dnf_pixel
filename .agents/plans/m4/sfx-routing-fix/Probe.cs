using System.Text.Json;

namespace DnfPixel.M4AudioJoin;

public static class Probe
{
    public static Dictionary<string, string> Measure()
    {
        var router = new SfxRouter();
        router.ApplyMix(new AudioMix(.4, .6));
        foreach (var kind in Enum.GetValues<SfxKind>())
            Assertions.True(router.Push(new SfxEvent(1, 1, "probe", kind)), $"missing route: {kind}");
        return router.Played.ToDictionary(s => s.Event.Kind.ToString(), s => s.Priority.ToString());
    }

    public static void Main(string[] args) =>
        File.WriteAllText(Path.Combine(args[1], "baseline.json"), JsonSerializer.Serialize(Measure()));
}
