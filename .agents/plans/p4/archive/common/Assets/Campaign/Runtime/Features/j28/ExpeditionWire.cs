using System;
using System.Globalization;
using System.Text;

namespace DnfPixel.Expedition
{
    public sealed partial class ExpeditionLink
    {
        // Both sides must know the same roster assignment before any input or map transfer.
        const string Protocol = "E2";
        static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        static string Number(long value) => value.ToString(CultureInfo.InvariantCulture);
        static bool Read(string value, out long n) =>
            long.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out n) && n >= 0;
        static string Pack(string value) => Convert.ToBase64String(Utf8.GetBytes(value));
        static bool Label(string value) => !string.IsNullOrWhiteSpace(value) && Fits(value, 128);
        static bool Fits(string value, int max, bool empty = false)
        {
            if (value == null || (!empty && value.Length == 0) || value.Length > max) return false;
            try { return Utf8.GetByteCount(value) <= max; }
            catch (EncoderFallbackException) { return false; }
        }

        static bool Unpack(string encoded, int max, out string result, bool empty = false)
        {
            result = null;
            if (encoded.Length > (max + 2) / 3 * 4) return false;
            try
            {
                byte[] bytes = Convert.FromBase64String(encoded);
                if (bytes.Length > max || (bytes.Length == 0 && !empty)) return false;
                result = Utf8.GetString(bytes);
                return true;
            }
            catch (Exception e) when (e is FormatException || e is DecoderFallbackException) { return false; }
        }

        string Header(string kind) => kind + "|" + session + "|" + Number(epoch) + "|" +
            Number(round) + "|" + Pack(RunId) + "|";

        bool Send(string message)
        {
            if (peer.Send(message)) return true;
            Lost();
            return false;
        }

        void Lost()
        {
            if (Closed) return;
            Error = peer.Error;
            if (established) Interrupt();
            else Finish(string.IsNullOrEmpty(Error) ? "组队连接中断，请返回大厅。" : Error);
        }

        bool Reject(string reason)
        {
            if (!Fits(reason, 512)) reason = "远征校验失败，请返回大厅。";
            if (peer.Connected) peer.Send("F|" + Pack(reason));
            // An unsuccessful return must not release another player's reserved seat.
            if (Host && Reconnecting) Interrupt();
            else Finish(reason);
            return false;
        }

        void Pump()
        {
            if (Reconnecting && !peer.Connected && !peer.Listening && !peer.Connecting)
            {
                if (Host && !peer.Host(Port, address)) Error = peer.Error;
                return;
            }
            peer.Tick();
            if (!peer.Connected)
            {
                if (!peer.Listening && !peer.Connecting) Lost();
                return;
            }
            if (!greeted)
            {
                greeted = true;
                handshakeAt = now;
                if (!Host && !Send(string.Join("|", Protocol, Pack(version), Pack(rules), Number(keyMask),
                    Number(tapMask), Pack(PlayerId), Pack(build), Pack(RoomId), session, Pack(RunId), Number(HostSeat)))) return;
            }
            while (!Closed && peer.Connected && peer.TryReceive(out string body)) Receive(body.Split('|'));
            if (!Closed && !Joined && greeted && now - handshakeAt >= 5) Reject("远征握手超时，请返回大厅。");
        }

        void Receive(string[] fields)
        {
            string kind = fields[0];
            if (!Host && kind == "F" && fields.Length == 2 && Unpack(fields[1], 512, out string reason))
            {
                Finish(reason);
                return;
            }
            if (kind == "X" && fields.Length == 1 && (Joined || !Host))
            {
                Finish((Host ? "队友已离开。" : "房主已离开。") + "请返回大厅或本镇。");
                return;
            }
            if (!Joined && !welcomed)
            {
                if (Host) Hello(fields); else Welcome(fields);
                return;
            }
            if (!Joined && Host)
            {
                if (fields.Length != 3 || kind != "A" || fields[1] != session || fields[2] != Number(epoch))
                {
                    Reject("远征席位确认不匹配。");
                    return;
                }
                BlockGuest();
                Activate();
                GuestOnlineChanged?.Invoke(true);
                Publish();
                return;
            }
            if (Joined && fields.Length == 2 && Read(fields[1], out long id))
            {
                if (kind == "P") Send("T|" + Number(id));
                if (kind == "T" && id == ping && pingAt >= 0)
                {
                    RttMs = (int)Math.Round(1000 * (now - pingAt));
                    pingAt = -1;
                }
                return;
            }
            if (fields.Length < 7 || fields[1] != session || fields[2] != Number(epoch)) return;
            if (Host) Input(fields); else Apply(fields);
        }

        void Activate()
        {
            established = Joined = true;
            nextPing = now;
            Error = "";
        }

        void Hello(string[] a)
        {
            if (a.Length != 11 || a[0] != Protocol || a[1] != Pack(version))
            { Reject("远征版本不匹配，请使用同一游戏版本。"); return; }
            if (a[10] != Number(HostSeat)) { Reject("房主角色席位不一致。"); return; }
            if (a[2] != Pack(rules) || a[3] != Number(keyMask) || a[4] != Number(tapMask))
            { Reject("规则表或操作版本不匹配。"); return; }
            if (!Unpack(a[5], 128, out string id) || !Label(id) || id == PlayerId ||
                !Unpack(a[6], MaxBuildBytes, out string loadout))
            { Reject("角色身份或构筑无效。"); return; }
            if (established)
            {
                // A start can commit just before its first snapshot is lost. The last run
                // observed on this seat may request a refresh, but never submits old input.
                if (a[7] != Pack(RoomId) || a[8] != session ||
                    (a[9] != Pack(RunId) && a[9] != Pack(acknowledgedRun)) || id != PeerId || loadout != PeerBuild)
                { Reject("需用原房间、原战局、原角色及已锁构筑重连。"); return; }
            }
            else
            {
                if (a[7] != "" || a[8] != "" || a[9] != "") { Reject("原房间已关闭，请返回大厅。"); return; }
                string reason = ValidateBuild(PeerSeat, id, loadout);
                if (!string.IsNullOrEmpty(reason)) { Reject("队友构筑不可用：" + reason); return; }
                PeerId = id;
                PeerBuild = loadout;
            }
            welcomed = true;
            Send(string.Join("|", "W", Protocol, Pack(version), Pack(rules), Pack(PlayerId), Pack(build),
                Pack(RoomId), session, Number(++epoch), Pack(RunId), Number(HostSeat)));
        }

        void Welcome(string[] a)
        {
            if (a.Length != 11 || a[0] != "W" || a[1] != Protocol || a[2] != Pack(version) || a[3] != Pack(rules) ||
                a[10] != Number(HostSeat) ||
                !Unpack(a[4], 128, out string id) || !Label(id) || id == PlayerId ||
                !Unpack(a[5], MaxBuildBytes, out string loadout) || !Unpack(a[6], 128, out string room) || !Label(room) ||
                !Guid.TryParseExact(a[7], "N", out _) || !Read(a[8], out long generation) || generation <= epoch ||
                generation > int.MaxValue || !Unpack(a[9], 128, out string current, true) ||
                (current != RunId && (!established || !Label(current) || runs.Contains(current))) ||
                (established && (id != PeerId || loadout != PeerBuild || room != RoomId || session != a[7])))
            { Reject("房主版本、房间或构筑不匹配，请返回大厅。"); return; }
            PeerId = id;
            PeerBuild = loadout;
            RoomId = room;
            session = a[7];
            epoch = (int)generation;
            offeredRun = current;
            welcomed = true;
            Send("A|" + session + "|" + Number(epoch));
            // Guests stay blocked and cannot submit input until a complete snapshot arrives.
        }

        void Input(string[] a)
        {
            if (a.Length != 7 || a[3] != Number(round) || a[4] != Pack(RunId) ||
                !Read(a[5], out long sequence) || sequence <= GuestSequence) return;
            if (a[0] == "Q")
            {
                if (guestBlocked || Command == null || !Unpack(a[6], MaxCommandBytes, out string request)) return;
                acknowledgedRun = RunId;
                GuestSequence = sequence;
                Command(PeerSeat, request);
                return;
            }
            if (!Read(a[6], out long value) || (value & ~((long)keyMask)) != 0) return;
            if (a[0] == "M" && value == 0) BlockGuest();
            else if (a[0] == "I" && (!guestBlocked || value == 0))
            {
                guestBlocked = false;
                guestHeld = (int)value & ~tapMask;
                guestTaps |= (int)value & tapMask;
                lastSample = now;
            }
            else return;
            acknowledgedRun = RunId;
            GuestSequence = sequence;
        }

        void Apply(string[] a)
        {
            if (a.Length != 10 || a[0] != "S" || !Read(a[3], out long attempt) || attempt < round ||
                attempt > int.MaxValue || !Unpack(a[4], 128, out string run, true) ||
                (!Joined && run != offeredRun) ||
                (attempt == round ? run != RunId : !Label(run) || runs.Contains(run)) ||
                !Read(a[5], out long revision) || revision <= Revision || !Read(a[6], out long tick) || tick < Tick ||
                !Read(a[7], out long h) || h < HostSequence || !Read(a[8], out long g) || g < GuestSequence || g > sent ||
                !Unpack(a[9], MaxSnapshotBytes, out string payload, true)) return;
            if (!Joined || attempt != round) BlockLocal();
            if (attempt != round) runs.Add(run);
            round = (int)attempt;
            RunId = run;
            Revision = revision;
            Tick = tick;
            HostSequence = h;
            GuestSequence = g;
            Snapshot = payload;
            if (!Joined) Activate();
            SnapshotReceived?.Invoke(payload);
        }
    }
}
