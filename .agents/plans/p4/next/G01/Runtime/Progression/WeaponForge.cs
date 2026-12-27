using System;
using System.Globalization;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public sealed partial class ProgressionService
    {
        // One permanent journal per character, separate from the rolling 128-request cache.
        // In this campaign: 14 recipes + 2 ascensions + at most 5 weapon attempts.
        const string ForgePrefix = "forge:";

        public int ForgeSequence => Profile.weaponForge.requests.Count;
        public string NextForgeRequest => ForgePrefix + (ForgeSequence + 1).ToString(CultureInfo.InvariantCulture);

        public int EnhancementLevel(ItemInstance item) => catalog.Item(item.itemId).slot == "weapon"
            ? CombatBuildFactory.WeaponLevel(Profile, item) : 0;

        ProgressionResult WorkshopGate(GameProfile p, string requestId)
        {
            if (Processed(p, requestId) || (ChapterActive && p.weaponForge.requests.Contains(requestId)))
                return Result(ProgressionCode.DuplicateRequest, "工坊已处理这笔请求");
            if (!ChapterActive) return null;
            if (!p.world.worldFlags.Contains(ChapterFlag))
                return Result(ProgressionCode.Locked, "请先完成战役存档迁移");
            if (ActiveAdventures != 0) return Result(ProgressionCode.Locked, "请先离开战斗再使用工坊");
            // Existing callers use opaque IDs. The forge page additionally checks an expected sequence.
            if (requestId.StartsWith(ForgePrefix, StringComparison.Ordinal) && requestId != NextForgeRequest)
                return Result(ProgressionCode.Locked, "工坊进度已变，请重新确认");
            return null;
        }

        void MarkWorkshop(GameProfile p, string requestId)
        {
            if (ChapterActive) p.weaponForge.requests.Add(requestId);
            MarkRequest(p, requestId);
        }

        ProgressionResult EnhanceWeapon(GameProfile p, ItemInstance item, string requestId)
        {
            var state = p.weaponForge;
            if (state.level >= 3) return Result(ProgressionCode.MaxEnhancement, "武器炉阶已满 +3");
            var rule = catalog.Enhancement(state.level);
            bool free = state.guaranteed;
            if (!free)
            {
                if (p.gold < rule.goldCost || !LegacyForge.TryQuote(p, catalog, null, out var payable))
                    return Result(ProgressionCode.MaterialsInsufficient, "扣除配方预留后，强化材料不足");
                Consume(p, payable, rule.goldCost);
            }

            // One roll per paid level. Changing weapon, retry ticket, caller seed or preset
            // after a failed write cannot change the outcome. Free attempts never roll.
            long roll = unchecked(state.salt + rule.toLevel * 104729L);
            bool success = free || DeterministicRng.Chance(roll, rule.successChance);
            state.guaranteed = !success;
            if (success)
            {
                state.level = rule.toLevel;
                string flag = "weapon.enhancement." + state.level;
                if (!p.unlockedFeatures.Contains(flag)) p.unlockedFeatures.Add(flag);
            }
            MarkWorkshop(p, requestId);
            var result = new ProgressionResult {
                Ok = true, Item = item, EnhancementSucceeded = success, Reward = new RewardSummary(),
                Code = success ? ProgressionCode.Ok : ProgressionCode.EnhancementFailed,
                Message = success
                    ? $"{(free ? "免费收锤" : "强化成功")}：本角色所有武器 +{state.level}"
                    : $"强化失败，已扣料。下次免费必成 +{rule.toLevel}。"
            };
            result.Reward.materials.Add(free ? "免费收锤，未扣料" : "本阶费用已结算");
            return result;
        }
    }
}
