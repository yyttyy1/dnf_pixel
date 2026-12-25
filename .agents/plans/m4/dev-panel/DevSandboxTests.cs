using System;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using Sandbox = DnfPixel.Progression.ProgressionService.DevSandbox;

public static class DevSandboxTests
{
    static void Check(bool value, string reason)
    {
        if (!value) throw new Exception(reason);
    }

    public static void Run(CombatConfig config, int cap)
    {
        var box = new Sandbox(config);
        var s = box.Service;
        string Snapshot() => ProfileCodec.Encode(s.Profile);
        string start = Snapshot();
        Check(!s.CanEnterLayer(3, out _), "fresh player may not enter boss");
        Check(!box.Jump(0, out _) && !box.Jump(4, out _), "missing room");
        for (int layer = 1; layer <= 3; layer++)
        {
            Check(box.Jump(layer, out string why), why);
            var battle = box.Session.Battle;
            Check(battle.Room == layer - 1 && battle.Enemies.Length > 0 && battle.RoomActive, "real room");
            box.Session.Tick(default);
            box.Give("iron_ore", 1);
            box.SetLevel(cap);
            box.ToggleDiscovery(WorldService.HiddenEventId);
            Check(!box.Jump(1, out _) && start == Snapshot(), "blocked during play");
            Check(box.Session.LeaveDungeon(out why), why);
        }
        Check(!s.CanEnterLayer(3, out _) && start == Snapshot(), "no gate or grant leak");
        box.SetLevel(0);
        box.SetLevel(cap + 1);
        box.Give("bogus", 1);
        box.Give("iron_ore", 0);
        box.Give("iron_ore", 10000);
        box.ToggleDiscovery("route:bridge");
        Check(Snapshot() == start, "invalid commands changed profile");
        box.SetLevel(cap);
        Check(s.Profile.level == cap && s.Profile.experience == 0 && s.Profile.unlockedFeatures.Contains("recipe.tempered_blade"), "level-up");
        box.Give("gatebreaker_edge", 2);
        box.Give("watch_charm", 1);
        box.Give("iron_ore", 5);
        box.Give("iron_ore", 8);
        Check(s.Profile.inventory.Count == 4 && s.MaterialCount("iron_ore") == 13, "grant");
        Check(s.Equip(s.Profile.inventory[1].instanceId, "weapon").Ok, "equip high weapon");
        Check(s.SwitchPreset("build_b").Ok && s.Equip(s.Profile.inventory[3].instanceId, "accessory").Ok, "equip B");
        box.SetLevel(1);
        Check(s.Profile.level == 1 && !s.Profile.unlockedFeatures.Contains("equipment.accessory") &&
              s.Profile.presets[0].weapon == null && s.Profile.presets[1].accessory == null &&
              s.Profile.inventory.Count == 4 && s.Profile.unlockedSkills.Contains("swordsman_guard"), "level-down");
        string before = Snapshot();
        box.Give("worn_sword", 17);
        Check(Snapshot() == before, "overfill rollback");
        box.Give("worn_sword", 16);
        Check(s.Profile.inventory.Count == ProgressionService.InventoryCapacity, "fill bag");
        before = Snapshot();
        box.ToggleDiscovery(WorldService.HiddenEventId);
        Check(box.World.HasEvent(WorldService.HiddenEventId), "discover");
        box.ToggleDiscovery(WorldService.HiddenEventId);
        Check(Snapshot() == before, "discovery changed world or rewards");
        string preview = box.Preview(1, 411, 1000, false);
        Check(preview == box.Preview(1, 411, 1000, false) && preview.Contains("经验 ×60000") &&
              preview.Contains("暮铃铜丝绳 ×1000") && preview.Contains("暮铁矿石 ×3000"), "seed or guarantee");
        Check(box.Preview(1, 411, 20, true).Contains("已领无重复掉落 ×20"), "repeat");
        Check(box.Preview(1, long.MaxValue, 2, false).Contains("溢出") &&
              box.Preview(1, 0, 1001, false).Contains("范围") && box.Preview(4, 0, 1, false).Contains("未接入"), "bounds");
        Check(Snapshot() == before && ProfileCodec.Encode(box.Reopen().Profile) == before, "simulation leaked");
        Check(ProfileCodec.Encode(new Sandbox(config).Service.Profile) == start, "profile carried over");
        Console.WriteLine($"PASS cap={cap}: rooms 1/2/3, lock restoration, grant, downgrade, capacity, discovery, isolation");
        Console.WriteLine(preview);
    }
}
