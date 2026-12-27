using System;
using DnfPixel.Combat;

public static class GateBellProbe
{
    static CombatConfig config;

    static void Require(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
    }

    // Use the project's standard chapter pilot to enter phase 2 by damage alone.
    static BattleSimulation Start(bool legacy = false, bool lureEdge = false)
    {
        var b = new BattleSimulation(config);
        if (legacy) b.StartRoom(2); else b.StartEncounter("C1-04");
        for (int i = 0; i < 3000 && b.Enemies[0].Phase == 1; ++i)
            b.Tick(lureEdge && i < 540 ? new CombatCommand(-1, b.Enemies[0].IsWarning ? 1 : 0) : BattlePilot.Next(b, i));
        Require(b.Enemies[0].Phase == 2, "phase transition");
        while (b.TryDrainEvent(out _)) { }
        return b;
    }

    static int Toward(float target, float at) => Math.Abs(target-at) <= 2 ? 0 : Math.Sign(target-at);

    static int Scenario(string intent)
    {
        var b = Start(lureEdge: intent == "edge");
        var e = b.Enemies[0];
        bool aligned = intent == "lure" || intent == "edge";
        bool edge = intent == "edge";
        bool ring = intent == "ring";
        bool sawAim = false, sawLock = false, sawQuake = false;
        int walls = 0, chime = 0, hurt = 0, slam = 0, rings = 0;
        float y = 0, x = 0;
        for (int t = 0; t < 1500; ++t)
        {
            CombatCommand cmd = default;
            switch (b.BellStep)
            {
                case GateBellStep.Lure:
                    sawAim = true;
                    int lane = aligned ? Toward(b.BellY, b.Y) : 0;
                    int side = edge ? (e.X > 597 ? 1 : -1) : (e.X > 597 ? -1 : 1);
                    cmd = new CombatCommand(side, lane);
                    break;
                case GateBellStep.Locked:
                    if (!sawLock)
                    {
                        Require(b.BellAligned == aligned, intent + ": lane");
                        Require(b.BellTimerMs >= 700, "reaction time");
                        sawLock = true;
                        y = e.Y;
                        Console.WriteLine($"{intent}: lock {e.X:0},{e.Y:0} vs {b.X:0},{b.Y:0}; mark {b.BellX:0},{b.BellY:0}");
                        if (ring) Require(b.RingBell(), "tower bell interrupt");
                    }
                    Require(Math.Abs(e.Y - y) < .001f, "locked depth changed");
                    cmd = new CombatCommand(depth: y > 500 ? -1 : 1);
                    break;
                case GateBellStep.Quake:
                    if (!sawQuake) x = b.BellFissureX;
                    sawQuake = true;
                    Require(x == b.BellFissureX, "fissure re-targeted");
                    if (intent == "jump" && e.IsWarning && b.BellTimerMs < 250) cmd = new CombatCommand(jump: true);
                    if (intent == "walk") cmd = new CombatCommand(horizontal: x > 597 ? -1 : 1);
                    break;
            }
            float oldMp = b.Mp;
            b.Tick(cmd);
            while (b.TryDrainEvent(out var ev))
            {
                if (ev.Type == CombatEventType.WallStunned) walls++;
                if (ev.Type == CombatEventType.Interrupted && ev.SourceId == "world.gate_chime")
                {
                    ++chime;
                    Require(b.Mp == Math.Min(oldMp+25, b.MaxMp) && b.ChaseCooldownMs == 0 &&
                        b.BellStep == GateBellStep.Exposed && b.BellTimerMs > 2000, "counter reward");
                }
                if (ev.Type == CombatEventType.Interrupted && ev.SourceId == "world.bell") ++rings;
                if (ev.Type == CombatEventType.PlayerHurt) ++hurt;
                if (ev.Type == CombatEventType.EnemyAttack && ev.Detail == "gate_slam") ++slam;
            }
            if (!sawLock || b.BellStep != GateBellStep.None) continue;
            Console.WriteLine($"{intent}: tick={t} aim={sawAim} locked={sawLock} quake={sawQuake} chime={chime} walls={walls} rings={rings} hurt={hurt}");
            Require(sawAim && walls == (edge ? 1 : 0) && chime == (aligned ? 1 : 0) && rings == (ring ? 1 : 0), "route/receipt: " + intent);
            Require(sawQuake == (!aligned && !ring) && slam == (sawQuake ? 1 : 0) && hurt == (intent == "stay" ? 1 : 0), "quake resolution: " + intent);
            return t;
        }
        throw new InvalidOperationException("no end: " + intent);
    }

    public static void Run(CombatConfig combat)
    {
        config = combat;
        Require(Scenario("lure") == Scenario("lure"), "replay");
        foreach (var intent in new[] { "edge", "ring", "stay", "jump", "walk" }) Scenario(intent);
        var b = Start();
        for (int t = 0; t < 500 && b.BellStep != GateBellStep.Locked; t++) b.Tick(default);
        Require(b.BellStep == GateBellStep.Locked, "no charge");
        b.RetryRoom();
        Require(b.BellStep == GateBellStep.None && b.BellTimerMs == 0 && b.BellX == 0 && b.BellY == 0 &&
            b.Enemies[0].Phase == 1 && !b.TryDrainEvent(out _), "retry residue");
        var old = Start(true);
        for (int t=0; t<500; ++t) { old.Tick(default); Require(old.BellStep == GateBellStep.None, "legacy"); }
        for (int t=0; t<6000 && !b.Finished; ++t) b.Tick(BattlePilot.Next(b, t));
        Require(b.Phase == BattlePhase.Completed, "ordinary clear");
        Console.WriteLine($"PASS retry, legacy, ordinary chapter clear: HP={b.Hp} elapsed={b.ElapsedMs:0}ms");
    }
}
