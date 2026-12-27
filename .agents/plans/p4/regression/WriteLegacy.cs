using System;
using System.IO;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

public static class WriteLegacy
{
    private static void Require(bool valid, string step)
    {
        if (!valid) throw new InvalidOperationException("M3 fixture: " + step);
    }

    public static void Run(CombatConfig config, string dir)
    {
        Require(SaveEnvelope.CurrentVersion == 2, "unexpected source format");
        var keys = InputProfile.CreateDefault();
        Require(keys.Assign(InputActionId.BasicAttack, InputKey.U).Changed, "legacy remap");
        Require(keys.Resolve(InputKey.F) == InputActionId.None, "legacy F should be reserved");
        File.WriteAllText(Path.Combine(dir, "input.json"), InputSettingsCodec.Encode(keys));
        foreach (string path in new [] { "bridge", "clock" })
        {
            var service = new ProgressionService(config, new ProfileStorage(Path.Combine(dir, path + ".json")));
            var world = new WorldService(service);
            Require(service.GrantRoomClear(1, 11, "first").Ok, "first");
            Require(world.Repair(path, "landmark").Ok, path);
            Require(service.GrantRoomClear(2, 22, "second").Ok, "second");
            var craft = service.Craft("tempered_blade", "craft");
            Require(craft.Ok, "craft");
            Require(service.Enhance(craft.Item.instanceId, 1, "enhance").EnhancementSucceeded, "enhance");
            Require(service.Equip(craft.Item.instanceId, "weapon", "equip").Ok, "equip");
            Require(service.GrantRoomClear(3, 33, "third").Ok, "third");
            if (path == "bridge") Require(world.DiscoverHiddenEvent("rescue").Ok, "rescue");
            else Require(world.CompleteRoute("bell_gate", "boss", false).Ok, "clock completion");
        }
    }
}
