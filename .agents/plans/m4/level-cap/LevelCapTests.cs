using System;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;

public static class LevelCapTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static void Reject(Action action, string message)
    {
        try { action(); }
        catch (ArgumentException) { return; }
        throw new InvalidOperationException(message);
    }

    private static void Write(string path, string payload, int version = 2) =>
        ProfileStorage.WriteComplete(path, Encoding.UTF8.GetBytes(SaveEnvelope.Create(payload, version)));

    private static ProgressionService Open(CombatConfig config, string path) =>
        new ProgressionService(config, new ProfileStorage(path));

    private static void CheckCurve(ProgressionService service)
    {
        var p = service.Profile.Clone();
        int total = 0;
        for (int level = 1; level < 90; ++level)
        {
            int xp = service.Catalog.Level(level).expToNext;
            if (level == 10) Check(total == 1880 && xp == 500, "Lv.10 boundary changed");
            Check(service.AddExperience(p, xp - 1) == xp - 1 && p.level == level &&
                p.experience == xp - 1, "Premature level at " + level);
            Check(service.AddExperience(p, 1) == 1 && p.level == level + 1 && p.experience == 0,
                "Threshold failed at " + level);
            total += xp;
        }
        Check(total == 76433 && service.Catalog.Level(90).expToNext == 0, "Final XP mismatch");
        Check(p.unlockedSkills.SequenceEqual(service.Profile.unlockedSkills) && p.unlockedSkills.Count == 4 &&
            p.unlockedFeatures.SequenceEqual(new [] { "equipment.accessory", "recipe.tempered_blade",
                "recipe.ashguard_mail" }), "Missing or unimplemented unlock");
        Check(service.AddExperience(p, int.MaxValue) == 0 && p.level == 90 && p.experience == 0,
            "XP leaked after cap");
        var jump = service.Profile.Clone();
        Check(service.AddExperience(jump, 76432) == 76432 && jump.level == 89 && jump.experience == 1477,
            "Incorrect multi-level remainder");
        Check(service.AddExperience(jump, int.MaxValue) == 1 && ProfileCodec.Encode(jump) == ProfileCodec.Encode(p),
            "Overflow or multi-level unlock mismatch");
        Reject(() => service.AddExperience(jump, -1), "Negative grant accepted");
        Check(service.Profile.level == 1 && service.Profile.experience == 0, "Leaked candidate mutation");
    }

    private static void CheckLegacy(CombatConfig config, string dir, GameProfile old)
    {
        var payloads = new [] { ProfileCodec.EncodeLegacyV0(old), ProfileCodec.EncodeLegacyV1(old),
            ProfileCodec.Encode(old) };
        for (int version = 0; version <= 2; version++)
        {
            string path = Path.Combine(dir, "legacy-" + version + ".json");
            Write(path, payloads[version], version);
            var original = File.ReadAllBytes(path);
            var service = Open(config, path);
            var p = service.Profile;
            Check(p.level == 10 && p.experience == 0 && p.unlockedSkills.SequenceEqual(old.unlockedSkills) &&
                p.inventory[0].instanceId == old.inventory[0].instanceId && original.SequenceEqual(File.ReadAllBytes(path)),
                "Loading v" + version + " changed progress or rewrote the file");
            if (version == 2) Check(ProfileCodec.Encode(p) == payloads[2], "v2 state changed on load");
            var expected = p.Clone();
            expected.level = 11;
            expected.experience = 7;
            Check(service.TryCommitAtomic(candidate => {
                service.AddExperience(candidate, 499);
                return null;
            }, out string why), why);
            service = Open(config, path);
            Check(service.Profile.level == 10 && service.Profile.experience == 499,
                "Partial Lv.10 XP lost after reloading v" + version);
            Check(service.TryCommitAtomic(candidate => {
                service.AddExperience(candidate, 8);
                return null;
            }, out why), why);
            Check(ProfileCodec.Encode(Open(config, path).Profile) == ProfileCodec.Encode(expected),
                "Upgrade changed old profile state or silently unlocked content");
        }
    }

    private static DropTableEntry Xp(int amount) => new DropTableEntry {
        room = 1, entryKind = "xp", entry = "xp", guarantee = true, firstClearOnly = true, quantity = amount
    };

    private static void CheckAwards(CombatConfig config, string dir, GameProfile old)
    {
        string path = Path.Combine(dir, "awards.json");
        var initial = old.Clone();
        initial.experience = 499;
        Write(path, ProfileCodec.Encode(initial));
        var service = Open(config, path);
        var drops = config.dropTable;
        try
        {
            config.dropTable = new [] { Xp(1), Xp(-1) };
            Check(!service.GrantRoomClear(1, 42, "clear").Ok && service.Profile.level == 10 &&
                !service.Profile.claimedRewards.Contains("floor:1"), "Failed payout committed changes");
            config.dropTable = new [] { Xp(int.MaxValue), Xp(int.MaxValue) };
            var result = service.GrantRoomClear(1, 42, "clear");
            Check(result.Ok && result.Reward.levelBefore == 10 && result.Reward.levelAfter == 90 &&
                result.Reward.experience == 76433 - 1880 - 499, "Overflow or excessive reward summary");
            var reloaded = Open(config, path);
            Check(reloaded.Profile.level == 90 && reloaded.Profile.experience == 0 &&
                reloaded.CreateBuild().maxHp == 960, "Level cap did not survive reload or build");
            Check(reloaded.GrantRoomClear(1, 42, "clear").Code == ProgressionCode.DuplicateRequest &&
                reloaded.GrantRoomClear(1, 42, "new").Code == ProgressionCode.AlreadyClaimed,
                "Claim or request ID lost");
        }
        finally { config.dropTable = drops; }
    }

    private static void CheckRecovery(CombatConfig config, string dir, GameProfile old)
    {
        string path = Path.Combine(dir, "bad.json");
        string good = ProfileCodec.Encode(old);
        Write(path + ".bak", good);
        foreach (string invalid in new [] {
            good.Replace("\"level\":10", "\"level\":0"),
            good.Replace("\"level\":10", "\"level\":91"),
            good.Replace("\"experience\":0", "\"experience\":-1"),
            good.Replace("\"experience\":0", "\"experience\":500"),
            good.Replace("\"experience\":0", "\"experience\":2147483648"),
            good.Replace("\"level\":10,\"experience\":0", "\"level\":90,\"experience\":1")
        })
        {
            // Keep the checksum correct: failures here must come from the decoded values.
            Write(path, invalid);
            var recovered = Open(config, path);
            Check(recovered.LoadMessage.Contains("回退") && ProfileCodec.Encode(recovered.Profile) == good,
                "Did not recover previous save from invalid progress");
            Check(recovered.SaveNow(out string why), why);
            Check(File.ReadAllText(path + ".bak") == SaveEnvelope.Create(good, 2), "Lost valid backup");
        }
        Write(path, good.Replace("\"experience\":0", "\"experience\":500"));
        File.WriteAllText(path + ".bak", "invalid");
        var before = File.ReadAllBytes(path);
        var reset = Open(config, path);
        Check(reset.Profile.level == 1 && reset.LoadMessage.Contains("均不可用") &&
            before.SequenceEqual(File.ReadAllBytes(path)) && File.ReadAllText(path + ".bak") == "invalid",
            "Two invalid saves must not be overwritten on open");
    }

    public static void Run(CombatConfig config, string dir)
    {
        var service = Open(config, Path.Combine(dir, "initial.json"));
        CheckCurve(service);
        var old = service.Profile.Clone();
        old.level = 10;
        old.gold = 733;
        old.world.landmarkChoice = "bridge";
        old.world.worldFlags.Add("world.choice.bridge");
        old.unlockedFeatures.Add("weapon.enhancement.1");
        old.claimedRewards.Add("floor:2");
        old.processedRequestIds.Add("old-request");
        CheckLegacy(config, dir, old);
        CheckAwards(config, dir, old);
        CheckRecovery(config, dir, old);
        var rows = config.progression;
        try
        {
            config.progression = rows.Take(10).ToArray();
            Reject(() => Open(config, Path.Combine(dir, "legacy-2.json")), "Stale M2 export accepted");
        }
        finally { config.progression = rows; }
    }
}
