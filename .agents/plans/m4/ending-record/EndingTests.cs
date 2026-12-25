using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;

public sealed class EndingTests
{
    const string Flag = "ending:ENDGAME_TRIAL";
    const ulong Seed = 20261224;
    static CombatConfig data;
    static RegionLink[] areas;
    static NodeLink[] links;
    static RewardRow[] rows;
    static TrialRules rules;
    static Cue[] cues;

    readonly string path;
    readonly ProgressionService service;
    readonly ChapterRoute route;
    readonly TrialGate gate;
    GameProfile P => service.Profile;
    bool Done => P.world.worldFlags.Contains(Flag);
    string Id => gate.PendingEndingId;

    EndingTests(string file)
    {
        path = file;
        service = new ProgressionService(data, new ProfileStorage(path));
        route = RegionalClaims.Open(service, areas, links, rows, (id, branch) => throw new InvalidOperationException(id));
        gate = new TrialGate(service, route, data, rules, cues);
    }

    static void Check(bool result, string why)
    {
        if (!result) throw new InvalidOperationException(why);
    }

    // Only the chapter prefix is synthetic. All credentials below require real trial inputs.
    static EndingTests Prepare(string root, string name)
    {
        string file = Path.Combine(root, name + ".json");
        var s = new EndingTests(file).service;
        Check(M4.Integration.LegacyBridge.Prepare(s, rows, out var error), error);
        Check(s.TryCommitAtomic(p => {
            p.world.worldFlags.AddRange(new[] { "choice:C2-A", "choice:C3-B", "choice:C4-A" });
            foreach (var r in rows.Where(x => x.Required == 1))
            {
                s.AddExperience(p, r.XP);
                p.claimedRewards.Add(r.RewardId);
                if (r.Kind == "encounter") p.world.worldFlags.Add(r.Trigger);
            }
            return null;
        }, out error), error);
        var result = new EndingTests(file);
        Check(result.P.level == 90 && !result.Done && File.Exists(file + ".bak"), "Bad v3 setup");
        return result;
    }

    Action Snapshot()
    {
        var original = P;
        var memory = ProfileCodec.Encode(P);
        var primary = File.ReadAllBytes(path);
        var backup = File.ReadAllBytes(path + ".bak");
        return () => Check(original == P && ProfileCodec.Encode(P) == memory &&
            File.ReadAllBytes(path).SequenceEqual(primary) && File.ReadAllBytes(path + ".bak").SequenceEqual(backup),
            "Unexpected profile or disk change: " + Path.GetFileName(path));
    }

    void Start() => Check(gate.Enter(Seed) && Id == null, "Could not start clean trial");
    void Reject(string token) => Check(!gate.TryRecordEnding(token, out string why) && !string.IsNullOrEmpty(why),
        "Accepted invalid or stale request");

    string Win()
    {
        var pilot = new TrialInputs("plain");
        while (gate.State == TrialState.Fighting && gate.Elapsed < 4000) gate.Tick(pilot.Next(gate));
        Check(gate.State == TrialState.Cleared && gate.BossHp == 0 && gate.Ending == TrialDecision.PendingReview,
            "Not a real win: " + gate.Failure);
        string exact = gate.Elapsed + ":Victory:ENDGAME_TRIAL";
        Check(Id == null, "State alone produced a credential");
        Reject(exact);
        int victories = 0;
        while (gate.TryDrain(out string signal))
        {
            if (signal == exact) victories++;
            if (victories == 0) Check(Id == null, "Non-victory event produced a credential");
        }
        Check(victories == 1 && (Done ? Id == null : !string.IsNullOrEmpty(Id)), "Credential count or replay");
        return Id;
    }

    void Revoke()
    {
        Action check = Snapshot();
        Reject(null);
        Reject(Flag);
        Start();
        gate.Tick(default);
        Reject(Guid.NewGuid().ToString("N"));
        Check(gate.ReturnToTown() && !gate.TryDrain(out _), "Mid-fight exit");
        Reject(Flag);
        Start();
        while (gate.State == TrialState.Fighting && gate.Elapsed < 4000) gate.Tick(default);
        while (gate.TryDrain(out _)) { }
        Check(gate.State == TrialState.Failed && Id == null, "Defeat issued a credential");
        Reject(Flag);
        Check(gate.Retry(), "Fight retry");
        string old = Win();
        Check(gate.ReturnToTown() && Id == null, "Exit did not revoke victory");
        Reject(old);
        Start();
        Reject(old);
        string next = Win();
        Check(next != old, "Reused victory id");
        Reject(old);
        route.ReturnToTown();
        var other = new TrialGate(service, route, data, rules, cues);
        Check(other.Enter(Seed) && Id == null, "Old gate retained visit");
        Reject(next);
        Check(other.ReturnToTown(), "Stale request disturbed new visit");
        check();
        Console.WriteLine("PASS no credential / defeat / midpoint exit / undrained victory / old visit & route reset");
    }

    void FailSave(string id)
    {
        Action check = Snapshot();
        using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Check(!gate.TryRecordEnding(id, out string why) && why.Contains("未提交"), "Expected real save failure");
        Check(!Done && Id == id && !gate.Retry() && service.ActiveAdventures == 1,
            "Write failure consumed the victory or restarted combat");
        check();
    }

    void Persist()
    {
        var stale = new EndingTests(path);
        stale.Start();
        string competitor = stale.Win();
        Start();
        string id = Win();
        FailSave(id);
        Reject(competitor);
        FailSave(id);
        var oldMain = File.ReadAllBytes(path);
        var expected = P.Clone();
        expected.world.worldFlags.Add(Flag);
        Check(gate.TryRecordEnding(id, out string why), why);
        Check(Done && Id == null && gate.Ending == TrialDecision.PendingReview &&
            ProfileCodec.Encode(P) == ProfileCodec.Encode(expected), "More than the completion flag changed");
        var saved = SaveEnvelope.Decode(File.ReadAllText(path), out int version, out _);
        var backup = SaveEnvelope.Decode(File.ReadAllText(path + ".bak"), out int prev, out _);
        Check(version == 3 && prev == 3 && ProfileCodec.Encode(saved) == ProfileCodec.Encode(expected) &&
            File.ReadAllBytes(path + ".bak").SequenceEqual(oldMain) && !backup.world.worldFlags.Contains(Flag),
            "Invalid save or .bak not the exact previous primary");

        Action check = Snapshot();
        Reject(id);
        Check(!stale.gate.TryRecordEnding(competitor, out string conflict) && conflict.Contains("其他会话") &&
            !stale.Done, "Second service overwrote a newer disk operation");
        stale.Reject(competitor);
        Check(stale.gate.ReturnToTown() && gate.ReturnToTown(), "Cannot leave after settling");
        var reopened = new EndingTests(path);
        Check(reopened.Done, "v3 reload lost ending");
        reopened.Reject(id);
        reopened.Start();
        Check(reopened.Win() == null, "Replay issued a second id");
        reopened.Reject(id);
        Check(reopened.gate.ReturnToTown(), "Cannot leave completed trial");
        check();
        Console.WriteLine("PASS 2 locked .tmp failures -> same-id retry, only one flag / exact .bak / second service / repeat after reload");

        // A subsequent normal save rotates the completed primary into .bak. Corrupt only our fixture.
        Check(reopened.service.SaveNow(out why), why);
        File.WriteAllText(path, "invalid");
        var recovered = new EndingTests(path);
        Check(recovered.Done && recovered.service.LoadMessage.Contains("备份"), "Backup did not recover the ending");
        check = recovered.Snapshot();
        recovered.Start();
        Check(recovered.Win() == null && recovered.gate.ReturnToTown(), "Recovery allowed another write");
        check();
        Console.WriteLine("PASS damaged primary -> recovered completed .bak -> no repeat write");
    }

    void AbandonFailure(EndingTests foreign)
    {
        var check = Snapshot();
        var otherCheck = foreign.Snapshot();
        Start();
        string old = Win();
        FailSave(old);
        foreign.Start();
        string other = foreign.Win();
        Check(other != old, "Shared id across separate profiles");
        Reject(other);
        foreign.Reject(old);
        Check(Id == old && foreign.Id == other, "Cross-use consumed a valid id");
        Check(gate.ReturnToTown() && foreign.gate.ReturnToTown(), "Exit after write failure");
        Reject(old);
        var reopened = new EndingTests(path);
        Check(!reopened.Done && reopened.Id == null, "Abandoned victory survived reload");
        reopened.Reject(old);
        reopened.Start();
        string fresh = reopened.Win();
        Check(fresh != old, "Reopen reused abandoned id");
        reopened.Reject(old);
        check();
        otherCheck();
        Check(reopened.gate.TryRecordEnding(fresh, out string why), why);
        otherCheck();
        Console.WriteLine("PASS identical profiles on different paths / failed save -> leave -> reload requires a new victory");
    }

    void ChangedProfile()
    {
        Start();
        string id = Win();
        P.gold++;
        var check = Snapshot();
        Reject(id);
        check();
        P.gold--;
        // Replace the profile reference with a byte-identical copy on the same service.
        Check(service.TryCommitAtomic(p => null, out string why), why);
        check = Snapshot();
        Check(Id == null, "Replaced profile retained id");
        Reject(id);
        check();
        Check(gate.ReturnToTown(), "Stale visit did not exit");
        Console.WriteLine("PASS changed profile payload and replaced profile reference invalidated requests");
    }

    static void Legacy(string root)
    {
        var p = new EndingTests(Path.Combine(root, "empty.json")).P;
        string[] payloads = { ProfileCodec.EncodeLegacyV0(p), ProfileCodec.EncodeLegacyV1(p),
            ProfileCodec.EncodeLegacyV2(p), ProfileCodec.Encode(p) };
        for (int v = 0; v <= 3; v++)
        {
            string file = Path.Combine(root, "old-" + v + ".json");
            string text = SaveEnvelope.Create(payloads[v], v);
            File.WriteAllText(file, text);
            var old = new EndingTests(file);
            Check(!old.Done && !old.gate.Enter(Seed) && old.P.level == p.level &&
                !old.service.LoadMessage.Contains("新档"), "Incorrect legacy load v" + v);
            old.Reject(Flag);
            Check(File.ReadAllText(file) == text && !File.Exists(file + ".bak"), "Legacy read wrote v" + v);
        }
        Console.WriteLine("PASS v0-v3 fixture loads: no inferred completion, no migration writes on read");
    }

    public static void Run(string root, CombatConfig config, RegionLink[] regions, NodeLink[] nodes,
        RewardRow[] ledger, TrialRules trial, Cue[] sequence)
    {
        data = config;
        areas = regions;
        links = nodes;
        rows = ledger;
        rules = trial;
        cues = sequence;
        Legacy(root);
        var first = Prepare(root, "same-file");
        first.Revoke();
        first.Persist();
        var other = Prepare(root, "foreign");
        Prepare(root, "abandon").AbandonFailure(other);
        other.ChangedProfile();
    }
}
