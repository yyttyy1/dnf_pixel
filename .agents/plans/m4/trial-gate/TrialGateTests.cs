using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;

public sealed class TrialGateTests
{
    private static CombatConfig data;
    private static RegionLink[] regions;
    private static NodeLink[] nodes;
    private static RewardRow[] ledger;
    private static TrialRules rules;
    private static Cue[] cues;
    private const string Close = "c4_q05_close", Boss = "c4_c04_boss", Clear = "clear:C4-04";
    private const InputActionId F = InputActionId.SkillSlotF, G = InputActionId.SkillSlotG, H = InputActionId.SkillSlotH;
    private const string Edge = "swordsman_edge_storm", Sky = "swordsman_skyfall";
    private const ulong Seed = 20261224;
    private readonly string path;
    private ProgressionService service;
    private ChapterRoute route;
    private TrialGate gate;
    private GameProfile P => service.Profile;

    private static void Check(bool ok, string reason)
    {
        if (!ok) throw new InvalidOperationException(reason);
    }

    private TrialGateTests(string directory)
    {
        path = Path.Combine(directory, "trial-fixture.json");
        Reload();
    }

    private void Reload()
    {
        service = new ProgressionService(data, new ProfileStorage(path));
        route = RegionalClaims.Open(service, regions, nodes, ledger,
            (id, branch) => throw new InvalidOperationException("Unexpected chapter fight " + id));
        gate = new TrialGate(service, route, data, rules, cues);
    }

    // Synthetic campaign prefix, not a combat replay. Only the final delivery runs as a regional claim.
    private void Prepare(EquipmentPreset[] templates)
    {
        Check(!gate.Enter(Seed), "fresh profile entered");
        Check(M4.Integration.LegacyBridge.Prepare(service, ledger, out string why), why);
        Check(service.TryCommitAtomic(p => {
            p.world.worldFlags.AddRange(new[] {"choice:C2-A", "choice:C3-B", "choice:C4-A"});
            foreach (var row in ledger.Where(r => r.Required == 1 && r.RewardId != Close))
            {
                service.AddExperience(p, row.XP);
                p.claimedRewards.Add(row.RewardId);
                if (row.Kind == "encounter") p.world.worldFlags.Add(row.Trigger);
            }
            foreach (string id in templates.SelectMany(t => EquipmentPreset.Slots.Select(t.Get)).Distinct())
                p.inventory.Add(new ItemInstance {
                    instanceId = "item_" + (++p.itemSequence).ToString("D4"), itemId = id,
                    rank = id == "rail_shoulders" ? 2 : 0,
                    enhancement = service.Catalog.Item(id).slot == "weapon" ? 1 : 0
                });
            return null;
        }, out why), why);
        Reload();
        Check(!gate.Enter(Seed) && route.Enter("C4-04") && route.Current.Action == ChapterAction.Deliver,
            "missing C4 delivery did not block trial");
        string disk = File.ReadAllText(path);
        using (File.Open(path + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            Check(!route.OnInteraction(route.Current.NodeId, route.Current.Trigger) && route.PendingNode == "C4-04",
                "expected real delivery write failure");
        route.ReturnToTown();
        Check(!gate.Enter(Seed) && !P.claimedRewards.Contains(Close) && File.ReadAllText(path) == disk, "pending grant leaked");
        Check(route.RetrySettlement() && P.level == 90 && P.claimedRewards.Contains(Close), route.Message);
        SaveEnvelope.Decode(File.ReadAllText(path), out int version, out _);
        Check(version == 3, "not a v3 file");
        Reload();
        Check(route.Options.Main.Single().Action == ChapterAction.EnterTrial && gate.Enter(Seed), "reloaded trial locked");
        Check(gate.EquippedSkills.All(id => id == null) && gate.EquippedItem("earring") == null && gate.ReturnToTown(),
            "trial should not require an endgame preset or any extra skill");
        Console.WriteLine("PASS synthetic C1-C4 prefix / real C4 delivery write failure -> pending -> retry -> v3 reload / sparse preset");
    }

    private void Denials()
    {
        void Reject(string label, Action<GameProfile> alter)
        {
            Reload();
            alter(P);
            Check(!gate.Enter(Seed) && route.Phase == ChapterPhase.Town && service.ActiveAdventures == 0 &&
                gate.State == TrialState.Town && gate.Build == null && !gate.TryDrain(out _), "admitted: " + label);
        }
        Reject("Lv89", p => p.level = 89);
        Reject("wrong class", p => p.classId = "other");
        Reject(Clear, p => { p.world.worldFlags.Remove(Clear); p.world.discoveredEvents.Add(Clear); p.claimedRewards.Add(Clear); });
        Reject(Boss, p => { p.claimedRewards.Remove(Boss); p.world.worldFlags.Add(Boss); });
        Reject(Close, p => { p.claimedRewards.Remove(Close); p.world.claimedWorldRewards.Add(Close); });
        Reject("missing earlier chapter", p => p.world.worldFlags.Remove("clear:C3-04"));
        Reject("double branch", p => p.world.worldFlags.Add("choice:C4-B"));
        Reject("unknown instance", p => p.presets[0].earring = "moon_earring");
        Reject("duplicate instance", p => p.presets[0].earring = p.presets[0].weapon);
        Reject("wrong slot", p => p.presets[0].earring = p.inventory.Single(item => item.itemId == "tide_ring").instanceId);
        Reject("missing preset", p => p.activePresetId = "gone");
        var foreign = route;
        Reload();
        bool refused = false;
        try { new TrialGate(service, foreign, data, rules, cues); }
        catch (ArgumentException) { refused = true; }
        Check(refused, "mixed two profile services");
        Console.WriteLine("PASS level/class/clear/boss/close, broken prefix, branch conflict, invalid instance/slot/preset, foreign service");
    }

    private void Equip(EquipmentPreset template)
    {
        string active = template.id == "guard" ? "build_b" : template.id == "flow" ? "build_c" : "build_a";
        Check(service.SwitchPreset(active).Ok, "switch to " + active);
        foreach (string slot in EquipmentPreset.Slots)
        {
            string id = P.inventory.Single(item => item.itemId == template.Get(slot)).instanceId;
            Check(service.Equip(id, slot).Ok, "equip " + slot);
        }
        Reload();
        Check(P.activePresetId == active, "reloaded wrong preset");
    }

    private void Snapshot(EquipmentPreset template)
    {
        var raw = service.CreateBuild();
        var sync = gate.Build;
        Check(gate.PresetId == P.activePresetId && raw.maxHp > sync.maxHp && raw.attackScale > sync.attackScale &&
            sync.maxHp == rules.MaxHp && sync.maxMp == rules.MaxMp && sync.attackScale == rules.AttackScale &&
            sync.damageReductionPercent == rules.Defense && sync.basicHitMpBonus == raw.basicHitMpBonus &&
            sync.basicHitHighHpBonus == raw.basicHitHighHpBonus && sync.cooldownScale == raw.cooldownScale &&
            sync.chaseHitCooldownRefundMs == raw.chaseHitCooldownRefundMs && sync.damageTakenPercent == raw.damageTakenPercent &&
            sync.perfectBlockBreakBonusPercent == raw.perfectBlockBreakBonusPercent, "synchronization or effects lost");
        foreach (string slot in EquipmentPreset.Slots)
        {
            var item = gate.EquippedItem(slot);
            Check(item.instanceId == CombatBuildFactory.ActivePreset(P).Get(slot) && item.itemId == template.Get(slot), slot);
        }
        gate.EquippedItem("shoulder").rank = 0;
        gate.EquippedSkills[1] = Sky;
        sync.maxHp = 9999;
        Check(gate.EquippedItem("shoulder").rank == 2 && gate.EquippedItem("weapon").enhancement == 1 &&
            gate.Build.maxHp == rules.MaxHp && gate.EquippedSkills.SequenceEqual(new[] {"swordsman_parry", Edge, "swordsman_whirlwind"}) &&
            gate.Build.HasUnlockedSkill(Sky) && gate.ExtraSkills == TrialDecision.PendingReview, "mutable or incomplete snapshot");
        Check(!service.TrySetSkill(G, Edge, Sky, out _) && service.Unequip("earring").Code == ProgressionCode.Locked &&
            service.SwitchPreset(P.activePresetId == "build_a" ? "build_b" : "build_a").Code == ProgressionCode.Locked,
            "loadout changed inside trial");
    }

    private string Replay(string name)
    {
        var inputs = new TrialInputs(name);
        var log = new List<string>();
        while (gate.State == TrialState.Fighting && gate.Elapsed < 4000)
        {
            gate.Tick(inputs.Next(gate));
            while (gate.TryDrain(out string signal)) log.Add(signal);
        }
        Check(gate.State == TrialState.Cleared && gate.BossHp == 0 && !gate.Retry() &&
            gate.Ending == TrialDecision.PendingReview && log.Count(e => e.Contains(":Victory:")) == 1 &&
            log.Last() == gate.Elapsed + ":Victory:" + ChapterGraph.Trial && !log.Any(e => e.Contains(":Failed:")),
            name + " replay: " + gate.Failure + " " + string.Join(" ", log));
        gate.Tick(default);
        Check(!gate.TryDrain(out _), "repeated victory");
        return string.Join(" ", log);
    }

    private void Visit(EquipmentPreset template)
    {
        Equip(template);
        string before = ProfileCodec.Encode(P), disk = File.ReadAllText(path), backup = File.ReadAllText(path + ".bak");
        Check(gate.Enter(Seed) && !gate.Enter(Seed) && !gate.Retry() && service.ActiveAdventures == 1, "trial lock");
        Snapshot(template);
        gate.Tick(new CombatCommand(equippedSkillId: Edge, secondSkillId: Sky, thirdSkillId: "unknown"));
        Check(gate.Action == CombatAction.None && gate.Mp == rules.MaxMp, "unapproved extra skill fired");
        while (gate.State == TrialState.Fighting && gate.Elapsed < 4000) gate.Tick(default);
        Check(gate.State == TrialState.Failed && gate.Failure == "Expired:Beat" &&
            gate.Ending == TrialDecision.Unavailable && service.ActiveAdventures == 1, "missed beat did not fail");
        int failed = gate.Elapsed;
        Check(gate.Retry() && gate.Elapsed == 0 && gate.Hp == rules.MaxHp && gate.Mp == rules.MaxMp &&
            gate.BossHp == rules.BossHp && gate.Failure == null && gate.Action == CombatAction.None, "dirty retry");
        Snapshot(template);
        string trace = Replay(template.id);
        Console.WriteLine($"PASS {template.id}/{gate.PresetId} 12 slots F/G/H | idle fail {failed} -> scripted win {gate.Elapsed}, hp={gate.Hp:F1}");
        Check(gate.ReturnToTown() && !gate.ReturnToTown() && !gate.Retry() && gate.Build == null && gate.Elapsed == 0 &&
            gate.EquippedSkills.Length == 0 && gate.Ending == TrialDecision.Unavailable && service.ActiveAdventures == 0 &&
            route.Phase == ChapterPhase.Town, "trial lock or stale victory after return");
        Check(gate.Enter(Seed) && Replay(template.id) == trace && gate.ReturnToTown(), "nondeterministic retry");
        Check(ProfileCodec.Encode(P) == before && File.ReadAllText(path) == disk && File.ReadAllText(path + ".bak") == backup,
            "trial changed the character, primary save, or backup");
    }

    private void Abandon()
    {
        Check(gate.Enter(Seed), "start a new run");
        gate.Tick(new CombatCommand(basicAttack: true));
        route.ReturnToTown();
        var next = new TrialGate(service, route, data, rules, cues);
        Check(next.Enter(Seed) && !gate.Retry() && !gate.TryDrain(out _) && !gate.ReturnToTown() &&
            next.State == TrialState.Fighting && service.ActiveAdventures == 1, "stale session controlled new visit");
        Check(next.ReturnToTown() && !next.TryDrain(out _) && service.ActiveAdventures == 0 &&
            service.TrySetSkill(G, Edge, Sky, out _) && gate.Enter(Seed) && gate.EquippedSkills[1] == Sky &&
            gate.ReturnToTown(), "abandonment lost lock or stale loadout after changing skills");
    }

    public static void Run(CombatConfig config, RegionLink[] areas, NodeLink[] links, RewardRow[] rewards,
        TrialRules trial, Cue[] sequence, EquipmentPreset[] templates, string directory)
    {
        data = config;
        regions = areas;
        nodes = links;
        ledger = rewards;
        rules = trial;
        cues = sequence;
        Check(rules.RequiredLevel == 90 && rules.Node == ChapterGraph.Trial && "clear:" + rules.Clear == Clear &&
            rules.CloseReward == Close && rules.ClearReward == Boss && EquipmentPreset.Slots.Count == 12 &&
            templates.Select(t => t.id).OrderBy(id => id).SequenceEqual(new[] { "chase", "flow", "guard" }),
            "table contract changed");
        var tests = new TrialGateTests(directory);
        tests.Prepare(templates);
        tests.Denials();
        var svc = tests.service;
        Check(svc.TrySetSkill(F, null, "swordsman_parry", out var why), why);
        Check(svc.TrySetSkill(G, null, Edge, out why), why);
        Check(svc.TrySetSkill(H, null, "swordsman_whirlwind", out why), why);
        foreach (var template in templates) tests.Visit(template);
        tests.Abandon();
        Console.WriteLine("PASS replay equality, stale session, town unlock; no trial save/rewards. Extra skills and ending pending review.");
    }
}
