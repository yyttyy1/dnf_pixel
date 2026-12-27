using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

// Only explicit paths in a newly created isolated directory. No application data lookup.
internal partial class Probe
{
    static CombatConfig config;
    static StreamWriter log;
    readonly List<(string action, string request, string result, string payload)> journal =
        new List<(string, string, string, string)>();
    string name, file, archive, root;
    byte[] source;
    int version;
    Campaign game;
    ProgressionService S => game.Service;
    string State => ProfileCodec.Encode(game.P);
    string Disk => Bytes(file) + "|" + Bytes(file+".bak");
    static string Bytes(string path) => File.Exists(path) ? Convert.ToBase64String(File.ReadAllBytes(path)) : "-";
    static void Check(bool test, string message)
    {
        if (!test) throw new InvalidDataException(message);
    }

    static void Main(string[] args)
    {
        Check(args.Single()=="p21" && !Directory.Exists("隔离核账"), "fresh P21 directory required");
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        using (log = new StreamWriter("actual.jsonl") { AutoFlush=true })
        foreach (var input in Directory.GetFiles("fixtures", "*.json").OrderBy(p=>p, StringComparer.Ordinal))
            new Probe().Run(input);
    }

    void Run(string input)
    {
        name = Path.GetFileNameWithoutExtension(input);
        root = Directory.CreateDirectory(Path.Combine("隔离核账",name)).FullName;
        source = File.ReadAllBytes(input);
        var preview = SaveEnvelope.Decode(File.ReadAllText(input), out version, out _);
        var roster = new CharacterRoster(root);
        file = roster.SavePath(CharacterRoster.Original);
        archive = file+".v"+version+".original";
        File.WriteAllBytes(file, source);
        var shown = roster.Preview(CharacterRoster.Original, config);
        Check(shown.classId=="swordsman" && shown.level==preview.level && shown.echo.Count==preview.echo.Count &&
            Directory.GetFiles(root).Length==1 && source.SequenceEqual(File.ReadAllBytes(file)), "preview changed input");
        CheckWriteFailure();
        game = Open(file);
        string initial = State;
        Record("migration");
        Reload();
        Record("reload");
        CheckSeats(roster);
        RehearseRecovery(initial);
        Check(source.SequenceEqual(File.ReadAllBytes(input)) && Directory.GetFiles(root,"*.original").Length==1,
            "original changed or duplicated");
        Console.WriteLine("PASS " + name);
    }

    static Campaign Open(string path)
    {
        var result = new Campaign(config, path);
        // v4/v5 without a pending bridge migrate on the next successful write.
        SaveEnvelope.Decode(File.ReadAllText(path), out int diskVersion, out _);
        if (diskVersion < SaveEnvelope.CurrentVersion) Check(result.Service.SaveNow(out var why), why);
        return result;
    }

    void Original()
    {
        Check(File.GetAttributes(archive).HasFlag(FileAttributes.ReadOnly) &&
            source.SequenceEqual(File.ReadAllBytes(archive)), "lost original: " + name);
    }

    void CheckWriteFailure()
    {
        string before = Disk;
        using (var blocker = new FileStream(file+".tmp", FileMode.CreateNew, FileAccess.Write, FileShare.None))
        {
            if (version < 4)
            {
                bool rejected = false;
                try { _ = new Campaign(config, file); }
                catch (InvalidOperationException e) when (e.Message.Contains("原子结算未提交")) { rejected = true; }
                Check(rejected, "migration should fail on locked temp");
            }
            else
            {
                game = new Campaign(config, file);
                string old = State;
                Check(!S.SaveNow(out _) && old==State, "delayed migration wrote on failure");
            }
        }
        Check(before==Disk, "failed migration changed old main or backup");
        Original();
    }

    void Reload()
    {
        string old = State, before = Disk;
        game = new Campaign(config, file);
        Check(State==old && before==Disk, "reload mutated profile");
    }

    void Record(string action, string result="Ok")
    {
        Original();
        var disk = SaveEnvelope.Decode(File.ReadAllText(file), out int v, out string payload);
        Check(v==6 && payload==State && ProfileCodec.Encode(disk)==State, "memory / disk mismatch");
        foreach (var item in game.P.inventory.Where(i=>S.Catalog.Item(i.itemId).slot=="weapon"))
            Check(S.EnhancementLevel(item)==game.P.weaponForge.level, "per-instance level leaked");
        log.WriteLine(JsonSerializer.Serialize(new {name, action, result, payload}));
    }

    void RehearseRecovery(string expected)
    {
        string before = Disk;
        var folder = Directory.CreateDirectory(Path.Combine(root,"回退"));
        string copy = Path.Combine(folder.FullName,"save.json");
        File.WriteAllText(copy, "broken-main");
        File.WriteAllBytes(copy+".bak", File.ReadAllBytes(archive));
        Check(new ProfileStorage(copy).Load().Status==ProfileLoadStatus.RecoveredBackup, "no fallback");
        var replay = new Campaign(config,copy);
        if (version>=4) Check(replay.Service.SaveNow(out string why),why);
        var rejected = Directory.GetFiles(folder.FullName,"*.rejected-*").Single();
        Check(File.ReadAllText(rejected)=="broken-main" && source.SequenceEqual(File.ReadAllBytes(copy+".bak")) &&
            source.SequenceEqual(File.ReadAllBytes(copy+".v"+version+".original")) &&
            ProfileCodec.Encode(replay.P)==expected && ProfileCodec.Encode(new Campaign(config,copy).P)==expected &&
            before==Disk, "backup roll-forward drift");
        Original();
        string recovered = ProfileCodec.Encode(replay.P);
        log.WriteLine(JsonSerializer.Serialize(new {name, action="rollback", result="RecoveredBackup", payload=recovered}));
        // Same archival bytes, no file locks or retries, a different sword and caller seed.
        // Each paid result (including failures), fee, request and free follow-up must match.
        foreach (var entry in journal)
        {
            string other = replay.P.inventory.Single(i=>i.itemId=="watchman_blade").instanceId;
            var step = entry.action=="free" || entry.action=="paid"
                ? replay.Service.Enhance(other,987654321,entry.request)
                : replay.Service.Craft(entry.action,entry.request);
            Check(step.Ok && step.Code.ToString()==entry.result && ProfileCodec.Encode(replay.P)==entry.payload,
                "outcome or ledger changed after rollback: "+entry.request);
        }
        Check(ProfileCodec.Encode(new Campaign(config,copy).P)==State && before==Disk,
            "rollback did not reach identical final save");
        Original();
    }
}
