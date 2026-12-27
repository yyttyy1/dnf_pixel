using System;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using DnfPixel.Adventure;

sealed class Replay
{
    const string Loop = "127.0.0.1";
    static string Port()
    {
        var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        try { return ((IPEndPoint)listener.LocalEndpoint).Port.ToString(); }
        finally { listener.Stop(); }
    }
    static void Check(bool value, string issue)
    {
        if (!value) throw new Exception(issue);
    }
    static void Until(LobbySession host, LobbySession guest, Func<bool> done)
    {
        var timer = Stopwatch.StartNew();
        while (!done())
        {
            host.Tick(.002f);
            guest.Tick(.002f);
            if (timer.ElapsedMilliseconds > 4000) throw new Exception("timeout: " + host.Message + " / " + guest.Message);
            Thread.Sleep(2);
        }
    }
    static void Pair(LobbySession host, LobbySession guest)
    {
        string port = Port();
        host.Open(true, "青雀", "回响·演练", null, port, Loop);
        guest.Open(false, "青雀", null, Loop, port);
        Until(host, guest, () => host.Joined && guest.Joined);
        Check(!host.Ready && !guest.Ready && host.Host && !guest.Host, "initial seats");
        Check(guest.Room == "回响·演练" && host.GuestName == guest.HostName, "room / repeated names");
    }
    static int Play(BellRaid raid, int slot)
    {
        var p = raid.Team[slot];
        int x = raid.Exposed ? BellRaid.X + (slot == 0 ? -64 : 64) : raid.PadX(slot);
        int y = raid.Exposed ? BellRaid.Y : raid.PadY(slot);
        int input = raid.Exposed ? BellRaid.Slash | BellRaid.Heavy : 0;
        if (p.X < x - 18) input |= BellRaid.Right;
        if (p.X > x + 18) input |= BellRaid.Left;
        if (p.Y < y - 10) input |= BellRaid.Down;
        if (p.Y > y + 10) input |= BellRaid.Up;
        if (raid.BeamIn <= 44) input |= BellRaid.Jump;
        return input;
    }
    static void Fight()
    {
        BellLink a = null, b = null;
        LobbySession host = null, guest = null;
        using (host = new LobbySession(on => a = on ? new BellLink(true, host.SendDuel) : null, msg => a.Receive(msg)))
        using (guest = new LobbySession(on => b = on ? new BellLink(false, guest.SendDuel) : null, msg => b.Receive(msg)))
        {
            Pair(host, guest);
            host.Toggle(); guest.Toggle();
            Until(host, guest, () => host.CanStart);
            host.Start();
            Until(host, guest, () => a != null && b != null);
            const float dt = 1f / 60;
            for (int i = 0; i < 6000 && !b.Raid.Over; i++)
            {
                host.Tick(dt); guest.Tick(dt);
                a.Advance(dt, Play(a.Raid, 0));
                b.Advance(dt, Play(b.Raid, 1));
                Thread.Sleep(1);
            }
            var left = a.Raid.Team[0]; var right = a.Raid.Team[1];
            Check(b.Raid.Hp == 0 && a.Raid.Hp == 0 && a.Raid.Pairs == b.Raid.Pairs && left.Damage > 0 && right.Damage > 0,
                "defeat not synced");
            Check(left.Damage == b.Raid.Team[0].Damage && right.Damage == b.Raid.Team[1].Damage, "score not synced");
            Console.WriteLine("PASS socket boss defeat: {0} paired shields, {1} + {2} dmg, {3} ticks", a.Raid.Pairs, left.Damage, right.Damage, a.Raid.Time);
            a.Retry(); b.Retry();
            for (int i = 0; i < 120 && b.Round == 1; i++)
            {
                host.Tick(dt); guest.Tick(dt);
                a.Advance(dt, 0); b.Advance(dt, 0);
                Thread.Sleep(2);
            }
            Check(a.Round == 2 && b.Round == 2 && a.Raid.Hp == BellRaid.Core && b.Raid.Hp == BellRaid.Core, "rematch");
            guest.Return();
            Until(host, guest, () => a == null && b == null);
            Console.WriteLine("PASS rematch, full HP reset, guest back to lobby");
        }
    }
    static void Main()
    {
        bool a = false, b = false;
        string atA = "", atB = "";
        using (var host = new LobbySession(on => a = on, msg => atA = msg))
        using (var guest = new LobbySession(on => b = on, msg => atB = msg))
        {
            host.Open(true, "客人", " ", null, "27961", Loop);
            Check(!host.Active && host.Message.Contains("房名"), "empty room");
            host.Open(true, "a|b", "队伍", null, "27961", Loop);
            Check(!host.Active && host.Message.Contains("昵称"), "separator");
            guest.Open(false, "客人", null, Loop, "99999");
            Check(!guest.Active && guest.Message.Contains("端口"), "port");
            Pair(host, guest);
            host.Start(); guest.Start();
            Check(!a && !b, "early start");
            guest.Toggle(); host.Toggle();
            Until(host, guest, () => host.CanStart && guest.HostReady && guest.GuestReady);
            guest.Toggle();
            Until(host, guest, () => !host.CanStart && !guest.Ready && guest.CanToggle);
            Check(!guest.CanStart, "guest authority");
            for (int i = 0; i < 5; i++)
            {
                if (!host.Ready) host.Toggle();
                guest.Toggle();
                Until(host, guest, () => host.CanStart && guest.Ready);
                guest.Start();
                Check(!a && !b, "guest start");
                host.Start();
                host.SendDuel("D|frame" + i);
                Until(host, guest, () => b && atB == "D|frame" + i);
                guest.SendDuel("D|request" + i);
                Until(host, guest, () => a && atA == "D|request" + i);
                if (i == 4) break;
                if (i % 2 == 0) guest.Return(); else host.Return();
                Until(host, guest, () => !a && !b);
                Check(!host.Ready && !guest.Ready, "return resets");
            }
            guest.Disconnect("left");
            Until(host, guest, () => !host.Active);
            Check(!a && !b && !string.IsNullOrEmpty(host.Message), "disconnect during round");
            Pair(host, guest);
            host.Dispose();
            Until(host, guest, () => !guest.Active);
            Check(!string.IsNullOrEmpty(guest.Message), "host closed");
        }
        Console.WriteLine("PASS real loopback: validation, duplicate names, readiness, authority, five rounds, bidirectional frames, both returns, disconnect and rejoin");
        Fight();
    }
}
