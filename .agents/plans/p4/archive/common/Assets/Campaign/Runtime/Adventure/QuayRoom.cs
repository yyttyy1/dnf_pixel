using System;
using DnfPixel.Expedition;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Expedition
{
    // J30 supplies the transport-facing object. All seats here are character seats, never connection indices.
    internal interface IQuayRoom
    {
        ExpeditionSeat Seat { get; }
        string Status { get; }
        bool Active { get; }
        void Open(bool host,string address,string port);
        void Poll(float seconds, bool focused, bool menu);
        bool Read(out QuaySnapshot snapshot);
        void Send(QuayTicket ticket, QuayCommand command);
        void Close();
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        IQuayRoom expedition;
        ExpeditionOwner expeditionOwner;
        bool openingExpedition;
        void ConfigureExpedition(string root,byte[] raw,string bind = "0.0.0.0") =>
            BindExpedition(new ExpeditionHall(root,raw,config,game.Service,keys,ExpeditionAction,bind),null);

        void ExpeditionAction(InputActionId action)
        {
            if (action == InputActionId.Pause) { controls.SetPaused(true); EnterPause(); }
            else if (action == InputActionId.Mute) ToggleSfx();
            else if (action == InputActionId.Interact) ConfirmExpedition();
            else if (action == InputActionId.Retry && expedition?.Seat?.View?.Quay.Phase == QuayPhase.Results)
                world.Party?.Choose(QuayCommand.Retry);
        }

        void ReturnExpedition(ExpeditionDestination destination)
        {
            void Navigate(ExpeditionDestination target)
            {
                StopExpedition();
                controls.SetPaused(false);
                if (world.LeaveQuay() && target == ExpeditionDestination.Lobby) SetAtlas(AtlasPage.Lobby);
                Fence();
            }
            if (expedition?.Seat == null) Navigate(destination);
            else expedition.Seat.Return(destination,Navigate);
        }

        bool HasCarry => expedition?.Seat?.View?.Undelivered != null;
        void RecoverExpedition()
        {
            var seat = expedition?.Seat;
            if (seat?.View == null) return;
            bool sent = seat.View.Recover(seat.Link,game.Service,expeditionOwner,seat.Authority);
            game.Message = sent ? "上次战果已保存，可在镇志重读。" : "未能确认，请检查存档并重试。";
            Fence();
        }
        internal void BindExpedition(IQuayRoom room, ExpeditionOwner owner)
        {
            StopExpedition();
            expeditionOwner = owner;
            expedition = room;
        }
        bool ConfirmExpedition()
        {
            var seat = expedition?.Seat;
            var view = seat?.View;
            if (view == null || view.Quay.Phase != QuayPhase.Settlement || view.Quay.Settled ||
                !view.Quay.Arrived || seat.Link.WaitingRelease || !seat.Link.Joined) return false;
            var result = view.Claim(seat.Link,game.Service,expeditionOwner,seat.Authority);
            bool sent = view.Confirm(seat.Link,game.Service,result);
            game.Message = sent ? "战果已保存，等待双方确认。" : "暂未确认，请检查本地存档后再试。";
            Fence(); return sent;
        }
        bool HasExpedition => expedition != null && !PracticeActive;
        bool CanOfferExpedition => HasExpedition && world.Party == null && !world.AtQuay;
        bool BeginExpedition(bool host)
        {
            if (!CanOfferExpedition || openingExpedition || !world.PartyEligible || world.TravelOpen ||
                atlas != AtlasPage.Lobby || settingsOpen || !focused || release || UnityEngine.Input.compositionString.Length != 0) return false;
            if (expedition is ExpeditionHall lobby) { lobby.Nickname = lobbyNick; lobby.RoomName = lobbyRoom; }
            expedition.Open(host,lobbyAddress,lobbyPort);
            if (expedition is ExpeditionHall hall) expeditionOwner = hall.Owner;
            openingExpedition = expedition.Active;
            if (openingExpedition)
            {
                lobbyHostIPs = host && expedition is ExpeditionHall hosting ? hosting.AddressHint : "";
                LobbyBackground(true); Fence();
            }
            return openingExpedition;
        }
        void StopExpedition()
        {
            if (expedition == null) return;
            openingExpedition = false;
            world?.Party?.Dispose();
            expedition.Close();
            if (!PracticeActive) LobbyBackground(false);
        }
        // Must run before menus and pause, including on frames without local input.
        void PumpExpedition(float seconds)
        {
            if (expedition == null || !openingExpedition && world.Party == null) return;
            expedition.Poll(seconds,focused,settingsOpen || controls.Paused || bindings.IsOpen || openKeys || release && MenuKeys.Held());
            if (!expedition.Active)
            {
                if (world.Party != null && expedition is ExpeditionHall) ReturnExpedition(ExpeditionDestination.Lobby);
                else StopExpedition();
                return;
            }
            if (!expedition.Read(out var snap)) return;
            if (snap.Phase == QuayPhase.Closed) { StopExpedition(); return; }
            if (openingExpedition)
            {
                if (atlas != AtlasPage.Lobby || !world.PartyEligible) { StopExpedition(); return; }
                openingExpedition = false;
                if (JoinExpedition(snap.Ticket,expedition.Send) == null) { StopExpedition(); return; }
                world.MarkDoor(QuayMap.Summit);
                LobbyBackground(true);
            }
            if (!world.Party.Apply(snap) && snap.Connected)
                game.Message = "地图未就绪，等待重试。也可退出队伍。";
        }

        void RingLobby()
        {
            if (world.Prompt != QuayMap.South || !CanOfferExpedition || !world.PartyEligible) return;
            world.Decide(false);
            if (!world.TravelOpen) SetAtlas(AtlasPage.Lobby);
        }

        bool ExpeditionKeys()
        {
            if (world.Party == null || !focused || world.TravelOpen || controls.Paused || settingsOpen ||
                release || UnityEngine.Input.compositionString.Length != 0) return false;
            var s = world.Party.View;
            if (HasCarry)
            {
                if (UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Interact))) RecoverExpedition();
                else if (UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Pause))) ExpeditionAction(InputActionId.Pause);
                return true;
            }
            if (UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Pause)) &&
                (expedition.Seat.Link.Reconnecting || s.Phase == QuayPhase.Settlement || s.Phase == QuayPhase.Results && s.Vote == QuayExit.None))
            { ExpeditionAction(InputActionId.Pause); return true; }
            if (s.Phase == QuayPhase.Battle) return false;
            if (s.Phase == QuayPhase.Settlement)
                return UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Interact)) && ConfirmExpedition();
            if (UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Pause)))
            {
                if (s.Phase == QuayPhase.Loading || s.Confirmed || s.Ready || s.Vote != QuayExit.None)
                    world.Party.Choose(QuayCommand.Cancel);
                else if (s.Phase==QuayPhase.Quay && !s.Confirmed || s.Phase==QuayPhase.Lobby && !s.Ready)
                    return false;
                else world.Party.Choose(QuayCommand.Leave);
            }
            else if (UnityKeyboardAdapter.IsDown(InputKey.Enter) && keys.Profile.FindOwner(InputKey.Enter)==InputActionId.None)
            {
                if (s.Phase == QuayPhase.Lobby && !s.Ready) world.Party.Choose(QuayCommand.Ready);
                else if (s.Phase == QuayPhase.Results) world.Party.Choose(QuayCommand.Home);
                else return false;
            }
            else if (s.Phase==QuayPhase.Results && !s.MustReturn && UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(InputActionId.Retry)))
                world.Party.Choose(QuayCommand.Retry);
            else return false;
            Fence(); return true;
        }
    }
}
