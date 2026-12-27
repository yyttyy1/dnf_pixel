using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;
using System.Threading;

namespace DnfPixel.Expedition
{
    // Test-only. Like J24/relay.py, delay bytes FIFO on both real loopback sockets;
    // never decode, fabricate or reorder LanPeer frames. Time is in simulated 120 Hz ticks.
    public sealed class ExpeditionLoop : IDisposable
    {
        const string Local = "127.0.0.1";
        readonly ExpeditionLink host, guest;
        readonly int rttMs, jitterMs;
        TcpListener listener;
        Socket toHost, toGuest;
        Pipe up, down;
        int frame;

        public int MinDelayTicks { get; private set; } = int.MaxValue;
        public int MaxDelayTicks { get; private set; }
        public long Bursts { get; private set; }
        public long DelaySum { get; private set; }

        public ExpeditionLoop(ExpeditionLink host, ExpeditionLink guest, int rttMs = 0, int jitterMs = 0)
        {
            if (!host.Host || guest.Host || rttMs < 0 || jitterMs < 0) throw new ArgumentException();
            this.host = host;
            this.guest = guest;
            this.rttMs = rttMs;
            this.jitterMs = jitterMs;
        }

        public bool Open(string roomId)
        {
            if (!host.Listen(roomId, 0, Local)) return false;
            int port = host.Port;
            if (rttMs + jitterMs > 0)
            {
                listener = new TcpListener(IPAddress.Loopback, 0);
                listener.Start(1);
                port = ((IPEndPoint)listener.LocalEndpoint).Port;
            }
            if (!guest.Join(Local, port)) return false;
            for (int i = 0; i < 600 && !guest.Closed; ++i)
            {
                Tick();
                if (host.Joined && guest.Joined && !host.WaitingRelease && !guest.WaitingRelease)
                {
                    // Let the first neutral sample reach the authority, also under jitter.
                    for (int n = 0; n < 180 && host.GuestSequence == 0; ++n) Tick();
                    return host.Joined && guest.Joined && host.GuestSequence != 0;
                }
            }
            return false;
        }

        public void Tick(int hostKeys = 0, int guestKeys = 0, bool hostMuted = false, bool guestMuted = false)
        {
            frame++;
            if (listener != null && toGuest == null && listener.Pending())
            {
                toGuest = listener.AcceptSocket();
                toHost = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                toHost.Connect(IPAddress.Loopback, host.Port);
                toHost.NoDelay = toGuest.NoDelay = true;
                toHost.SendTimeout = toGuest.SendTimeout = 1000;
                up = new Pipe(this, toGuest, toHost, 7);
                down = new Pipe(this, toHost, toGuest, 61);
            }
            up?.Deliver();
            down?.Deliver();
            guest.Advance(1.0 / ExpeditionLink.Hz, guestKeys, guestMuted);
            host.Advance(1.0 / ExpeditionLink.Hz, hostKeys, hostMuted);
            up?.Collect();
            down?.Collect();
            // Only yield during connection setup. Delay and short outages use the game clock.
            if (!guest.Joined && !guest.Closed && (frame < 4 || frame % 32 == 0)) Thread.Sleep(1);
        }

        public void Drop()
        {
            if (!host.Joined || !guest.Joined) throw new InvalidOperationException("Both seats must be online.");
            ClosePipe();
            guest.Interrupt();
            for (int i = 0; i < 120 && host.Joined; i++)
            {
                host.Advance(0);
                if (host.Joined) Thread.Sleep(1);
            }
            if (!host.Reconnecting || !guest.Reconnecting) throw new InvalidOperationException("No reconnect reservation.");
        }

        void ClosePipe()
        {
            toHost?.Dispose();
            toGuest?.Dispose();
            toHost = toGuest = null;
            up = down = null;
        }

        public void Dispose()
        {
            ClosePipe();
            listener?.Stop();
            guest.Dispose();
            host.Dispose();
        }

        sealed class Pipe
        {
            readonly ExpeditionLoop loop;
            readonly Socket source, destination;
            readonly Queue<Tuple<int, int, byte[]>> pending = new Queue<Tuple<int, int, byte[]>>();
            readonly Random random;
            double remainder;
            bool eof;
            public Pipe(ExpeditionLoop loop, Socket source, Socket destination, int seed)
            {
                this.loop = loop;
                this.source = source;
                this.destination = destination;
                random = new Random(seed);
            }

            public void Collect()
            {
                if (eof || !source.Poll(0, SelectMode.SelectRead)) return;
                int size = Math.Min(65536, source.Available);
                var bytes = new byte[size];
                if (size != 0) Array.Resize(ref bytes, source.Receive(bytes));
                eof = bytes.Length == 0;
                double ms = Math.Max(0, loop.rttMs * 0.5 + random.Next(-loop.jitterMs, loop.jitterMs + 1));
                remainder += ms * ExpeditionLink.Hz / 1000;
                int ticks = (int)remainder;
                remainder -= ticks;
                pending.Enqueue(Tuple.Create(loop.frame, Math.Max(1, ticks), bytes));
            }

            public void Deliver()
            {
                while (pending.Count != 0 && loop.frame - pending.Peek().Item1 >= pending.Peek().Item2)
                {
                    var item = pending.Dequeue();
                    byte[] data = item.Item3;
                    if (data.Length == 0) { destination.Shutdown(SocketShutdown.Send); return; }
                    int delay = loop.frame - item.Item1;
                    loop.MinDelayTicks = Math.Min(loop.MinDelayTicks, delay);
                    loop.MaxDelayTicks = Math.Max(loop.MaxDelayTicks, delay);
                    loop.DelaySum += delay;
                    loop.Bursts++;
                    for (int offset = 0; offset < data.Length;)
                    {
                        int sent = destination.Send(data, offset, data.Length - offset, SocketFlags.None);
                        if (sent == 0) throw new InvalidOperationException("Loopback stream closed.");
                        offset += sent;
                    }
                }
            }
        }
    }
}
