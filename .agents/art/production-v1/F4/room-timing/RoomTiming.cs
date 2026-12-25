using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

public static class RoomTiming
{
    sealed class Store : IProfileStore
    {
        public int Attempts, Writes;
        public bool Fail;
        public GameProfile Last;
        public string Description => "memory only";
        public ProfileLoad Load() => new ProfileLoad { Profile = Last?.Clone(), Message = "test" };
        public void Save(GameProfile candidate)
        {
            Attempts++;
            if (Fail) throw new IOException("simulated save failure");
            Last = candidate.Clone();
            Writes++;
        }
        public void MoveToTrash() => throw new NotSupportedException();
    }

    static void Require(bool ok, string why)
    {
        if (!ok) throw new InvalidOperationException(why);
    }

    public static object Run(CombatConfig cfg, bool world, string scenario)
    {
        const int boundary = 102; // 850 ms at 120 Hz, excluding the RoomCleared event tick.
        Require(Math.Abs(boundary * (double)BattleSimulation.TickMs - 850) < 0.0001, "clock changed");
        var disk = new Store();
        var service = new ProgressionService(cfg, disk);
        var session = new AdventureSession(cfg, service, false, world ? new WorldService(service) : null);
        bool full = scenario == "inventoryFull";
        if (full)
            while (service.Profile.inventory.Count < ProgressionService.InventoryCapacity)
                service.Profile.inventory.Add(new ItemInstance { itemId = "worn_sword", instanceId = "filler-" + service.Profile.inventory.Count });
        Require(session.Enter(1, out _), "enter first floor");
        string request = $"clear:{service.NextEncounterSeed(1)}:1";
        disk.Fail = scenario == "saveRetry";
        // Keep the target in range. Do not set HP, phase, countdown or reward flags.
        for (int t = 0; t < 2000 && session.Battle.RoomActive; t++)
        {
            foreach (var e in session.Battle.Enemies) { e.X = 360; e.Y = 500; }
            session.Tick(new CombatCommand(basicAttack: t % 76 == 0));
        }
        Require(session.Battle.Phase == BattlePhase.RoomCleared, "attack did not clear room");
        int clears = 0;
        while (session.TryDrainEvent(out var e)) if (e.Type == CombatEventType.RoomCleared) clears++;
        Require(clears == 1, "clear event missing or duplicated");
        int blockedTicks = 0;
        if (full || disk.Fail)
        {
            float start = session.Battle.ElapsedMs;
            for (; blockedTicks < 204; blockedTicks++) session.Tick(default);
            Require(session.RewardBlocked && !session.RetryRoom() && !session.RetryReward(out _) &&
                session.Battle.Room == 0 && session.Battle.ElapsedMs == start && session.LastReward == null &&
                disk.Attempts == (full ? 0 : 2) && disk.Writes == 0 && service.Profile.encounterCounter == 0 &&
                service.Profile.processedRequestIds.Count == 0 && service.Profile.claimedRewards.Count == 0 &&
                service.MaterialCount("iron_ore") == 0, "blocked reward leaked, restarted or advanced");
        }
        if (full)
        {
            Require(session.LeaveDungeon(out _) && !session.RetryReward(out _) && session.Enter(1, out _), "abandon failed");
            for (int t = 0; t < 204; t++) session.Tick(default);
            Require(!session.RetryReward(out _) && session.Battle.RoomActive && session.Battle.Room == 0 &&
                disk.Writes == 1 && disk.Last.encounterCounter == 0 && disk.Last.processedRequestIds.Count == 0 &&
                disk.Last.claimedRewards.Count == 0 && service.MaterialCount("iron_ore") == 0, "stale reward after re-entry");
            return new { scenario, blockedTicks, grants = 0, reentryClean = true, grantsBeforeExit = 0 };
        }
        if (disk.Fail)
        {
            disk.Fail = false;
            Require(session.RetryReward(out _), "recovery failed");
        }
        Require(!session.RewardBlocked && !session.GateReached && session.LastReward != null, "transition not armed");
        int firstChange = 0;
        string phaseAt102 = null;
        for (int tick = 1; tick <= boundary + 2; tick++)
        {
            Require(!session.RetryReward(out _), "repeat grant accepted");
            session.Tick(default);
            if (tick == boundary) phaseAt102 = session.Battle.Phase.ToString();
            if (session.Battle.Room == 0) Require(session.Battle.Phase == BattlePhase.RoomCleared, "unexpected phase");
            else
            {
                Require(session.Battle.Room == 1 && session.Battle.RoomActive, "wrong destination");
                if (firstChange == 0) firstChange = tick;
            }
            Require(disk.Writes == 1 && disk.Last.encounterCounter == 1 && service.Profile.encounterCounter == 1 &&
                disk.Last.claimedRewards.SequenceEqual(new[] { "floor:1" }) &&
                disk.Last.processedRequestIds.SequenceEqual(new[] { request }) && service.MaterialCount("iron_ore") == 3,
                "missing or duplicate rewards");
        }
        Require(firstChange > 0, "never reached floor 2");
        Require(session.LeaveDungeon(out _) && session.Enter(1, out _) && !session.RetryReward(out _) &&
            disk.Writes == 2 && disk.Last.encounterCounter == 1, "re-entry replayed clear");
        return new { scenario, blockedTicks, grants = 1, reentryClean = true, phaseAt102, firstChange,
            milliseconds = Math.Round(firstChange * 1000.0 / 120, 3), exact850ms = firstChange == boundary };
    }
}
