using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;

namespace DnfPixel.Adventure
{
    // Test only: transparent, ordered TCP byte relay. Keep the lobby and E2 on the same stream.
    // Model the P14/P19 delay in 120 Hz game time, carrying fractional ticks per direction.
    sealed class Delay : IDisposable
    {
        readonly TcpListener listen = new TcpListener(IPAddress.Loopback, 0);
        readonly int server, jitter;
        Socket client, host;
        Pipe up, down;
        int tick;
        public int Port => ((IPEndPoint)listen.LocalEndpoint).Port;
        public int Batches, Min = int.MaxValue, Max, Sum;
        public Delay(int port, bool jittered)
        {
            server = port; jitter = jittered ? 35 : 0;
            listen.Start(1);
        }

        public void Begin()
        {
            ++tick;
            if (client == null && listen.Pending())
            {
                client = listen.AcceptSocket();
                host = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                host.Connect(IPAddress.Loopback, server);
                host.NoDelay = client.NoDelay = true;
                host.SendTimeout = client.SendTimeout = 1000;
                up = new Pipe(client,host,7);
                down = new Pipe(host,client,61);
            }
            up?.Deliver(this); down?.Deliver(this);
        }
        public void End() { up?.Capture(this); down?.Capture(this); }
        public void Dispose() { client?.Dispose(); host?.Dispose(); listen.Stop(); }

        sealed class Pipe
        {
            readonly Queue<(int start,int delay,byte[] bytes)> fifo = new Queue<(int,int,byte[])>();
            readonly Socket src,dst;
            readonly Random random;
            double carry;
            public Pipe(Socket from,Socket to,int seed) { src=from; dst=to; random=new Random(seed); }

            public void Capture(Delay clock)
            {
                int n = Math.Min(src.Available,65536);
                if (n == 0) return;
                byte[] bytes = new byte[n];
                Array.Resize(ref bytes,src.Receive(bytes));
                carry += (60 + random.Next(-clock.jitter,clock.jitter+1)) * .120;
                int delay = (int)carry; carry -= delay;
                fifo.Enqueue((clock.tick,delay,bytes));
            }
            public void Deliver(Delay clock)
            {
                while (fifo.Count>0 && clock.tick-fifo.Peek().start>=fifo.Peek().delay)
                {
                    var batch=fifo.Dequeue(); int d=clock.tick-batch.start;
                    ++clock.Batches; clock.Sum+=d;
                    clock.Min=Math.Min(clock.Min,d); clock.Max=Math.Max(clock.Max,d);
                    for (int sent=0;sent<batch.bytes.Length;)
                    {
                        int n=dst.Send(batch.bytes,sent,batch.bytes.Length-sent,SocketFlags.None);
                        if (n==0) throw new InvalidOperationException("relay closed");
                        sent+=n;
                    }
                }
            }
        }
    }
}
