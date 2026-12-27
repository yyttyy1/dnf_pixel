using System;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using DnfPixel.Adventure;

public static class LanTests
{
    const string Loop = "127.0.0.1";

    static void Check(bool condition, string label)
    {
        if (!condition) throw new Exception(label);
    }

    static void Pump(Func<bool> done, params LanPeer[] peers)
    {
        var sw = Stopwatch.StartNew();
        do
        {
            foreach (var peer in peers) peer.Tick();
            if (done()) return;
            Thread.Sleep(2);
        } while (sw.ElapsedMilliseconds < 7500);
        throw new Exception("Timed out: " + string.Join(", ", Array.ConvertAll(peers, p => p.Status)));
    }

    static void Pair(LanPeer host, LanPeer guest)
    {
        Check(host.Host(0, Loop) && host.Listening && host.IsHost, host.Status);
        Check(guest.Join(Loop, host.Port) && guest.Connecting && !guest.IsHost, guest.Status);
        Pump(() => host.Connected && guest.Connected, host, guest);
        Check(!host.Listening && !guest.Connecting, "extra listener");
    }

    static void Exchange()
    {
        using (var host = new LanPeer())
        using (var guest = new LanPeer())
        {
            Check(!guest.Join("255.255.255.255", 12000), "address accepted");
            Check(!host.Host(-1, Loop) && !guest.Join(Loop, 65536), "bad port");
            Pair(host, guest);
            string largest = new string('剑', 5461) + "!";
            Check(!host.Send(null) && !host.Send("") && !host.Send(largest + "1") && !guest.Send("\ud800"), "bounds");
            Check(host.Send(largest), "maximum frame");
            for (int i = 0; i < 100; i++) Check(guest.Send(i + "\n灯🔥\0"), "send");
            int count = 0;
            bool got = false;
            Pump(() => {
                while (host.TryReceive(out string fromGuest)) Check(fromGuest == (count++) + "\n灯🔥\0", "FIFO");
                if (guest.TryReceive(out string fromHost)) { Check(fromHost == largest, "large payload"); got = true; }
                return got && count == 100;
            }, host, guest);
            int port = host.Port;
            Check(host.Send("再会"), "farewell");
            host.Close();
            Pump(() => guest.TryReceive(out string bye) && bye == "再会", guest);
            Pump(() => !guest.Connected && guest.Error.Length > 0, guest);
            Check(host.Host(port, Loop), "reopen: " + host.Error);
            Check(!guest.Host(port, Loop) && guest.Error.Length != 0, "duplicate host");
            Check(guest.Join("localhost", port), "retry");
            Pump(() => host.Connected && guest.Connected, host, guest);
            Check(guest.Send("stale"), "stale");
            guest.Close();
            Pump(() => host.TryReceive(out _), host);
            Pump(() => !host.Connected, host);
            Check(guest.Join(Loop, port), "join closed");
            Pump(() => !guest.Connecting, guest);
            Check(!guest.Connected && guest.Error.Length != 0, "closed host");
            Check(guest.Join(Loop, port), "cancel connect");
            guest.Close();
            Pair(host, guest);
            Check(!host.TryReceive(out _) && !guest.TryReceive(out _), "old payload");
        }
        Console.WriteLine("PASS ordered duplex UTF-8, limits, leave, same-port reopen, refusal, cancellation");
    }

    static TcpClient Raw(LanPeer host)
    {
        Check(host.Host(0, Loop), host.Status);
        var raw = new TcpClient(Loop, host.Port) { NoDelay = true };
        Pump(() => host.Connected, host);
        return raw;
    }

    static void Framing()
    {
        using (var host = new LanPeer())
        {
            using (var raw = Raw(host))
            {
                var stream = raw.GetStream();
                stream.WriteByte(0);
                Thread.Sleep(10);
                host.Tick();
                Check(host.Connected && !host.TryReceive(out _), "half header");
                stream.Write(new byte[] { 3, 0xe5 }, 0, 2);
                Thread.Sleep(10);
                host.Tick();
                Check(host.Connected && !host.TryReceive(out _), "half payload");
                stream.Write(new byte[] { 0x89, 0x91, 0, 0, 0, 1, 65 }, 0, 7);
                Pump(() => host.TryReceive(out string s) && s == "剑", host);
                Check(host.TryReceive(out string second) && second == "A", "merged, heartbeat");
            }
            foreach (byte[] invalid in new[] { new byte[] { 64, 1 }, new byte[] { 0, 1, 255 },
                Encoding.ASCII.GetBytes(string.Concat(System.Linq.Enumerable.Repeat("\0\u0001Q", 257))) })
            using (var raw = Raw(host))
            {
                raw.GetStream().Write(invalid, 0, invalid.Length);
                Pump(() => !host.Connected, host);
                Check(host.Error.Length > 0 && !host.TryReceive(out _), "malformed frame");
            }
        }
        Console.WriteLine("PASS split/merged frames, reserved heartbeat, invalid length, malformed UTF-8, overload");
    }

    static void Heartbeat()
    {
        using (var host = new LanPeer())
        using (var guest = new LanPeer())
        using (var other = new LanPeer())
        using (var paused = Raw(other))
        {
            Pair(host, guest);
            var timer = Stopwatch.StartNew();
            while (timer.ElapsedMilliseconds < 13000)
            {
                host.Tick(); guest.Tick(); other.Tick();
                Thread.Sleep(10);
            }
            Check(host.Connected && guest.Connected && !host.TryReceive(out _) && !guest.TryReceive(out _), "idle heartbeat");
            Check(!other.Connected && other.Error.Contains("超时") && paused.Available >= 2, "timeout");
        }
        Console.WriteLine("PASS live idle session and silent peer timeout (13 s)");
    }

    public static void Main()
    {
        Exchange();
        Framing();
        Heartbeat();
    }
}
