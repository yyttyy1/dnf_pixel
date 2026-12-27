using System;
using System.Globalization;
using System.Text;

namespace DnfPixel.Adventure
{
    // Ordered LAN messages. Only the host simulates; guests display validated, atomic snapshots.
    internal sealed class BellLink
    {
        readonly Action<string> send;
        internal readonly bool Host;
        internal BellRaid Raid { get; private set; } = new BellRaid();
        internal int Round { get; private set; } = 1;
        int sent, received, guest, guestEdges, localEdges, lastKeys = -1;
        double budget, untilSend, guestAge;
        internal bool Waiting => !Host && received == 0;

        internal BellLink(bool host, Action<string> send)
        {
            Host = host;
            this.send = send;
        }

        internal void Advance(float seconds, int keys)
        {
            if (float.IsNaN(seconds)) return;
            double dt = Math.Max(0, Math.Min(0.25, seconds));
            untilSend -= dt;
            keys = Raid.Over ? 0 : (keys & BellRaid.All);
            if (!Host)
            {
                if (!Raid.Over && (keys != lastKeys || untilSend <= 0))
                {
                    lastKeys = keys;
                    untilSend = 0.05;
                    send("D|I|" + Round + "|" + (++sent) + "|" + keys);
                }
                return;
            }
            if (Raid.Over && Raid.Votes == 3)
            {
                Raid = new BellRaid();
                Round++;
                guest = guestEdges = localEdges = 0;
                budget = guestAge = untilSend = 0;
            }
            bool wasOver = Raid.Over;
            guestAge += dt;
            if (guestAge > 0.4) guest = guestEdges = 0;
            // Latch quick taps across high-refresh frames and same-frame packet bursts.
            localEdges |= keys & (BellRaid.Jump | BellRaid.Heavy | BellRaid.Slash);
            budget += dt * BellRaid.Hz;
            while (budget >= 1)
            {
                budget--;
                Raid.Step(keys | localEdges, guest | guestEdges);
                localEdges = guestEdges = 0;
            }
            if (untilSend <= 0 || wasOver != Raid.Over)
            {
                untilSend = Raid.Over ? 0.25 : 0.05;
                send(Snapshot());
            }
        }

        internal void Retry()
        {
            if (!Raid.Over) return;
            if (Host) { Raid.Votes |= 1; untilSend = 0; }
            else send("D|R|" + Round + "|" + (++sent));
        }

        internal void Receive(string message)
        {
            if (message == null || message.Length > 512 || !message.StartsWith("D|", StringComparison.Ordinal)) return;
            string[] a = message.Split('|');
            if (a.Length < 4 || !Number(a[2], out int round) || !Number(a[3], out int seq)
                || seq <= received || round < Round) return;
            if (Host)
            {
                if (round != Round) return;
                if (!Raid.Over && a.Length == 5 && a[1] == "I" && Number(a[4], out int keys) && keys <= BellRaid.All)
                {
                    guest = keys;
                    guestEdges |= keys & (BellRaid.Jump | BellRaid.Heavy | BellRaid.Slash);
                    guestAge = 0;
                }
                else if (Raid.Over && a.Length == 4 && a[1] == "R")
                {
                    Raid.Votes |= 2;
                    untilSend = 0;
                }
                else return;
            }
            else
            {
                if (round > Round + 1 || a[1] != "S" || !Decode(a, out BellRaid incoming)) return;
                if (round == Round && (incoming.Time < Raid.Time || Raid.Over && !incoming.Over)) return;
                if (round != Round) { Round = round; lastKeys = -1; }
                Raid = incoming;
            }
            received = seq;
        }

        static bool Number(string s, out int n) => int.TryParse(s, NumberStyles.None, CultureInfo.InvariantCulture, out n);

        string Snapshot()
        {
            var r = Raid;
            var sb = new StringBuilder(180).Append("D|S|").Append(Round).Append('|').Append(++sent);
            sb.Append('|').Append(r.Time).Append('|').Append(r.Hp).Append('|').Append(r.Timer).Append('|').Append(r.Pairs)
                .Append('|').Append(r.Hold).Append('|').Append(r.Lane).Append('|').Append(r.Flash).Append('|').Append(r.Votes)
                .Append('|').Append(r.Exposed ? 1 : 0);
            foreach (var p in r.Team)
                sb.Append('|').Append(p.X).Append('|').Append(p.Y).Append('|').Append(p.Hp).Append('|').Append(p.Swing)
                    .Append('|').Append(p.Smash).Append('|').Append(p.Leap).Append('|').Append(p.Hurt).Append('|').Append(p.Rescue)
                    .Append('|').Append(p.Damage).Append('|').Append(p.Saves).Append('|').Append(p.Input);
            return sb.ToString();
        }

        static bool Decode(string[] a, out BellRaid r)
        {
            r = null;
            if (a.Length != 35) return false;
            int pos = 4;
            bool valid = true;
            int Read(int max, int min = 0)
            {
                if (!Number(a[pos++], out int n) || n < min || n > max) valid = false;
                return n;
            }
            r = new BellRaid
            {
                Time = Read(BellRaid.MaxTime), Hp = Read(BellRaid.Core), Timer = Read(BellRaid.Shield, 1),
                Pairs = Read(90), Hold = Read(BellRaid.Charge), Lane = Read(330, 205), Flash = Read(15),
                Votes = Read(3), Exposed = Read(1) != 0
            };
            foreach (var p in r.Team)
            {
                p.X = Read(852, 48); p.Y = Read(330, 205); p.Hp = Read(100);
                p.Swing = Read(BellRaid.HeavyTime); p.Smash = Read(BellRaid.HeavyWait); p.Leap = Read(BellRaid.LeapWait);
                p.Hurt = Read(28); p.Rescue = Read(BellRaid.Revive); p.Damage = Read(BellRaid.Core);
                p.Saves = Read(90); p.Input = Read(BellRaid.All);
            }
            return valid && r.Team[0].Damage + r.Team[1].Damage == BellRaid.Core - r.Hp;
        }
    }
}
