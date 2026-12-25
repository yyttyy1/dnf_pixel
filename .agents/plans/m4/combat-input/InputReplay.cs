using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;

// Only drive public commands and inspect emitted events. No actor/MP writes or synthetic kills.
public static class InputReplay
{
    private static CombatConfig config;
    private static readonly CombatCommand X = new CombatCommand(basicAttack: true);
    private static readonly CombatCommand A = new CombatCommand(chase: true);

    private static void Must(bool condition, string detail)
    {
        if (!condition) throw new InvalidOperationException(detail);
    }

    private static void Check(bool correct, bool knownOriginalBug, string detail)
    {
#if ORIGINAL
        Must(correct != knownOriginalBug, "unexpected original behavior: " + detail);
#else
        Must(correct, detail);
#endif
        Console.WriteLine((correct ? "PASS " : "REPRO FAIL ") + detail);
    }

    private sealed class RunLog
    {
        public readonly BattleSimulation B;
        public readonly List<(int tick, CombatEvent item)> Events = new List<(int, CombatEvent)>();
        public int Tick;
        public RunLog(BattleSimulation battle) { B = battle; }
        public void Step(CombatCommand command = default)
        {
            B.Tick(command);
            ++Tick;
            while (B.TryDrainEvent(out var e)) Events.Add((Tick, e));
        }
        public int Count(CombatEventType type, string detail = null) =>
            Events.Count(p => p.item.Type == type && (detail == null || p.item.Detail == detail));
        public int First(CombatEventType type) => Events.FirstOrDefault(p => p.item.Type == type).tick;
        public void Approach(int index = 0)
        {
            var enemy = B.Enemies[index];
            for (int i = 0; i < 400; ++i)
            {
                float dx = enemy.X - B.X, dy = enemy.Y - B.Y;
                if (dx >= 0 && dx <= 80 && Math.Abs(dy) < 2) return;
                Step(new CombatCommand(dx > 80 ? 1 : 0, Math.Abs(dy) < 2 ? 0 : Math.Sign(dy)));
            }
            throw new InvalidOperationException("Could not walk into sword range");
        }
        public void Strike(bool idle = false)
        {
            int before = Count(CombatEventType.Hit, "BasicAttack");
            Step(X);
            for (int i = 0; i < 80 && Count(CombatEventType.Hit, "BasicAttack") == before; i++) Step();
            Must(Count(CombatEventType.Hit, "BasicAttack") == before + 1, "basic missed");
            if (idle) Recover();
        }
        public void Recover()
        {
            for (int i = 0; i < 150 && B.Action != CombatAction.None; i++) Step();
            Must(B.Action == CombatAction.None, "did not finish current cast");
        }
    }

    private static RunLog Ready(float mp = 100)
    {
        // The cap fixes the post-hit boundary even after the ordinary 8 MP restore.
        var r = new RunLog(new BattleSimulation(config, false, new CombatBuild { maxMp = mp }));
        r.Approach();
        return r;
    }

    private static void Resource(float mp, bool idle)
    {
        var r = Ready(mp);
        var b = r.B;
        r.Strike(idle);
        var previous = b.Action;
        float cost = config.Skill("swordsman_chase").mp;
        bool allowed = mp >= cost;
        Must(b.Mp == mp, "wrong MP boundary");
#if FIXED
        Must(b.CanChase == allowed, "HUD gate disagrees with the configured skill");
#endif
        r.Step(A);
        bool charged = b.Action == CombatAction.Chase && b.Mp == mp - cost && b.ChaseCooldownMs > 0 &&
            r.Count(CombatEventType.ActionStarted, "Chase") == 1;
        bool denied = b.Action == previous && b.Mp == mp && b.ChaseCooldownMs == 0 &&
            r.Count(CombatEventType.ActionStarted, "Chase") == 0;
        Check(allowed ? charged : denied, !allowed || cost != 20,
            $"{previous} + A MP={mp} cost={cost} => {b.Action} MP={b.Mp} CD={b.ChaseCooldownMs:F1}");
    }

    private static RunLog OnCooldown(bool idle)
    {
        var r = Ready();
        r.Strike();
        r.Step(A);
        r.Recover();
        r.Strike(idle);
        Must(r.B.ChaseCooldownMs > 0 && r.B.Mp >= config.Skill("swordsman_chase").mp, "CD setup");
#if FIXED
        Must(!r.B.CanChase, "CD must hide the chase hint");
#endif
        return r;
    }

    private static void Cooldown()
    {
        var normal = OnCooldown(false);
        var rejected = OnCooldown(false);
        int divergence = 0;
        for (int i = 1; i <= 60; ++i)
        {
            normal.Step();
            rejected.Step(i == 1 ? A : default);
            var a = normal.B;
            var b = rejected.B;
            if (divergence == 0 && (a.Action != b.Action || a.SegmentId != b.SegmentId ||
                a.ActionProgress != b.ActionProgress || a.BasicCooldownMs != b.BasicCooldownMs ||
                a.Mp != b.Mp || a.ChaseCooldownMs != b.ChaseCooldownMs || a.X != b.X ||
                normal.Events.Count != rejected.Events.Count)) divergence = i;
        }
        Check(divergence == 0, true, $"CD rejection vs no key: first differing tick={divergence} (0=identical)");
        var idle = OnCooldown(true);
        idle.Step(new CombatCommand(chase: true, guard: true));
        Check(idle.B.Action == CombatAction.Guard, true, $"idle A on CD + guard => {idle.B.Action}");
    }

    private static void Buffers()
    {
        foreach (int tick in new[] { 1, 25 })
        {
            var r = Ready();
            for (int i = 1; i <= 90; ++i)
                r.Step(new CombatCommand(basicAttack: i == 1, chase: i == tick));
            bool cast = tick == 25;
            Must(r.Count(CombatEventType.ActionStarted, "Chase") == (cast ? 1 : 0) &&
                r.B.Mp == r.B.MaxMp - (cast ? config.Skill("swordsman_chase").mp : 0), "A buffer");
        }
        var late = Ready();
        late.Strike(true);
        for (int i = 0; i < 40; ++i) late.Step();
        late.Step(A);
        Must(late.B.Action == CombatAction.None && late.B.Mp == late.B.MaxMp, "expired chase window");
        var low = Ready(19);
        low.Strike(true);
        low.Step(new CombatCommand(chase: true, basicAttack: true));
        Check(low.B.Action == CombatAction.BasicAttack, true, $"idle low MP A + X => {low.B.Action}");
        var lethal = new RunLog(new BattleSimulation(config, false, new CombatBuild { attackScale = 6 }));
        lethal.Approach();
        for (int i = 1; i <= 120; ++i)
            lethal.Step(new CombatCommand(basicAttack: i == 1, chase: i == 25));
        Check(lethal.Count(CombatEventType.EnemyDied) == 1 && lethal.Count(CombatEventType.RoomCleared) == 1 &&
            lethal.Count(CombatEventType.ActionStarted, "Chase") == 0 && lethal.B.Mp == lethal.B.MaxMp,
            true, $"A buffered before lethal hit; released after hit: MP={lethal.B.Mp}, starts={lethal.Count(CombatEventType.ActionStarted)}");
        Console.WriteLine("PASS early buffer expires; late buffer casts once; closed window rejects");
    }

    private static RunLog FinalSwing(int mode)
    {
        var r = new RunLog(new BattleSimulation(config, false));
        r.B.StartRoom(2);
        r.Approach();
        for (int i = 0; i < 1700; ++i)
        {
            bool ended = r.First(CombatEventType.EnemyDied) > 0;
            r.Step(!ended || mode == 1 ? X : mode == 2 ? new CombatCommand(-1, 1, true, true, true, true, true) : default);
        }
        Must(r.Count(CombatEventType.EnemyDied) == 1 && r.Count(CombatEventType.EnteredPhase) == 1,
            "boss was not defeated with normal chained attacks");
        return r;
    }

    private static void LastEnemy()
    {
        var natural = FinalSwing(0);
        int death = natural.First(CombatEventType.EnemyDied), clear = natural.First(CombatEventType.RoomCleared),
            victory = natural.First(CombatEventType.Victory);
        Must(death > 0 && clear > death && victory > clear, "natural finish");
        foreach (int mode in new[] { 1, 2 })
        {
            var r = FinalSwing(mode);
            int extras = r.Events.Count(p => p.tick > death && p.item.Type == CombatEventType.ActionStarted);
            Check(r.First(CombatEventType.EnemyDied) == death && r.First(CombatEventType.RoomCleared) == clear &&
                r.First(CombatEventType.Victory) == victory && r.Count(CombatEventType.RoomCleared) == 1 &&
                r.Count(CombatEventType.Victory) == 1 && extras == 0 && r.B.Mp == natural.B.Mp &&
                r.B.X == natural.B.X && r.B.Y == natural.B.Y && r.B.Facing == natural.B.Facing,
                true, $"boss {(mode == 1 ? "held X" : "all keys")} death={death} extra starts={extras} " +
                $"clear={r.First(CombatEventType.RoomCleared)} victory={r.First(CombatEventType.Victory)} " +
                $"(released X: {clear}/{victory})");
        }
    }

    private static void LiveEnemyAndRetry()
    {
        var r = new RunLog(new BattleSimulation(config, false));
        r.B.StartRoom(1);
        r.Approach();
        for (int i = 0; i < 500; ++i) r.Step(X);
        int died = r.First(CombatEventType.EnemyDied);
        Must(died > 0 && r.B.Enemies.Count(e => e.IsAlive) == 1 && r.B.RoomActive &&
            r.Events.Any(p => p.tick > died && p.item.Type == CombatEventType.ActionStarted), "other target alive");
        var b = new BattleSimulation(config, true);
        for (int i = 0; i < 20000 && !b.Finished; ++i) b.Tick(default);
        Must(b.Phase == BattlePhase.Defeated, "AI defeat");
        b.RetryRoom();
        Must(!b.TryDrainEvent(out _) && b.Room == 0 && b.RoomActive && b.Hp == b.MaxHp, "defeat retry");
        var dirty = OnCooldown(false).B;
        dirty.Tick(new CombatCommand(basicAttack: true, chase: true, @break: true, guard: true, jump: true));
        dirty.RetryRoom();
        Must(!dirty.TryDrainEvent(out _), "old event leaked on retry");
        for (int i = 0; i < 35; ++i) dirty.Tick(default);
        Must(!dirty.IsJumping && dirty.Mp == dirty.MaxMp && dirty.Action == CombatAction.None &&
            dirty.ChaseCooldownMs == 0 && dirty.BasicCooldownMs == 0 && !dirty.TryDrainEvent(out _), "dirty retry");
        Console.WriteLine("PASS first of two enemies down: X still chains; AI defeat and buffered/CD retry reset");
    }

#if M4
    private static void SkillChain()
    {
        const string wind = "swordsman_whirlwind", storm = "swordsman_edge_storm";
        string[] ids = { wind, storm };
        var build = new CombatBuild(ids);
        var b = new BattleSimulation(config, false, build, ids);
        b.StartEncounter("C1-01");
        var r = new RunLog(b);
        r.Approach();
        r.Strike();
        r.Step(A);
        r.Recover();
        r.Strike(true);
        Must(!b.CanChase && b.ChaseCooldownMs > 0 && b.Enemies[0].IsAlive, "second window during chase CD");
        float previous = b.Mp;
        r.Step(new CombatCommand(chase: true, equippedSkillId: wind, secondSkillId: storm));
        Must(b.EquippedSkillId == wind && b.GetSkillCooldownMs(storm) == 0 &&
            b.Mp == previous - config.Skill(wind).mp, "CD rejection starved the selected new skill");
        r.Recover();
        Must(r.Count(CombatEventType.Hit, wind) == 2, "missing multi-hit after chase");
        for (int i = 0; i < 380; ++i)
            r.Step(new CombatCommand(basicAttack: true, chase: true, equippedSkillId: storm));
        Must(r.Count(CombatEventType.ActionStarted, "Chase") == 1 && r.Count(CombatEventType.ActionStarted, storm) == 0 &&
            r.Count(CombatEventType.RoomCleared, "C1-01") == 1 && r.Count(CombatEventType.Victory) == 1 &&
            !b.CanChase && b.Finished, "C1 clear inputs replayed");
        b.RetryRoom();
        r.Step();
        Must(b.RoomActive && b.EncounterId == "C1-01" && b.Action == CombatAction.None && b.Mp == b.MaxMp &&
            b.GetSkillCooldownMs(wind) == 0 && b.ChaseCooldownMs == 0 && !b.CanChase, "C1 retry");
        Console.WriteLine("PASS C1-01: X->A->X->A(CD)+two slots->wind x2->X; one clear and victory, clean retry");
    }
#endif

    public static void Run(CombatConfig cfg)
    {
        config = cfg;
        LastEnemy();
        foreach (bool idle in new[] { false, true })
            foreach (int mp in new[] { 0, 19, 20 }) Resource(mp, idle);
        var chase = config.Skill("swordsman_chase");
        float cost = chase.mp;
        try
        {
            chase.mp = 27; // Test-only price change on the deserialized config, never on disk.
            Resource(26, false);
            Resource(31, true);
        }
        finally { chase.mp = cost; }
        Cooldown();
        Buffers();
        LiveEnemyAndRetry();
#if M4
        SkillChain();
#endif
    }
}
