using System;
using System.Globalization;

namespace DnfPixel.Adventure
{
    // One transport connection represents one two-seat room. Only the host
    // publishes seat changes and starts/ends a fight; clients submit requests.
    internal sealed class LobbySession : IDisposable
    {
        const string Prefix = "L|1|";
        readonly LanPeer peer = new LanPeer();
        readonly Action<bool> changeBattle;
        readonly Action<string> battlePacket;
        bool greeting, waitingForReady, desiredReady, leavingBattle;
        float waitTime;

        internal bool Active { get; private set; }
        internal bool Host { get; private set; }
        internal bool Joined { get; private set; }
        internal bool Fighting { get; private set; }
        internal bool HostReady { get; private set; }
        internal bool GuestReady { get; private set; }
        internal bool Ready => Host ? HostReady : GuestReady;
        internal bool CanToggle => Joined && !Fighting && !waitingForReady;
        internal bool CanStart => Host && Joined && !Fighting && HostReady && GuestReady;
        internal string Room { get; private set; }
        internal string HostName { get; private set; }
        internal string GuestName { get; private set; }
        internal string Message { get; private set; }
        internal int Port => peer.Port;

        internal LobbySession(Action<bool> changeBattle, Action<string> battlePacket)
        {
            this.changeBattle = changeBattle;
            this.battlePacket = battlePacket;
        }

        // No rich text or separators in visible labels. Lengths are in UTF-16
        // code units, matching the text fields and the other party's parser.
        internal static bool LabelValid(string value, int max)
        {
            if (string.IsNullOrWhiteSpace(value) || value.Length > max || value.Trim() != value) return false;
            bool readable = false;
            foreach (char c in value)
            {
                if (char.IsLetterOrDigit(c)) readable = true;
                else if (" -_·".IndexOf(c) < 0) return false;
            }
            return readable;
        }

        internal void Open(bool host, string nickname, string room, string address, string portText,
            string bindAddress = "0.0.0.0")
        {
            if (Active) return;
            nickname = nickname?.Trim();
            room = room?.Trim();
            if (!LabelValid(nickname, 12)) { Message = "昵称须为 1–12 字，可用汉字、字母、数字、空格、-、_、·。"; return; }
            if (host && !LabelValid(room, 16)) { Message = "房名须为 1–16 字，可用汉字、字母、数字、空格、-、_、·。"; return; }
            if (!int.TryParse(portText, NumberStyles.None, CultureInfo.InvariantCulture, out int port) || port < 1024 || port > 65535)
            { Message = "端口请填写 1024–65535 间的整数，双方须相同。"; return; }
            if (!host && string.IsNullOrWhiteSpace(address)) { Message = "请填写房主提供的局域网 IPv4 地址。"; return; }
            Host = host;
            HostName = host ? nickname : null;
            GuestName = host ? null : nickname;
            Room = host ? room : null;
            Active = host ? peer.Host(port, bindAddress) : peer.Join(address.Trim(), port);
            if (!Active) { Disconnect(ErrorOr("连接失败，请检查地址和端口后重试。")); return; }
            Message = host ? "等待队友加入。把地址和端口告诉同一局域网内的队友。" : "正在连接房主…";
        }

        string ErrorOr(string fallback) => string.IsNullOrEmpty(peer.Error) ? fallback : peer.Error;
        internal void Disconnect(string reason)
        {
            peer.Close();
            Active = Joined = greeting = false;
            waitTime = 0;
            ResetSeats();
            Message = reason;
        }

        void ResetSeats()
        {
            HostReady = GuestReady = waitingForReady = leavingBattle = false;
            if (!Fighting) return;
            Fighting = false;
            changeBattle(false);
        }

        internal void Tick(float seconds)
        {
            if (!Active) return;
            peer.Tick();
            if (!peer.Connected)
            {
                if (!peer.Listening && !peer.Connecting)
                    Disconnect(ErrorOr(Host ? "队友已离开，请重新建房。" : "房间已关闭，请重新连接。"));
                return;
            }
            if (!greeting)
            {
                greeting = true;
                Message = "已连接，正在确认队友…";
                if (!Host && !Send(Prefix + "hello|" + GuestName)) return;
            }
            for (int i = 0; i < 128 && Active && peer.TryReceive(out string text); i++)
                Receive(text);
            if (!Active || (Joined && !waitingForReady && !leavingBattle)) return;
            waitTime += Math.Max(0, seconds);
            if (waitTime > 10) Disconnect("队友没有响应，请确认游戏版本相同，再重新连接。");
        }

        bool Send(string text)
        {
            if (peer.Send(text)) return true;
            Disconnect(ErrorOr("消息未能送达，请重新连接。"));
            return false;
        }

        internal void SendDuel(string text)
        {
            if (Fighting && !leavingBattle && text != null && text.StartsWith("D|", StringComparison.Ordinal)) Send(text);
        }

        internal void Toggle()
        {
            if (!CanToggle) return;
            if (Host)
            {
                HostReady = !HostReady;
                PublishSeats();
            }
            else
            {
                desiredReady = !GuestReady;
                waitingForReady = true;
                waitTime = 0;
                Send(Prefix + (desiredReady ? "ready|1" : "ready|0"));
            }
        }

        void PublishSeats()
        {
            Send(Prefix + "seats|" + (HostReady ? "1" : "0") + (GuestReady ? "1" : "0"));
        }

        internal void Start()
        {
            if (CanStart && Send(Prefix + "start")) BeginBattle();
        }

        void BeginBattle()
        {
            Fighting = true;
            waitingForReady = false;
            changeBattle(true);
        }

        internal void Return()
        {
            if (!Fighting || leavingBattle) return;
            if (Host)
            {
                if (Send(Prefix + "back")) ResetSeats();
            }
            else
            {
                leavingBattle = true;
                waitTime = 0;
                Send(Prefix + "leave");
            }
        }

        void Receive(string text)
        {
            if (text.StartsWith("D|", StringComparison.Ordinal))
            {
                // Ignore any final in-flight frames after a return to the hall.
                if (Fighting && !leavingBattle) battlePacket(text);
                return;
            }
            if (!text.StartsWith(Prefix, StringComparison.Ordinal) || text.Length > 80)
            { Disconnect("联机版本不匹配，请确认双方使用相同的游戏版本。"); return; }
            string body = text.Substring(Prefix.Length);
            if (!Joined)
            {
                string[] fields = body.Split('|');
                if (Host && fields.Length == 2 && fields[0] == "hello" && LabelValid(fields[1], 12))
                {
                    GuestName = fields[1];
                    if (!Send(Prefix + "welcome|" + HostName + "|" + Room)) return;
                }
                else if (!Host && fields.Length == 3 && fields[0] == "welcome" && LabelValid(fields[1], 12) && LabelValid(fields[2], 16))
                {
                    HostName = fields[1];
                    Room = fields[2];
                }
                else { Disconnect("无法确认房间和队友，请重新连接。"); return; }
                Joined = true;
                Message = null;
                return;
            }
            if (Host)
            {
                if (body == "leave") Return();
                // The host's start wins if a cancellation crossed it in transit.
                else if (!Fighting && (body == "ready|0" || body == "ready|1"))
                {
                    GuestReady = body == "ready|1";
                    PublishSeats();
                }
            }
            else if (Fighting)
            {
                if (body == "back") ResetSeats();
            }
            else if (body == "seats|00" || body == "seats|01" || body == "seats|10" || body == "seats|11")
            {
                HostReady = body[6] == '1';
                GuestReady = body[7] == '1';
                if (GuestReady == desiredReady) waitingForReady = false;
            }
            else if (body == "start" && HostReady && GuestReady) BeginBattle();
        }

        public void Dispose()
        {
            Disconnect(null);
            peer.Dispose();
        }
    }
}
