using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Text;

namespace DnfPixel.Adventure
{
    // One connection, driven from the game thread. The lobby owns the protocol and identity.
    public sealed class LanPeer : IDisposable
    {
        public const int DefaultPort = 27961;
        const string JoinFailed = "无法连接房主，房间可能已满或已关闭。请核对地址与端口后重试。";
        public const int MaxBytes = 16384;
        const int MaxPending = 256, QueueBytes = 256 * 1024;
        const int HeartbeatMs = 2000, TimeoutMs = 12000, ConnectMs = 6000;
        static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        readonly Stopwatch clock = Stopwatch.StartNew();
        readonly Queue<string> received = new Queue<string>();
        readonly Queue<byte[]> outgoing = new Queue<byte[]>();
        readonly byte[] buffer = new byte[MaxBytes * 2];
        Socket listener, socket;
        IAsyncResult connecting;
        int offset, queuedBytes, receivedBytes, buffered;
        long started, lastSent, lastReceived;

        public bool Connected => socket != null && !Connecting;
        public bool Connecting => connecting != null;
        public bool Listening => listener != null;
        public bool IsHost { get; private set; }
        public int Port { get; private set; }
        public string Error { get; private set; } = "";
        public string Status => Error.Length > 0 ? Error : Listening ? "等待队友加入" :
            Connecting ? "正在连接房主" : Connected ? "已连接" : "未连接";

        static bool Local(IPAddress ip)
        {
            if (ip.AddressFamily != AddressFamily.InterNetwork) return false;
            var octets = ip.GetAddressBytes();
            return octets[0] == 127 || octets[0] == 10 ||
                (octets[0] == 192 && octets[1] == 168) ||
                (octets[0] == 172 && octets[1] >= 16 && octets[1] <= 31) ||
                (octets[0] == 169 && octets[1] == 254);
        }

        public static string[] LocalAddresses()
        {
            var result = new List<string>();
            try
            {
                foreach (var adapter in NetworkInterface.GetAllNetworkInterfaces())
                {
                    if (adapter.OperationalStatus != OperationalStatus.Up) continue;
                    foreach (var entry in adapter.GetIPProperties().UnicastAddresses)
                    {
                        var ip = entry.Address;
                        if (Local(ip) && !IPAddress.IsLoopback(ip) && !result.Contains(ip.ToString()))
                            result.Add(ip.ToString());
                    }
                }
            }
            catch (Exception e) when (e is NetworkInformationException || e is NotSupportedException ||
                e is NotImplementedException || e is SocketException) { /* Address hints are optional. */ }
            return result.ToArray();
        }

        static bool Parse(string address, bool allowAny, out IPAddress ip)
        {
            address = address?.Trim();
            if (string.Equals(address, "localhost", StringComparison.OrdinalIgnoreCase)) address = "127.0.0.1";
            return IPAddress.TryParse(address, out ip) && ip.ToString() == address &&
                (Local(ip) || (allowAny && ip.Equals(IPAddress.Any)));
        }

        public bool Host(int port, string bindAddress = "0.0.0.0")
        {
            Close();
            if (port < 0 || port > 65535) return Fail("端口无效");
            if (!Parse(bindAddress, true, out var ip)) return Fail("请选择本机局域网 IPv4 地址");
            try
            {
                listener = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                listener.ExclusiveAddressUse = true;
                listener.Blocking = false;
                listener.Bind(new IPEndPoint(ip, port));
                listener.Listen(1);
                Port = ((IPEndPoint)listener.LocalEndPoint).Port;
                IsHost = true;
                return true;
            }
            catch (SocketException e) { return Fail(e.SocketErrorCode == SocketError.AddressAlreadyInUse ?
                "端口已被占用，请换个端口" : "创建房间失败，请检查地址与端口"); }
        }

        public bool Join(string address, int port)
        {
            Close();
            if (port <= 0 || port > 65535) return Fail("端口无效");
            if (!Parse(address, false, out var ip)) return Fail("请填写房主的局域网 IPv4 地址");
            try
            {
                socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                Port = port;
                started = clock.ElapsedMilliseconds;
                connecting = socket.BeginConnect(ip, port, null, null);
                return true;
            }
            catch (SocketException) { return Fail(JoinFailed); }
        }

        void Open()
        {
            socket.NoDelay = true;
            socket.Blocking = false;
            lastSent = lastReceived = clock.ElapsedMilliseconds;
        }

        public void Tick()
        {
            try
            {
                if (Listening)
                {
                    if (!listener.Poll(0, SelectMode.SelectRead)) return;
                    socket = listener.Accept();
                    if (!Local(((IPEndPoint)socket.RemoteEndPoint).Address))
                    {
                        socket.Close();
                        socket = null;
                        return;
                    }
                    listener.Close();
                    listener = null;
                    Open();
                }
                else if (Connecting)
                {
                    if (!connecting.IsCompleted)
                    {
                        if (clock.ElapsedMilliseconds - started > ConnectMs) Fail("连接超时，请检查房主地址与端口");
                        return;
                    }
                    socket.EndConnect(connecting);
                    connecting = null;
                    Open();
                }
                if (!Connected) return;
                Receive();
                if (!Connected) return;
                long now = clock.ElapsedMilliseconds;
                if (now - lastReceived >= TimeoutMs) { Fail("队友连接超时，请重新组队"); return; }
                if (outgoing.Count == 0 && now - lastSent >= HeartbeatMs) Enqueue(new byte[2]);
                Flush();
            }
            catch (SocketException) { Fail(Connecting ? JoinFailed : "队友连接已中断，请重新组队。"); }
            catch (DecoderFallbackException) { Fail("收到无效的联机消息"); }
        }

        // Two network-order bytes give payload length. Zero is reserved for transport heartbeat.
        public bool Send(string text)
        {
            if (!Connected || string.IsNullOrEmpty(text) || text.Length > MaxBytes) return false;
            try
            {
                var size = Utf8.GetByteCount(text);
                if (size > MaxBytes) return false;
                if (outgoing.Count >= MaxPending || queuedBytes + size + 2 > QueueBytes)
                    return Fail("队友接收过慢，请重新组队");
                var frame = new byte[size + 2];
                frame[0] = (byte)(size >> 8);
                frame[1] = (byte)(size & 255);
                Utf8.GetBytes(text, 0, text.Length, frame, 2);
                Enqueue(frame);
                Flush();
                return Connected;
            }
            catch (EncoderFallbackException) { return false; }
            catch (SocketException) { return Fail("队友连接已中断"); }
        }

        void Enqueue(byte[] frame)
        {
            outgoing.Enqueue(frame);
            queuedBytes += frame.Length;
        }

        void Flush()
        {
            while (outgoing.Count > 0)
            {
                var frame = outgoing.Peek();
                int n = socket.Send(frame, offset, frame.Length - offset, SocketFlags.None, out var error);
                if (error == SocketError.WouldBlock) return;
                if (error != SocketError.Success || n <= 0) { Fail("联机消息发送失败"); return; }
                offset += n;
                lastSent = clock.ElapsedMilliseconds;
                if (offset < frame.Length) return;
                queuedBytes -= frame.Length;
                outgoing.Dequeue();
                offset = 0;
            }
        }

        void Receive()
        {
            // Bound each update; preserve partial frames and let the lobby read a farewell before EOF.
            for (int pass = 0; pass < 4 && socket.Poll(0, SelectMode.SelectRead); pass++)
            {
                int n = socket.Receive(buffer, buffered, buffer.Length - buffered, SocketFlags.None, out var error);
                if (error == SocketError.WouldBlock) return;
                if (error != SocketError.Success || n <= 0)
                {
                    if (received.Count == 0) Fail(IsHost ? "队友已离开房间" : "房主已关闭房间");
                    return;
                }
                buffered += n;
                int cursor = 0;
                while (buffered - cursor >= 2)
                {
                    int size = (buffer[cursor] << 8) | buffer[cursor + 1];
                    if (size > MaxBytes) { Fail("收到过长的联机消息"); return; }
                    if (buffered - cursor < size + 2) break;
                    if (size > 0)
                    {
                        if (received.Count >= MaxPending || receivedBytes + size > QueueBytes)
                        { Fail("联机消息过多，请重新组队"); return; }
                        received.Enqueue(Utf8.GetString(buffer, cursor + 2, size));
                        receivedBytes += size;
                    }
                    cursor += 2 + size;
                    lastReceived = clock.ElapsedMilliseconds;
                }
                buffered -= cursor;
                if (buffered != 0 && cursor > 0) Buffer.BlockCopy(buffer, cursor, buffer, 0, buffered);
            }
        }

        public bool TryReceive(out string text)
        {
            if (received.Count == 0) { text = null; return false; }
            text = received.Dequeue();
            receivedBytes -= Utf8.GetByteCount(text);
            return true;
        }

        bool Fail(string message)
        {
            Close();
            Error = message;
            return false;
        }

        public void Close()
        {
            socket?.Close();
            listener?.Close();
            listener = socket = null;
            connecting = null;
            IsHost = false;
            Port = offset = queuedBytes = receivedBytes = buffered = 0;
            received.Clear();
            outgoing.Clear();
            Error = "";
        }

        public void Dispose() => Close();
    }
}
