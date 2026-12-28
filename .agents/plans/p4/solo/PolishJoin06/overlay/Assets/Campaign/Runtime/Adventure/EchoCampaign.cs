using System;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal EchoEncounter Echo { get; private set; }
        internal Action ShowEchoBoard;
        internal bool EchoPending => P.echo.Pending != null || (Echo?.Victory != null && Echo.Victory.Number > P.echo.Wins);
        internal bool CanEcho => Walking && route.Phase == ChapterPhase.Town && Service.ActiveAdventures == 0 && EchoLedger.Open(P);

        void OfferEcho()
        {
            if (!CanEcho) return;
            GateTicketFor("回响", "四地首领", "查看回响", "echo");
            Options.Add(("回响追件   ·   四地首领", "单人可选挑战。两枚回响片任选一张图样，不影响终局。",
                () => { if (CanEcho) ShowEchoBoard?.Invoke(); }));
        }

        internal bool EnterEcho(int index)
        {
            if (!CanEcho || index < 0 || index >= EchoLedger.Rooms.Length) return false;
            var build = Service.CreateBuild();
            if (P.classId == CharacterClassCatalog.Summoner && !build.HasUnlockedSkill("summoner_basic"))
            {
                Message = "当前角色尚未学会手击";
                return false;
            }
            Echo = new EchoEncounter(Service, index, build);
            Battle = Echo.Room;
            regionalSkills = Echo.Slots;
            Service.SetBattleActive(true);
            NewRound();
            Message = "回响 · " + EchoEncounter.Choices[index].title;
            return true;
        }

        void TickEcho(CombatCommand command)
        {
            Echo.Tick(command, ObserveAudio);
            if (Echo.Victory != null) PayEcho();
        }

        void PayEcho()
        {
            if (!EchoPending) return;
            var r = P.echo.Pending ?? Echo.Victory;
            bool full = P.echo.Full;
            long coins = 0;
            // If either write is blocked, the retry keeps the same receipt. After a restart
            // only a persisted victory is payable; starting or abandoning a visit never pays.
            if ((P.echo.Pending == null && !Service.TryCommitAtomic(p => p.echo.Record(r), out Message)) ||
                !Service.TryCommitAtomic(p => {
                    string error = p.echo.Grant(r.Number);
                    if (error == null) coins = MarketLedger.PayWin(p, "echo");
                    return error;
                }, out Message))
            {
                Sound("UiError");
                Message = "回响尚未到账，请解除写入占用后重试。本场目标与结果已锁定。";
                return;
            }
            var book = P.echo;
            string loot = full ? "图样已齐，余片留念" : "回响片 +1" +
                (r.Direct ? "，直获「" + EchoPattern.Find(r.Target).Name + "」图样" : "");
            string next = book.Full ? "已收齐" : book.Pieces >= 2 ? "可兑换" : "再胜一场可兑换";
            Message = loot + " · 金币 +" + GoldText.Format(coins) + (r.Counter ? " · 反制达成" : "") + $"\n现存 {book.Pieces} 片 · {next} · 图样 {book.Count}/7";
            Win("RoomClear");
            if (Echo == null) Refresh();
        }

        void LeaveEcho()
        {
            if (Echo.Victory == null) Message = "已撤回，目标和回响片保留。";
            // A voluntary exit bypasses the simulation's defeat/clear cleanup.
            Battle.ClearPendingInput();
            Battle.DismissSummons();
            Echo = null;
            Battle = null;
            regionalSkills = null;
            Service.SetBattleActive(false);
            Refresh();
        }

        bool EditEcho(Func<GameProfile, string> apply, string success)
        {
            if (!CanEcho) { Message = "请先交付深庭星图并回镇整备"; return false; }
            bool ok = Service.TryCommitAtomic(p => CanEcho && EchoLedger.Open(p) && p.echo.Pending == null
                ? apply(p) : "本场回响尚未结束", out Message);
            if (ok) Message = success;
            ResultSound(ok, "Loadout");
            return ok;
        }

        internal bool PinEcho(string id) => EditEcho(p => p.echo.Pin(id), id == "" ? "已取消定向，仍可获得回响片。" : "已钉住图样，换目标不扣片。");
        internal bool BuyEcho(string id) => EditEcho(p => p.echo.Buy(id), "已支付两片。穿上原件即可免费换面。");
        internal bool TurnEcho(string preset, string item, bool reverse) => EditEcho(p => p.echo.Turn(p, preset, item, reverse),
            reverse ? "已换成反面，只在当前预设生效。" : "已还原原面。");
    }
}
