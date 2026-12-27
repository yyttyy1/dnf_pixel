using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Combat
{
    // Test assembly only. Place fixtures where clipping and interruptibility can be isolated.
    public sealed partial class BattleSimulation
    {
        internal void At(float x, float y) { X = x; Y = y; }
        internal void RepeatCollider() => enemies = new[] { enemies[0], enemies[1], enemies[0] };
        internal void Hurt(bool fatal = false)
        {
            if (fatal) Hp = 1;
            ReceiveEnemyHit(enemies[0], config.EnemyAttack("thrower_stone"), true);
            CheckRoom();
        }
    }
}

static class Check
{
    static CombatConfig cfg;
    const string Drive = "summoner_drive", Owl = "summoner_feather", Wall = "summoner_step_wall", Recall = "summoner_recall";
    static readonly string[] skills = { Drive, Owl, Wall };
    static readonly int[] cost = { 32, 46, 24 }, cd = { 720, 1200, 960 }, pets = { 32, 25, 22 };
    static readonly List<SummonEvent> log = new List<SummonEvent>();
    static SummonGear gear;
    static int checks;
    static void Need(bool ok, string label)
    {
        if (!ok) throw new Exception(label);
        ++checks;
    }
    static BattleSimulation Room(int mask = 7, int mp = 500, string[] slots = null, float attack = 1, float scale = 1)
    {
        var build = new CombatBuild(new[] { "summoner_basic", Drive, Owl, Wall, Recall, "summoner_return_arc" }) {
            maxMp = mp, cooldownScale = scale, attackScale = attack, chaseHitCooldownRefundMs = 1200,
            perfectBlockBreakBonusPercent = 100 };
        var b = new BattleSimulation(cfg, false, build, slots ?? skills);
        b.StartRoom(1);
        b.EnableSummoner(run => (gear = new SummonGear(run, build)).Accept);
        if (mask != 0 && !b.EnablePetVariants(mask)) throw new Exception("mask " + mask);
        log.Clear();
        b.SummonSignal += log.Add;
        foreach (var e in b.Enemies)
        {
            e.X = b.X + 100; e.Y = b.Y; e.Health = 1000;
            e.State = EnemyState.Recovering; e.StateDurationMs = 100000;
        }
        return b;
    }
    static void Buy(BattleSimulation b, int pet)
    {
        // The base owl includes an intercept on purchase; keep it outside the test target.
        b.Tick(new CombatCommand(horizontal:pet == 1 ? -1 : 0, chase:pet == 0, @break:pet == 1, guard:pet == 2));
        if (pet == 1) b.Tick(new CombatCommand(horizontal:1));
    }
    static void Cast(BattleSimulation b, int pet, int dir = 0) => b.Tick(new CombatCommand(horizontal:dir, thirdSkillId:skills[pet]));
    static void Step(BattleSimulation b, int n, int depth = 0, int horizontal = 0)
    {
        var input = new CombatCommand(horizontal, depth);
        for (int i = 0; i < n; ++i) b.Tick(input);
    }
    static IEnumerable<CombatEvent> Drain(BattleSimulation b)
    { while (b.TryDrainEvent(out var ev)) yield return ev; }

    static void OriginalAndGates()
    {
        var b = Room(0);
        Need(b.PetVariants == 0 && !b.EnablePetVariants(-1) && !b.EnablePetVariants(8), "default and unknown bits");
        Buy(b, 0); Buy(b, 1); Buy(b, 2);
        Cast(b, 0); Need(b.Enemies[0].Health == 958, "original drive instant 42");
        Cast(b, 1); Step(b, 36); Need(b.Enemies[0].Health == 892, "original feather 66");
        Cast(b, 2); Step(b, 24); Need(b.Summon.Orders.WallTicks == 144, "original wall");
        b.Hurt(); Need(b.Hp == 100 && !b.EnablePetVariants(7), "original defense; no mid-room toggle");
        b = Room(1, slots:new[] { Drive, Recall });
        Need(!b.EnablePetVariants(3) && b.PetVariants == 1 && b.EnablePetVariants(0), "reject unequipped atomically");
        Need(!new BattleSimulation(cfg).EnablePetVariants(1), "wrong class");
        for (int pet = 0; pet < 3; ++pet)
        {
            b = Room(1 << pet, pets[pet]+cost[pet]-1); Cast(b, pet);
            Need(log.Count == 0 && b.GetSkillAvailability(skills[pet]) == SkillAvailability.NeedsPartner, "no pet");
            Buy(b, pet); Cast(b, pet);
            Need(!b.PetCue(pet).Active && b.Mp == cost[pet]-1 && b.GetSkillCooldownMs(skills[pet]) == 0, "short one");
            b = Room(1 << pet, scale:.8f); Buy(b, pet);
            b.Tick(new CombatCommand(jump:true, equippedSkillId:skills[pet])); Step(b, 80);
            Need(!b.PetCue(pet).Active && gear.CommandCount == 2, "jump blocks");
            Cast(b, pet);
            Need(b.Mp == 500-pets[pet]-cost[pet] && b.Summon.ChoiceTimers[SummonPact.ChoiceSlot(skills[pet])] == cd[pet]*4/5, "scaled timer");
            Step(b, cd[pet]*4/5-2); Cast(b, pet); Need(gear.CommandCount == 3, "one tick short");
            Cast(b, pet); Need(gear.CommandCount == 4, "cooldown exact");
            b = Room(); Buy(b, pet); Step(b, 30*60*120);
            Need(b.Enemies.All(e => e.Health == 1000) && gear.PetAttackCount == 0 && b.Summon.Active == 0, "no passive");
        }
        Console.WriteLine("Original drive/feather/wall, 3 x 30 simulated minutes idle, slots, class, low MP, jump, scaled CD-1/CD passed");
    }

    static void Rail()
    {
        // At .17 px/ms the first safe vertical displacement is 17 full movement steps.
        foreach (int direction in new[] { -1, 1 })
        foreach (int steps in new[] { 16, 17 })
        {
            var b = Room(1, attack:1.5f); Buy(b, 0);
            b.At(600, 500);
            Cast(b, 0, direction);
            var c = b.PetCue(0);
            Need(c.Locked && c.X == 600+360*direction && c.Facing == direction && c.Age == 0, "locked rail");
            var a = b.Enemies[0]; var other = b.Enemies[1];
            a.X = c.X; a.Y = c.Y+24; other.X = c.X+direction; other.Y = c.Y;
            a.CurrentAttack = cfg.EnemyAttack("thrower_stone"); a.State = EnemyState.Warning;
            b.RepeatCollider();
            Step(b, steps, depth:direction); Step(b, 35-steps);
            Need(a.Health == 1000 && b.PetCue(0).Age == 35, "no early hit");
            b.Tick(default);
            Need(!b.PetCue(0).Active && a.Health == (steps == 17 ? 925 : 1000) && other.Health == 1000 && b.Mp == 436,
                 "rail edge and cost");
            Need(a.IsInterruptible && !Drain(b).Any(e => e.Type == CombatEventType.Interrupted), "rail does not interrupt");
        }
        var edge = Room(1); Buy(edge, 0); edge.At(BattleSimulation.Right-2, 500); Cast(edge, 0);
        Need(edge.PetCue(0).X == BattleSimulation.Right, "rail clipped");
        edge.At(edge.X-500, 524); Step(edge, 36);
        Need(edge.Summon.Hint.StartsWith("离轨落空"), "must dodge in depth");
        Console.WriteLine("Rail: 16/17 depth steps, both facings, clipped end, duplicate collider, 1.5x scale, owner on edge whiffs; interrupt unchanged");
    }

    static void Latch()
    {
        foreach (int age in new[] { 1, 23, 24 })
        {
            var b = Room(2, 71); Buy(b, 1);
            var a = b.Enemies[0]; var other = b.Enemies[1];
            other.X = b.X-110;
            Cast(b, 1); var c = b.PetCue(1);
            Need(c.X == a.X && !c.Locked && b.Summon.Feather == 0 && b.Mp == 0, "initial owl mark");
            Step(b, age-1); Cast(b, 1, -1);
            Need(b.PetCue(1).Locked && b.PetCue(1).X == (age < 24 ? other.X : a.X), "single relock " + age);
            Cast(b, 1, 1); Step(b, 46-age);
            Need(b.PetCue(1).Age == 47 && gear.PetAttackCount == 0, "owl delay intact");
            b.Tick(default);
            Need(a.Health == (age < 24 ? 1000 : 930) && other.Health == (age < 24 ? 930 : 1000) &&
                gear.CommandCount == 2 && gear.PetAttackCount == 1 && log.Last().CommandSequence == c.CommandSequence &&
                b.Summon.ChoiceTimers[2] == 1152 && b.Mp == 0, "single payment and hit");
        }
        var miss = Room(2); Buy(miss, 1); Cast(miss, 1);
        var mark = miss.PetCue(1);
        miss.Enemies[0].X = mark.X+81; miss.Enemies[1].Y = mark.Y+41;
        Step(miss, 48);
        Need(gear.PetAttackCount == 0 && !miss.PetCue(1).Active, "no auto follow");
        var no = Room(2); Buy(no, 1); Cast(no, 1, -1);
        Need(no.Mp == 475 && !no.PetCue(1).Active, "no initial target");
        Cast(no, 1, 1); Cast(no, 1, -1);
        Need(no.PetCue(1).Active && !no.PetCue(1).Locked, "invalid retarget preserves first mark and opportunity");
        Console.WriteLine("Latch: ages 1/23 redirect even at zero MP; age 24 locked; failed redirect, duplicate edge and moving target whiff passed");
    }

    static void Gap()
    {
        var b = Room(4); Buy(b, 2); Cast(b, 2);
        var a = b.Enemies[0]; var other = b.Enemies[1];
        a.X = b.X + 160; a.Y = b.Y + 64;
        Step(b, 35, horizontal:1);
        Need(!b.PetCue(2).Locked && b.PetCue(2).GapX > b.PetCue(2).X, "gap follows");
        float x = b.X; b.Tick(default);
        var c = b.PetCue(2);
        Need(c.Locked && c.GapX == x && !c.Contains(x+48, b.Y+24) && c.Contains(x+49, b.Y+24), "hole edge");
        other.X = x+48; other.Y = b.Y+24;
        Step(b, 11, horizontal:-1);
        Need(b.PetCue(2).GapX == x && other.Health == 1000 && a.Health == 1000, "gap no longer follows");
        b.Tick(default);
        Need(a.Health == 970 && other.Health == 1000 && b.Summon.Orders.WallTicks == 0, "no wall or double pulse");
        b.Hurt(); Need(b.Hp < 100 && gear.GuardCount == 0, "stone trades wall");
        Console.WriteLine("Gap: old footprint, tracking to 36, frozen hole including boundary, strike at 48, projectile not blocked");
    }

    static void Cleanup()
    {
        for (int pet = 0; pet < 3; ++pet)
        foreach (string reason in new[] { "hurt", "death", "recall", "focus", "retry", "change", "leave", "expiry", "replace" })
        {
            var b = Room(1 << pet, slots:new[] { Recall, skills[pet] }); Buy(b, pet); Cast(b, pet);
            Step(b, PetVariantBook.Delay(pet)-2, depth:1);
            var s = b.Summon; long run = s.RunId; float mp = b.Mp;
            float rest = b.GetSkillCooldownMs(skills[pet]);
            switch (reason)
            {
                case "hurt": b.Hurt(); break;
                case "death": b.Hurt(true); break;
                case "recall": b.Tick(new CombatCommand(secondSkillId:Recall)); break;
                case "focus": b.SuspendSummons(); break;
                case "retry": b.RetryRoom(); break;
                case "change": b.StartRoom(0); break;
                case "leave": b.DismissSummons(); break;
                case "expiry": s.Remaining[pet] = 1; b.Tick(default); break;
                case "replace": s.Instance[pet]++; b.Tick(default); break;
            }
            Need(!s.Variants[pet].Active && !b.PetCue(pet).Active, "clear " + reason);
            if (reason == "focus") Need(b.Mp == mp && b.Summon.RunId != run && b.GetSkillCooldownMs(skills[pet]) == rest, "focus retains cost");
            if (reason == "retry") Need(b.Mp == 500 && b.Summon.RunId != run && b.GetSkillCooldownMs(skills[pet]) == 0, "retry fresh");
            Step(b, 64);
            Need(!log.Any(e => e.Outcome == PetVariantBook.Id(pet)), "ghost strike " + reason);
        }
        Console.WriteLine("Cleanup: hurt/death/recall/focus/retry/change/leave/expiry/replacement x 3; no late strike");
    }

    static void Mechanisms()
    {
        for (int pet = 0; pet < 3; ++pet)
        {
            var b = Room(); b.StartEncounter("C2-01"); Buy(b, pet);
            var shield = b.Enemies[0]; shield.X = b.X+100; shield.Y = b.Y; shield.Facing = -1;
            shield.State = EnemyState.Recovering; shield.StateDurationMs = 100000;
            float hp = shield.Health;
            Cast(b, pet); Need(b.PetCue(pet).Active, "cast before shield");
            shield.State = EnemyState.Approaching;
            Step(b, 50, depth:pet == 0 ? 1 : 0);
            var events = Drain(b).ToArray();
            Need(shield.Health == hp && b.MineShieldFacingPlayer(shield) && gear.PetAttackCount == 0 &&
                events.Any(e => e.Type == CombatEventType.Blocked) && !events.Any(e => e.Type == CombatEventType.Interrupted), "mine shield intact");
            b = Room(); Buy(b, pet); b.RepeatCollider();
            foreach (var enemy in b.Enemies) enemy.Health = 10;
            Cast(b, pet); Step(b, 60, depth:pet == 0 ? 1 : 0);
            Need(log.Last().Amount == 20 && gear.PetAttackCount == 1 && b.Summon.Active == 0 &&
                Drain(b).Count(e => e.Type == CombatEventType.EnemyDied && e.SourceId == "player") == 2, "two deaths to owner");
        }
        Console.WriteLine("C2-01: all three stopped by real mine shield; duplicate collider + two kills => two owner receipts, one pet hit per cast");
    }

    static string Replay(bool inspect)
    {
        var b = Room(); Buy(b, 0); Buy(b, 1); Buy(b, 2);
        b.RepeatCollider();
        var rows = new List<string>();
        int tick = 0;
        b.SummonSignal += e => rows.Add(FormattableString.Invariant(
            $"{tick},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.Kind},{e.Outcome},{e.Amount},{b.Mp}"));
        for (tick = 1; tick <= 200; ++tick)
        {
            b.Tick(tick switch {
                1 => new CombatCommand(equippedSkillId:Wall, secondSkillId:Owl, thirdSkillId:Drive),
                2 => new CombatCommand(secondSkillId:Owl),
                3 => new CombatCommand(equippedSkillId:Wall),
                5 => new CombatCommand(ward:true),
                > 6 and < 32 => new CombatCommand(depth:1),
                _ => default });
            if (inspect)
            {
                if (tick == 12) b.ClearPendingInput();
                for (int n = 0; n < 3; ++n)
                    for (int i = 0; i < 3; ++i)
                    {
                        b.GetSkillAvailability(skills[i]);
                        b.PetCue(i).Contains(b.X, b.Y);
                    }
            }
        }
        foreach (var row in log) gear.Accept(row, true);
        Need(gear.CommandCount == 7 && gear.PetAttackCount == 3 && gear.ComboCount == 0 && gear.GuardCount == 0 &&
            b.Enemies.All(e => e.Health == 850) && b.Mp == 319, "three concurrent orders, no double gear");
        for (int pet = 0; pet < 3; ++pet)
        {
            var hit = log.Single(e => e.Outcome == PetVariantBook.Id(pet));
            Need(hit.CommandSequence == 4+pet && hit.PetInstanceId == pet+1 && hit.AttackSequence == 1 && hit.RunId == b.Summon.RunId,
                "retained command and pet");
        }
        return string.Join("\n", rows);
    }

    static void Main()
    {
        cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions {IncludeFields=true});
        OriginalAndGates(); Rail(); Latch(); Gap(); Cleanup(); Mechanisms();
        var rows = Replay(false); Need(rows == Replay(true), "replay drift");
        File.WriteAllText("variants.csv", "tick,command,pet,attack,kind,outcome,amount,mp\n" + rows + "\n");
        Console.WriteLine("Replay: 2 x 200 ticks, 3 simultaneous pending orders, repeated HUD reads and gear receipts, identical CSV");
        Console.WriteLine("PASS " + checks);
    }
}
