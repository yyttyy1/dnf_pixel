using System;
using System.Collections.Generic;

namespace DnfPixel.Input
{
    public enum BindingConflictResolution
    {
        None,
        Cancel,
        Swap,
        Overwrite
    }

    public enum BindingAttemptStatus
    {
        Assigned,
        Unchanged,
        Conflict,
        Cancelled,
        ReservedKey,
        Invalid
    }

    public readonly struct BindingAttemptResult
    {
        public readonly BindingAttemptStatus Status;
        public readonly InputActionId Action;
        public readonly InputKey Key;
        public readonly InputActionId ConflictingAction;

        public BindingAttemptResult(BindingAttemptStatus status, InputActionId action, InputKey key,
            InputActionId conflictingAction = InputActionId.None)
        {
            Status = status;
            Action = action;
            Key = key;
            ConflictingAction = conflictingAction;
        }

        public bool Changed => Status == BindingAttemptStatus.Assigned;
        public bool NeedsConflictChoice => Status == BindingAttemptStatus.Conflict;
    }

    public sealed class InputProfile
    {
        private readonly Dictionary<InputActionId, InputKey> bindings =
            new Dictionary<InputActionId, InputKey>();

        private InputProfile()
        {
            foreach (var definition in InputActionCatalog.All)
                bindings.Add(definition.Id, InputKey.None);
        }

        public static InputProfile CreateDefault()
        {
            var result = new InputProfile();
            result.RestoreDefaults();
            return result;
        }

        public InputKey GetKey(InputActionId action)
        {
            InputKey key;
            return bindings.TryGetValue(action, out key) ? key : InputKey.None;
        }

        public InputActionId Resolve(InputKey key)
        {
            if (key == InputKey.None) return InputActionId.None;
            foreach (var definition in InputActionCatalog.All)
                if (definition.Listed && bindings[definition.Id] == key) return definition.Id;
            return InputActionId.None;
        }

        public void RestoreDefaults()
        {
            foreach (var definition in InputActionCatalog.All)
                bindings[definition.Id] = definition.DefaultKey;
        }

        public BindingAttemptResult Assign(InputActionId action,
            InputKey key, BindingConflictResolution resolution = BindingConflictResolution.None)
        {
            InputActionDefinition definition;
            try { definition = InputActionCatalog.Get(action); }
            catch { return new BindingAttemptResult(BindingAttemptStatus.Invalid, action, key); }
            if (!definition.Listed || !InputKeyCatalog.IsSupported(key))
                return new BindingAttemptResult(BindingAttemptStatus.Invalid, action, key);
            if (InputKeyCatalog.IsReserved(key))
                return new BindingAttemptResult(BindingAttemptStatus.ReservedKey, action, key);

            InputKey oldKey = bindings[action];
            if (oldKey == key)
                return new BindingAttemptResult(BindingAttemptStatus.Unchanged, action, key);
            InputActionId conflict = FindOwner(key);
            if (conflict != InputActionId.None && resolution == BindingConflictResolution.None)
                return new BindingAttemptResult(BindingAttemptStatus.Conflict, action, key, conflict);
            if (conflict != InputActionId.None && resolution == BindingConflictResolution.Cancel)
                return new BindingAttemptResult(BindingAttemptStatus.Cancelled, action, key, conflict);

            bindings[action] = key;
            if (conflict != InputActionId.None)
            {
                // 交换保留双方可用性；覆盖则把被占用动作清为未绑定，绝不产生同键双绑定。
                bindings[conflict] = resolution == BindingConflictResolution.Swap ? oldKey : InputKey.None;
            }
            return new BindingAttemptResult(BindingAttemptStatus.Assigned, action, key, conflict);
        }

        public InputActionId FindOwner(InputKey key)
        {
            if (key == InputKey.None) return InputActionId.None;
            foreach (var definition in InputActionCatalog.All)
                if (bindings[definition.Id] == key) return definition.Id;
            return InputActionId.None;
        }

        public InputProfile Clone()
        {
            var result = new InputProfile();
            foreach (var pair in bindings) result.bindings[pair.Key] = pair.Value;
            return result;
        }

        public void Validate()
        {
            foreach (var definition in InputActionCatalog.All)
            {
                if (!bindings.ContainsKey(definition.Id))
                    throw new ArgumentException("Missing input action: " + definition.StringId);
                InputKey key = bindings[definition.Id];
                if (key != InputKey.None && !InputKeyCatalog.IsSupported(key))
                    throw new ArgumentException("Unsupported key for " + definition.StringId);
                if (!definition.Listed && key != definition.DefaultKey)
                    throw new ArgumentException("Reserved binding changed: " + definition.StringId);
                if (definition.Listed && InputKeyCatalog.IsReserved(key))
                    throw new ArgumentException("Active action uses a reserved key: " + definition.StringId);
            }

            var owners = new Dictionary<InputKey, InputActionId>();
            foreach (var definition in InputActionCatalog.All)
            {
                InputKey key = bindings[definition.Id];
                if (key == InputKey.None) continue;
                InputActionId owner;
                if (owners.TryGetValue(key, out owner))
                    throw new ArgumentException("Duplicate input binding: " + key);
                owners.Add(key, definition.Id);
            }
        }

        internal static InputProfile FromBindings(Dictionary<InputActionId, InputKey> source)
        {
            var result = new InputProfile();
            foreach (var pair in source) result.bindings[pair.Key] = pair.Value;
            result.Validate();
            return result;
        }
    }
}
