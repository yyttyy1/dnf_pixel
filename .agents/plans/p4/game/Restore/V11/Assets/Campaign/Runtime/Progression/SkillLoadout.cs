using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Progression
{
    // Immutable: a profile clone may share this object, but a battle receives a fresh array.
    public sealed class SkillLoadout
    {
        private static readonly InputActionId[] Slots = {
            InputActionId.SkillSlotF, InputActionId.SkillSlotG, InputActionId.SkillSlotH
        };
        // SkillPlan.csv: first three prefer the matching slot; the fourth never displaces one.
        private static readonly string[] SwordChoices = {
            "swordsman_whirlwind", "swordsman_parry", "swordsman_skyfall", "swordsman_edge_storm",
            SwordForms.Lift, SwordForms.Arc
        };
        static int ChoiceIndex(string id) => Math.Max(Array.IndexOf(SwordChoices, id), SummonPact.ChoiceSlot(id));
        internal static bool IsChoice(string id) => ChoiceIndex(id) >= 0;
        internal static readonly SkillLoadout Empty = new SkillLoadout(new string[Slots.Length]);
        private readonly string[] ids;
        private SkillLoadout(string[] ids) { this.ids = ids; }

        public string Resolve(InputActionId action, CombatBuild build)
        {
            int index = Array.IndexOf(Slots, action);
            string id = index < 0 ? null : ids[index];
            return id != null && build != null && build.HasUnlockedSkill(id) ? id : null;
        }

        public string[] Snapshot(CombatBuild build) => Array.ConvertAll(Slots, slot => Resolve(slot, build));

        public InputActionId PreferredEmptySlot(string id, CombatBuild build)
        {
            int index = ChoiceIndex(id);
            return index >= 0 && index < Slots.Length && ids[index] == null &&
                Array.IndexOf(ids, id) < 0 && build != null && build.HasUnlockedSkill(id)
                ? Slots[index] : InputActionId.None;
        }

        // Explicit expected ID protects against stale replacement dialogs. Null means an empty slot.
        internal string Change(InputActionId action, string expected, string next, CombatBuild build,
            out SkillLoadout changed)
        {
            changed = this;
            int index = Array.IndexOf(Slots, action);
            if (index < 0) return "请选择三个预留技能槽之一";
            if (ids[index] != expected) return "槽位已变化，请重新确认";
            if (expected == next) return "装配未变化";
            if (next != null)
            {
                if (!IsChoice(next)) return "该技能不能装配";
                if (!build.HasUnlockedSkill(next)) return "尚未学会该技能";
                if (Array.IndexOf(ids, next) >= 0) return "该技能已装在其他槽位";
            }
            var copy = (string[])ids.Clone();
            copy[index] = next;
            changed = new SkillLoadout(copy);
            return null;
        }

        internal void Validate(Predicate<string> learned)
        {
            foreach (string id in ids)
                if (id != null && !learned(id)) throw new ArgumentException("Unlearned equipped skill: " + id);
        }

        // Optional profile field. Empty slots are omitted; physical key names are never persisted here.
        internal string EncodeField()
        {
            var fields = new List<string>();
            for (int i = 0; i < Slots.Length; i++)
                if (ids[i] != null)
                    fields.Add(SaveJson.Quote(InputActionCatalog.Get(Slots[i]).StringId) + ":" + SaveJson.Quote(ids[i]));
            return fields.Count == 0 ? "" : ",\"skillLoadout\":{" + string.Join(",", fields) + "}";
        }

        internal static SkillLoadout Decode(Dictionary<string, object> root)
        {
            if (!root.TryGetValue("skillLoadout", out object field)) return Empty;
            if (!(field is Dictionary<string, object> rows)) throw new ArgumentException("Invalid skillLoadout");
            var ids = new string[Slots.Length];
            foreach (var row in rows)
            {
                if (!InputActionCatalog.TryGet(row.Key, out var action)) throw new ArgumentException("Unknown action");
                int index = Array.IndexOf(Slots, action.Id);
                if (index < 0 || !(row.Value is string id) || !IsChoice(id) ||
                    Array.IndexOf(ids, id) >= 0) throw new ArgumentException("Invalid skill binding: " + row.Key);
                ids[index] = id;
            }
            return rows.Count == 0 ? Empty : new SkillLoadout(ids);
        }
    }
}
