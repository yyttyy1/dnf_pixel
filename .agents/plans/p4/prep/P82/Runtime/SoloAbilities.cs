using System;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // Keep the three slot positions, even when the encounter cannot use a skill.
    // Never project a different ID into a locked slot or write to the loadout.
    internal enum SoloUse { Empty, Echo, Core, Disabled }

    internal readonly struct SoloAbility
    {
        internal readonly string Id, Name, Hint;
        internal readonly SoloUse Use;

        SoloAbility(string id, string name, SoloUse use, string hint)
        { Id = id; Name = name; Use = use; Hint = hint; }

        internal string Caption(string key) => key + "  " + Name +
            (Id == null ? "" : "  " + (key == "未绑定" && Use != SoloUse.Disabled ? "请先改键" : Hint));

        static string DisabledReason(bool summoner) => summoner ? "试炼禁用手令" : "试炼禁用此招";

        internal static SoloAbility[] Preview(Campaign game, bool summit)
        {
            var slots = game.P.skillLoadout.Snapshot(game.Service.CreateBuild());
            return Array.ConvertAll(slots, id => Describe(game, id, summit));
        }

        static SoloAbility Describe(Campaign game, string id, bool summit)
        {
            if (id == null) return new SoloAbility(null, "空槽", SoloUse.Empty, "");
            var skill = game.Service.Catalog.Config.Skill(id);
            if (summit)
                return !game.Summoner && SwordForms.Includes(id)
                    ? new SoloAbility(id, skill.name, SoloUse.Core, "仅留痕开核")
                    : new SoloAbility(id, skill.name, SoloUse.Disabled, DisabledReason(game.Summoner));
            int choice = SummonPact.ChoiceSlot(id);
            string hint = choice >= 0 ? SummonPact.ChoicePet(choice) switch {
                0 => "需火狐", 1 => "需铃鸮", 2 => "需矿甲犰", _ => "需伙伴"
            } : id == "swordsman_parry" ? "需完美格挡" : $"可用 · {skill.mp:0} 蓝";
            return new SoloAbility(id, skill.name, SoloUse.Echo, hint);
        }

        static string Cooldown(float ms) => $"冷却 {Math.Ceiling(ms / 100d) / 10:0.0} 秒";

        internal static SoloAbility[] Trial(Campaign game)
        {
            var trial = game.Trial;
            var ids = trial.EquippedSkills;
            var result = new SoloAbility[ids.Length];
            for (int i = 0; i < ids.Length; ++i)
            {
                var id = ids[i];
                var row = Describe(game, id, true);
                result[i] = row;
                if (row.Use != SoloUse.Core || trial.FormSlot(i) != id) continue;
                float cd = trial.FormCooldown(id), mp = game.Service.Catalog.Config.Skill(id).mp;
                string status = cd > 0 ? Cooldown(cd) : trial.Mp < mp ? "蓝量不足" :
                    trial.Action != CombatAction.None || trial.VisualJump > 0 || trial.VisualHurt > 0
                    ? "稍候" : $"可用 · {mp:0} 蓝";
                result[i] = new SoloAbility(id, row.Name, SoloUse.Core, status);
            }
            return result;
        }

        internal static SoloAbility Echo(Campaign game, int slot)
        {
            var battle = game.Echo.Room;
            var id = game.Echo.Slots[slot];
            var row = Describe(game, id, false);
            if (id == null) return row;
            var state = battle.GetSkillAvailability(id);
            int k = SummonPact.ChoiceSlot(id);
            if ((game.Summoner && battle.SummonSlot(slot) != id) || state == SkillAvailability.Unknown ||
                state == SkillAvailability.Locked || state == SkillAvailability.NotEquipped || state == SkillAvailability.Inactive)
                return new SoloAbility(id, row.Name, SoloUse.Disabled, "本场禁用");
            var s = battle.Summon;
            float cd = battle.GetSkillCooldownMs(id);
            int active = s == null ? 0 : k == 1 ? s.Recall : k == 2 ? s.Feather : k == 3 ? s.Shelter : 0;
            string prompt = s == null ? null : SkillBook.Prompt(id, s.Orders);
            // During recall the original command remains on cooldown. The second
            // press is free, but the caster can still be temporarily unable to act.
            string hint = state == SkillAvailability.Busy && prompt != null && id == DnfPixel.SummonTactics.OrderState.Arc && s.Orders.ReturnTicks > 0
                ? "稍候 · 待收回" : prompt ?? (active > 0 ? $"生效 {active / 120f:0.0} · {Cooldown(cd)}" :
                cd > 0 ? Cooldown(cd) : state switch {
                    SkillAvailability.Ready => $"可用 · {game.Service.Catalog.Config.Skill(id).mp:0} 蓝",
                    SkillAvailability.Busy => "稍候",
                    SkillAvailability.NeedsTarget => "面向目标",
                    SkillAvailability.LowMp => "蓝量不足",
                    _ => row.Hint
                });
            return new SoloAbility(id, row.Name, row.Use, hint);
        }
    }
}
