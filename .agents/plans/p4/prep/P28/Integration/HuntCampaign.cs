using System;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SideHunts;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // These are cosmetic journal borders. They never count as a claim, a cleared room or a kill.
        static readonly string[] seals = { "", "归灯", "止轨", "平潮", "留刻" };
        static string SealKey(int chapter) => "cosmetic.side_hunt." + chapter;
        internal bool HasSeal(int chapter) => P.unlockedFeatures.Contains(SealKey(chapter));
        internal string SealLabel(int chapter) => "纪念框 · " + seals[chapter];
        internal HuntBattle Hunt { get; private set; }
        internal bool HuntPending { get; private set; }
        GameProfile huntOwner;
        internal IElite HuntOffer { get; private set; }

        void OfferHunt(int chapter)
        {
            var rumor = Rumors.Chapter(chapter);
            if (!rumor.Done || ActiveSite != rumor.Site) return;
            HuntOffer = chapter switch {
                1 => new Elite1(), 2 => new Elite2(), 3 => new Elite3(), 4 => new Elite4(),
                _ => throw new ArgumentOutOfRangeException(nameof(chapter))
            };
            dialog.Add(((HasSeal(chapter) ? "再战 · " : "可选挑战 · ") + HuntOffer.Name,
                HasSeal(chapter) ? "已收录，不重复发放。可随时撤回原地。" :
                "基础数值同步。首次胜利点亮图鉴的" + SealLabel(chapter) + "。跳过不影响主线。", -1, 0));
        }

        void EnterHunt()
        {
            if (!SiteMenu || HuntOffer == null || HuntOffer.Chapter != RumorPanel) return;
            var rumor = Rumors.Chapter(RumorPanel);
            if (ActiveSite != rumor.Site || !rumor.Done) return;
            var build = Service.CreateBuild();
            // A Lv.50 revisit must still show the opening. As in SoloTrial, project only
            // the four base values; learned slots, cooldown and equipment effects survive.
            build.maxHp = BattleSimulation.PlayerMaxHp;
            build.maxMp = BattleSimulation.PlayerMaxMp;
            build.attackScale = 1;
            build.damageReductionPercent = 0;
            var skills = P.skillLoadout.Snapshot(build);
            bool summoner = P.classId == CharacterClassCatalog.Summoner;
            var encounter = new HuntBattle(HuntOffer, summoner, config, build, skills, SummonGear.Attach);
            EndSite();
            Hunt = encounter;
            huntOwner = P;
            Battle = Hunt.Battle;
            regionalBuild = build;
            regionalSkills = skills;
            NewRound();
            Message = Hunt.Elite.Guide;
        }

        void TickHunt(CombatCommand command)
        {
            // Keep campaign bounty, boss and first-clear observers outside this room.
            Hunt.Step(command, e => {
                if (e.Type == CombatEventType.Hit) Sound("Hit");
                if (e.Type == CombatEventType.PlayerHurt) Sound("Hurt");
                if (e.Type == CombatEventType.PerfectBlocked) Sound("Perfect");
            });
            if (Hunt.State == HuntState.Won) RecordSeal();
            else if (Hunt.State == HuntState.Lost) { Message = Hunt.Elite.Guide; Sound("Defeat"); }
        }

        void RecordSeal()
        {
            if (Hunt?.State != HuntState.Won) return;
            int n = Hunt.Elite.Chapter;
            HuntPending = true;
            if (P != huntOwner || !Rumors.Chapter(n).Done) { Message = "角色记录已变化，未写入纪念框。"; return; }
            bool first = !HasSeal(n);
            if (first && !Service.TryCommitAtomic(candidate => {
                if (P != huntOwner || candidate.unlockedFeatures.Contains(SealKey(n))) return "纪念记录已变化。";
                candidate.unlockedFeatures.Add(SealKey(n));
                return null;
            }, out Message)) { Sound("UiError"); return; }
            HuntPending = false;
            Message = first ? "已点亮图鉴的" + SealLabel(n) : "再次获胜，纪念框已收录。";
            Win("RoomClear");
        }

        void RetryHunt()
        {
            if (!Hunt.Retry()) return;
            Battle = Hunt.Battle;
            NewRound();
            Message = Hunt.Elite.Guide;
        }

        internal void LeaveHunt()
        {
            if (Hunt == null) return;
            Hunt.Retreat();
            HuntPending = false;
            Hunt = null;
            huntOwner = null;
            Battle = null;
            regionalBuild = null;
            regionalSkills = null;
            Refresh();
            Message = "已回到传闻原址。";
        }
    }
}
