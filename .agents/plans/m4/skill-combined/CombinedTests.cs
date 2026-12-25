using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

public static class CombinedTests
{
    const InputActionId F = InputActionId.SkillSlotF, G = InputActionId.SkillSlotG, H = InputActionId.SkillSlotH;
    static CombatConfig config;
    static string path;
    static ProgressionService service;
    static AdventureSession session;
    static BattleSimulation Battle => session.Battle;

    static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    static void Reload()
    {
        service = new ProgressionService(config, new ProfileStorage(path));
        Require(service.Profile.seed == 81473, "lost the original character: " + service.LoadMessage);
    }

    static void Enter(bool fromTown)
    {
        var world = new WorldService(service);
        session = new AdventureSession(config, service, true, world);
        string message;
        bool ok = fromTown ? session.EnterWorldRoute(world.Route("mountain_trial"), out message)
                           : session.Enter(1, out message);
        Require(ok, message);
    }

    static void Set(InputActionId slot, string expected, string next)
    {
        Require(service.TrySetSkill(slot, expected, next, out string msg), msg);
    }

    static void Press(params InputActionId[] actions)
    {
        var buffer = new ActionInputBuffer();
        foreach (var action in actions) buffer.Press(action);
        session.Tick(session.BuildCommand(0, 0, buffer.IsPressed));
        buffer.Clear();
    }

    static List<CombatEvent> Drain()
    {
        var events = new List<CombatEvent>();
        while (session.TryDrainEvent(out var item)) events.Add(item);
        return events;
    }

    static void Cast(InputActionId slot, string id)
    {
        float before = Battle.Mp;
        Press(slot);
        Require(Battle.Action == CombatAction.EquippedSkill && Battle.EquippedSkillId == id,
            $"{slot}: expected {id}, got {Battle.Action}/{Battle.EquippedSkillId}");
        Require(Drain().Count(e => e.Type == CombatEventType.ActionStarted && e.Detail == id) == 1,
            "missing or duplicated session event: " + id);
        Require(before - Battle.Mp == config.Skill(id).mp && Battle.GetSkillCooldownMs(id) > 0,
            "wrong MP/CD: " + id);
        Console.WriteLine($"PASS {slot} -> {id} MP {before}->{Battle.Mp}");
    }

    // Walk into the watcher's first charge; let its real AI, warning and collision determine contact.
    static void ApproachCharge()
    {
        for (int n = 0; n < 400; n++)
        {
            var enemy = Battle.Enemies[0];
            float gap = enemy.X - Battle.X;
            if (enemy.IsAttacking && gap > enemy.Radius && gap < 60) return;
            session.Tick(session.BuildCommand(gap > 175 ? 1 : 0, 0));
        }
        throw new InvalidOperationException("watcher did not approach");
    }

    static void Retry()
    {
        byte[] disk = File.ReadAllBytes(path);
        Require(session.RetryRoom() && !session.TryDrainEvent(out _), "retry left a stale session event");
        session.Tick(session.BuildCommand(0, 0));
        Require(Battle.Mp == Battle.MaxMp && Battle.Hp == Battle.MaxHp && Battle.Action == CombatAction.None &&
            Battle.HurtMs == 0 && Battle.GuardCooldownMs == 0 &&
            config.skills.All(s => Battle.GetSkillCooldownMs(s.id) == 0) && !Drain().Any(), "dirty retry");
        Require(File.ReadAllBytes(path).SequenceEqual(disk), "retry changed the character save");
    }

    static void BeforeFourth(string wind, string parry, string sky, string storm)
    {
        Enter(false);
        Require(Battle.GetSkillAvailability(storm) == SkillAvailability.Locked, "premature fourth skill");
        Press(F);
        Require(Battle.Action == CombatAction.None && Battle.Mp == Battle.MaxMp &&
            Battle.GetSkillAvailability(parry) == SkillAvailability.NeedsPerfectBlock, "unguarded parry");
        ApproachCharge();
        Press(InputActionId.Guard);
        for (int n = 0; n < 70 && Battle.Action == CombatAction.Guard; n++) session.Tick(default);
        Require(Drain().Any(e => e.Type == CombatEventType.PerfectBlocked), "no perfect block");
        Cast(F, parry);
        Retry();
        Cast(G, sky);
        Retry();
        Cast(H, wind);
    }

    static void AfterFourth(string wind, string parry, string sky, string storm)
    {
        Enter(true);
        Require(Battle.GetSkillAvailability(sky) == SkillAvailability.NotEquipped, "replaced skill still active");
        ApproachCharge();
        Cast(G, storm);
        float mp = Battle.Mp;
        for (int n = 0; n < 14 && Battle.HurtMs == 0; n++) session.Tick(default);
        var events = Drain();
        Require(events.Count(e => e.Type == CombatEventType.Interrupted && e.TargetId == "player" &&
            e.Detail == storm) == 1 && Battle.HurtMs > 0 && Battle.EquippedSkillId == null &&
            Battle.Mp == mp && Battle.GetSkillCooldownMs(storm) > 0, "bad cancellation across session boundary");
        for (int n = 0; n < 110; n++) session.Tick(default);
        Require(!Drain().Any(e => e.Type == CombatEventType.Hit), "late hit after interruption");
        Require(!service.TrySetSkill(G, storm, sky, out _), "combat lock lost after interruption");
        Console.WriteLine("PASS watcher charge cancelled storm; paid MP and cooldown retained");

        Press(H); // Intentionally leave ActionStarted queued in AdventureSession and another request buffered.
        Require(Battle.EquippedSkillId == wind, "could not stage stale event");
        Press(G); // Retry makes storm available again: a leaked edge would spend MP on tick one.
        Retry();
        Require(Battle.GetSkillAvailability(parry) == SkillAvailability.NeedsPerfectBlock &&
            !service.TrySetSkill(G, storm, sky, out _), "retry lost lock or parry gate");
        // Fire from the leading edge of the first wave before the charge can pass through the player.
        for (int n = 0; n < 180 && Battle.Enemies[0].X - Battle.X > 140; n++)
            session.Tick(session.BuildCommand(1, 0));
        Cast(G, storm);
        for (int n = 0; n < 40; n++) session.Tick(default);
        Require(Drain().Any(e => e.Type == CombatEventType.Hit && e.Detail == storm && e.Damage > 0),
            "post-retry hit did not reach the session");
        Require(session.LeaveDungeon(out string reason), reason);
        Reload();
        Require(service.Profile.skillLoadout.Snapshot(service.CreateBuild()).SequenceEqual(new[] { parry, storm, wind }),
            "loadout changed across retry/exit/reload");
        Console.WriteLine("PASS retry cleared pending session events; recast hit; loadout persisted");
    }

    public static void Run(CombatConfig candidate, string save, string[] rewards, int[] xp, string[] ids, string[] triggers)
    {
        config = candidate;
        path = save;
        string wind = ids[0], parry = ids[1], sky = ids[2], storm = ids[3];
        Require(config.progression.Length == 90 && config.skills.Length == 8, "wrong candidate");
        var old = new ProgressionService(config, new ProfileStorage(path)).Profile;
        old.seed = 81473;
        string v1 = SaveEnvelope.Create(ProfileCodec.EncodeLegacyV1(old), 1);
        File.WriteAllText(path, v1);
        Reload();
        Require(!service.TrySetSkill(F, null, storm, out _) && File.ReadAllText(path) == v1, "v1 unlearned write");
        Enter(false);
        Press(F, G, H);
        Require(ids.All(id => Battle.GetSkillAvailability(id) == SkillAvailability.Locked) &&
            Battle.Action == CombatAction.None && Battle.Mp == Battle.MaxMp && !Drain().Any(), "unlearned cast");
        Require(session.LeaveDungeon(out string reason), reason);
        Require(!File.ReadAllText(path).Contains("skillLoadout"), "unexpected automatic loadout");
        Reload();
        Console.WriteLine("PASS v1 -> empty v2; unlearned skills blocked at loadout and battle");

        // Batch only the mandatory XP up to each real unlock. This is not a chapter reward handler.
        int cursor = 0;
        for (int i = 0; i < ids.Length; ++i)
        {
            int through = Array.IndexOf(rewards, triggers[i]);
            Require(through >= cursor, "missing mandatory milestone: " + triggers[i]);
            int amount = xp.Skip(cursor).Take(through - cursor + 1).Sum();
            Require(service.TryCommitAtomic(profile => service.AddExperience(profile, amount) == amount ? null : "XP",
                out reason), reason);
            cursor = through + 1;
            Reload();
            var build = service.CreateBuild();
            Require(ids.Take(i + 1).All(build.HasUnlockedSkill) && !ids.Skip(i + 1).Any(build.HasUnlockedSkill),
                "unexpected unlock at " + triggers[i]);
            Console.WriteLine($"PASS {triggers[i]} Lv{service.Profile.level} -> {ids[i]}");
            if (i == 0) Set(H, null, wind);
            if (i == 1) Set(F, null, parry);
            if (i == 2)
            {
                Set(G, null, sky);
                Reload();
                Require(!service.TrySetSkill(G, sky, storm, out _), "replaced with unlearned fourth skill");
                BeforeFourth(wind, parry, sky, storm);
                Require(session.LeaveDungeon(out reason), reason);
            }
        }
        Require(service.Profile.unlockedFeatures.Contains("equipment.belt") &&
            service.Profile.unlockedFeatures.Contains("equipment.earring"), "lost shared unlocks");
        Require(service.Profile.skillLoadout.Snapshot(service.CreateBuild()).SequenceEqual(new[] { parry, sky, wind }),
            "Lv80 displaced saved slots");
        Set(G, sky, storm);
        Reload();
        AfterFourth(wind, parry, sky, storm);
    }
}
