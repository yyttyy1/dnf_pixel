using System;
using System.Collections.Generic;
using System.Text;
using DnfPixel.Combat;

// Compile alongside Combat/*.cs. No AI overrides, forced states, stat or table edits.
public static class EnemyTurnsTests
{
    private static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static CombatCommand Close(int t) => new CombatCommand(t >= 380 && t < 400 ? 1 : 0);

    // Same commands on both builds. Move out of slam range on turn 2, step in to
    // break, then cross half health on turn 4. Dodge along depth after wall lock.
    private static CombatCommand TwoPhases(int t)
    {
        int x = (t >= 380 && t < 407) || (t >= 941 && t < 1040) ? -1 :
                (t >= 520 && t < 560) || (t >= 1495 && t < 1540) ? 1 : 0;
        return new CombatCommand(x, t >= 1924 && t < 1980 ? 1 : 0,
            basicAttack: (t >= 634 && t < 956) || (t >= 1040 && t < 1184), @break: t == 560);
    }

    private static BattleSimulation Room(CombatConfig cfg, int room)
    {
        var b = new BattleSimulation(cfg);
        b.StartRoom(room);
        return b;
    }

    private sealed class Observation
    {
        public int Starts, Warnings, Attacks;
        public int Direction;
        public float Axis, TargetX, TargetY;

        public void Observe(CombatEnemy e, BattleSimulation b, bool entered, bool attacking,
            List<CombatEvent> events, int tick, bool baseline)
        {
            string where = e.InstanceId + " @" + tick;
            if (entered)
            {
                Starts++;
                Direction = e.Facing;
                Axis = e.Y;
                TargetX = e.CurrentAttack.id == "gate_slam" ? e.X : b.X;
                TargetY = e.CurrentAttack.id == "gate_slam" ? e.Y : b.Y;
                Check(e.StateMs == 0 && e.StateDurationMs == e.CurrentAttack.warningMs &&
                    e.WarningProgress == 0 && (b.X == e.X || Math.Sign(b.X - e.X) == Direction),
                    "Bad warning start " + where);
            }
            if (e.IsWarning || e.IsAttacking)
            {
                Check(e.Facing == Direction && e.ChargeDirection == Direction && e.ChargeAxisY == Axis,
                    "Direction or axis changed " + where);
                if (e.CurrentAttack.shape == "circle")
                    Check(e.TargetX == TargetX && e.TargetY == TargetY, "Target moved " + where);
            }
            int warningCount = 0, attackCount = 0;
            foreach (var ev in events)
            {
                if (ev.SourceId != e.InstanceId) continue;
                if (ev.Type == CombatEventType.EnemyWarning)
                {
                    warningCount++;
                    Check(entered && ev.Detail == e.CurrentAttack.id && ev.X == e.X && ev.Y == e.Y &&
                        ev.TargetId == null && ev.Damage == 0, "Bad warning payload " + where);
                }
                if (ev.Type == CombatEventType.EnemyAttack)
                {
                    attackCount++;
                    Check(attacking && ev.Detail == e.CurrentAttack.id && ev.Damage == e.CurrentAttack.damage,
                        "Bad attack payload " + where);
                }
            }
            Check(warningCount == (entered && !baseline ? 1 : 0), "Wrong warning count " + where);
            Check(attackCount == (attacking ? 1 : 0), "Wrong attack count " + where);
            Check(e.AttackSequence == (baseline ? 0 : Starts), "Wrong sequence " + where);
            Warnings += warningCount;
            Attacks += attackCount;
        }
    }

    private static void Play(CombatConfig cfg, string test, int room, int ticks,
        Func<int, CombatCommand> input, bool baseline, StringBuilder log)
    {
        var b = Room(cfg, room);
        var seen = Array.ConvertAll(b.Enemies, e => new Observation());
        var starts = new List<string>();
        var events = new List<CombatEvent>();
        var all = new List<CombatEvent>();
        var previous = new EnemyState[b.Enemies.Length];
        CombatCommand last = default;
        for (int t = 1; t <= ticks; t++)
        {
            var cmd = input(t);
            for (int i = 0; i < previous.Length; i++) previous[i] = b.Enemies[i].State;
            b.Tick(cmd);
            events.Clear();
            while (b.TryDrainEvent(out var ev))
            {
                if (ev.Type == CombatEventType.EnemyWarning || ev.Type == CombatEventType.EnemyAttack)
                    Check(Array.Exists(b.Enemies, e => e.InstanceId == ev.SourceId), "Unknown event source");
                events.Add(ev);
                all.Add(ev);
            }
            for (int i = 0; i < previous.Length; i++)
            {
                var e = b.Enemies[i];
                bool changed = e.State != previous[i];
                bool entered = changed && e.IsWarning;
                seen[i].Observe(e, b, entered, changed && e.IsAttacking, events, t, baseline);
                if (entered) starts.Add(t + ":" + e.CurrentAttack.id);
                if (!changed && events.Count == 0 && t != 1 && t != ticks && cmd.Equals(last))
                    continue;
                var emitted = events.FindAll(a => a.SourceId == e.InstanceId || (i == 0 &&
                    !Array.Exists(b.Enemies, other => a.SourceId == other.InstanceId)));
                string payload = string.Join("|", emitted.ConvertAll(a => a.Type + ":" + a.SourceId + ":" + a.Detail));
                log.Append(FormattableString.Invariant($"{test},{t},{cmd.Horizontal},{cmd.Depth},{cmd.BasicAttack},{cmd.Break},{b.X:F2},{b.Y:F2},{b.Hp},{b.Mp},{e.InstanceId},{e.X:F2},{e.Y:F2},{e.Health},{e.Phase},{e.AttackSequence},{e.State},{e.CurrentAttack?.id},{e.Facing},{e.ChargeAxisY:F2},{e.TargetX:F2},{e.TargetY:F2},{payload}\n"));
            }
            last = cmd;
        }
        var boss = b.Enemies[0];
        string order = string.Join(" ", starts);
        if (test == "near")
        {
            string expected = baseline ? "213:gate_charge 519:gate_charge" : "213:gate_charge 519:gate_slam";
            Check(order == expected && seen[0].Attacks == 2 && b.Hp == (baseline ? 74 : 76), "Near: " + order);
        }
        if (test == "cross")
            Check(order == "213:gate_charge 519:gate_charge" && seen[0].Attacks == 2 && b.X > 379.6f &&
                boss.X < 110 && b.Hp == 100, "Far fallback or reverse-side dodge failed: " + order);
        if (test == "armor" && !baseline)
            Check(all.FindAll(ev => ev.Type == CombatEventType.BreakFailed && ev.Detail == "armored").Count == 1 &&
                b.BreakCooldownMs == 0 && b.Mp == 100 && boss.Health == 240 && b.Hp == 76,
                "Armored slam was broken or failed to refund");
        if (test == "watcher" || test == "throwers")
            foreach (var result in seen)
                Check(result.Starts >= 1 && result.Attacks >= 1 && b.Hp == 100, test + " lock/dodge: " + order);
        if (test == "phase2far")
            Check(starts.Count == 6 && starts[5] == (baseline ? "1623:gate_wall_charge" : "1663:gate_charge") &&
                Math.Abs(b.X - boss.X) > 150, "Phase two distant target: " + order);
        if (test == "phases")
        {
            string expected = "213:gate_charge 519:gate_charge 751:gate_charge 1150:gate_charge " +
                (baseline ? "1314:gate_wall_charge 1623:gate_wall_charge 1932:gate_wall_charge" :
                            "1314:gate_charge 1663:gate_slam 1923:gate_wall_charge");
            Check(order == expected && seen[0].Attacks == 5, "Phases: " + order);
            Check(boss.Health == 112 && boss.Phase == 2 && all.FindAll(ev => ev.Type == CombatEventType.EnteredPhase).Count == 1,
                "Expected a single phase change via player damage");
            Check(all.FindAll(ev => ev.Type == CombatEventType.Interrupted && ev.SourceId == "player" &&
                ev.Detail == "gate_charge").Count == 1, "Expected a successful Break");
            Check(all.FindAll(ev => ev.Type == CombatEventType.WallStunned).Count == (baseline ? 0 : 1), "Wall count");
            if (!baseline) Check(boss.X == 106 && boss.State == EnemyState.Staggered && boss.StateDurationMs == 1400 &&
                b.Hp == 24 && boss.CurrentAttack == null, "Expected a depth dodge and wall impact");
        }
    }

    private static void Retry(CombatConfig cfg, bool baseline)
    {
        var b = Room(cfg, 2);
        for (int t = 1; t <= 1663; t++) b.Tick(TwoPhases(t));
        var old = b.Enemies[0];
        Check(old.Phase == 2 && old.IsWarning, "Missing pre-retry warning");
        b.RetryRoom();
        var fresh = b.Enemies[0];
        Check(fresh != old && fresh.State == EnemyState.Approaching && fresh.CurrentAttack == null &&
            fresh.AttackSequence == 0 && fresh.Phase == 1 && !b.TryDrainEvent(out _) && b.Hp == 100 &&
            fresh.Health == 240, "Retry retained combat state or events");
        for (int t = 1; t <= 213; t++) b.Tick(default);
        Check(fresh.IsWarning && fresh.CurrentAttack.id == "gate_charge" && fresh.AttackSequence == (baseline ? 0 : 1),
            "Retry changed opener");
        if (!baseline) Check(b.TryDrainEvent(out var ev) && ev.Type == CombatEventType.EnemyWarning,
            "Retry lost warning");
        Check(!b.TryDrainEvent(out _), "Unexpected pending event after retry");
    }

    public static string Replay(CombatConfig cfg, bool baseline)
    {
        var log = new StringBuilder("case,tick,xInput,depthInput,basic,break,px,py,hp,mp,enemy,ex,ey,enemyHp,phase,sequence,state,attack,facing,axisY,targetX,targetY,tickEvents\n");
        Play(cfg, "near", 2, 700, Close, baseline, log);
        Play(cfg, "phases", 2, 2120, TwoPhases, baseline, log);
        Play(cfg, "cross", 2, 690, t => new CombatCommand(t >= 380 && t < 407 ? -1 : t >= 520 && t < 610 ? 1 : 0), baseline, log);
        Play(cfg, "phase2far", 2, 1670, t => t >= 1495 ? default : TwoPhases(t), baseline, log);
        Play(cfg, "armor", 2, 700, t => t == 521 ? new CombatCommand(@break: true) : Close(t), baseline, log);
        Play(cfg, "watcher", 0, 400, t => new CombatCommand(depth: t >= 180 ? 1 : 0), baseline, log);
        Play(cfg, "throwers", 1, 210, t => new CombatCommand(depth: t > 1 && t < 75 ? 1 : t >= 75 ? -1 : 0), baseline, log);
        Retry(cfg, baseline);
        return log.ToString();
    }

    public static void Run(CombatConfig config) => Replay(config, false);
}
