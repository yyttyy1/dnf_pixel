using System;
using System.Collections.Generic;

namespace DnfPixel.Progression
{
    // 推荐只规定核心件。槽位、实例、解锁与效果始终以物品表和角色档为准。
    internal sealed class FixedOutfit
    {
        public static readonly IReadOnlyList<FixedOutfit> Plans = Array.AsReadOnly(new[] {
            new FixedOutfit("build_a", "A · 追击", "普攻命中再追斩。逐风战靴使生命少 15、承伤多 20%，求稳可换轻履。",
                "tempered_blade", "reckless_boots", "pulley_bracelet", "dial_compass"),
            new FixedOutfit("build_b", "B · 守势", "正面精挡强化下一次破势。徽记叠满后，原面耳坠的加成也会溢出。",
                "gatebreaker_edge", "ashguard_mail", "duelist_charm"),
            new FixedOutfit("build_c", "C · 回能", "普攻命中回蓝。生命至少七成时额外回复，蓝量回满为止。",
                "watchman_blade", "echo_charm", "tide_ring", "reflection_stone")
        });
        public readonly string Id, Name, Tip;
        readonly string[] items;

        FixedOutfit(string id, string name, string tip, params string[] items)
        {
            Id = id; Name = name; Tip = tip; this.items = items;
        }

        // 只改临时档。缺一件时允许查看整张清单，但不会保存部分穿戴。
        internal ProgressionCode Fit(GameProfile p, ProgressionCatalog catalog,
            List<(string name, string status)> rows, out string reason)
        {
            reason = "";
            var target = p.presets.Find(x => x.id == Id);
            if ((p.classId != "swordsman" && p.classId != "summoner") || target == null)
            {
                reason = "当前角色没有这份预设";
                return ProgressionCode.Locked;
            }
            var result = ProgressionCode.Ok;
            foreach (string source in items)
            {
                string id = CharacterClassCatalog.ForClass(p.classId, source);
                var def = catalog.Item(id);
                var worn = CombatBuildFactory.Find(p, target.Get(def.slot));
                var instance = worn?.itemId == id ? worn : p.inventory.Find(i => i.itemId == id);
                var code = catalog.CheckEquipment(p, def, def.slot, out string status);
                if (code == ProgressionCode.Ok && instance == null)
                {
                    code = ProgressionCode.NotFound;
                    status = string.IsNullOrEmpty(def.recipeId) ? "山道首领首胜" : "待制作 · 工坊";
                }
                if (code == ProgressionCode.Ok)
                {
                    status = instance == worn ? "已穿戴" : worn == null ? "可穿戴" : "替换" + catalog.Item(worn.itemId).name;
                    target.Set(def.slot, instance.instanceId);
                }
                else if (result == ProgressionCode.Ok)
                {
                    result = code;
                    reason = def.name + "：" + status;
                }
                rows?.Add((def.name, status));
            }
            if (result == ProgressionCode.Ok)
            {
                catalog.ValidatePreset(p, target);
                target.name = "预设 " + Name;
                p.activePresetId = Id;
            }
            return result;
        }
    }

    public sealed partial class ProgressionService
    {
        public ProgressionResult ApplyOutfit(string presetId)
        {
            return Commit(candidate => {
                if (ActiveAdventures != 0) return Result(ProgressionCode.Locked, "请先离开战斗再更换搭配");
                foreach (var plan in FixedOutfit.Plans)
                {
                    if (plan.Id != presetId) continue;
                    var code = plan.Fit(candidate, catalog, null, out string reason);
                    return Result(code, code == ProgressionCode.Ok ? "已保存并启用 " + plan.Name : reason);
                }
                return Result(ProgressionCode.NotFound, "没有这份搭配");
            });
        }
    }
}
