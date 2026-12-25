using System;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;

public static class SkillUnlockTests
{
    private static readonly string[] Starter = { "swordsman_basic_attack", "swordsman_chase",
        "swordsman_break", "swordsman_guard" };
    private static readonly string[] Extra = { "swordsman_whirlwind", "swordsman_parry",
        "swordsman_skyfall", "swordsman_edge_storm" };
    private static readonly int[] Threshold = { 7252, 20823, 38906, 62388 };
    private static readonly string[] Milestone = { "c2_q02_dispatch", "c3_q01_tide", "c3_c04_boss", "c4_q03_beam" };

    private static void Check(bool ok, string why)
    {
        if (!ok) throw new InvalidOperationException(why);
    }

    private static ProgressionService Open(CombatConfig config, string path) =>
        new ProgressionService(config, new ProfileStorage(path));

    private static void CheckSkills(GameProfile p, CombatBuild build, int count)
    {
        var expected = Starter.Concat(Extra.Take(count)).ToArray();
        Check(p.unlockedSkills.SequenceEqual(expected), "Missing, duplicated or wrongly prefixed skills at " + p.level);
        Check(expected.All(build.HasUnlockedSkill) && !Extra.Skip(count).Any(build.HasUnlockedSkill),
            "Incorrect combat snapshot at " + p.level);
        Check(!build.HasUnlockedSkill(null) && !build.HasUnlockedSkill("skill." + Extra[0]) &&
            !build.HasUnlockedSkill("swordsman_unknown"), "Invalid skill ID authorized");
    }

    private static void Boundaries(CombatConfig config, string dir)
    {
        var service = Open(config, Path.Combine(dir, "boundaries.json"));
        var factory = new CombatBuildFactory(service.Catalog);
        var p = service.Profile.Clone();
        CheckSkills(p, service.CreateBuild(), 0);
        Check(!Extra.Any(new BattleSimulation(config, false).Build.HasUnlockedSkill), "M1 granted extra skills");
        int spent = 0;
        for (int i = 0; i < Extra.Length; i++)
        {
            service.AddExperience(p, Threshold[i] - spent - 1);
            var previous = new BattleSimulation(config, false, factory.Create(p));
            CheckSkills(p, previous.Build, i);
            var timeline = new SkillTimeline(config, Extra[i]);
            bool started = previous.Build.HasUnlockedSkill(Extra[i]) && timeline.TryStart();
            Check(!started && !timeline.IsCasting && timeline.CooldownMs == 0, "Locked cast consumed a timeline");
            Check(p.level == 20 * (i + 1) - 1, "Mismatch one XP before threshold");
            service.AddExperience(p, 1);
            Check(p.level == 20 * (i + 1) && p.experience == 0, "Wrong milestone level");
            CheckSkills(p, factory.Create(p), i + 1);
            Check(factory.Create(p).HasUnlockedSkill(Extra[i]) && timeline.TryStart(), "Learned skill has no timeline");
            previous.RetryRoom();
            Check(!previous.Build.HasUnlockedSkill(Extra[i]), "Room snapshot changed on retry");
            spent = Threshold[i];
        }
        var frozen = factory.Create(p);
        p.unlockedSkills.Remove(Extra[0]);
        Check(frozen.HasUnlockedSkill(Extra[0]) && !factory.Create(p).HasUnlockedSkill(Extra[0]),
            "Level alone granted a missing skill or changed the old snapshot");
        p.unlockedSkills.Add("swordsman_unknown");
        Check(!factory.Create(p).HasUnlockedSkill("swordsman_unknown"), "Unknown legacy skill authorized");
        p.classId = "foreign";
        Check(!Extra.Any(factory.Create(p).HasUnlockedSkill), "Wrong class authorized");
        p = service.Profile.Clone();
        p.unlockedSkills.AddRange(Extra);
        Check(!Extra.Any(factory.Create(p).HasUnlockedSkill), "Level-1 save bypassed skill gates");
        CheckSkills(service.Profile, service.CreateBuild(), 0);
        Console.WriteLine("PASS thresholds 7252/20823/38906/62388, invalid IDs, old snapshots, M1, class/level guards");
    }

    private static void AtomicJump(CombatConfig config, string dir)
    {
        string path = Path.Combine(dir, "jump.json");
        var service = Open(config, path);
        Check(service.SaveNow(out string why), why);
        var first = File.ReadAllBytes(path);
        var original = config.dropTable;
        try
        {
            // Test-only XP fixture through the existing room settlement and request deduplication.
            config.dropTable = new[] { new DropTableEntry { room = 1, entryKind = "xp", entry = "xp",
                quantity = 76433, guarantee = true, firstClearOnly = true } };
            using (File.Open(path + ".tmp", FileMode.Create, FileAccess.ReadWrite, FileShare.None))
                Check(service.GrantRoomClear(1, 73, "one").Code == ProgressionCode.SaveFailed, "Write failure accepted");
            CheckSkills(service.Profile, service.CreateBuild(), 0);
            Check(first.SequenceEqual(File.ReadAllBytes(path)), "Failed transaction rewrote the original file");
            Check(service.GrantRoomClear(1, 73, "one").Ok, "Could not retry original request");
            var reloaded = Open(config, path);
            Check(reloaded.Profile.level == 90 && reloaded.Profile.experience == 0, "Multi-level jump failed");
            CheckSkills(reloaded.Profile, new BattleSimulation(config, false, reloaded.CreateBuild()).Build, 4);
            var committed = File.ReadAllBytes(path);
            Check(reloaded.GrantRoomClear(1, 73, "one").Code == ProgressionCode.DuplicateRequest &&
                reloaded.GrantRoomClear(1, 73, "another").Code == ProgressionCode.AlreadyClaimed,
                "Duplicate claim or replay accepted");
            Check(committed.SequenceEqual(File.ReadAllBytes(path)) && first.SequenceEqual(File.ReadAllBytes(path + ".bak")),
                "Duplicate write or bad backup");
            CheckSkills(reloaded.Profile, reloaded.CreateBuild(), 4);
        }
        finally { config.dropTable = original; }
        Console.WriteLine("PASS Lv.1 -> 90, .tmp rollback, retry, reload, .bak, both duplicate paths");
    }

    private static ProgressionService Legacy(CombatConfig config, RewardRow[] ledger, string dir, string path, int version)
    {
        var source = Open(config, Path.Combine(dir, "source-" + version + ".json"));
        if (version > 0)
            for (int floor = 1; floor <= 3; floor++)
                Check(source.GrantRoomClear(floor, 73, "old-" + floor).Ok, "Legacy floor setup failed");
        var old = source.Profile.Clone();
        if (version == 2) old.world.discoveredEvents.Add(WorldService.HiddenEventId);
        string payload = version == 0 ? ProfileCodec.EncodeLegacyV0(old) :
            version == 1 ? ProfileCodec.EncodeLegacyV1(old) : ProfileCodec.Encode(old);
        var data = Encoding.UTF8.GetBytes(SaveEnvelope.Create(payload, version));
        ProfileStorage.WriteComplete(path, data);
        var service = Open(config, path);
        Check(data.SequenceEqual(File.ReadAllBytes(path)) && old.level == service.Profile.level &&
            old.inventory.Count == service.Profile.inventory.Count, "Read changed a legacy save");
        CheckSkills(service.Profile, service.CreateBuild(), 0);
        Check(LegacyBridge.Prepare(service, ledger, out string why), why);
        Check(LegacyBridge.Prepare(service, ledger, out why), why);
        int paid = service.Profile.claimedRewards.Where(k => !k.StartsWith("floor:")).Sum(k =>
            ledger.Single(r => r.RewardId == k).XP);
        int actual = config.progression.Take(service.Profile.level - 1).Sum(l => l.expToNext) + service.Profile.experience;
        Check(paid == actual && paid == (version == 0 ? 0 : version == 1 ? 460 : 540), "Wrong legacy credit");
        return service;
    }

    private static void Route(CombatConfig config, RewardRow[] ledger, string dir, int optional, int version = -1)
    {
        string path = Path.Combine(dir, $"route-{version}-{optional}.json");
        var service = version < 0 ? Open(config, path) : Legacy(config, ledger, dir, path, version);
        var selected = ledger.Where(row => row.Required == 1 ||
            (row.RewardId == "c1_h01_lamplighter" && (optional & 1) != 0) ||
            (row.RewardId == "c2_h01_shift" && (optional & 2) != 0)).ToArray();
        int boss = Array.FindIndex(selected, r => r.Trigger == "clear:C3-04");
        Check(boss > 0 && selected[boss].RewardId == Milestone[2], "Boss reward mapping changed");
        int before = selected.Take(boss).Sum(r => r.XP);
        Check(before == 36869 + ((optional & 1) * 80) + ((optional >> 1) * 1450) && before < Threshold[2],
            "Pre-boss budget can learn Skyfall");
        // Replay XP only on transaction clones. No second runtime settlement or entitlement writer.
        for (int i = 0; i < selected.Length; i++)
        {
            var row = selected[i];
            if (service.Profile.claimedRewards.Contains(row.RewardId)) continue;
            var previous = service.CreateBuild();
            int oldCount = service.Profile.unlockedSkills.Count - Starter.Length;
            if (i == boss)
            {
                CheckSkills(service.Profile, previous, 2);
                bool learnedOnClone = false;
                using (File.Open(path + ".tmp", FileMode.Create, FileAccess.ReadWrite, FileShare.None))
                    Check(!service.TryCommitAtomic(p => {
                        service.AddExperience(p, row.XP);
                        learnedOnClone = p.unlockedSkills.Contains(Extra[2]);
                        return null;
                    }, out string failure) && learnedOnClone && failure.Contains("原子结算未提交"),
                        "Expected an actual failed disk commit after Skyfall was learned on the candidate");
                CheckSkills(service.Profile, service.CreateBuild(), 2);
                service = Open(config, path);
                CheckSkills(service.Profile, service.CreateBuild(), 2);
            }
            Check(service.TryCommitAtomic(p => {
                service.AddExperience(p, row.XP);
                return null;
            }, out string why), why);
            if (i == boss) service = Open(config, path);
            int learned = service.Profile.unlockedSkills.Count - Starter.Length;
            if (optional == 0 && learned > oldCount)
                Check(learned == oldCount + 1 && row.RewardId == Milestone[oldCount], "Wrong milestone: " + row.RewardId);
            if ((optional & 2) != 0 && row.RewardId == "c3_c01_clear")
                Check(learned == 2 && oldCount == 1, "Early Parry delayed despite crossing Lv.40");
            var next = service.CreateBuild();
            Check(next.HasUnlockedSkill(Extra[2]) == (i >= boss) && previous.HasUnlockedSkill(Extra[2]) == (i > boss),
                "Skyfall learned outside the C3-04 commit: " + row.RewardId);
            CheckSkills(service.Profile, next, learned);
        }
        CheckSkills(service.Profile, service.CreateBuild(), 4);
        Check(service.Profile.level == 90, "Main route failed to reach Lv.90");
        string origin = version < 0 ? "fresh" : "v" + version;
        Console.WriteLine($"PASS {origin} optional={optional}: C3-04 XP {before} -> {before + selected[boss].XP}; Lv.90");
    }

    private static void UnattributedLegacyXp(CombatConfig config, RewardRow[] ledger, string dir)
    {
        // Distinguish a budget invariant from a hard story gate. v0 has no claimedRewards evidence.
        string path = Path.Combine(dir, "v0-lv10.json");
        var old = Open(config, path).Profile.Clone();
        old.level = 10;
        var bytes = Encoding.UTF8.GetBytes(SaveEnvelope.Create(ProfileCodec.EncodeLegacyV0(old), 0));
        ProfileStorage.WriteComplete(path, bytes);
        var service = Open(config, path);
        Check(service.Profile.level == 10 && bytes.SequenceEqual(File.ReadAllBytes(path)), "Legacy Lv.10 was altered");
        CheckSkills(service.Profile, service.CreateBuild(), 0);
        Check(LegacyBridge.Prepare(service, ledger, out string why), why);
        int before = ledger.TakeWhile(r => r.Trigger != "clear:C3-04").Sum(r => r.XP);
        GameProfile clone = service.Profile.Clone();
        service.AddExperience(clone, before);
        Check(before == 38399 && new CombatBuildFactory(service.Catalog).Create(clone).HasUnlockedSkill(Extra[2]),
            "Review the legacy excess-XP boundary if a new migration policy has been added");
        Console.WriteLine("LIMIT v0 synthetic Lv.10 without claim evidence: 1880 + 38399 XP can reach Skyfall early");
    }

    public static void Run(CombatConfig config, RewardRow[] ledger, string dir)
    {
        Boundaries(config, dir);
        AtomicJump(config, dir);
        for (int optional = 0; optional < 4; optional++) Route(config, ledger, dir, optional);
        for (int v = 0; v <= 2; v++) Route(config, ledger, dir, v == 2 ? 3 : 0, v);
        UnattributedLegacyXp(config, ledger, dir);
    }
}
