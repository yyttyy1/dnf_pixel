using System;
using System.Collections.Generic;

namespace DnfPixel.Input
{
    // 数值显式固定；存档使用 stringId，战斗与 HUD 只传这个动作意图。
    public enum InputActionId
    {
        None = 0,
        MoveUp = 1, MoveDown = 2, MoveLeft = 3, MoveRight = 4,
        BasicAttack = 10, Jump = 11, Chase = 12, Break = 13, Guard = 14,
        Updraft = 15, Traverse = 16,
        SkillSlotF = 20, SkillSlotG = 21, SkillSlotH = 22,
        QuickSlot1 = 30, QuickSlot2 = 31, QuickSlot3 = 32,
        QuickSlot4 = 33, QuickSlot5 = 34, QuickSlot6 = 35,
        Interact = 40, Pause = 50, Retry = 60, Mute = 61, QuickSave = 62
    }

    public sealed class InputActionDefinition
    {
        public readonly InputActionId Id;
        public readonly string StringId;
        public readonly string DisplayName;
        public readonly InputKey DefaultKey;
        public readonly bool Listed;
        public readonly string Group;

        public InputActionDefinition(InputActionId id, string stringId, string displayName,
            InputKey defaultKey, bool listed, string group)
        {
            Id = id;
            StringId = stringId;
            DisplayName = displayName;
            DefaultKey = defaultKey;
            Listed = listed;
            Group = group;
        }
    }

    public static class InputActionCatalog
    {
        private static readonly InputActionDefinition[] definitions = {
            new InputActionDefinition(InputActionId.MoveUp, "move.up", "向上移动", InputKey.UpArrow, true, "移动"),
            new InputActionDefinition(InputActionId.MoveDown, "move.down", "向下移动", InputKey.DownArrow, true, "移动"),
            new InputActionDefinition(InputActionId.MoveLeft, "move.left", "向左移动", InputKey.LeftArrow, true, "移动"),
            new InputActionDefinition(InputActionId.MoveRight, "move.right", "向右移动", InputKey.RightArrow, true, "移动"),
            new InputActionDefinition(InputActionId.BasicAttack, "combat.basic", "普通攻击", InputKey.X, true, "战斗"),
            new InputActionDefinition(InputActionId.Jump, "combat.jump", "跳跃", InputKey.C, true, "战斗"),
            new InputActionDefinition(InputActionId.Chase, "combat.chase", "追斩", InputKey.A, true, "战斗"),
            new InputActionDefinition(InputActionId.Break, "combat.break", "破势", InputKey.S, true, "战斗"),
            new InputActionDefinition(InputActionId.Guard, "combat.guard", "回风守", InputKey.D, true, "战斗"),
            new InputActionDefinition(InputActionId.Interact, "world.interact", "交互 / 确认 / 拾取", InputKey.Z, true, "通用"),
            new InputActionDefinition(InputActionId.Pause, "system.pause", "暂停", InputKey.Escape, true, "系统"),
            new InputActionDefinition(InputActionId.Retry, "system.retry", "重练当前房", InputKey.R, true, "系统"),
            new InputActionDefinition(InputActionId.Mute, "system.mute", "音效开关", InputKey.M, true, "系统"),
            new InputActionDefinition(InputActionId.QuickSave, "system.save", "快速保存", InputKey.F5, true, "系统"),

            new InputActionDefinition(InputActionId.SkillSlotF, "reserved.skill.f", "章节技能槽 F", InputKey.F, true, "战斗"),
            new InputActionDefinition(InputActionId.SkillSlotG, "reserved.skill.g", "章节技能槽 G", InputKey.G, true, "战斗"),
            new InputActionDefinition(InputActionId.SkillSlotH, "reserved.skill.h", "章节技能槽 H", InputKey.H, true, "战斗"),
            new InputActionDefinition(InputActionId.Updraft, "combat.updraft", "借风印 · 高跳增益", InputKey.Q, true, "战斗"),
            new InputActionDefinition(InputActionId.Traverse, "combat.traverse", "折霞三渡 / 星隙移", InputKey.E, true, "战斗"),
            new InputActionDefinition(InputActionId.QuickSlot1, "reserved.item.1", "道具槽 1（预留）", InputKey.Digit1, false, "预留"),
            new InputActionDefinition(InputActionId.QuickSlot2, "reserved.item.2", "道具槽 2（预留）", InputKey.Digit2, false, "预留"),
            new InputActionDefinition(InputActionId.QuickSlot3, "reserved.item.3", "道具槽 3（预留）", InputKey.Digit3, false, "预留"),
            new InputActionDefinition(InputActionId.QuickSlot4, "reserved.item.4", "道具槽 4（预留）", InputKey.Digit4, false, "预留"),
            new InputActionDefinition(InputActionId.QuickSlot5, "reserved.item.5", "道具槽 5（预留）", InputKey.Digit5, false, "预留"),
            new InputActionDefinition(InputActionId.QuickSlot6, "reserved.item.6", "道具槽 6（预留）", InputKey.Digit6, false, "预留"),
        };

        private static readonly Dictionary<InputActionId, InputActionDefinition> byId = IndexById();
        private static readonly Dictionary<string, InputActionDefinition> byString = IndexByString();

        public static IEnumerable<InputActionDefinition> All => definitions;

        public static InputActionDefinition Get(InputActionId id)
        {
            InputActionDefinition item;
            if (!byId.TryGetValue(id, out item)) throw new ArgumentOutOfRangeException(nameof(id));
            return item;
        }

        public static bool TryGet(string id, out InputActionDefinition definition) =>
            byString.TryGetValue(id ?? "", out definition);

        private static Dictionary<InputActionId, InputActionDefinition> IndexById()
        {
            var result = new Dictionary<InputActionId, InputActionDefinition>();
            foreach (var item in definitions) result.Add(item.Id, item);
            return result;
        }

        private static Dictionary<string, InputActionDefinition> IndexByString()
        {
            var result = new Dictionary<string, InputActionDefinition>(StringComparer.Ordinal);
            foreach (var item in definitions) result.Add(item.StringId, item);
            return result;
        }
    }
}
