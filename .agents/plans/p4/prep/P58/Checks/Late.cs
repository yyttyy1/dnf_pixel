using System;
using DnfPixel.Expedition;

// Validation assembly only. Use the actual E2 encoder/decoder without changing either runtime source.
namespace DnfPixel.Expedition
{
    public sealed partial class ExpeditionLink
    {
        internal string[] ProbeHeader() => Header("I").Split('|');
        internal void ProbeFrame(string kind, string[] old, int changed)
        {
            string tail = kind switch {
                "I" => Number(GuestSequence + 1) + "|1",
                "Q" => Number(GuestSequence + 1) + "|" + Pack("return"),
                _ => Number(Revision + 1) + "|" + Number(Tick) + "|" + Number(HostSequence) + "|" +
                    Number(GuestSequence) + "|" + Pack("frame") };
            var packet = (Header(kind) + tail).Split('|');
            if (old != null) packet[changed] = old[changed];
            Receive(packet);
        }
        internal bool ProbeNeutral => guestHeld == 0 && guestTaps == 0 && !guestBlocked;
    }
}

sealed partial class Replay
{
    void Late()
    {
        // TCP owns the handshake, both real run changes, and the reconnect. Inject only at Receive.
        ExpeditionLink Side(int i) => new ExpeditionLink(i == h, "0.9", "E2-demo", owners[i].PlayerId, Jobs[i], 3, 2, h);
        using var H = Side(h); using var G = Side(g);
        int callbacks = 0, commands = 0, applied = 0;
        H.ValidateBuild = (i, player, payload) => owners[i].PlayerId == player && payload == Jobs[i] ? "" : "seat";
        H.Step = (a, b) => applied |= g == 0 ? a : b;
        H.Capture = () => H.RunId;
        H.Command = (i, text) => commands += i == g && text == "return" ? 1 : 99;
        G.SnapshotReceived = _ => callbacks++;
        void Sync(string run) => Pump(H, G, () => H.Joined && G.Joined && G.RunId == run && H.ProbeNeutral, "sync " + run);
        trace.Observe(g, "connect", "tcp", true, H.Listen("demo") && G.Join("127.0.0.1", H.Port), "E2:ExpeditionLink.Join");
        Sync("");
        trace.Observe(h, "prepare", "first", true, H.SetRun("first"), "E2:ExpeditionLink.SetRun");
        Sync("first");
        var first = G.ProbeHeader();
        trace.Observe(h, "prepare", "again", true, H.SetRun("again"), "E2:ExpeditionLink.SetRun");
        Sync("again");
        var previous = G.ProbeHeader();
        G.Interrupt();
        Pump(H, G, () => H.Reconnecting, "host noticed cut");
        trace.Observe(g, "prepare", "reconnect", true, G.Reconnect(), "E2:ExpeditionLink.Reconnect");
        Sync("again");
        foreach (int field in new[] { 2, 3, 4 })
        {
            string fault = field switch { 2 => "epoch", 3 => "round", _ => "run" };
            var old = field == 2 ? previous : first;
            trace.Observe(g, fault, "header-changed", true, old[field] != G.ProbeHeader()[field], "E2:ExpeditionWire.Header");
            foreach (var kind in new[] { "I", "Q", "S" })
            {
                long seq = H.GuestSequence, revision = G.Revision;
                int count = callbacks;
                (kind == "S" ? G : H).ProbeFrame(kind, old, field);
                trace.Observe(kind == "S" ? g : h, fault, kind + "-ignored", true,
                    H.GuestSequence == seq && H.ProbeNeutral && commands == 0 && applied == 0 &&
                    G.Revision == revision && G.Snapshot == "again" && G.RunId == "again" && callbacks == count,
                    "E2:ExpeditionWire." + (field == 2 ? "Receive" : kind == "S" ? "Apply" : "Input"));
            }
        }
        long s = H.GuestSequence, r = G.Revision;
        int before = callbacks;
        H.ProbeFrame("I", null, 0);
        H.ProbeFrame("Q", null, 0);
        G.ProbeFrame("S", null, 0);
        H.Advance(1d / 120);
        trace.Observe(h, "recovery", "I+Q", true, H.GuestSequence == s + 2 && applied == 1 && commands == 1, "E2:ExpeditionWire.Input");
        trace.Observe(g, "recovery", "S", true, G.Revision == r + 1 && callbacks == before + 1 && G.Snapshot == "frame",
            "E2:ExpeditionWire.Apply");
    }
}
