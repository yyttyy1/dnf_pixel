using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;

public static class WorkshopBridgeTests
{
    private static void Check(bool valid, string why)
    {
        if (!valid) throw new InvalidOperationException(why);
    }

    public static void Run(CombatConfig baseline, CombatConfig data, RegionLink[] regions, NodeLink[] nodes,
        RewardRow[] ledger, string folder)
    {
        ProgressionService Open(string name) => new ProgressionService(data,
            new ProfileStorage(Path.Combine(folder, name + ".json")));
        var service = Open("standardFalse");
        var p = service.Profile;
        Check(p.level == 10 && p.inventoryCapacity > GameProfile.DefaultCapacity,
            "legacy profile capacity was not preserved");
        while (p.inventory.Count < p.inventoryCapacity - 1)
            p.inventory.Add(new ItemInstance { instanceId = "item_" + (++p.itemSequence).ToString("D4"), itemId = "worn_sword" });
        Check(service.SaveNow(out string reason), reason);
        Check(!service.Catalog.HasBlueprint(p, "recipe.rail_trousers"), "premature blueprint");
        // Isolated compatibility probe, not a combat test. The regular suite uses route.Tick for proof.
        var claims = new RegionalClaims(service, regions, nodes, ledger);
        var route = RegionalClaims.Open(service, regions, nodes, ledger, (id, branch) => null);
        var step = route.Options.Main.Single();
        var proof = new ChapterIntent(step, new CombatEvent(CombatEventType.RoomCleared, detail: step.NodeId));
        var result = claims.Submit(proof);
        Check(result.Ok && result.Reward.experience == 1524, result.Message);
        service = Open("standardFalse");
        Check(service.Profile.inventory.Count == p.inventoryCapacity && service.MaterialCount("rail_copper") == 2 &&
            service.Catalog.HasBlueprint(service.Profile, "recipe.rail_trousers"), "v3 last slot/recipe");
        Console.WriteLine($"PASS v3 synthetic claim at {p.inventoryCapacity}/{p.inventoryCapacity} slots after v2 migration");

        service = Open("regional-0-0");
        Check(service.Profile.level == 90, "expected full regional save");
        foreach (var id in new[] { "rail_trousers", "signal_belt", "pulley_bracelet", "tide_ring", "dial_compass",
            "reflection_stone", "moon_earring", "forge_steel" })
        {
            var crafted = service.Craft(id, "craft:" + id);
            Check(crafted.Ok, id + ": " + crafted.Message);
        }
        var shoulder = service.Profile.inventory.Single(i => i.itemId == "rail_shoulders").instanceId;
        foreach (var rank in new[] { "rift_temper", "moon_temper" })
            Check(service.Ascend(shoulder, rank, "ascend:" + rank).Ok, rank);
        service = Open("regional-0-0");
        Check(service.Profile.inventory.Single(i => i.instanceId == shoulder).rank == 2 &&
            new[] { "rail_copper", "rift_salt", "moon_quartz", "rail_core", "tide_core", "dial_core" }
                .All(id => service.MaterialCount(id) == 0), "craft resource balance");
        Console.WriteLine("PASS real workshop on v2 regional save: 7 awarded recipes, 1 level recipe, 2 ascensions; 6 resources spent exactly");
    }
}
