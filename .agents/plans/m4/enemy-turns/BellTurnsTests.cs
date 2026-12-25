using System;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

public static class BellTurnsTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private sealed class MemoryStore : IProfileStore
    {
        public string Description => "in-memory bell test";
        public string Payload;
        public ProfileLoad Load() => new ProfileLoad { Status = ProfileLoadStatus.New };
        public void Save(GameProfile profile) => Payload = ProfileCodec.Encode(profile);
        public void MoveToTrash() => throw new InvalidOperationException("Unexpected reset");
    }

    private static void Route(CombatConfig cfg, bool clock, bool baseline, StringBuilder log)
    {
        var store = new MemoryStore();
        var progression = new ProgressionService(cfg, store);
        var world = new WorldService(progression);
        string route = clock ? "bell_gate" : "sentry_route";
        Check(progression.GrantRoomClear(1, 101, "first").Ok &&
            world.Repair(clock ? "clock" : "bridge", "repair").Ok, "Route setup failed");
        var session = new AdventureSession(cfg, progression, true, world);
        Check(session.EnterWorldRoute(world.Route(route), out _) && session.BellAvailable == clock,
            "Route unavailable");
        string saved = store.Payload;
        string second = baseline ? "gate_charge" : "gate_slam";
        for (int attempt = 1; attempt <= 2; attempt++)
        {
            var b = session.Battle;
            var boss = b.Enemies[0];
            int warnings = 0, attacks = 0, interrupts = 0;
            Check(!session.UseBell() && session.BellAvailable == clock, "Idle consumed bell");
            Check(boss.AttackSequence == 0 && boss.Phase == 1 && !session.TryDrainEvent(out _),
                "Retry retained turn or old event");
            for (int t = 1; t <= 1000; t++)
            {
                // M3TownGame handles interact before Tick. Interrupt the second warning,
                // then the active opener on a fresh attempt.
                bool ring = t == (attempt == 1 ? 520 : 313);
                if (ring)
                {
                    Check(attempt == 1 ? boss.IsWarning && boss.CurrentAttack.id == second &&
                        boss.IsInterruptible == baseline : boss.IsAttacking && boss.CurrentAttack.id == "gate_charge",
                        "Wrong natural bell window");
                    Check(session.UseBell() == clock && !session.UseBell() && !session.BellAvailable,
                        "Bell availability or route leaked");
                    if (clock) Check(boss.State == EnemyState.Staggered && boss.StateDurationMs == 1800 &&
                        boss.CurrentAttack == null, "Bell failed to clear current attack");
                }
                bool prev = boss.IsWarning;
                session.Tick(new CombatCommand(t >= 380 && t < 400 ? 1 : 0));
                int tickWarnings = 0;
                while (session.TryDrainEvent(out var e))
                {
                    if (e.Type == CombatEventType.EnemyWarning) { warnings++; tickWarnings++; }
                    if (e.Type == CombatEventType.EnemyAttack) attacks++;
                    if (e.Type == CombatEventType.Interrupted)
                    {
                        interrupts++;
                        Check(ring && e.SourceId == "world.bell" && e.TargetId == boss.InstanceId &&
                            e.Detail == (attempt == 1 ? second : "gate_charge"), "Wrong bell event");
                    }
                    log.Append($"{route},{attempt},{t},{e.Type},{e.SourceId},{e.Detail},{boss.State},{boss.AttackSequence},{session.BellAvailable}\n");
                }
                Check(tickWarnings == (!baseline && !prev && boss.IsWarning ? 1 : 0), "Bell warning count");
                if (!clock && ring) break;
                if (clock && interrupts == 1 && boss.IsWarning)
                {
                    int expected = attempt == 1 ? 3 : 2;
                    Check(!session.UseBell() && boss.CurrentAttack.id == "gate_charge" &&
                        boss.AttackSequence == (baseline ? 0 : expected) && warnings == (baseline ? 0 : expected)
                        && b.Hp == b.MaxHp, "Canceled attack leaked, bell reused or turn repeated");
                    break;
                }
            }
            Check(interrupts == (clock ? 1 : 0) && attacks == 1 && (!clock || boss.IsWarning),
                "Wrong attack count or missing follow-up");
            Check(session.RetryRoom() && session.BellAvailable == clock && store.Payload == saved &&
                ProfileCodec.Encode(progression.Profile) == saved, "Retry altered progression or bell");
        }
    }

    public static string Replay(CombatConfig cfg, bool baseline)
    {
        var log = new StringBuilder("route,attempt,tick,event,source,detail,state,sequence,bellAvailable\n");
        Route(cfg, true, baseline, log);
        Route(cfg, false, baseline, log);
        return log.ToString();
    }
}
