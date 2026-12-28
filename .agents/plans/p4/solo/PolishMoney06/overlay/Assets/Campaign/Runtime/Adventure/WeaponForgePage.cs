using System;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        GameProfile weaponForgeProfile;
        string weaponForgeRequest, weaponForgeNote;

        bool DrawWeaponForge()
        {
            var p = game.P;
            var service = game.Service;
            var state = p.weaponForge;
            if (weaponForgeProfile != p || forgeTicket != null)
            {
                weaponForgeProfile = null;
                string action = state.guaranteed ? $"收锤 +{state.level+1}" : $"强化 +{state.level}";
                if (!ForgeButton(new Rect(136,4,84,34),action, state.guaranteed, forgeTicket == null))
                    return false;
                weaponForgeProfile = p;
                weaponForgeRequest = service.NextForgeRequest;
                weaponForgeNote = null;
                return true;
            }

            var catalog = service.Catalog;
            float attack = 0;
            for (int i = 0; i < state.level; ++i) attack += catalog.Enhancement(i).attackBonus;
            ForgeLabel(new Rect(38,15,824,40),$"武器强化    炉阶 +{state.level}    ·    攻击 +{attack}",23,Gold);
            ForgeLabel(new Rect(38,58,824,30),"本角色的武器共用炉阶。换武器、换预设或离开工坊都保留进度。",17,Ivory);
            if (ForgeButton(new Rect(38,372,190,48),"返回工坊")) { weaponForgeProfile = null; return true; }
            if (state.level == 3)
            {
                ForgeLabel(new Rect(38,145,824,64),"已达到最高炉阶。终局试炼统一基础攻击。",20,Jade);
                return true;
            }

            var step = catalog.Enhancement(state.level);
            bool free = state.guaranteed;
            MaterialCostData[] payable = null;
            bool quoted = free || LegacyForge.TryQuote(p, catalog, null, out payable);
            string chance = free ? "免费必成" : $"成功率 {step.successChance*100:0}%";
            ForgeLabel(new Rect(38,98,824,38),$"下一阶 +{step.toLevel}    ·    攻击 +{attack} → +{attack+step.attackBonus}    ·    {chance}",20,Jade);
            if (free)
                ForgeLabel(new Rect(38,151,824,56),"上次已付清本阶费用。本次不消耗材料和金币。",18,Ivory);
            else
                DrawWeaponCosts(step, quoted ? payable : null);

            var target = CombatBuildFactory.Find(p, forgeBook.Preset.weapon) ??
                p.inventory.Find(i => catalog.Item(i.itemId).slot == "weapon");
            string blocked = target == null ? "背包中没有武器" : !quoted ? "配方留料后不足" :
                !free && p.gold < step.goldCost ? "金币不足" : null;
            string confirm = free ? "免费收锤" : "确认强化";
            ForgeLabel(new Rect(38,307,824,50),weaponForgeNote ?? (free ? "可直接收锤，无需补料。" :
                step.successChance < 1 ? "失败会扣本次费用，不掉阶、不碎武器；下一次免费必成。" : "本阶必成。"),
                17,weaponForgeNote == null ? Ivory : ForgeRose);
            if (!ForgeButton(new Rect(601,372,261,48),blocked ?? confirm,true,blocked == null)) return true;
            if (game.Pending || game.InRoom || weaponForgeProfile != game.P) { weaponForgeProfile = null; return true; }
            var result = service.Enhance(target.instanceId, 0, weaponForgeRequest);
            game.ResultSound(result.EnhancementSucceeded, "CraftSuccess", weaponForgeRequest);
            if (!result.Ok)
            {
                game.Message = weaponForgeNote = result.Code == ProgressionCode.SaveFailed
                    ? "保存失败，未扣料。请解除存档占用后重试。" : result.Message;
                return true;
            }
            weaponForgeProfile = null;
            ForgeReload(result.Item);
            forgeFailed = !result.EnhancementSucceeded;
            game.Message = forgeNote = result.Message;
            return true;
        }

        void DrawWeaponCosts(EnhancementDefinition step, MaterialCostData[] payable)
        {
            int y = 141;
            foreach (var cost in step.materialCosts)
            {
                var service = game.Service;
                service.MaterialBudget(cost.itemId,out int held,out int available);
                string name = service.Catalog.Item(cost.itemId).name;
                int due = payable == null ? cost.quantity : Array.Find(payable,c => c.itemId == cost.itemId)?.quantity ?? 0;
                string bill = payable == null ? $"需 {due}" : $"实扣 {due}";
                if (due < cost.quantity) bill += $" · 旧炉抵 {cost.quantity-due}";
                ForgeTile(cost.itemId,38,y+3,30);
                ForgeLabel(new Rect(77,y,785,36),$"{name}    持有 {held+available}    配方保留 {held}    可用 {available}    {bill}",17,Ivory);
                y += 42;
            }
            var win = Array.Find(config.firstClears, r => r.nodeId == "C2-04");
            string source = win != null && !game.P.claimedRewards.Contains(win.rewardId) ?
                "铜轨中枢（C2-04）首胜可得 5 矿、2 木和 1 守门残片。" : "首次费用只扣一次，优先留足未持有装备的配方用料。";
            ForgeLabel(new Rect(38,y+9,824,38),$"金币 ×{GoldText.Format(step.goldCost)}    ·    {source}",16,ForgeMuted);
        }
    }
}
