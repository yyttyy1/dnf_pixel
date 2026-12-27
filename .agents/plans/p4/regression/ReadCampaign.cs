using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

// Headless replacement for Unity input polling; no real keyboard state is read.
namespace DnfPixel.Input
{
    internal static class UnityKeyboardAdapter
    {
        internal static bool IsDown(InputKey key) => key == InputKey.M;
        internal static bool IsHeld(InputKey key) => false;
    }
}

public static class ReadCampaign
{
    private static void Require(bool valid, string step)
    {
        if (!valid) throw new InvalidOperationException("Campaign compatibility: " + step);
    }

    public static void Run(CombatConfig config, string dir, string maskDir)
    {
        var keys = InputSettingsCodec.Decode(File.ReadAllText(Path.Combine(dir, "input.json")));
        Require(keys.Resolve(InputKey.U) == InputActionId.BasicAttack && keys.Resolve(InputKey.X) == InputActionId.None,
            "legacy remap lost");
        Require(keys.Resolve(InputKey.F) == InputActionId.SkillSlotF && keys.Resolve(InputKey.G) == InputActionId.SkillSlotG &&
            keys.Resolve(InputKey.H) == InputActionId.SkillSlotH, "reserved skills not activated");
        Require(keys.Assign(InputActionId.BasicAttack, InputKey.F).ConflictingAction == InputActionId.SkillSlotF &&
            keys.Assign(InputActionId.BasicAttack, InputKey.Digit1).Status == BindingAttemptStatus.ReservedKey,
            "skill conflict or quick-item reservation lost");
        foreach (string path in new [] { "bridge", "clock" })
        {
            var source = Path.Combine(dir, path + ".json");
            var target = Path.Combine(dir, path + "-campaign.json");
            File.Copy(source, target);
            var old = SaveEnvelope.Decode(File.ReadAllText(source), out int version, out _);
            Require(version == 2 && old.level == 4, "invalid legacy source");
            var game = new Campaign(config, target);
            game.Signal = e => throw new InvalidOperationException("Combat during load: " + e.Type);
            game.AudioCue = (cue, ms) => throw new InvalidOperationException("Audio during load: " + cue);
            var router = new InputRouter(new InputSettingsStore(Path.Combine(dir, "input.json")));
            var controls = new CampaignControls(game, router);
            int toggles = 0;
            controls.ToggleSound = () => toggles++;
            var world = controls.OpenWorld(File.ReadAllBytes(Path.Combine(maskDir,"broken.bytes")),
                File.ReadAllBytes(Path.Combine(maskDir,"repaired.bytes")));
            world.Look = 2;
            world.Running = true;
            world.Frame(16, false);
            Require(world.Near == "gate" && world.Look == 2, "wrong spawn or lost appearance");
            Require(toggles == 1, "legacy mute action");
            var p = game.P;
            var town = game.TownVisualState;
            bool bridge = path == "bridge";
            Require(p.world.landmarkChoice == path && town.BridgeOpen == bridge && town.ClockRinging != bridge, "landmark");
            Require(town.LamplighterRescued == bridge && town.AllLit == bridge && town.GateLit, "lamplighter");
            Require(p.presets.Count == 3 && old.presets.All(a => p.presets.Any(b => a.id == b.id && a.weapon == b.weapon)), "presets");
            Require(old.inventory.All(a => p.inventory.Any(b => a.instanceId == b.instanceId && a.itemId == b.itemId &&
                a.enhancement == b.enhancement)), "inventory");
            Require(p.inventory.Any(i => i.itemId == "tempered_blade" && i.enhancement == 1), "enhanced blade");
            Require(game.Service.MaterialCount(WorldService.KeyMaterial) == 0, "repaired cord re-issued");
            Require(p.claimedRewards.Contains("c1_h01_lamplighter") == bridge &&
                p.claimedRewards.Contains("c1_c04_boss") && p.world.worldFlags.Contains("clear:C1-04"), "receipts");
            Require(game.Service.GrantRoomClear(3, 33, "replay").Code == ProgressionCode.Locked, "legacy double claim");
            Require(game.Options.Count > 0 && !game.InRoom, "no objective after migration");
            var previous = ProfileCodec.Encode(p);
            var reopen = new Campaign(config, target);
            Require(ProfileCodec.Encode(reopen.P) == previous, "migration replayed after reload");
            SaveEnvelope.Decode(File.ReadAllText(target), out int migratedVersion, out _);
            Require(migratedVersion == 3 && File.ReadAllBytes(target + ".bak").SequenceEqual(File.ReadAllBytes(source)), "v2 backup");
            reopen.P.world.worldFlags.Add("test:later");
            Require(reopen.Service.SaveNow(out _) && !game.Service.SaveNow(out _), "stale writer accepted");
            Require(new Campaign(config, target).P.world.worldFlags.Contains("test:later"), "newer state lost");
        }
    }
}
