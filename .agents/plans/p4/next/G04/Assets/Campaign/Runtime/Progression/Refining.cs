using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    // One bit per permanent chapter receipt. The two preset slots each accept one bit or None.
    [Flags]
    public enum ForgeSeal { None = 0, Gate = 1, Mine = 2, Tide = 4, Dial = 8 }

    public sealed class Refining
    {
        public readonly ForgeSeal Seal, Opener;
        public readonly string Name, Node, Reward, Effect, Unit;
        readonly ModifierDefinition modifier;
        readonly Func<CombatBuild, float> read;

        Refining(ForgeSeal seal, ForgeSeal opener, string name, string node, string reward,
            string effect, string unit, string trigger, string operation, int value, int cap,
            Func<CombatBuild, float> read, string condition = "")
        {
            Seal = seal; Opener = opener; Name = name; Node = node; Reward = reward;
            Effect = effect; Unit = unit; this.read = read;
            modifier = new ModifierDefinition { id = "seal_" + node, trigger = trigger,
                operation = operation, condition = condition, value = value, cap = cap };
        }

        public static readonly IReadOnlyList<Refining> Plans = System.Array.AsReadOnly(new[] {
            new Refining(ForgeSeal.Gate, ForgeSeal.Gate, "守门", "C1-04", "c1_c04_boss",
                "追斩命中返还冷却", " ms", "ChaseHit", "RefundCooldownMs", 200, 1200,
                b => b.chaseHitCooldownRefundMs),
            new Refining(ForgeSeal.Mine, ForgeSeal.Gate, "督工", "C2-04", "c2_c04_boss",
                "精挡后下一次破势增伤", "%", "PerfectBlock", "EmpowerNextBreakPercent", 10, 100,
                b => b.perfectBlockBreakBonusPercent),
            new Refining(ForgeSeal.Tide, ForgeSeal.Tide, "司闸", "C3-04", "c3_c04_boss",
                "本人普攻命中额外回复", " MP", "BasicHit", "RestoreMp", 2, 8,
                b => b.basicHitMpBonus),
            new Refining(ForgeSeal.Dial, ForgeSeal.Tide, "守晷", "C4-04", "c4_c04_boss",
                "生命 ≥70% 时本人普攻额外回复", " MP", "BasicHit", "RestoreMp", 4, 12,
                b => b.basicHitHighHpBonus, "HpAbove:70")
        });

        public bool Front => Opener == ForgeSeal.Gate;
        public string Slot => Front ? "前刻" : "后刻";
        public bool Crafted(GameProfile p) => (p.refining & Seal) != 0;
        public bool Open(GameProfile p) => (p.refining & Opener) != 0;
        public bool Equipped(EquipmentPreset preset) => (Front ? preset.frontSeal : preset.backSeal) == Seal;
        public bool Earned(GameProfile p) => p.world.worldFlags.Contains("clear:" + Node) &&
            p.claimedRewards.Contains(Reward);

        // The original proofs are durable even on v2-v4 saves. Never copy them into the material bag
        // or depend on the rolling request cache. An unspent seal is exactly Earned && !Crafted.
        internal static ForgeSeal Sources(GameProfile p)
        {
            ForgeSeal sources = ForgeSeal.None;
            foreach (var plan in Plans) if (plan.Earned(p)) sources |= plan.Seal;
            return sources;
        }

        internal static void Validate(GameProfile p)
        {
            if ((p.refining & ~Sources(p)) != 0) throw new ArgumentException("缺少炉印来源");
            foreach (var plan in Plans)
                if (plan.Crafted(p) && !plan.Open(p)) throw new ArgumentException("未开启刻位");
            foreach (var preset in p.presets)
            {
                var front = preset.frontSeal;
                var back = preset.backSeal;
                if ((front != ForgeSeal.None && front != ForgeSeal.Gate && front != ForgeSeal.Mine) ||
                    (back != ForgeSeal.None && back != ForgeSeal.Tide && back != ForgeSeal.Dial) ||
                    ((front | back) & ~p.refining) != 0)
                    throw new ArgumentException("印片与预设不符：" + preset.id);
            }
        }

        internal void Set(EquipmentPreset preset, bool equip)
        {
            var value = equip ? Seal : ForgeSeal.None;
            if (Front) preset.frontSeal = value;
            else preset.backSeal = value;
        }

        internal static void AddEffects(GameProfile p, string presetId, List<ModifierDefinition> effects)
        {
            var preset = p.presets.Find(x => x.id == presetId);
            foreach (var plan in Plans)
                if (plan.Equipped(preset) && plan.Crafted(p)) effects.Add(plan.modifier);
        }

        // Compare against the empty socket, not the previously selected alternative.
        public string Preview(ProgressionService service)
        {
            var candidate = service.Profile.Clone();
            var preset = CombatBuildFactory.ActivePreset(candidate);
            var factory = new CombatBuildFactory(service.Catalog);
            Set(preset, false);
            float before = read(factory.Create(candidate));
            candidate.refining |= Seal | Opener;
            Set(preset, true);
            float after = read(factory.Create(candidate));
            float gain = after - before, excess = modifier.value - gain;
            return $"{Effect} +{modifier.value}{Unit}    实增 +{gain}{Unit}    合计 {after}/{modifier.cap}{Unit}"
                + (excess > 0 ? $"    溢出 {excess}{Unit}" : "");
        }
    }

    public sealed partial class CombatBuildFactory
    {
        static partial void AddRefining(GameProfile p, string presetId, List<ModifierDefinition> effects)
            => Refining.AddEffects(p, presetId, effects);
    }

    public static partial class ProfileCodec
    {
        // Preserve the strict twelve-item preset format; seals are not inventory instances.
        static string EncodeSeals(GameProfile p)
        {
            var slots = new List<string>();
            foreach (var preset in p.presets)
                slots.Add("{\"id\":" + SaveJson.Quote(preset.id)
                    + ",\"front\":" + SaveJson.Number((int)preset.frontSeal)
                    + ",\"back\":" + SaveJson.Number((int)preset.backSeal) + "}");
            return "{\"sources\":" + SaveJson.Number((int)Refining.Sources(p))
                + ",\"crafted\":" + SaveJson.Number((int)p.refining)
                + ",\"slots\":[" + string.Join(",", slots) + "]}";
        }

        static void DecodeSeals(GameProfile p, Dictionary<string, object> root)
        {
            var state = Object(Required(root, "refining"), "refining");
            if (state.Count != 3 || RequiredInt(state, "sources") != (int)Refining.Sources(p))
                throw new ArgumentException("炉印来源与首胜记录不符");
            p.refining = (ForgeSeal)RequiredInt(state, "crafted");
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in Array(state, "slots"))
            {
                var row = Object(item, "slots");
                var id = RequiredString(row, "id");
                var preset = p.presets.Find(x => x.id == id);
                if (row.Count != 3 || preset == null || !seen.Add(id))
                    throw new ArgumentException("未知或重复的印片预设");
                preset.frontSeal = (ForgeSeal)RequiredInt(row, "front");
                preset.backSeal = (ForgeSeal)RequiredInt(row, "back");
            }
            if (seen.Count != p.presets.Count) throw new ArgumentException("印片预设缺失");
        }
    }

    public sealed partial class ProgressionService
    {
        // One explicit action per button. A stale craft may never turn into an equip or unequip.
        public ProgressionResult Refine(GameProfile expected, Refining plan) => Commit(p => {
            if (ActiveAdventures != 0 || !p.world.worldFlags.Contains(ChapterFlag))
                return Result(ProgressionCode.Locked, "请先回镇再精炼");
            if (plan == null || !plan.Earned(p)) return Result(ProgressionCode.Locked, "缺少首胜炉印");
            if (plan.Crafted(p)) return Result(ProgressionCode.AlreadyCrafted, "这枚炉印已经精炼");
            if (plan.Seal != plan.Opener && !plan.Open(p))
                return Result(ProgressionCode.Locked, "请先开启" + plan.Slot);
            if (Profile != expected) return Result(ProgressionCode.Locked, "角色进度已改变，请重新确认");
            p.refining |= plan.Seal;
            return Result(ProgressionCode.Ok, $"{plan.Name}炉印已精炼，印片可在各预设中免费装卸。");
        });

        public ProgressionResult SetSeal(GameProfile expected, Refining plan, bool equip) => Commit(p => {
            if (ActiveAdventures != 0 || !p.world.worldFlags.Contains(ChapterFlag))
                return Result(ProgressionCode.Locked, "请先回镇再改配");
            if (Profile != expected) return Result(ProgressionCode.Locked, "角色或预设已改变，请重新确认");
            if (plan == null || !plan.Crafted(p)) return Result(ProgressionCode.Locked, "请先精炼炉印");
            var preset = CombatBuildFactory.ActivePreset(p);
            if (plan.Equipped(preset) == equip) return Result(ProgressionCode.Locked, "当前印片未变化");
            plan.Set(preset, equip);
            return Result(ProgressionCode.Ok, $"{plan.Slot}已{(equip ? "装入" : "卸下")}{plan.Name}印片。");
        });
    }
}
