using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using Key = DnfPixel.Input.InputActionId;
using static System.Console;

namespace M4.ManualRoute;

public sealed partial class Town
{
    EquipmentPreset Preset => CombatBuildFactory.ActivePreset(P);
    ItemDefinition Item(string id) => service.Catalog.Item(id);
    string Slot(string id) => Config.equipmentSlots.Single(s => s.slot == id).name;
    string Describe(ItemInstance instance) => instance == null ? "—" : Item(instance.itemId).name +
        (instance.rank == 0 ? "" : $" {instance.rank}阶") + (instance.enhancement == 0 ? "" : $" +{instance.enhancement}");
    string Cost(MaterialCostData[] costs) => string.Join("、", costs.Select(c =>
        $"{Item(c.itemId).name} {service.MaterialCount(c.itemId)}/{c.quantity}"));

    string Stats(ItemDefinition def)
    {
        var labels = new Dictionary<string,string>{ ["MaxHp"]="生命", ["MaxMp"]="法力", ["Defense"]="防御", ["Attack"]="攻击" };
        var stats = def.baseStats.Select(s => $"{labels.GetValueOrDefault(s.stat, s.stat)}{s.value:+0;-0;0}");
        var effects = def.effectIds.Select(id => Config.modifiers.Single(m => m.id == id)).Select(m => m.operation switch {
            "CooldownReductionPercent" => $"冷却-{m.value}%", "DamageTakenPercent" => $"承伤+{m.value}%",
            "RestoreMp" => (m.condition == "HpAbove:70" ? "生命>70%时" : "") + $"普攻回蓝+{m.value}",
            "RefundCooldownMs" => $"追斩命中返还{m.value}ms", "EmpowerNextBreakPercent" => $"精准格挡后破势+{m.value}%",
            _ => m.operation });
        return string.Join(" ", stats.Concat(effects));
    }

    void Workshop()
    {
        var actions = new List<(string text, Func<ProgressionResult> order)>();
        foreach (var recipe in Config.recipes)
        {
            if (!service.Catalog.HasBlueprint(P, recipe.unlockFlag) ||
                !recipe.repeatable && P.recipes.Any(r => r.recipeId == recipe.id)) continue;
            var item = Item(recipe.outputItem);
            string text = $"Lv.{item.requiredLevel} {Slot(item.slot)} · {item.name} {Stats(item)} | {Cost(recipe.materialCosts)}";
            if (recipe.goldCost > 0) text += $" 金币 {P.gold}/{recipe.goldCost}";
            actions.Add((text, () => service.Craft(recipe.id, Request())));
        }
        foreach (var step in Config.ascensions.Where(s => service.Catalog.HasBlueprint(P, s.unlockFlag)))
        foreach (var item in P.inventory.Where(i => i.itemId == step.item && i.rank == step.fromRank))
            actions.Add(($"Lv.{step.requiredLevel} 升阶 · {Describe(item)} → {step.name} 攻击+{step.attackDelta} | {Cost(step.materialCosts)}",
                () => service.Ascend(item.instanceId, step.id, Request())));
        WriteLine("工坊 · 已获得的图纸，材料为持有/所需。制作后到装备页穿戴。");
        for (int i = 0; i < actions.Count; i++) WriteLine($"  {i+1}. {actions[i].text}");
        if (actions.Count == 0) { WriteLine("暂时没有可用的图纸。"); return; }
        int index = Index(Read("选制作或升阶编号，回车返回"), actions.Count);
        if (index >= 0 && Confirm(actions[index].text)) WriteLine(actions[index].order().Message);
    }

    void Equipment()
    {
        var build = service.CreateBuild();
        WriteLine($"{Preset.name} · HP {build.maxHp}  MP {build.maxMp}  攻击倍率 {build.attackScale:0.00}");
        foreach (var group in Config.equipmentSlots.GroupBy(s => s.group))
            WriteLine(string.Join("  ", group.Select(s => s.name + ":" + (string.IsNullOrEmpty(Preset.Get(s.slot))
                ? (P.level < s.level ? $"Lv.{s.level}" : "—") : Describe(CombatBuildFactory.Find(P, Preset.Get(s.slot)))))));
        WriteLine("材料 · " + string.Join("  ", P.materials.Select(m => $"{Item(m.itemId).name}×{m.quantity}")));
        for (int i = 0; i < P.inventory.Count; i++)
        {
            var instance = P.inventory[i];
            var item = Item(instance.itemId);
            WriteLine($"  {i+1}. {(Preset.Contains(instance.instanceId) ? "◆" : "◇")} Lv.{item.requiredLevel} {Slot(item.slot)} {Describe(instance)} {Stats(item)}");
        }
        int index = Index(Read("选编号穿戴，已穿戴的 ◆ 再选则卸下，回车返回"), P.inventory.Count);
        if (index < 0) return;
        var selected = P.inventory[index];
        string slot = Item(selected.itemId).slot;
        WriteLine((Preset.Contains(selected.instanceId) ? service.Unequip(slot, Request()) :
            service.Equip(selected.instanceId, slot, Request())).Message);
    }

    void Presets()
    {
        for (int i = 0; i < P.presets.Count; i++)
        {
            var preset = P.presets[i];
            WriteLine($"  {i+1}. {(P.activePresetId == preset.id ? "◆" : "◇")} {preset.name}  已装 {P.inventory.Count(it => preset.Contains(it.instanceId))} 件");
        }
        int selected = Index(Read("选编号切换装备预设，技能栏共用，回车返回"), P.presets.Count);
        if (selected >= 0) WriteLine(service.SwitchPreset(P.presets[selected].id).Message);
    }

    string SkillName(string id) => id == null ? "—" : Config.Skill(id).name;
    string Bar(CombatBuild build) => string.Join("  ", P.skillLoadout.Snapshot(build).Select((id, i) => $"{"FGH"[i]}:{SkillName(id)}"));

    void Skills()
    {
        var build = service.CreateBuild();
        var slots = new[] { Key.SkillSlotF, Key.SkillSlotG, Key.SkillSlotH };
        string[] actions = { "swordsman_whirlwind", "swordsman_parry", "swordsman_skyfall", "swordsman_edge_storm" };
        WriteLine(Bar(build));
        for (int i = 0; i < actions.Length; i++)
        {
            var skill = Config.Skill(actions[i]);
            WriteLine($"  {i+1}. {skill.name}  MP {skill.mp}  冷却 {skill.cooldown}s  {(build.HasUnlockedSkill(skill.id) ? "已学习" : "未解锁")}");
        }
        var slot = Read("选 F / G / H，回车返回");
        if (slot.Length != 1 || !"FGH".Contains(slot)) return;
        var key = slots["FGH".IndexOf(slot)];
        string old = P.skillLoadout.Resolve(key, build);
        string choice = Read($"{slot} 当前 {SkillName(old)} · 选技能编号或 0 卸下");
        int selected = Index(choice, actions.Length);
        if (choice != "0" && selected < 0) return;
        string next = selected < 0 ? null : actions[selected];
        WriteLine(service.TrySetSkill(key, old, next, out string message) ? $"{slot} → {SkillName(next)}" : message);
    }
}
