using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // Original item IDs double as pattern IDs. The reverse never replaces the instance or base stats.
    internal sealed class EchoPattern
    {
        internal readonly string Item, Slot, Name, Trade;
        readonly ModifierDefinition[] modifiers;

        EchoPattern(string item, string slot, string name, string trade, params ModifierDefinition[] effects)
        {
            Item = item; Slot = slot; Name = name; Trade = trade; modifiers = effects;
            for (int i = 0; i < effects.Length; i++) effects[i].id = "reverse_" + item + "_" + i;
        }

        static ModifierDefinition Effect(string trigger, string operation, int value, int cap, string condition = "") =>
            new ModifierDefinition { trigger = trigger, operation = operation, condition = condition, value = value, cap = cap };
        static ModifierDefinition Exposure() => Effect("Build", "DamageTakenPercent", 5, 35);
        internal static readonly EchoPattern[] All = {
            new EchoPattern("rail_trousers", "bottom", "导轨护腿", "追斩命中返 200 毫秒，承伤 +5%",
                Effect("ChaseHit", "RefundCooldownMs", 200, 1200), Exposure()),
            new EchoPattern("signal_belt", "belt", "调车腰带", "普攻回蓝 +2，承伤 +5%",
                Effect("BasicHit", "RestoreMp", 2, 8), Exposure()),
            new EchoPattern("pulley_bracelet", "bracelet", "滑轮腕机", "追斩返 200 毫秒 → 精挡后破势 +15%",
                Effect("PerfectBlock", "EmpowerNextBreakPercent", 15, 100)),
            new EchoPattern("tide_ring", "ring", "潮痕指环", "普攻回蓝 +2 → 生命 ≥70% 时回蓝 +4",
                Effect("BasicHit", "RestoreMp", 4, 12, "HpAbove:70")),
            new EchoPattern("dial_compass", "sub_equipment", "影长罗盘", "冷却减 5% → 追斩命中返 400 毫秒",
                Effect("ChaseHit", "RefundCooldownMs", 400, 1200)),
            new EchoPattern("reflection_stone", "magic_stone", "回流镜石", "高血回蓝 +2 → 普攻常驻回蓝 +1",
                Effect("BasicHit", "RestoreMp", 1, 8)),
            new EchoPattern("moon_earring", "earring", "守晷耳坠", "精挡后破势 +10% → 冷却减 3%",
                Effect("Build", "CooldownReductionPercent", 3, 40))
        };

        internal static EchoPattern Find(string id) => Array.Find(All, e => e.Item == id);
        internal bool Equipped(GameProfile p) => CombatBuildFactory.Find(p,
            CombatBuildFactory.ActivePreset(p).Get(Slot))?.itemId == Item;
        internal void AddTo(List<ModifierDefinition> output) => output.AddRange(modifiers);
    }

    public sealed partial class CombatBuildFactory
    {
        // G03 calls this before adding the original modifiers, then applies the shared caps once.
        static partial void ReverseItem(GameProfile p, string presetId, string itemId,
            List<ModifierDefinition> effects, ref bool replaced)
        {
            if (!p.echo.Reversed(presetId, itemId)) return;
            EchoPattern.Find(itemId).AddTo(effects);
            replaced = true;
        }
    }
}
