using System;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using DnfPixel.Adventure;

sealed class LobbyRecoveryReplay
{
    const string Loop = "127.0.0.1";

    static void Check(bool value, string issue)
    {
        if (!value) throw new Exception(issue);
    }

    static string Port()
    {
        var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        try { return ((IPEndPoint)listener.LocalEndpoint).Port.ToString(); }
        finally { listener.Stop(); }
    }

    static void Tick(LobbySession host, LobbySession guest, LobbySession extra = null)
    {
        host?.Tick(.002f);
        guest?.Tick(.002f);
        extra?.Tick(.002f);
        Thread.Sleep(2);
    }

    static void Until(Func<bool> done, LobbySession host, LobbySession guest, LobbySession extra = null)
    {
        var timer = Stopwatch.StartNew();
        while (!done())
        {
            Tick(host, guest, extra);
            if (timer.ElapsedMilliseconds > 4500)
                throw new Exception("timeout: " + host?.Message + " / " + guest?.Message + " / " + extra?.Message);
        }
    }

    static void Pair(LobbySession host, LobbySession guest, string port)
    {
        host.Open(true, "青雀", "回响·演练", null, port, Loop);
        guest.Open(false, "青雀", null, Loop, port);
        Until(() => host.Joined && guest.Joined, host, guest);
        Check(host.GuestName == guest.HostName && guest.Room == "回响·演练", "seat identity");
    }

    static void Main()
    {
        string port = Port();

        using (var host = new LobbySession(_ => { }, _ => { }))
        using (var guest = new LobbySession(_ => { }, _ => { }))
        using (var extra = new LobbySession(_ => { }, _ => { }))
        {
            // Invalid input must fail locally and remain retryable.
            host.Open(true, "客人", " ", null, port, Loop);
            Check(!host.Active && host.Message.Contains("房名"), "empty room validation");
            guest.Open(false, "客人", null, "not-an-ip", port);
            Check(!guest.Active && guest.Message.Contains("IPv4"), "bad address validation");

            Pair(host, guest, port);

            // A two-seat room rejects the third connection without changing either seat.
            extra.Open(false, "第三席", null, Loop, port);
            Until(() => !extra.Active, host, guest, extra);
            Check(host.Active && guest.Active && host.Joined && guest.Joined, "full room changed seats");
            Check(extra.Message.Contains("已满") && extra.Message.Contains("已关闭") && extra.Message.Contains("重试"),
                "ambiguous refusal needs a retry hint: " + extra.Message);

            // Ready can be cancelled before the host starts.
            guest.Toggle();
            Until(() => guest.Ready, host, guest);
            guest.Toggle();
            Until(() => !guest.Ready && !host.GuestReady, host, guest);
            Check(host.Active && guest.Active && !host.CanStart, "ready cancellation");

            // Closing the host gives the guest a recoverable state.
            host.Disconnect("关闭房间");
            Until(() => !guest.Active, null, guest);
            Check(!guest.Joined && !guest.Fighting && !guest.CanStart && !guest.CanToggle &&
                !string.IsNullOrEmpty(guest.Message), "host close state");
            Pair(host, guest, Port());
            Check(!host.Ready && !guest.Ready, "ready state survived close and reconnect");
        }

        // A failed attempt can be followed by a fresh room using the same guest object.
        using (var host2 = new LobbySession(_ => { }, _ => { }))
        using (var guest2 = new LobbySession(_ => { }, _ => { }))
        {
            string port2 = Port();
            guest2.Open(false, "青雀", null, Loop, port2);
            Until(() => !guest2.Active, host2, guest2);
            Check(guest2.Message.Contains("重试"), "failed join message");
            Pair(host2, guest2, port2);
            Check(host2.Joined && guest2.Joined, "rejoin after failure");
        }

        Console.WriteLine("PASS J22 lobby recovery: validation, duplicate names, full room refusal, ready cancel, host close and retry");
    }
}
