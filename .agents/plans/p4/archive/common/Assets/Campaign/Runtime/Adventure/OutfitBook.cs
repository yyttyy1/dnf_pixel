using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        GameProfile outfitSource;
        FixedOutfit selectedOutfit;
        readonly List<(string name, string status)> outfitRows = new List<(string, string)>();
        BuildPreview savedOutfit, proposedOutfit;

        void PreviewOutfit(FixedOutfit plan)
        {
            if (game.P == outfitSource && selectedOutfit == plan) return;
            selectedOutfit = plan;
            outfitSource = game.P;
            var copy = outfitSource.Clone();
            copy.activePresetId = plan.Id;
            var factory = new CombatBuildFactory(game.Service.Catalog);
            savedOutfit = factory.Preview(copy);
            outfitRows.Clear();
            proposedOutfit = plan.Fit(copy,game.Service.Catalog,outfitRows,out _) == ProgressionCode.Ok
                ? factory.Preview(copy) : null;
        }

        void OutfitBook()
        {
            Panel(48,120,1180,76);
            if (Button(66,133,136,"返回装备")) { page = 0; return; }
            Label(232,137,342,"搭配册  /  " + CharacterClassCatalog.Name(game.P.classId),title);
            for (int i = 0; i < FixedOutfit.Plans.Count; ++i)
            {
                var choice = FixedOutfit.Plans[i];
                string mark = choice.Id == game.P.activePresetId ? "   使用中" : "";
                if (Button(548 + 223*i,133,211,choice.Name + mark,page == i+1)) page = i+1;
            }
            var plan = FixedOutfit.Plans[page-1];
            PreviewOutfit(plan);
            Panel(48,207,486,393);
            Label(72,217,427,"核心装备   /   仅替换下列部位");
            for (int i = 0; i < outfitRows.Count; ++i)
            {
                var row = outfitRows[i];
                Label(72,262+i*43,164,row.name);
                Label(240,262+i*43,276,row.status,small);
            }
            Label(72,441,442,SummonGrowth.Caption(game.P,plan.Tip),small,76);
            if (proposedOutfit == null) Label(72,527,442,"集齐且解锁后即可保存本套搭配。",small,54);
            else if (Button(72,528,438,"保存到预设 " + plan.Name[0] + " 并启用",true))
            {
                var result = game.Service.ApplyOutfit(plan.Id);
                game.ResultSound(result.Ok,"Loadout");
                game.Message = result.Message;
                if (result.Ok) gearIndex = 0;
                return;
            }
            DrawOutfitStats(plan);
        }

        void DrawOutfitStats(FixedOutfit plan)
        {
            Panel(546,207,682,393);
            Label(570,217,270,"预设 " + plan.Name[0] + "   /   实际生效");
            Label(833,217,167,"已保存",small);
            Label(1017,217,188,proposedOutfit == null ? "搭配未齐" : "套用后",small);
            string[] stats = { "生命 / 蓝量", "承伤 / 冷却缩短", "追斩命中返还", "精挡后下次破势", "普攻回蓝 / 高血时" };
            for (int i = 0; i < stats.Length; ++i) Label(570,260+i*38,255,SummonGrowth.Caption(game.P,stats[i]),body,38);
            void Column(int x, BuildPreview report)
            {
                var b = report.Build;
                float mp = 8 + b.basicHitMpBonus;
                Label(x,260,184,$"{b.maxHp:0} / {b.maxMp:0}",small,38);
                Label(x,298,184,$"+{b.damageTakenPercent:0}% / {(1-b.cooldownScale)*100:0}%",small,38);
                Label(x,336,184,$"{b.chaseHitCooldownRefundMs:0} ms",small,38);
                Label(x,374,184,$"+{b.perfectBlockBreakBonusPercent:0}%",small,38);
                Label(x,412,184,$"{mp:0} / {mp + b.basicHitHighHpBonus:0}",small,38);
            }
            Column(833,savedOutfit);
            if (proposedOutfit != null) Column(1017,proposedOutfit);
            string excess = (proposedOutfit ?? savedOutfit).Overflow;
            Label(570,453,633,(proposedOutfit == null ? "已保存" : "套用后") +
                (excess.Length == 0 ? "无溢出" : "溢出：" + SummonGrowth.Caption(game.P,excess)),small,57);
            Label(570,513,633,SummonGrowth.Caption(game.P,"上限：冷却缩短 40%，追斩返 1200 ms，破势加 100%。\n普攻回 8，额外最多 8；生命 ≥ 70% 时再加至多 12。"),small,72);
        }
    }
}
