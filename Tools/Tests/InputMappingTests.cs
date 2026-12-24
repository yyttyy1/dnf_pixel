using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Input;

public static class InputMappingTests
{
    private static void Check(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    private static void CheckDefaults()
    {
        var profile = InputProfile.CreateDefault();
        profile.Validate();
        Check(profile.GetKey(InputActionId.MoveUp) == InputKey.UpArrow, "DNF move up default");
        Check(profile.GetKey(InputActionId.MoveDown) == InputKey.DownArrow, "DNF move down default");
        Check(profile.GetKey(InputActionId.MoveLeft) == InputKey.LeftArrow, "DNF move left default");
        Check(profile.GetKey(InputActionId.MoveRight) == InputKey.RightArrow, "DNF move right default");
        Check(profile.GetKey(InputActionId.BasicAttack) == InputKey.X, "DNF basic attack default");
        Check(profile.GetKey(InputActionId.Jump) == InputKey.C, "DNF jump default");
        Check(profile.GetKey(InputActionId.Chase) == InputKey.A, "DNF chase default");
        Check(profile.GetKey(InputActionId.Break) == InputKey.S, "DNF break default");
        Check(profile.GetKey(InputActionId.Guard) == InputKey.D, "DNF guard default");
        Check(profile.GetKey(InputActionId.Interact) == InputKey.Z, "DNF interact default");
        Check(profile.GetKey(InputActionId.Pause) == InputKey.Escape, "DNF pause default");
        foreach (var definition in InputActionCatalog.All)
        {
            if (!definition.Listed) continue;
            Check(profile.GetKey(definition.Id) != InputKey.None,
                "Default does not cover active action " + definition.StringId);
        }
        foreach (var key in new[] {
            InputKey.F, InputKey.G, InputKey.H, InputKey.Digit1, InputKey.Digit2,
            InputKey.Digit3, InputKey.Digit4, InputKey.Digit5, InputKey.Digit6 })
        {
            Check(InputKeyCatalog.IsReserved(key), "Reserved key missing: " + key);
            Check(profile.Resolve(key) == InputActionId.None, "Reserved key triggered current action: " + key);
        }
    }

    private static void CheckRebindAndConflicts()
    {
        foreach (var definition in InputActionCatalog.All)
        {
            if (!definition.Listed) continue;
            var profile = InputProfile.CreateDefault();
            var result = profile.Assign(definition.Id, InputKey.L);
            Check(result.Changed && profile.GetKey(definition.Id) == InputKey.L &&
                  profile.Resolve(InputKey.L) == definition.Id,
                "Action could not be rebound: " + definition.StringId);
            profile.Validate();
        }

        var conflict = InputProfile.CreateDefault();
        var attempt = conflict.Assign(InputActionId.MoveLeft, InputKey.RightArrow);
        Check(attempt.Status == BindingAttemptStatus.Conflict &&
              attempt.ConflictingAction == InputActionId.MoveRight,
            "Occupied key was not reported as a conflict");
        Check(conflict.GetKey(InputActionId.MoveLeft) == InputKey.LeftArrow &&
              conflict.GetKey(InputActionId.MoveRight) == InputKey.RightArrow,
            "Conflict silently changed a binding");

        var cancelled = conflict.Assign(InputActionId.MoveLeft, InputKey.RightArrow,
            BindingConflictResolution.Cancel);
        Check(cancelled.Status == BindingAttemptStatus.Cancelled &&
              conflict.GetKey(InputActionId.MoveLeft) == InputKey.LeftArrow &&
              conflict.GetKey(InputActionId.MoveRight) == InputKey.RightArrow,
            "Cancel conflict changed a binding");

        var swap = InputProfile.CreateDefault();
        Check(swap.Assign(InputActionId.MoveLeft, InputKey.RightArrow,
                  BindingConflictResolution.Swap).Changed,
            "Swap did not apply");
        Check(swap.GetKey(InputActionId.MoveLeft) == InputKey.RightArrow &&
              swap.GetKey(InputActionId.MoveRight) == InputKey.LeftArrow,
            "Swap did not exchange both bindings");
        swap.Validate();

        var overwrite = InputProfile.CreateDefault();
        Check(overwrite.Assign(InputActionId.MoveLeft, InputKey.RightArrow,
                  BindingConflictResolution.Overwrite).Changed,
            "Overwrite did not apply");
        Check(overwrite.GetKey(InputActionId.MoveLeft) == InputKey.RightArrow &&
              overwrite.GetKey(InputActionId.MoveRight) == InputKey.None &&
              overwrite.Resolve(InputKey.RightArrow) == InputActionId.MoveLeft,
            "Overwrite did not clear the old owner");
        overwrite.Validate();

        var reserved = InputProfile.CreateDefault();
        Check(reserved.Assign(InputActionId.BasicAttack, InputKey.F).Status ==
              BindingAttemptStatus.ReservedKey &&
              reserved.GetKey(InputActionId.BasicAttack) == InputKey.X,
            "Active action consumed a future skill slot");
        Check(reserved.Assign(InputActionId.BasicAttack, InputKey.Digit1).Status ==
              BindingAttemptStatus.ReservedKey,
            "Active action consumed a future item slot");

        var capture = InputProfile.CreateDefault();
        Check(KeyBindingCapturePolicy.Decide(InputKey.Escape) == KeyCaptureDecision.Cancel,
            "Esc did not cancel binding capture");
        Check(capture.GetKey(InputActionId.BasicAttack) == InputKey.X,
            "Cancelled capture changed the saved binding");

        reserved.RestoreDefaults();
        reserved.Validate();
        Check(reserved.GetKey(InputActionId.MoveLeft) == InputKey.LeftArrow &&
              reserved.GetKey(InputActionId.BasicAttack) == InputKey.X &&
              reserved.GetKey(InputActionId.Pause) == InputKey.Escape,
            "Restore DNF defaults did not restore the expected layout");
    }

    private static void CheckPersistenceAndCorruption()
    {
        string root = Path.Combine(Path.GetTempPath(), "dnf-pixel-input-" + Guid.NewGuid().ToString("N"));
        string path = Path.Combine(root, "DnfPixel", "settings", "input.json");
        try
        {
            var first = new InputSettingsStore(path);
            var missing = first.Load();
            Check(missing.Status == InputSettingsLoadStatus.MissingDefaultsCreated &&
                  File.Exists(path) && missing.Profile.GetKey(InputActionId.BasicAttack) == InputKey.X,
                "Missing input file did not safely create DNF defaults");

            var custom = InputProfile.CreateDefault();
            Check(custom.Assign(InputActionId.BasicAttack, InputKey.U).Changed &&
                  custom.Assign(InputActionId.Jump, InputKey.V).Changed,
                "Could not prepare custom profile");
            Check(first.Save(custom), "Could not persist custom profile");
            var reopened = new InputSettingsStore(path).Load();
            Check(reopened.Status == InputSettingsLoadStatus.Loaded &&
                  reopened.Profile.GetKey(InputActionId.BasicAttack) == InputKey.U &&
                  reopened.Profile.GetKey(InputActionId.Jump) == InputKey.V,
                "Custom bindings did not survive reopening");

            const string sentinel = "SENSITIVE_SAMPLE_8f13";
            File.WriteAllText(path, "{ broken " + sentinel, Encoding.UTF8);
            var corruptStore = new InputSettingsStore(path);
            var recovered = corruptStore.Load();
            Check(recovered.Status == InputSettingsLoadStatus.RecoveredFromInvalid &&
                  recovered.UsedDefaults &&
                  recovered.Profile.GetKey(InputActionId.BasicAttack) == InputKey.X,
                "Corrupt input file did not fall back to DNF defaults");
            Check(recovered.Message.Contains("损坏") && recovered.Message.Contains("日志"),
                "Corrupt recovery did not expose a safe warning");
            Check(File.Exists(path + ".invalid") && File.Exists(corruptStore.LogPath),
                "Corrupt input diagnostics were not preserved");
            Check(!File.ReadAllText(corruptStore.LogPath).Contains(sentinel),
                "Safe input log leaked the corrupt file content");

            string defaultPath = InputSettingsStore.DefaultFilePath();
            string normalized = defaultPath.Replace('\\', '/');
            Check(normalized.EndsWith("DnfPixel/settings/input.json", StringComparison.Ordinal),
                "Input settings are not stored in the independent LocalAppData path");
            Check(normalized.IndexOf("profiles/save.json", StringComparison.OrdinalIgnoreCase) < 0,
                "Input settings are coupled to save.json");
        }
        finally
        {
            if (Directory.Exists(root)) Directory.Delete(root, true);
        }
    }

    private static CombatCommand CommandFrom(InputProfile profile,
        bool rightHeld, bool actionDown, InputKey actionKey)
    {
        int x = rightHeld && profile.Resolve(InputKey.RightArrow) == InputActionId.MoveRight ? 1 : 0;
        InputActionId action = actionDown ? profile.Resolve(actionKey) : InputActionId.None;
        return new CombatCommand(x, 0,
            basicAttack: action == InputActionId.BasicAttack,
            chase: action == InputActionId.Chase,
            @break: action == InputActionId.Break,
            guard: action == InputActionId.Guard,
            jump: action == InputActionId.Jump);
    }

    private static string ReplayTrace(CombatConfig config, InputProfile profile, InputKey actionKey)
    {
        var battle = new BattleSimulation(config, false);
        var trace = new StringBuilder();
        for (int tick = 0; tick < 280; tick++)
        {
            bool right = tick < 178;
            CombatCommand command = CommandFrom(profile, right, tick == 170, actionKey);
            battle.Tick(command);
            trace.Append(battle.X.ToString("R")).Append('|')
                .Append(battle.Y.ToString("R")).Append('|')
                .Append(battle.Facing).Append('|')
                .Append(battle.Action).Append('|')
                .Append(battle.SegmentId).Append('|')
                .Append(battle.Mp.ToString("R")).Append('|')
                .Append(battle.Enemies[0].Health.ToString("R")).Append(';');
        }
        Check(battle.Enemies[0].Health == battle.Enemies[0].MaxHealth - 12,
            "Replay fixture did not land exactly one basic hit");
        return trace.ToString();
    }

    private static void CheckMappingDoesNotChangeReplay(CombatConfig config)
    {
        var standard = InputProfile.CreateDefault();
        var custom = InputProfile.CreateDefault();
        Check(custom.Assign(InputActionId.BasicAttack, InputKey.U).Changed,
            "Could not remap basic attack");
        Check(standard.Resolve(InputKey.X) == InputActionId.BasicAttack &&
              custom.Resolve(InputKey.X) == InputActionId.None &&
              custom.Resolve(InputKey.U) == InputActionId.BasicAttack,
            "Default and custom key did not resolve to the same action intent");
        Check(ReplayTrace(config, standard, InputKey.X) == ReplayTrace(config, custom, InputKey.U),
            "Bindings changed the fixed combat replay");

        var leftFacing = new BattleSimulation(config, false);
        leftFacing.Tick(new CombatCommand(-1, 0, true));
        for (int i = 0; i < 80; i++) leftFacing.Tick(default);
        Check(leftFacing.Facing == -1 &&
              leftFacing.Enemies[0].Health == leftFacing.Enemies[0].MaxHealth,
            "Attack did not follow the character's facing direction");

        var rightFacing = new BattleSimulation(config, false);
        for (int i = 0; i < 170; i++) rightFacing.Tick(new CombatCommand(1, 0, i == 169));
        for (int i = 0; i < 120; i++) rightFacing.Tick(default);
        Check(rightFacing.Facing == 1 &&
              rightFacing.Enemies[0].Health == rightFacing.Enemies[0].MaxHealth - 12,
            "Direction key facing did not control a right-facing attack");
    }

    private static void Tick(BattleSimulation battle, int count, CombatCommand command = default)
    {
        for (int i = 0; i < count; i++) battle.Tick(command);
    }

    private static void CheckJumpAndReset(CombatConfig config)
    {
        var jump = new BattleSimulation(config, false);
        jump.Tick(new CombatCommand(jump: true));
        Check(jump.IsJumping && jump.JumpHeight >= 0, "Jump command did not enter airborne state");
        Tick(jump, 30);
        jump.Tick(new CombatCommand(jump: true));
        Tick(jump, 35);
        Check(jump.IsJumping, "Jump fixture landed before the original single-jump duration");
        jump.Tick(default);
        Check(!jump.IsJumping, "Second press mid-air reset the jump into a double jump");
        jump.Tick(new CombatCommand(basicAttack: true));
        Check(jump.Action == CombatAction.BasicAttack,
            "Basic attack did not become available after landing");
        jump.RetryRoom();
        Check(!jump.IsJumping && jump.Action == CombatAction.None,
            "Retry did not clear jump state and attack action");

        var air = new BattleSimulation(config, false);
        air.Tick(new CombatCommand(jump: true));
        air.Tick(new CombatCommand(basicAttack: true));
        Check(air.Action == CombatAction.None && air.IsJumping,
            "Air attack was allowed in the minimal jump implementation");
        Tick(air, 70);
        Check(!air.IsJumping && air.Action == CombatAction.None,
            "An attack pressed during jump remained buffered into an air combo");

        var cleared = new BattleSimulation(config, false);
        cleared.Tick(new CombatCommand(jump: true));
        Tick(cleared, 59);
        cleared.Tick(new CombatCommand(basicAttack: true));
        Check(cleared.IsJumping, "Jump ended too early in clear fixture");
        cleared.ClearPendingInput();
        Check(!cleared.IsJumping, "Pause/settings clear did not clear jump state");
        Tick(cleared, 20);
        Check(cleared.Action == CombatAction.None,
            "Pause/settings clear did not discard buffered attack input");

        var first = new ActionInputBuffer();
        first.Press(InputActionId.BasicAttack);
        var reenteredScene = new ActionInputBuffer();
        Check(first.IsPressed(InputActionId.BasicAttack) &&
              !reenteredScene.IsPressed(InputActionId.BasicAttack),
            "Short press or scene-local input leaked across scene instances");
        first.Clear();
        Check(first.Count == 0, "Explicit scene transition did not clear cached presses");
    }

    public static void Run(CombatConfig config)
    {
        CheckDefaults();
        CheckRebindAndConflicts();
        CheckPersistenceAndCorruption();
        CheckMappingDoesNotChangeReplay(config);
        CheckJumpAndReset(config);
    }
}
