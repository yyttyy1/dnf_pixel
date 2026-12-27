using System;
using DnfPixel.Expedition;

namespace DnfPixel.Expedition
{
    // Replay stale samples into the decoder without changing the production API or the socket.
    public sealed partial class ExpeditionLink
    {
        internal string RecordedRequest(string text, long sequence) => Header("Q") + Number(sequence) + "|" + Pack(text);
        internal string RecordedSnapshot() => Header("S") + Number(Revision) + "|" + Number(Tick) + "|" +
            Number(HostSequence) + "|" + Number(GuestSequence) + "|" + Pack(Snapshot);
        internal void ReplayFrame(string text) => Receive(text.Split('|'));
        internal string ReturnFrame(string id, string gear, string run) => string.Join("|", Protocol, Pack(version),
            Pack(rules), Number(keyMask), Number(tapMask), Pack(id), Pack(gear), Pack(RoomId), session, Pack(run));
    }
}

static class Replay
{
    const int Held = 1, Tap = 2;
    static int checks;
    static void Require(bool ok, string detail)
    {
        checks++;
        if (!ok) throw new Exception(detail);
    }

    // Synthetic rules probe: only observe callback delivery, never simulate a battle or issue rewards.
    sealed class Pair : IDisposable
    {
        public readonly ExpeditionLink Host, Guest;
        public readonly ExpeditionLoop Loop;
        public int Steps, Locks, Joins, Drops, Local, Remote, HostTaps, GuestTaps;
        public string LastRequest = "";
        public int Requests;
        public string Payload = "北院|已到齐\n阶段\t资源、冷却、手令、待确认凭据";
        public Pair(int rtt = 0, int jitter = 0, bool swap = false, string version = "0.9",
            string rules = "rules-v1", string id = null, string build = "build-B")
        {
            GuestBuild = build;
            Host = new ExpeditionLink(true, "0.9", "rules-v1", swap ? "B" : "A", "build-A", Held | Tap, Tap);
            Guest = new ExpeditionLink(false, version, rules, id ?? (swap ? "A" : "B"), build, Held | Tap, Tap);
            Host.ValidateBuild = (seat, player, value) => { Locks++; return value == "bad" ? "拒绝" : ""; };
            Host.Step = (local, remote) =>
            {
                Steps++;
                Local = local;
                Remote = remote;
                if ((local & Tap) != 0) HostTaps++;
                if ((remote & Tap) != 0) GuestTaps++;
            };
            Host.Command = (seat, request) => { Requests++; LastRequest = seat + ":" + request; };
            Host.GuestOnlineChanged = online => { if (online) Joins++; else Drops++; };
            Host.Capture = () => Payload;
            Guest.Step = (a, b) => throw new Exception("Guest must not simulate");
            Loop = new ExpeditionLoop(Host, Guest, rtt, jitter);
        }

        public void Open()
        {
            Require(Loop.Open("room|1"), "Open: " + Host.Error + "/" + Guest.Error);
            Require(Locks == 2 && Host.PeerId == Guest.PlayerId && Guest.PeerId == Host.PlayerId &&
                Host.PeerBuild == GuestBuild && Guest.RoomId == "room|1" && Guest.Snapshot == Payload, "handshake");
        }
        readonly string GuestBuild;

        public void Frames(int count, int h = 0, int g = 0, bool muted = false)
        {
            for (int i = 0; i < count; i++) Loop.Tick(h, g, false, muted);
        }

        public void Dispose() => Loop.Dispose();
    }

    static void Rejected(Pair pair, string reason)
    {
        using (pair)
        {
            Require(!pair.Loop.Open("room|1") && pair.Host.Closed && pair.Guest.Closed && pair.Steps == 0 &&
                pair.Host.Error.Contains(reason) && pair.Guest.Error.Contains(reason), "mismatched seat " + reason);
        }
    }

    static void Guardrails()
    {
        Rejected(new Pair(version: "0.8"), "版本");
        Rejected(new Pair(rules: "other"), "规则");
        Rejected(new Pair(id: "A"), "身份");
        Rejected(new Pair(build: "bad"), "构筑");
        using (var p = new Pair())
        {
            p.Host.ValidateBuild = (seat, id, loadout) => "非法装备";
            Require(!p.Host.Listen("room") && p.Host.Error.Contains("非法装备") && p.Steps == 0, "own build");
        }
        using (var p = new Pair(build: new string('b', ExpeditionLink.MaxBuildBytes)))
        {
            p.Payload = new string('s', ExpeditionLink.MaxSnapshotBytes);
            p.Open();
            Require(!p.Guest.Request(new string('中', 342)), "overlong UTF-8 request");
            Require(p.Guest.Request(new string('q', ExpeditionLink.MaxCommandBytes)), "max request");
            p.Frames(10);
            Require(p.Requests == 1 && p.LastRequest.Length == 1026, "request delivered");
            p.Payload += "s";
            Require(!p.Host.Publish() && p.Host.Closed, "overlong snapshot");
            p.Frames(10);
            Require(p.Guest.Closed && p.Guest.Error.Contains("快照"), "snapshot error");
        }
        Console.WriteLine("PASS version, rules, stable player, build validation, UTF-8 byte limits");
    }

    static void ReplayOldFrames()
    {
        using (var p = new Pair())
        {
            p.Open();
            var h = p.Host;
            var g = p.Guest;
            Require(h.SetRun("trial1"), "first run");
            p.Frames(20);
            Require(g.Request("开门"), "original");
            p.Frames(3);
            Require(p.Requests == 1, "original delivery");
            long seq = h.GuestSequence;
            h.ReplayFrame(g.RecordedRequest("重复", seq));
            h.ReplayFrame(g.RecordedRequest("迟到", seq - 1));
            h.ReplayFrame(g.RecordedRequest("越界", seq + 1) + "|非法字段");
            h.ReplayFrame("D|R|1|888");
            Require(p.Requests == 1 && h.GuestSequence == seq, "duplicate, late, malformed, practice");
            var oldRequest = g.RecordedRequest("上局重试", seq + 1000);
            var oldSnap = h.RecordedSnapshot();
            Require(h.SetRun("trial2") && !h.SetRun("trial1") && !h.Request("开门"), "start barrier");
            p.Payload = "新局已开";
            p.Frames(25);
            h.ReplayFrame(oldRequest);
            g.ReplayFrame(oldSnap);
            Require(p.Requests == 1 && g.RunId == "trial2" && g.Snapshot == p.Payload, "old run");
            oldRequest = g.RecordedRequest("断线前重试", seq + 2000);
            p.Loop.Drop();
            Require(g.Reconnect(), "reconnect");
            p.Frames(30);
            h.ReplayFrame(oldRequest);
            Require(g.Request("新请求"), "new request");
            p.Frames(10);
            Require(p.Requests == 2 && p.LastRequest == "1:新请求" && h.GuestSequence < seq + 1000, "old connection");
            h.Advance(0, Tap);
            g.Advance(0, Tap);
            g.Advance(0);
            h.Advance(0);
            h.Advance(1.0 / 30);
            Require(p.HostTaps == 1 && p.GuestTaps == 1 && p.Local == 0 && p.Remote == 0, "render-frame tap");
        }
        Console.WriteLine("PASS duplicates, out-of-order, malformed, practice, prior attempt, prior connection, sub-frame taps");
    }

    static void Exit()
    {
        foreach (bool hostLeaves in new[] {true, false})
        using (var p = new Pair())
        {
            p.Open();
            (hostLeaves ? p.Host : p.Guest).Leave();
            p.Frames(10, Held, Held, true);
            Require(p.Host.Closed && p.Guest.Closed && p.Host.Error.Contains("大厅") && p.Guest.Error.Contains("本镇") &&
                !p.Guest.Reconnect() && !p.Guest.Request("离场"), "exit recovery hostLeaves=" + hostLeaves +
                " host=" + p.Host.Closed + ":" + p.Host.Error + " guest=" + p.Guest.Closed + ":" + p.Guest.Error);
        }
        using (var p = new Pair())
        {
            p.Open();
            p.Loop.Drop();
            Require(p.Guest.ReconnectMs == ExpeditionLink.GraceMs && p.Host.ReconnectMs == ExpeditionLink.GraceMs, "grace");
            p.Host.Leave();
            for (int n = 0; n < 60; n++) p.Guest.Advance(0.25, Held);
            Require(p.Guest.Closed && !p.Guest.Reconnect() && p.Guest.Error.Contains("超时"), "host lost");
        }
        using (var p = new Pair())
        {
            p.Open();
            p.Loop.Drop();
            int at = p.Steps;
            for (int n = 0; n < 59; n++) p.Host.Advance(0.25);
            Require(p.Steps == at + 59 * 30 && p.Host.ReconnectMs <= 251, "continue countdown");
            p.Host.Advance(0.26);
            Require(p.Host.Closed && !p.Host.Reconnecting && p.Host.Error.Contains("大厅"), "guest lost");
        }
        Console.WriteLine("PASS host/guest leave, missing host, missing guest, bounded reservation and recovery exits");
    }

    static void Reservation()
    {
        using (var p = new Pair())
        {
            p.Open();
            var h = p.Host;
            var g = p.Guest;
            Require(h.SetRun("trial1"), "start");
            p.Frames(25);
            p.Frames(4, 0, Held);
            Require(p.Remote == Held, "guest held");
            h.Advance(.24);
            h.Advance(.24);
            Require(p.Remote == 0, "clear stale input after silence");
            p.Loop.Drop();
            var attempts = new[]
            {
                g.ReturnFrame("other-player", "build-B", g.RunId),
                g.ReturnFrame(g.PlayerId, "different-gear", g.RunId),
                g.ReturnFrame(g.PlayerId, "build-B", "older-run")
            };
            int remaining = h.ReconnectMs;
            foreach (string attempt in attempts)
            {
                p.Frames(3);
                h.ReplayFrame(attempt);
                Require(h.Reconnecting && h.ReconnectMs < remaining && h.PeerId == g.PlayerId &&
                    h.PeerBuild == "build-B" && h.RunId == "trial1" && p.Locks == 2, "seat must remain reserved");
                remaining = h.ReconnectMs;
            }
            Require(g.Reconnect(), "resume after rejected attempts");
            p.Frames(20);
            Require(h.Joined && g.Joined && p.Joins == 2 && p.Drops == 1, "reserved seat recovered");
        }
        using (var p = new Pair(120, 35))
        {
            p.Open();
            Require(p.Guest.Request("重试"), "in flight request");
            p.Loop.Tick(Held, Tap);
            p.Loop.Drop();
            Require(p.Guest.Reconnect(), "rejoin after pending request loss");
            p.Frames(100);
            Require(p.Guest.Joined && p.Requests == 0 && p.GuestTaps == 0 && p.Remote == 0, "discard pending retry/tap");
            Require(p.Host.SetRun("new-attempt"), "attempt commit");
            p.Payload = "attempt-started";
            p.Loop.Tick();
            Require(p.Guest.RunId == "", "first new attempt frame must be pending");
            p.Loop.Drop();
            Require(p.Guest.Reconnect(), "resume with last acknowledged run");
            p.Frames(100);
            Require(p.Guest.Joined && p.Guest.RunId == "new-attempt" && p.Guest.Snapshot == p.Payload &&
                p.Locks == 2 && p.Requests == 0 && p.GuestTaps == 0, "lost start must restore current attempt only");
        }
        Console.WriteLine("PASS silent input expiry, player/build/run reservation, in-flight retry/tap discarded, lost start refresh");
    }

    static void Run(int rtt, int jitter, bool swap)
    {
        using (var p = new Pair(rtt, jitter, swap))
        {
            p.Open();
            var h = p.Host;
            var g = p.Guest;
            Require(h.SetRun("trial|1"), "start failed");
            p.Frames(50);
            Require(g.RunId == h.RunId && !g.WaitingRelease && !h.WaitingRelease, "run sync");
            int start = p.Steps;
            p.Loop.Tick(Held | Tap, Held | Tap);
            p.Frames(119, Held, Held);
            Require(p.Steps == start + 120 && p.Steps == h.Tick, "120 Hz");
            Require(p.HostTaps == 1 && p.GuestTaps == 1 && p.Local == Held && p.Remote == Held, "tap/hold");
            Require(g.Request("门|1"), "request");
            p.Frames(30, Held, Held, true);
            Require(p.Remote == 0 && p.Local == Held && p.LastRequest == "1:门|1" && p.Requests == 1 &&
                !g.Request("blocked") && p.Steps == start + 150, "guest settings");
            p.Frames(30, 0, Held);
            Require(g.WaitingRelease && p.Remote == 0, "settings require release");
            p.Frames(30);
            p.Frames(30, 0, Held);
            Require(p.Remote == Held, "resume after release");
            long before = g.GuestSequence;
            p.Loop.Drop();
            p.Payload = "current|阶段三|MP:7|手令:已用|待领:票";
            p.Frames(45, Held, Held | Tap);
            Require(h.Reconnecting && g.Reconnecting && p.Remote == 0 && p.Local == Held && p.Drops == 1 &&
                !g.Request("重试") && !h.SetRun("new") && g.Reconnect(), "drop and resume");
            p.Frames(110, Held, Held | Tap);
            Require(h.Joined && g.Joined && g.WaitingRelease && p.GuestTaps == 1 && p.Remote == 0 &&
                g.RunId == "trial|1" && g.Snapshot == p.Payload && p.Joins == 2 && p.Locks == 2 &&
                g.GuestSequence > before && !g.Request("重试"), "stale input or lost snapshot " + h.Error + g.Error);
            p.Frames(1);
            Require(g.Request("ACK|凭据"), "ACK after release");
            p.Loop.Tick(0, Tap);
            p.Frames(80);
            Require(p.Requests == 2 && p.LastRequest == "1:ACK|凭据" && p.GuestTaps == 2 &&
                h.HostSequence >= g.HostSequence && h.GuestSequence >= g.GuestSequence &&
                h.Tick >= g.Tick && g.Revision > 0 && h.RttMs >= 0 && g.RttMs >= 0, "post-recovery");
            var relay = p.Loop;
            if (rtt > 0) Require(relay.Bursts >= 60 && relay.MaxDelayTicks > relay.MinDelayTicks &&
                (jitter == 0 ? relay.MinDelayTicks == 7 && relay.MaxDelayTicks == 8 : relay.MinDelayTicks < 7 && relay.MaxDelayTicks > 8), "relay");
            Console.WriteLine("PASS host={0} rtt={1} jitter={2} steps={3} taps=1/2 requests=2 snapshots={4} bursts={5} delayTicks={6}..{7} mean={8:F2}",
                h.PlayerId, rtt, jitter, p.Steps, g.Revision, relay.Bursts, relay.Bursts == 0 ? 0 : relay.MinDelayTicks,
                relay.MaxDelayTicks, (double)relay.DelaySum / Math.Max(1, relay.Bursts));
        }
    }

    static void Main()
    {
        Guardrails();
        ReplayOldFrames();
        Exit();
        Reservation();
        foreach (bool swap in new[] { false, true })
        {
            Run(0, 0, swap);
            Run(120, 0, swap);
            Run(120, 35, swap);
        }
        Console.WriteLine("PASS {0} checks", checks);
    }
}
