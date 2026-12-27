using DnfPixel.SummonTactics;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal RangeDrill Range { get; private set; }

        // Local dojo rows, kept out of the south gate's shared route list.
        const int RangeMenu = -41, RangeFirst = -42;
        void OfferRange() => dialog.Add(("三桩阵  ·  转火、换位与护送",
            "带当前招式试练十秒。生命、蓝量与攻击归一，保留装备效果。无消耗、无奖励。", RangeMenu, 0));

        bool PickRange(int option)
        {
            if (option == RangeMenu)
            {
                dialog.Clear(); dialogIndex = 0;
                dialog.Add(("一  ·  横线转火", "击倒近桩，远桩会前移。看谁先击中第二个目标。", RangeFirst, 0));
                dialog.Add(("二  ·  交叉落点", "随桩上下换线，移出中线后贴近新落点击中一次。", RangeFirst - 1, 0));
                dialog.Add(("三  ·  箭雨护送", "站在灯前挡四轮箭雨，保护换线的引路灯。别让三箭漏过。", RangeFirst - 2, 0));
                dialog.Add(("返回道场", "查看技能与其他练习。", RangeFirst - 3, 0));
                return true;
            }
            int index = RangeFirst - option;
            if (index < 0 || index > 3) return false;
            EndSite();
            if (index == 3) OpenSite("dojo");
            else if (Walking && !First.Active) StartRange((RangeMode)index);
            return true;
        }

        void StartRange(RangeMode mode)
        {
            regionalBuild = Service.CreateBuild();
            regionalSkills = P.skillLoadout.Snapshot(regionalBuild);
            var next = new RangeDrill(config, regionalBuild, regionalSkills, mode, (int)P.seed);
            if (Range == null) Service.SetBattleActive(true);
            Range = next;
            Battle = Range.Arena;
            NewRound();
        }

        void EndRange()
        {
            Range.Close();
            Range = null;
            Battle = null;
            regionalBuild = null;
            regionalSkills = null;
            Service.SetBattleActive(false);
            Refresh();
            Message = "已结束桩阵练习。";
        }
    }
}
