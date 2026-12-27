using System.Linq;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    // Read-only directions. TrialGate still rechecks the profile, loadout and entire route on entry.
    internal sealed class SummitPass
    {
        internal readonly (bool done, string title, string direction)[] Rows;
        internal readonly bool Ready;
        internal readonly string Hint;

        internal SummitPass(GameProfile p, TrialRules rules, ChapterOptions route)
        {
            Rows = new[] {
                (p.level == rules.RequiredLevel, $"旅程等级  {p.level} / {rules.RequiredLevel}", "在公告栏交付主线及勘察，领取尚缺的经验。"),
                (p.world.worldFlags.Contains("clear:" + rules.Clear), "击败守晷人", $"从南门前往 {rules.Clear} 晷心深庭，击败守晷人。"),
                (p.claimedRewards.Contains(rules.ClearReward), "深庭首胜已结算", "胜利后先完成首胜结算；未写入时在战果页重试。"),
                (p.claimedRewards.Contains(rules.CloseReward), "交付深庭星图", "回暮铃镇公告栏，交付晷心深庭最后一份委托。")
            };
            bool qualified = Rows.All(row => row.done);
            Ready = qualified && route.Main.Any(step => step.Action == ChapterAction.EnterTrial);
            Hint = Ready ? "基础数值同步，保留装备搭配。首胜记入镇志，再战不重复领取。" :
                qualified ? "主线记录未接续，请打开冒险手记核对之前的交付。" :
                "完成四项即可独自上山。传闻、回响与强化都不是入场条件。";
        }
    }

    internal sealed partial class Campaign
    {
        internal SummitPass ReadSummit() => new SummitPass(P, CampaignTables.Rules.Single(), route.Options);
    }
}
