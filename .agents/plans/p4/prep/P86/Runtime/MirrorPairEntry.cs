using System;
using System.IO;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.MirrorHall;
using DnfPixel.SideAdventures;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class WorldDriver
    {
        internal bool MirrorParty { get; set; }
    }

    public sealed partial class M4Game
    {
        // Only the release owner can change this default after a same-build two-device sign-off.
        static bool PairEnabled => MirrorPair.Available();
        ExpeditionHall PairDesk => expedition is ExpeditionHall hall && hall.MirrorRoom ? hall : null;
        MirrorMap pairMap;
        MirrorPairPanel pairPanel;
        readonly WornAppearance[] pairLooks = new WornAppearance[2];
        string pairRun, pairNote;
        ExpeditionDestination? pairLeaving;
        bool leaveSent, soloPaid;

        void LocalPairRecovery()
        {
            if (PairDesk!=null || game.Sides?.PairPending!=true || !(expedition is ExpeditionHall hall)) return;
            pairNote=hall.RecoverMirrorHost(game.Sides) ? "双影纪念已收录。" : "本机未能核对原票，请检查写入权限或连接原房主。";
            game.Message=pairNote;
            if (!game.Pending) world.LeaveQuay();
            Fence();
        }

        bool BeginPair(bool host)
        {
            if (!PairEnabled || !(expedition is ExpeditionHall hall) || openingExpedition || PracticeActive ||
                hall.Active || world.Party != null || world.TravelOpen || settingsOpen || controls.Paused ||
                !focused || release || UnityEngine.Input.compositionString.Length!=0) return false;
            bool recovery = game.Sides?.PairPending == true;
            if (!recovery && (atlas != AtlasPage.Lobby || !world.PartyEligible || world.AtQuay)) return false;
            hall.Nickname = recovery ? RosterName : lobbyNick;
            hall.RoomName = recovery ? "双影待领" : lobbyRoom;
            try
            {
                if (!hall.OpenMirror(host,lobbyAddress,lobbyPort,game.Sides,
                    TownCanvas.Bytes("Quay/bell_quay_walkmask"),WornLook,PairEnabled))
                { pairNote = hall.Status ?? "未能连接双影馆。"; return false; }
            }
            catch (Exception e) when (e is IOException || e is InvalidOperationException || e is ArgumentException)
            { hall.Close(); pairNote = "摆渡牌不可用，请检查地图。"; return false; }
            if (atlas == AtlasPage.Lobby) SetAtlas(AtlasPage.Closed);
            pairNote = null;
            lobbyHostIPs = host ? hall.AddressHint : "";
            LobbyBackground(true); Fence(); return true;
        }

        void ClearPair()
        {
            pairPanel?.Dispose(); pairPanel=null;
            pairMap?.Dispose(); pairMap=null;
            if (world != null) world.MirrorParty=false;
            pairRun=null; soloPaid=leaveSent=false; pairLeaving=null;
            Array.Clear(pairLooks,0,2);
        }

        void ExitPair(ExpeditionDestination target, string note=null)
        {
            StopExpedition();
            controls.SetPaused(false);
            if (world.LeaveQuay() && target==ExpeditionDestination.Lobby && !game.Pending)
                SetAtlas(AtlasPage.Lobby);
            pairNote=note;
            if (note!=null) game.Message=note;
            Fence();
        }

        void LeavePair(ExpeditionDestination target)
        {
            var side=PairDesk?.Pair;
            var view=side?.View;
            if (side==null || view==null || PairDesk.RecoveryOnly || view.Quay.Phase==QuayPhase.Lobby && view.Ticket!=null)
            { ExitPair(target); return; }
            if (game.Sides.Pending || side.Session?.JournalBlocked==true ||
                view.Quay.Phase==QuayPhase.Settlement && !view.Quay.Settled ||
                side.Detached && view.Frame?.Eligible==true && !soloPaid)
            {
                pairNote="请先确认本席纪念。"; controls.SetPaused(false); Fence(); return;
            }
            if (!side.Host && view.Quay.Phase==QuayPhase.Battle)
            {
                // Pause blocks the transport. Wait for a neutral sample, then send the current ticket once.
                pairLeaving=target; controls.SetPaused(false); Fence(); return;
            }
            side.Return(target,where=>ExitPair(where));
        }

        void PumpPair(float seconds)
        {
            var hall=PairDesk;
            bool menu=settingsOpen || controls.Paused || bindings.IsOpen || openKeys || release && MenuKeys.Held();
            hall.Poll(seconds,focused,menu);
            var side=hall.Pair;
            if (!hall.Active)
            { ExitPair(pairLeaving ?? ExpeditionDestination.Lobby,hall.Status); return; }
            if (side==null || !side.Joined && !side.Detached || side.View==null) return;
            var view=side.View;
            if (view.Quay.Phase==QuayPhase.Closed) { ExitPair(ExpeditionDestination.Lobby); return; }
            if (pairLeaving.HasValue)
            {
                if (view.Quay.Phase!=QuayPhase.Battle) { pairLeaving=null; leaveSent=false; }
                else
                {
                    if (!leaveSent && !side.WaitingRelease) leaveSent=side.Travel(view.Quay.Ticket,QuayCommand.Leave);
                    return;
                }
            }
            if (hall.RecoveryOnly || view.Quay.Phase==QuayPhase.Lobby && view.Outstanding)
            {
                if (!view.Quay.Arrived) side.Travel(view.Quay.Ticket,QuayCommand.Arrived);
                return;
            }
            try
            {
                if (pairMap==null)
                {
                    if (side.WaitingRelease || menu || !focused) return;
                    pairMap=new MirrorMap(side,world,canvas);
                    world.MirrorParty=true;
                    pairLooks[side.LocalSeat]=Appearance;
                    pairLooks[1-side.LocalSeat]=new AppearanceSession().Preview(side.Link.PeerId,
                        RaidBuildWire.Read(side.Link.PeerBuild),game.Service.Catalog,hall.PeerLook);
                    world.MarkDoor(QuayMap.Summit);
                    game.Message="双方准备后，前往南街传送阵。";
                    Fence();
                }
                pairMap.Apply(false,pairPanel!=null);
                if (world.AtQuay && pairPanel==null) pairPanel=new MirrorPairPanel(this);
                if (pairRun!=view.Quay.RunId)
                {
                    if (pairRun!=null) { pairPanel?.Dispose(); pairPanel=world.AtQuay ? new MirrorPairPanel(this) : null; }
                    pairRun=view.Quay.RunId; pairNote=null;
                }
                if (side.Detached && view.Quay.Phase==QuayPhase.Battle)
                {
                    MirrorInput input=default;
                    if (focused && !menu && !release)
                    {
                        keys.Poll();
                        if (keys.IsPressed(Pause)) ExpeditionAction(Pause);
                        else if (keys.IsPressed(Mute)) ExpeditionAction(Mute);
                        else input=new MirrorInput(keys.Axis(MoveLeft,MoveRight),keys.Axis(MoveUp,MoveDown),
                            keys.IsPressed(Interact),keys.IsPressed(BasicAttack));
                        keys.ClearUnconsumed();
                    }
                    side.ContinueAlone(seconds,input);
                    view=side.View;
                }
                if (view.Frame.HasValue && pairPanel!=null) pairPanel.Listen(view.Frame,view.Recent);
            }
            catch (Exception e) when (e is ArgumentException || e is InvalidDataException || e is InvalidOperationException || e is FormatException)
            { ExitPair(ExpeditionDestination.Lobby,"双影馆未能载入，请核对角色与地图。"); }
        }

        void ConfirmPair()
        {
            var side=PairDesk?.Pair;
            if (side==null || side.WaitingRelease || side.Reconnecting) return;
            var result=side.Claim();
            bool ok=result==SideResult.Applied || result==SideResult.AlreadyApplied;
            if (side.Detached && ok) soloPaid=true;
            pairNote=ok ? "双影纪念已收录。" : result==SideResult.Retry ? "暂未写入，请重试。" : "请用原角色连接原房主。";
            Fence();
        }

        bool PairFrame(float seconds)
        {
            if (PairDesk==null && game.Sides?.PairPending!=true) return false;
            if (PreferencesFrame()) return true;
            PairKeys(seconds);
            return true;
        }

        void PairKeys(float seconds)
        {
            bool Down(InputActionId id)=>UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(id));
            var side=PairDesk?.Pair;
            var view=side?.View;
            if (pairLeaving.HasValue) return;
            if (view==null || !side.Joined && !side.Detached || side.WaitingRelease)
            {
                if (PairDesk!=null && Down(Pause)) LeavePair(ExpeditionDestination.Lobby);
                else if (PairDesk==null && Down(Interact) && UnityEngine.Input.compositionString.Length==0) LocalPairRecovery();
                return;
            }
            var q=view.Quay;
            if (q.Phase==QuayPhase.Battle) return; // Only the combat controller polls combat keys.
            if (q.Phase==QuayPhase.Settlement || q.Phase==QuayPhase.Results)
            {
                // P87:ReviewStep
            }
            if (world.TravelOpen) { world.Frame(seconds*1000,false); return; }
            if (Down(Pause))
            {
                if (pairMap==null) LeavePair(ExpeditionDestination.Lobby);
                else if (q.Ready || q.Confirmed || q.Phase==QuayPhase.Loading || q.Vote!=QuayExit.None)
                    world.Party.Choose(QuayCommand.Cancel);
                else ExpeditionAction(Pause);
                return;
            }
            if (Down(Mute)) { ToggleSfx(); return; }
            if (view.Ticket!=null || side.Detached && view.Frame?.Eligible==true && !soloPaid)
            { if (Down(Interact)) ConfirmPair(); return; }
            if (pairMap==null || q.Phase==QuayPhase.Settlement) return;
            bool enter=UnityKeyboardAdapter.IsDown(InputKey.Enter) && keys.Profile.FindOwner(InputKey.Enter)==InputActionId.None;
            if (q.Phase==QuayPhase.Results)
            {
                if (enter && side.Detached) LeavePair(ExpeditionDestination.Town);
                else if (enter) world.Party.Choose(QuayCommand.Home);
                else if (!side.Detached && Down(Retry)) world.Party.Choose(QuayCommand.Retry);
                return;
            }
            if (q.Phase==QuayPhase.Lobby && !q.Ready && enter) world.Party.Choose(QuayCommand.Ready);
            else if (world.AtQuay && world.Quay.CanTouchFerry() && Down(Interact)) pairMap.Apply(true,pairPanel!=null);
            else world.Frame(seconds*1000,false);
        }

        void DrawPair()
        {
            var hall=PairDesk;
            var side=hall?.Pair;
            var view=side?.View;
            if (hall==null)
            {
                Panel(280,172,720,440);
                Label(317,193,650,"双影待领 · 重新核对原席",title);
                Label(317,250,650,PairEnabled ? "请原房主建房，由原队友加入。仅核对旧票，不恢复战斗。" :
                    "演武房尚未开放。原票已保留，请用支持双人演武的版本领取。",body,76);
                if (Button(317,537,632,Key(Interact)+" 本机是原房主 · 直接核对旧票")) { LocalPairRecovery(); return; }
                Label(317,474,649,pairNote ?? game.Message,small,60);
                if (!PairEnabled) return;
                Label(317,340,130,"房主地址");
                lobbyAddress=GUI.TextField(new Rect(451,340,232,44),lobbyAddress,15);
                Label(700,340,90,"端口"); lobbyPort=GUI.TextField(new Rect(794,340,154,44),lobbyPort,5);
                if (Button(317,406,305,"原房主 · 建房")) BeginPair(true);
                if (Button(644,406,305,"原队友 · 加入")) BeginPair(false);
                return;
            }
            if (view==null || !side.Joined && !side.Detached || pairLeaving.HasValue)
            {
                Panel(285,230,710,252);
                Label(324,252,640,pairLeaving.HasValue ? "正在通知房主离队…" : hall.Status ?? "正在核对演武名册…");
                Label(324,300,640,lobbyHostIPs,small,75);
                if (!pairLeaving.HasValue && Button(324,395,628,"取消 · 返回大厅")) LeavePair(ExpeditionDestination.Lobby);
                return;
            }
            var q=view.Quay;
            if (view.Frame.HasValue && pairPanel!=null)
            {
                // P87:DrawReview
                pairPanel.Draw(view.Frame,side.LocalSeat,pairLooks[0],pairLooks[1]);
            }
            if (q.Phase==QuayPhase.Battle)
            {
                if (side.Session?.JournalBlocked==true) Label(325,144,700,"暂时无法保存演武凭据，正在重试。",small);
                if (Button(1050,112,206,"演武菜单")) ExpeditionAction(Pause);
                return;
            }
            if (hall.RecoveryOnly || q.Phase==QuayPhase.Lobby && view.Outstanding ||
                q.Phase==QuayPhase.Settlement || q.Phase==QuayPhase.Results)
            {
                bool eligible=view.Ticket!=null || side.Detached && view.Frame?.Eligible==true && !soloPaid;
                bool results=q.Phase==QuayPhase.Results;
                string note=eligible ? "请确认本席纪念" : view.Outstanding ? "等队友确认双影纪念" :
                    game.Sides.PairPending ? "未找到原票，请重连原房主" : !results ? "已核对原席" :
                    q.Vote!=QuayExit.None ? "等待队友选择" : view.Frame?.Won==true ? "演武完成" : "演武失利";
                Panel(254,209,772,291);
                Label(290,226,700,note,title);
                Label(290,282,700,(pairNote ?? "")+(view.Frame.HasValue ? "    "+Key(BasicAttack)+" 回看" : ""),small,65);
                if (eligible)
                {
                    if (Button(290,353,690,Key(Interact)+" 确认并保存",true)) ConfirmPair();
                }
                else if (results && !side.Detached)
                {
                    if (q.Vote!=QuayExit.None)
                    { if (Button(290,353,690,"撤回选择")) world.Party.Choose(QuayCommand.Cancel); }
                    else
                    {
                        if (Button(290,353,338,Key(Retry)+" 再战")) world.Party.Choose(QuayCommand.Retry);
                        if (Button(642,353,338,"一起回镇")) world.Party.Choose(QuayCommand.Home);
                    }
                }
                if (q.Phase==QuayPhase.Lobby || !eligible)
                    if (Button(290,423,690,"离队 · 回镇")) LeavePair(ExpeditionDestination.Town);
                return;
            }
            if (pairMap==null) return;
            string hint=q.Phase==QuayPhase.Loading || !q.Arrived || !q.PartnerArrived ? "两端换图中…" :
                q.Confirmed ? "已确认 · 等队友" : world.AtQuay ? "在摆渡牌分别确认" :
                !q.Ready ? "请准备" : !q.PartnerReady ? "等待队友准备" : "前往南街传送阵";
            Panel(18,14,1244,65);
            Label(34,24,640,$"双影馆 · {side.LocalSeat+1} 席   {hint}");
            if (q.Phase==QuayPhase.Lobby && !q.Ready)
            { if (Button(694,21,240,"准备",true)) world.Party.Choose(QuayCommand.Ready); }
            else if (q.Ready || q.Confirmed || q.Phase==QuayPhase.Loading || q.Vote!=QuayExit.None)
            { if (Button(694,21,240,"取消确认")) world.Party.Choose(QuayCommand.Cancel); }
            if (Button(951,21,290,"离队 · 回大厅")) { LeavePair(ExpeditionDestination.Lobby); return; }
            if (!world.Party.MayWalk) return;
            if (world.AtQuay) FerrySignHud();
            Panel(18,632,1244,74);
            Label(40,644,660,game.Message,small,54);
            if (world.AtQuay && world.Quay.CanTouchFerry())
            {
                if (q.InCircle && !q.Confirmed && Button(726,644,503,Key(Interact)+" 摆渡牌 · 确认演武",true)) pairMap.Apply(true,pairPanel!=null);
            }
            else if (world.Near=="south_ring" || world.Near=="home_ring")
            { if (Button(726,644,503,Key(Interact)+(world.AtQuay?" 一起回镇":" 前往候钟埠"))) TouchSite(); }
        }
    }
}
