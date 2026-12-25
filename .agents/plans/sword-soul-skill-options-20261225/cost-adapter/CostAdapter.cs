using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace CandidateReplay
{
    // One isolated actor. Catalog entries and source configs are read-only inputs.
    public sealed class CostAdapter
    {
        public sealed class Entry
        {
            public string id { get; set; }
            public string sourceId { get; set; }
            public string batch { get; set; }
            public string type { get; set; }
            public CombatConfig config { get; set; }
        }

        public enum Intent { Cast, EnterStance, AttackChain, PlaceField, Support }
        public enum Result { STARTED, UNKNOWN_ID, SUPPORT_ONLY, WRONG_INTENT, DISABLED,
                             UNBOUND, COOLDOWN, INSUFFICIENT_MP, BUSY }

        public readonly struct Binding
        {
            public readonly decimal? MpCost;
            public readonly float? CooldownSeconds;
            public Binding(decimal? mpCost, float? cooldownSeconds)
            {
                if (mpCost < 0) throw new ArgumentOutOfRangeException(nameof(mpCost));
                if (cooldownSeconds is float seconds && (!(seconds >= 0) || float.IsInfinity(seconds * 1000f)))
                    throw new ArgumentOutOfRangeException(nameof(cooldownSeconds));
                MpCost = mpCost;
                CooldownSeconds = cooldownSeconds;
            }
        }

        private sealed class Slot
        {
            public Intent Mode;
            public EventBridge Bridge;
            public decimal Cost;
            public bool Enabled = true;
        }

        private readonly Dictionary<string, Slot> slots = new Dictionary<string, Slot>(StringComparer.Ordinal);
        private readonly decimal initialMp;
        private Slot current;
        private bool advancing;
        public decimal Mp { get; private set; }
        public string ActiveId { get; private set; }
        public float? CooldownMs(string id) => slots[id].Bridge?.CooldownMs;
        public long Starts(string id) => slots[id].Bridge?.Cast ?? 0;

        private static Intent ModeOf(Entry row)
        {
            if (row.batch == "D") return Intent.Support;
            switch (row.type)
            {
                case "action": return Intent.Cast;
                case "stance": return Intent.EnterStance;
                case "chain": return Intent.AttackChain;
                case "state": return Intent.PlaceField;
                default: throw new ArgumentException(row.id + ": unknown cast type");
            }
        }

        // Bind once per room. An incomplete pair never creates a zero-cost timeline.
        public CostAdapter(IEnumerable<Entry> catalog, decimal mp,
                           IReadOnlyDictionary<string, Binding> bindings = null)
        {
            if (mp < 0) throw new ArgumentOutOfRangeException(nameof(mp));
            Mp = initialMp = mp;
            foreach (var row in catalog)
            {
                if (!row.id.StartsWith("ss_", StringComparison.Ordinal) ||
                    row.sourceId != "swordsman_" + row.id.Substring(3) ||
                    (row.batch != "A" && row.batch != "B" && row.batch != "C" && row.batch != "D"))
                    throw new ArgumentException("Invalid catalog row: " + row.id);
                var slot = new Slot { Mode = ModeOf(row) };
                slots.Add(row.id, slot);
                if (slot.Mode == Intent.Support || bindings == null ||
                    !bindings.TryGetValue(row.id, out var pair) ||
                    !pair.MpCost.HasValue || !pair.CooldownSeconds.HasValue) continue;

                var source = row.config.Skill(row.sourceId);
                var view = new SkillDefinition { id = source.id, moveAllowed = source.moveAllowed,
                    segments = source.segments, cooldown = pair.CooldownSeconds.Value };
                slot.Bridge = new EventBridge(new CombatConfig { animations = row.config.animations,
                    skills = new[] { view } }, row.sourceId);
                slot.Cost = pair.MpCost.Value;
            }
            if (bindings != null)
                foreach (string id in bindings.Keys)
                    if (!slots.TryGetValue(id, out var slot) || slot.Mode == Intent.Support)
                        throw new ArgumentException("Not a castable candidate: " + id);
        }

        private void Guard()
        {
            if (advancing) throw new InvalidOperationException("Read-only callbacks");
        }

        public Result TryStart(string id, Intent intent)
        {
            Guard();
            if (id == null || !slots.TryGetValue(id, out var slot)) return Result.UNKNOWN_ID;
            if (slot.Mode == Intent.Support) return Result.SUPPORT_ONLY;
            if (slot.Mode != intent) return Result.WRONG_INTENT;
            if (!slot.Enabled) return Result.DISABLED;
            if (slot.Bridge == null) return Result.UNBOUND;
            if (slot.Bridge.CooldownMs > 0) return Result.COOLDOWN;
            if (Mp < slot.Cost) return Result.INSUFFICIENT_MP;
            if (current != null && current != slot) return Result.BUSY;
            if (!slot.Bridge.TryStart()) return Result.BUSY;
            Mp -= slot.Cost;
            current = slot;
            ActiveId = id;
            return Result.STARTED;
        }

        public void CancelCurrent()
        {
            Guard();
            current?.Bridge.CancelCurrent();
            current = null;
            ActiveId = null;
        }

        public void SetEnabled(string id, bool enabled)
        {
            Guard();
            var slot = slots[id];
            if (slot.Mode == Intent.Support) throw new ArgumentException("Support only: " + id);
            if (!enabled && current == slot) CancelCurrent();
            slot.Enabled = enabled;
        }

        public void Retry()
        {
            Guard();
            foreach (var slot in slots.Values) slot.Bridge?.Reset();
            current = null;
            ActiveId = null;
            Mp = initialMp;
        }

        // Same ordering as BattleSimulation.AdvancePlayer: idle timelines receive the full
        // input delta, the current one handles its own hitstop. No second cooldown clock.
        public float Advance(float deltaMs, Func<EventBridge.Delivery, bool> hit,
                             Action<EventBridge.Delivery> dispatch)
        {
            Guard();
            if (!(deltaMs >= 0) || float.IsInfinity(deltaMs)) throw new ArgumentOutOfRangeException(nameof(deltaMs));
            if (dispatch == null) throw new ArgumentNullException(nameof(dispatch));
            advancing = true;
            try
            {
                foreach (var slot in slots.Values)
                    if (slot != current) slot.Bridge?.Advance(deltaMs, null, dispatch);
                if (current == null) return deltaMs;
                float elapsed = current.Bridge.Advance(deltaMs, hit, dispatch);
                if (!current.Bridge.IsCasting) { current = null; ActiveId = null; }
                return elapsed;
            }
            finally { advancing = false; }
        }
    }
}
