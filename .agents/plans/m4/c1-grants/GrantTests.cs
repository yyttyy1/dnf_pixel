using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.ClaimPrototype;

// Compiled with the existing settlement fixtures only in the private rehearsal tree.
public sealed partial class SettlementTests
{
    private static Dictionary<string, int> Stock(GameProfile profile)
    {
        var stock = profile.inventory.GroupBy(i => i.itemId).ToDictionary(g => g.Key, g => g.Count());
        foreach (var stack in profile.materials) stock.Add(stack.itemId, stack.quantity);
        return stock;
    }

    private void CheckVictory(GameProfile before, int node)
    {
        string id = "C1-0" + node, proof = "clear:" + id;
        bool first = !before.world.worldFlags.Contains(proof);
        var row = config.firstClears.Single(r => r.nodeId == id);
        var expected = Stock(before);
        var actual = Stock(p.Profile);
        if (first)
        {
            foreach (var grant in row.grants)
                expected[grant.itemId] = expected.GetValueOrDefault(grant.itemId) + grant.quantity;
            var delta = expected.Keys.Union(actual.Keys).Where(k => expected.GetValueOrDefault(k) != actual.GetValueOrDefault(k)).ToArray();
            Assert(delta.Length == 1 && config.dropTable.Any(d => d.room == row.optionalPool && !d.guarantee &&
                d.entryKind == "item" && d.entry == delta[0] && d.quantity == actual[d.entry] - expected.GetValueOrDefault(d.entry)),
                id + " must have all guarantees plus exactly one matching draw: " + string.Join(",", delta));
            Assert(session.LastReward != null && session.LastReward.items.Count(label => label.StartsWith("图纸：")) == row.blueprints.Length,
                id + " incorrect blueprint receipt");
            if (before.claimedRewards.Contains(row.rewardId)) Assert(session.LastReward.experience == 0, id + " survey XP doubled");
        }
        else Assert(expected.OrderBy(k => k.Key).SequenceEqual(actual.OrderBy(k => k.Key)), id + " replay granted items");
        Assert(p.Profile.encounterCounter == before.encounterCounter + (first ? 1 : 0) && world.HasFlag(proof) &&
            p.Profile.claimedRewards.Count(r => r == row.rewardId) == 1, id + " incomplete/double claim or wrong event");
    }

    private void CheckBoss(string route)
    {
        bool full = route == "standard";
        Assert(p.MaterialCount("tower_seal") == 2 && p.MaterialCount("gate_shard") >= 1 &&
            p.MaterialCount("iron_ore") == (full ? 7 : 6) && p.MaterialCount("ash_wood") == (full ? 8 : 5) &&
            p.Profile.inventory.Any(i => i.itemId == "windstep_boots") && p.Profile.inventory.Any(i => i.itemId == "watchman_blade") &&
            p.Catalog.HasBlueprint(p.Profile, "recipe.duelist_charm") && p.Catalog.HasBlueprint(p.Profile, "recipe.echo_charm"),
            "boss fixed grants, bypass or blueprint proof");
    }

    private void Backtrack(int xp)
    {
        Assert(p.Profile.encounterCounter == 2 && !world.HasFlag("clear:C1-02") && !world.HasFlag("clear:C1-03"), "survey forged clears");
        Fight("standard", 2, xp);
        Fight("standard", 3, xp);
        Assert(p.Profile.encounterCounter == 4 && p.MaterialCount("iron_ore") == 7 && p.MaterialCount("ash_wood") == 8,
            "backtrack missed fixed grants");
        string before = Snapshot;
        Fight("standard", 2, xp);
        Fight("standard", 3, xp);
        Fight("standard", 4, xp); // second route can mark the route, but cannot reroll the boss
        Assert(p.Profile.encounterCounter == 4 && p.MaterialCount("tower_seal") == 2 &&
            p.GrantRoomClear(3, 1, "legacy-after-boss").Code == ProgressionCode.Locked, "alternate boss double grant");
    }

    private void InvalidInput()
    {
        var chapter = new ChapterClaims(p, ledger, routes, null);
        string before = Snapshot, disk = Disk;
        foreach (var signal in new[] { new CombatEvent(CombatEventType.RoomCleared, detail: "C1-03"),
            new CombatEvent(CombatEventType.RoomCleared), new CombatEvent(CombatEventType.Defeated, detail: "C1-01"),
            new CombatEvent(CombatEventType.Victory, detail: "C1-01") })
            Assert(chapter.OnCombat("standard", "C1-01", signal, "forged").Code == ProgressionCode.Locked, "stale event accepted");
        void Reject(Action change, Action restore)
        {
            change();
            try { new ChapterClaims(p, ledger, routes, mixedItems); }
            catch (ArgumentException) { return; }
            finally { restore(); }
            throw new InvalidOperationException("bad first-win source accepted");
        }
        var row = config.firstClears.Single(r => r.nodeId == "C1-03");
        var pool = config.dropTable.First(r => !r.guarantee && r.room == row.optionalPool);
        string key = row.rewardId;
        int source = row.optionalPool, quantity = row.grants[0].quantity;
        float weight = pool.weight;
        Reject(() => row.rewardId = "c1_c02_clear", () => row.rewardId = key);
        Reject(() => row.optionalPool = 999, () => row.optionalPool = source);
        Reject(() => row.grants[0].quantity = 0, () => row.grants[0].quantity = quantity);
        Reject(() => pool.entryKind = "xp", () => pool.entryKind = "item");
        Reject(() => pool.firstClearOnly = false, () => pool.firstClearOnly = true);
        Reject(() => pool.weight = float.NaN, () => pool.weight = weight);
        Assert(Snapshot == before && Disk == disk, "invalid proof changed state");
        Console.WriteLine("PASS wrong room/null/defeat/Victory + six malformed source counterexamples; client items ignored");
    }

    private void RetryMixed()
    {
        ToBoss("bridge");
        Fight("standard", 2, 1180);
        Assert(p.TryCommitAtomic(q => {
            while (q.inventory.Count < q.inventoryCapacity)
                q.inventory.Add(new ItemInstance { itemId = "worn_sword", instanceId = "bag:" + (++q.itemSequence) });
            return null;
        }, out string why), why);
        // Capture a real room receipt, then drive the internal transaction with a known request ID.
        Enter("standard", 3);
        var sim = session.Battle;
        CombatEvent signal = default;
        for (int tick = 0; tick < 120 * 90 && signal.Type != CombatEventType.RoomCleared; tick++)
        {
            var e = sim.Enemies.FirstOrDefault(enemy => enemy.IsAlive) ?? sim.Enemies[0];
            float dx = e.X - sim.X, dy = e.Y - sim.Y;
            bool attack = e.IsAlive && Math.Abs(dx) < 83 && Math.Abs(dy) < 22 && dx * sim.Facing >= 0;
            sim.Tick(new CombatCommand(horizontal: attack ? 0 : Math.Sign(dx),
                depth: Math.Abs(dy) > 12 ? Math.Sign(dy) : 0, basicAttack: attack));
            while (sim.TryDrainEvent(out var evt)) if (evt.Type == CombatEventType.RoomCleared) signal = evt;
        }
        Assert(signal.Detail == "C1-03", "missing real mixed room event");
        var claims = new ChapterClaims(p, ledger, routes, null);
        ProgressionResult Pay(string request) => claims.OnCombat("standard", "C1-03", signal, request);
        const string key = "retry:03";
        string start = Snapshot, disk = Disk;
        Assert(Pay(key).Code == ProgressionCode.InventoryFull && Pay(key).Code == ProgressionCode.InventoryFull &&
            start == Snapshot && disk == Disk && !world.HasFlag("clear:C1-03"), "partial mixed payout while full");
        Assert(p.TryCommitAtomic(q => { q.inventory.RemoveAt(q.inventory.Count - 1); return null; }, out why), why);
        start = Snapshot; disk = Disk;
        using (FailWrites()) Assert(Pay(key).Code == ProgressionCode.SaveFailed && start == Snapshot && disk == Disk,
            "partial same-request payment during write fault");
        var result = Pay(key);
        Assert(result.Ok && result.Reward.experience == 0 && XP == 1180 && p.MaterialCount("iron_ore") == 7 &&
            p.MaterialCount("ash_wood") == 8 && p.Profile.inventory.Count == p.Profile.inventoryCapacity &&
            world.HasFlag("clear:C1-03") && p.Profile.processedRequestIds.Count(r => r == key) == 1, "same-request loot recovery");
        start = Snapshot; disk = Disk;
        Assert(Pay(key).Code == ProgressionCode.DuplicateRequest && Pay("again").Code == ProgressionCode.AlreadyClaimed &&
            start == Snapshot && disk == Disk, "duplicate receipt or changed request paid twice");
        Assert(p.TryCommitAtomic(q => { q.processedRequestIds.Clear(); return null; }, out why), why);
        Reload();
        claims = new ChapterClaims(p, ledger, routes, null);
        Assert(Pay(key).Code == ProgressionCode.AlreadyClaimed && XP == 1180 && p.Profile.encounterCounter == 3,
            "request eviction lost permanent evidence");
        Console.WriteLine("PASS C1-03 real backtrack, full bag twice -> free slot -> file fault -> same ID once, no XP, persisted dedupe");
    }

    public static void Extra()
    {
        new SettlementTests("invalid").InvalidInput();
        new SettlementTests("retry-mixed").RetryMixed();
    }
}
