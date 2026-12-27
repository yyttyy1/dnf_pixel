using DnfPixel.Expedition;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
#if UNITY_5_3_OR_NEWER
        readonly RaidHudUnity expeditionHud = new RaidHudUnity();
#endif
        void ExpeditionLobby()
        {
            if (openingExpedition)
            {
                Label(40,277,600,expedition.Status ?? "正在集结，等待对方确认。",small,74);
                Label(40,370,805,lobbyHostIPs,small,64);
                if (Button(650,289,210,"取消集结")) StopExpedition();
                return;
            }
            if (world.PartyEligible)
            {
                if (Button(40,270,380,"创建远征 · 双钟院",true)) BeginExpedition(true);
                if (Button(480,270,380,"加入远征 · 双钟院",true)) BeginExpedition(false);
            }
            else Label(40,266,820,game.ReadSummit().Hint,small,59);
            if (!game.Summoner)
            {
                if (Button(40,328,380,"创建练习 · 双剑士")) LobbyConnect(true);
                if (Button(480,328,380,"加入练习 · 双剑士")) LobbyConnect(false);
            }
            Label(40,386,826,expedition.Status ?? "远征：双方准备后，各自前往南街阵确认。练习不发奖励。",small,56);
        }

        void ExpeditionPanel()
        {
            var client = world.Party;
            var s = client.View;
            if (HasCarry)
            {
                Panel(348,243,584,216);
                Label(376,255,534,"上次远征已获胜 · 本席尚未确认",body,60);
                if (Button(376,320,520,Key(InputActionId.Interact)+"  补领并确认",true)) RecoverExpedition();
                Label(376,380,534,game.Message,small,66);
                if (Button(376,465,520,"离队 · 稍后补领")) ReturnExpedition(ExpeditionDestination.Town);
                return;
            }
            if (s.Phase == QuayPhase.Battle)
            {
#if UNITY_5_3_OR_NEWER
                var seat = expedition.Seat;
                if (seat?.HudView?.Battle != null) expeditionHud.Draw(seat.HudView.Battle,keys,font,seat.Link);
                if (seat?.Link.Reconnecting == true || keys.Profile.GetKey(InputActionId.Pause) == InputKey.None)
                    if (Button(1022,76,218,"远征菜单")) ExpeditionAction(InputActionId.Pause);
#endif
                return;
            }
            if (s.Phase == QuayPhase.Settlement)
            {
                Panel(348,243,584,216);
                Label(376,255,534,s.Settled ? "已确认，等队友完成结算。" : "远征胜利 · 请确认本席战果。",body,60);
                if (!s.Settled && Button(376,320,520,Key(InputActionId.Interact)+"  确认并保存",true)) ConfirmExpedition();
                Label(376,380,534,game.Message,small,66);
                return;
            }
            bool result = s.Phase == QuayPhase.Results;
            string note;
            if (!s.PartnerConnected || !s.Connected) note = "等待重新连接";
            else if (s.Phase == QuayPhase.Loading) note = s.Loaded ? "已载入，等队友" : "检查两端地图…";
            else if (s.Phase == QuayPhase.Committed || !s.Arrived || !s.PartnerArrived) note = "等两人落地";
            else if (s.Vote != QuayExit.None) note = "等队友选择";
            else if (result) note = s.MustReturn ? "首胜 · 回镇交班" : "北院 · 选择去向";
            else if (s.Confirmed) note = "已确认，等队友";
            else if (world.AtQuay) note = "北院集合 · 双人远征";
            else if (s.Ready && s.PartnerReady) note = "前往南街阵";
            else note = s.Ready ? "等队友准备" : "请准备 · Enter";
            Panel(18,14,1244,65);
            Label(35,24,420,$"{s.Ticket.Seat+1:00} 席    {note}",body);
            if (s.Phase==QuayPhase.Lobby && expedition is ExpeditionHall hall && !s.Ready)
            {
                Panel(18,85,660,60);
                Label(35,94,626,hall.RoomName+"   /   "+(hall.Seat.Link.Host?"队友":"房主")+" · "+hall.PartnerName,small);
            }
            if (s.Phase==QuayPhase.Lobby && !s.Ready)
            {
                if (Button(480,21,224,"准备",true)) client.Choose(QuayCommand.Ready);
            }
            else if (s.Phase!=QuayPhase.Committed && (s.Ready || s.Confirmed || s.Phase==QuayPhase.Loading || s.Vote!=QuayExit.None))
            {
                if (Button(480,21,224,"取消确认")) client.Choose(QuayCommand.Cancel);
            }
            if (result && s.Vote==QuayExit.None)
            {
                if (!s.MustReturn && Button(480,21,224,Key(InputActionId.Retry)+"  同门再战")) client.Choose(QuayCommand.Retry);
                if (Button(728,21,224,"一起回镇")) client.Choose(QuayCommand.Home);
            }
            if (Button(978,21,264,"离开队伍")) client.Choose(QuayCommand.Leave);
            if (!client.MayWalk) return;
            Panel(18,632,520,74); Panel(765,632,497,74);
            Label(39,636,475,game.Message,small,64);
            var near = world.Near;
            var target = near=="summit" ? "双钟院 · 确认开战" : near=="south_ring" ? "出发去候钟埠" : near=="home_ring" ? "一起回镇" : null;
            if (target != null)
            {
                if (Button(785,644,457,Key(InputActionId.Interact)+"  "+target,true)) TouchSite();
            }
            else Label(785,646,458,near?.StartsWith("echo_")==true ? "单人回响，退组后可进。" : world.AtQuay ? "北院挑战，南栈桥回镇。" : "沿金点到南街传送阵。",small);
        }
    }
}
