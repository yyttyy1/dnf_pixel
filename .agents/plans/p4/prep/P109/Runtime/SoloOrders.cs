#if P109_SOLO_ORDERS
using System;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using M4.SoloTrial;

namespace M4.SoloTrial
{
    public sealed partial class TrialGate
    {
        // Only a campaign visit has this hook. A bare raid (even with a single
        // remaining seat) never acquires the local player's extra actions.
        void OpenSoloOrders()
        {
            if (Caster == null || room.State != TrialState.Fighting || room.Phase != Mechanic.Core ||
                room.LocalTick != room.Sample.OpenTick) return;
            // Attach after resolving the opening tick. A stale press cannot cross
            // the boundary. Retry constructs a new caster; skills is the entry copy.
            Caster.BindSoloOrders(skills);
        }

        string SoloOrderSlot(int i) => State == TrialState.Fighting && room.Phase == Mechanic.Core &&
            room.OpensIn == 0 && i >= 0 && i < skills.Length && Caster.SummonSlot(i) == skills[i]
                ? skills[i] : null;
    }
}

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void BindSoloOrders(string[] slots)
        {
            if (Summon == null || !RoomActive || slots?.Length != summonSlots.Length)
                throw new InvalidOperationException("无效的单人试炼契约");
            for (int i = 0; i < slots.Length; ++i)
            {
                string id = slots[i];
                if (summonSlots[i] != null || id != null && (SummonPact.ChoiceSlot(id) < 0 ||
                    Array.IndexOf(slots, id) != i || GetSkillAvailability(id) != SkillAvailability.NotEquipped))
                    throw new InvalidOperationException("单人手令与入场构筑不符");
            }
            slots.CopyTo(summonSlots, 0);
        }
    }
}

namespace DnfPixel.Adventure
{
    internal static class SoloOrderHint
    {
        internal static string Preview(int choice) => $"仅留痕开核 · {SummonPact.ChoiceCost(choice)} 蓝";

        internal static string Live(TrialGate gate, int slot, string id)
        {
            if (gate.State != TrialState.Fighting) return "试炼结束";
            if (gate.FormSlot(slot) != id) return gate.Step switch {
                0 or 1 => "未开核 · 请手击", 2 => "未开核 · 请截令",
                3 or 4 => "未开核 · 本人换位", _ => "等待开核"
            };
            var caster = gate.Caster;
            var pact = caster.Summon;
            int k = SummonPact.ChoiceSlot(id);
            var state = caster.GetSkillAvailability(id);
            string Seconds(int ticks) => $"{Math.Ceiling(ticks / 12d) / 10:0.0}秒";
            if (id == OrderState.Arc && pact.Orders.ReturnTicks > 0 && state == SkillAvailability.Busy)
                return "稍候 · 待收回";
            if (id == OrderState.Wall && pact.Orders.WallTicks > 0)
                return "垒不挡机关 " + Seconds(pact.Orders.WallTicks);
            string prompt = SkillBook.Prompt(id, pact.Orders);
            if (prompt != null) return prompt;
            if (k == 1 && pact.Recall > 0) return (ManaRules.RecallBoostCost > 0 ?
                $"增伤需{ManaRules.RecallBoostCost}蓝 " : "追截撞增伤 ") + Seconds(pact.Recall);
            if (k == 2 && pact.Feather > 0) return "落羽倒计时 " + Seconds(pact.Feather);
            if (k == 3 && pact.Shelter > 0) return "减伤 " + Seconds(pact.Shelter);
            return state switch {
                SkillAvailability.NeedsPartner => SummonPact.ChoicePet(k) switch {
                    0 => "需火狐", 1 => "需铃鸮", 2 => "需矿甲犰", _ => "需伙伴"
                },
                SkillAvailability.NeedsTarget => "对线并面向目标",
                SkillAvailability.LowMp => "蓝量不足",
                SkillAvailability.Cooldown => "冷却 " + Seconds(pact.ChoiceTimers[k]),
                SkillAvailability.Busy => "稍候",
                SkillAvailability.Ready => $"可用 · {SummonPact.ChoiceCost(k)} 蓝",
                _ => "本场禁用"
            };
        }
    }
}
#endif
