using System;
using System.Collections.Generic;
using DnfPixel.Adventure;

namespace DnfPixel.Expedition
{
    // A single formal two-seat room. Drive on the game thread with unscaled seconds.
    // The host owns the rules. No opponent profile, preferences or rewards are written here.
    public sealed partial class ExpeditionLink : IDisposable
    {
        public const int Hz = 120, SnapshotTicks = 6, GraceMs = 15000;
        public const int MaxBuildBytes = 10000, MaxSnapshotBytes = 11000, MaxCommandBytes = 1024;
        LanPeer peer = new LanPeer();
        readonly string version, rules, build;
        readonly int keyMask, tapMask;
        readonly HashSet<string> runs = new HashSet<string>(StringComparer.Ordinal);
        string address, session = "", acknowledgedRun = "", offeredRun = "";
        bool opened, established, greeted, welcomed, lastBlocked, guestBlocked;
        int epoch, round, guestHeld, guestTaps, hostTaps, lastKeys = -1;
        long sent, nextSnapshot, ping;
        double now, budget, nextInput, lastSample, handshakeAt, retryUntil, pingAt = -1, nextPing;

        public bool Host { get; }
        // Transport order stays host/guest. Gameplay callbacks always use roster seats 0/1.
        public int HostSeat { get; }
        public int LocalSeat => HostSeat ^ (Host ? 0 : 1);
        public int PeerSeat => LocalSeat ^ 1;
        public string PlayerId { get; }
        public string PeerId { get; private set; }
        public string PeerBuild { get; private set; }
        public string RoomId { get; private set; } = "";
        public string RunId { get; private set; } = "";
        public int Port { get; private set; }
        public bool Joined { get; private set; }
        public bool Closed { get; private set; }
        public bool WaitingRelease { get; private set; } = true;
        public bool Reconnecting => !Closed && established && !Joined;
        public int ReconnectMs => Reconnecting ? Math.Max(0, (int)Math.Ceiling((retryUntil - now) * 1000)) : 0;
        public int RttMs { get; private set; } = -1;
        public string Error { get; private set; } = "";
        public long Tick { get; private set; }
        public long Revision { get; private set; }
        public long HostSequence { get; private set; }
        public long GuestSequence { get; private set; }
        public string Snapshot { get; private set; } = "";

        // The validator is mandatory on the host. Empty/null means the seat passed.
        public Func<int, string, string, string> ValidateBuild;
        public Action<int, int> Step;
        public Func<string> Capture;
        public Action<int, string> Command;
        public Action<bool> GuestOnlineChanged;
        public Action<string> SnapshotReceived;

        public ExpeditionLink(bool host, string version, string rules, string playerId,
            string build, int keyMask, int tapMask, int hostSeat = 0)
        {
            if ((uint)hostSeat > 1) throw new ArgumentOutOfRangeException(nameof(hostSeat));
            HostSeat = hostSeat;
            if (!Label(version) || !Label(rules) || !Label(playerId) || !Fits(build, MaxBuildBytes) ||
                keyMask <= 0 || (tapMask & ~keyMask) != 0) throw new ArgumentException("远征握手参数无效");
            Host = host;
            this.version = version;
            this.rules = rules;
            PlayerId = playerId;
            this.build = build;
            this.keyMask = keyMask;
            this.tapMask = tapMask;
        }

        internal bool Adopt(LanPeer connection, string endpoint, string roomId)
        {
            if (opened || Closed || connection == null || !connection.Connected || connection.IsHost != Host ||
                !Label(roomId)) return Finish("远征名册连接无效。");
            if (Host)
            {
                if (!Prepare(roomId)) return false;
                RoomId = roomId;
                session = Guid.NewGuid().ToString("N");
            }
            peer.Dispose();
            peer = connection;
            Port = peer.Port;
            address = endpoint;
            opened = true;
            return true;
        }

        bool Prepare(string roomId)
        {
            if (!Host || opened || Closed) return false;
            if (!Label(roomId)) return Finish("房间号无效。");
            if (ValidateBuild == null || Capture == null || Step == null) return Finish("远征规则尚未就绪。");
            string reason = ValidateBuild(LocalSeat, PlayerId, build);
            if (!string.IsNullOrEmpty(reason)) return Finish("房主构筑不可用：" + reason);
            return true;
        }

        public bool Listen(string roomId, int port = 0, string bindAddress = "127.0.0.1")
        {
            if (!Prepare(roomId)) return false;
            address = bindAddress;
            if (!peer.Host(port, address)) return Finish(peer.Error);
            opened = true;
            RoomId = roomId;
            session = Guid.NewGuid().ToString("N");
            Port = peer.Port;
            return true;
        }

        public bool Join(string address, int port)
        {
            if (Host || opened || Closed) return false;
            if (!peer.Join(address, port)) return Finish(peer.Error);
            this.address = address;
            Port = port;
            opened = true;
            return true;
        }

        // Switch to a fresh input generation before accepting the next encounter's actions.
        public bool SetRun(string runId)
        {
            if (!Host || !Joined || !Label(runId) || !runs.Add(runId)) return false;
            RunId = runId;
            round++;
            BlockLocal();
            BlockGuest();
            nextSnapshot = Tick;
            return true;
        }

        public bool Request(string request)
        {
            if (!Joined || WaitingRelease || !Fits(request, MaxCommandBytes)) return false;
            if (!Host) return Send(Header("Q") + Number(++sent) + "|" + Pack(request));
            if (Command == null) return false;
            HostSequence++;
            Command(LocalSeat, request);
            return true;
        }

        void BlockGuest()
        {
            guestBlocked = true;
            guestHeld = guestTaps = 0;
        }

        void BlockLocal()
        {
            WaitingRelease = true;
            lastKeys = -1;
            hostTaps = 0;
        }

        public void Advance(double seconds, int keys = 0, bool muted = false)
        {
            if (!opened || Closed || seconds < 0 || double.IsInfinity(seconds) || double.IsNaN(seconds)) return;
            now += seconds;
            if (Reconnecting && now >= retryUntil)
            {
                Finish("重连超时，请返回大厅或本镇。");
                return;
            }
            Pump();
            if (!established || Closed) return;
            keys &= keyMask;
            if (muted) BlockLocal();
            else if (keys == 0 && (Host || Joined)) WaitingRelease = false;
            if (WaitingRelease) keys = 0;
            if (Joined && now >= nextPing)
            {
                pingAt = now;
                nextPing = now + 1;
                Send("P|" + Number(++ping));
            }
            if (!Host)
            {
                // No team pause. On focus loss clear even a tap buffered earlier this tick.
                if (Joined && (lastBlocked != WaitingRelease || lastKeys != keys || now >= nextInput || (keys & tapMask) != 0))
                {
                    lastKeys = keys;
                    nextInput = now + 0.05;
                    lastBlocked = WaitingRelease;
                    Send(Header(WaitingRelease ? "M" : "I") + Number(++sent) + "|" + Number(keys));
                }
                return;
            }

            // As in BellLink, hold brief presses across render frames. Only held bits repeat.
            if (now - lastSample > 0.4) guestHeld = guestTaps = 0;
            hostTaps |= keys & tapMask;
            budget += Math.Min(0.25, seconds) * Hz;
            while (!Closed && budget >= 1)
            {
                budget--;
                Tick++;
                HostSequence++;
                int local = WaitingRelease ? 0 : (keys & ~tapMask) | hostTaps;
                int remote = Joined ? guestHeld | guestTaps : 0;
                hostTaps = guestTaps = 0;
                if (LocalSeat == 0) Step(local, remote);
                else Step(remote, local);
            }
            if (Joined && Tick >= nextSnapshot) Publish();
        }

        public bool Publish()
        {
            if (!Host || !Joined) return false;
            string payload = Capture();
            if (!Fits(payload, MaxSnapshotBytes, true)) return Reject("远征快照无法发送。");
            Snapshot = payload;
            nextSnapshot = Tick + SnapshotTicks;
            return Send(Header("S") + Number(++Revision) + "|" + Number(Tick) + "|" +
                Number(HostSequence) + "|" + Number(GuestSequence) + "|" + Pack(payload));
        }

        // Grace period never extends on failed attempts. The host keeps stepping without
        // touching the locked build, gate, receipt ledger or encounter instance.
        public void Interrupt()
        {
            if (!established || Closed) return;
            if (Joined) retryUntil = now + GraceMs / 1000.0;
            bool notify = Host && Joined;
            Joined = greeted = welcomed = false;
            RttMs = -1;
            pingAt = -1;
            peer.Close();
            if (Host) BlockGuest(); else BlockLocal();
            if (notify) GuestOnlineChanged?.Invoke(false);
            if (Host && !Closed && !peer.Host(Port, address)) Error = peer.Error;
        }

        public bool Reconnect()
        {
            if (Host || !Reconnecting || peer.Connected || peer.Connecting) return false;
            Error = "";
            if (peer.Join(address, Port)) return true;
            Error = peer.Error;
            return false;
        }

        bool Finish(string reason)
        {
            if (Closed) return false;
            bool notify = Host && Joined;
            Closed = true;
            Joined = false;
            Error = reason;
            BlockLocal();
            BlockGuest();
            peer.Close();
            if (notify) GuestOnlineChanged?.Invoke(false);
            return false;
        }

        public void Leave()
        {
            if (Closed) return;
            // Drain already arrived frames before shutdown. Closing a TCP socket with
            // unread data can discard the farewell and look like a recoverable outage.
            if (peer.Connected) peer.Tick();
            if (peer.Connected) peer.Send("X");
            Finish("已离开远征，可返回大厅或本镇。");
        }

        public void Dispose() => Leave();
    }
}
