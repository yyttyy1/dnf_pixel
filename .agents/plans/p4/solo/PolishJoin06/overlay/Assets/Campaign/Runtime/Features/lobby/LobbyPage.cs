using System;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        LobbySession lobbySession;
        bool PracticeActive => lobbySession?.Active == true || lobbyDuel != null;
        CoopDuel lobbyDuel;
        bool? lobbyPriorBackground;
        string lobbyNick, lobbyRoom = "暮铃远征队", lobbyAddress = "", lobbyHostIPs;
        string lobbyPort = LanPeer.DefaultPort.ToString();
        GUIStyle lobbyField, lobbyHead, lobbyText, lobbyHint, lobbyAction;
        static readonly string[] LobbyFields = { "LobbyNick", "LobbyPort", "LobbyRoom", "LobbyAddress" };

        void CloseLobby()
        {
            lobbySession?.Dispose();
            lobbySession = null;
            lobbyDuel = null;
            lobbyNick = null;
            LobbyBackground(false);
        }

        // Keep heartbeats and authoritative ticks alive when a player tabs out.
        // Restore the previous single-player behavior as soon as the room ends.
        void LobbyBackground(bool active)
        {
            if (active == lobbyPriorBackground.HasValue) return;
            if (active)
            {
                lobbyPriorBackground = Application.runInBackground;
                Application.runInBackground = true;
            }
            else
            {
                Application.runInBackground = lobbyPriorBackground.Value;
                lobbyPriorBackground = null;
            }
        }

        void LobbyFight(bool playing)
        {
            lobbyDuel = playing ? new CoopDuel(lobbySession.Host, lobbySession.SendDuel, keys, font) : null;
        }

        void LeaveLobbyRoom()
        {
            lobbySession.Disconnect("已离开房间，可重新连接。");
            LobbyBackground(false);
            Fence();
        }

        void OpenLobbySettings()
        {
            clearAtlasFocus=true;
            OpenPreferences();
        }

        void TickLobby(bool allowInput)
        {
            var room = lobbySession;
            if (room == null) return;
            bool wasActive = room.Active, wasFighting = room.Fighting;
            room.Tick(Time.unscaledDeltaTime);
            LobbyBackground(room.Active || openingExpedition);
            // A remote return or disconnect must not consume the same key on the new page.
            if (wasActive != room.Active || wasFighting != room.Fighting) { Fence(); return; }
            allowInput &= focused && UnityEngine.Input.compositionString.Length == 0;
            if (allowInput && UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F1)))
            {
                OpenLobbySettings();
                allowInput=false; // Still advance the duel and send neutral input this frame.
            }
            if (allowInput && UnityKeyboardAdapter.IsDown(InputKey.Escape))
            {
                if (openingExpedition) { StopExpedition(); Fence(); }
                else if (room.Fighting) { room.Return(); Fence(); }
                else if (room.Active) LeaveLobbyRoom();
                else SetAtlas(AtlasPage.Closed);
                return;
            }
            if (lobbyDuel != null)
            {
                lobbyDuel.Tick(Time.unscaledDeltaTime, allowInput);
                if (lobbyDuel != null && lobbyDuel.ExitRequested) { room.Return(); Fence(); }
                return;
            }
            if (!allowInput || !UnityKeyboardAdapter.IsDown(InputKey.Enter)) return;
            bool shift = UnityKeyboardAdapter.IsHeld(InputKey.LeftShift) || UnityKeyboardAdapter.IsHeld(InputKey.RightShift);
            if (!room.Active && CanOfferExpedition) BeginExpedition(!shift);
            else if (!room.Active) LobbyConnect(!shift);
            else if (shift && room.CanStart) { room.Start(); Fence(); }
            else if (!shift && room.CanToggle) room.Toggle();
        }

        void LobbyConnect(bool host)
        {
            lobbySession.Open(host, lobbyNick, lobbyRoom, lobbyAddress, lobbyPort);
            if (!lobbySession.Active) return;
            Fence();
            LobbyBackground(true);
            if (host)
            {
                string[] addresses = LanPeer.LocalAddresses();
                lobbyHostIPs = addresses.Length == 0 ? "未找到局域网地址。同机测试可填 127.0.0.1。" :
                    string.Join("    /    ", addresses, 0, Math.Min(4, addresses.Length));
            }
        }

        bool LobbyButton(Rect rect, string caption, bool primary = false, bool enabled = true)
        {
            var bg = GUI.backgroundColor;
            bool before = GUI.enabled;
            GUI.enabled = before && enabled;
            GUI.backgroundColor = primary ? new Color(1f,.75f,.35f) : new Color(.53f,.75f,.84f);
            bool pressed = UiCaption.Button(rect, caption, lobbyAction);
            GUI.backgroundColor = bg;
            GUI.enabled = before;
            if (pressed) GUI.FocusControl(null);
            return pressed;
        }

        void LobbySetup()
        {
            var e = Event.current;
            string focus = null;
            if (e.type == EventType.KeyDown && UnityKeyboardAdapter.FromKeyCode(e.keyCode) == InputKey.Tab &&
                UnityEngine.Input.compositionString.Length == 0 && !release)
            {
                int index = Array.IndexOf(LobbyFields, GUI.GetNameOfFocusedControl());
                if (index < 0 && e.shift) index = 0;
                focus = LobbyFields[(index + (e.shift ? -1 : 1) + LobbyFields.Length) % LobbyFields.Length];
                e.Use();
            }
            Label(24, 66, 100, "昵称", lobbyText);
            GUI.SetNextControlName(LobbyFields[0]);
            lobbyNick = GUI.TextField(new Rect(88, 66, 282, 42), lobbyNick, 12, lobbyField);
            Label(391, 66, 76, "端口", lobbyText);
            GUI.SetNextControlName(LobbyFields[1]);
            lobbyPort = GUI.TextField(new Rect(455, 66, 110, 42), lobbyPort, 5, lobbyField);
            Label(585, 66, 300, "双方端口一致，Tab 切换输入框", lobbyHint);

            Panel(20, 130, 420, 222);
            Panel(460, 130, 420, 222);
            Label(40, 140, 370, "我是房主   /   房间名", lobbyText);
            Label(480, 140, 370, "我是队友   /   房主 IPv4 地址", lobbyText);
            GUI.SetNextControlName(LobbyFields[2]);
            lobbyRoom = GUI.TextField(new Rect(40, 185, 380, 42), lobbyRoom, 16, lobbyField);
            GUI.SetNextControlName(LobbyFields[3]);
            lobbyAddress = GUI.TextField(new Rect(480, 185, 380, 42), lobbyAddress, 15, lobbyField);
            if (focus != null) GUI.FocusControl(focus);
            Label(40, 232, 380, "建好后把地址和端口告诉队友。", lobbyHint);
            Label(480, 232, 380, "填房主提供的地址，例如 192.168.1.6。", lobbyHint);
            if (CanOfferExpedition) { ExpeditionLobby(); return; }
            if (LobbyButton(new Rect(40, 283, 380, 50), "创建双人房    Enter", true)) LobbyConnect(true);
            if (LobbyButton(new Rect(480, 283, 380, 50), "加入房间    Shift + Enter")) LobbyConnect(false);
            Label(24, 362, 852, lobbySession.Message ?? "同一局域网直接连接。房主先建房，再由队友加入。", lobbyText);
            Label(24, 403, 852, "双剑士练习，不消耗材料、不结算奖励。离开此页会断开连接。", lobbyHint);
        }

        void LobbySeat(int x, bool hostSeat, string name, bool ready)
        {
            Panel(x, 130, 420, 138);
            bool mine = hostSeat == lobbySession.Host;
            Label(x + 20, 140, 381, (hostSeat ? "01   房主" : "02   队友") + (mine ? "   /   你" : ""), lobbyHint);
            Label(x + 20, 189, 286, name ?? "等待加入…", lobbyText);
            if (name != null) Label(x + 315, 189, 100, ready ? "已准备" : "未准备", ready ? lobbyHint : lobbyText);
        }

        void LobbyHall()
        {
            var room = lobbySession;
            Label(24, 63, 852, (room.Room ?? "正在加入") + "     ·     " + (room.Joined ? "2 / 2" : "1 / 2"), lobbyHead);
            LobbySeat(20, true, room.HostName, room.HostReady);
            LobbySeat(460, false, room.GuestName, room.GuestReady);
            if (!room.Joined)
            {
                Label(24, 275, 852, room.Message, lobbyText);
                if (room.Host) Label(24, 318, 852, "端口 " + room.Port + "    ·    " + lobbyHostIPs, lobbyHint);
            }
            else
            {
                Label(24, 275, 852, room.CanStart ? "双方已准备，房主可开始。" :
                    room.Ready ? "已准备，等待队友或房主开始。" : "请双方准备，随后由房主开始。", lobbyText);
                Label(24, 318, 852, "跨过红线，分站两座钟台破盾，一起夹击核心。离开此页会断开连接。", lobbyHint);
                if (LobbyButton(new Rect(22, 377, 251, 52), (room.Ready ? "取消准备" : "准备") + "    Enter", !room.Ready, room.CanToggle)) room.Toggle();
                if (room.Host && LobbyButton(new Rect(290, 377, 333, 52), "开始合作战    Shift + Enter", true, room.CanStart))
                { room.Start(); Fence(); }
            }
            if (LobbyButton(new Rect(658, 377, 220, 52), room.Host ? "关闭房间" : "离开房间"))
            {
                LeaveLobbyRoom();
            }
        }

        void DrawLobby(Rect area)
        {
            if (lobbySession == null)
            {
                lobbySession = new LobbySession(LobbyFight, packet => lobbyDuel?.Receive(packet));
                lobbyNick = RosterName;
            }
            if (lobbyDuel != null) { lobbyDuel.Draw(area); return; }
            if (lobbyField == null)
            {
                lobbyHead = Style(26, Gold);
                lobbyText = Style(21, Ivory);
                lobbyHint = Style(18, Jade);
                lobbyAction = new GUIStyle(GUI.skin.button) { font = font, fontSize = 20, wordWrap = false,
                    contentOffset = new Vector2(0, -TownFrames.ButtonTextLift(20)) };
                lobbyField = new GUIStyle(GUI.skin.textField) { font = font, fontSize = 21,
                    alignment = TextAnchor.MiddleLeft, richText = false, padding = new RectOffset(10, 8, 3, 3) };
            }
            Label(24, 6, 852, CanOfferExpedition ? "双钟远征   /   正式挑战" : "双钟练习   /   不发放奖励", lobbyHead, 50);
            if (!lobbySession.Active) LobbySetup();
            else LobbyHall();
        }
    }
}
