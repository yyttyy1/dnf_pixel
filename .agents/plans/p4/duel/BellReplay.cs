using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using static DnfPixel.Adventure.BellRaid;

static class BellReplay
{
    static void Check(bool pass, string why)
    {
        if (!pass) throw new Exception(why);
    }

    static void Rules()
    {
        var r = new BellRaid();
        for (int i = 0; i < BeamPeriod; i++) r.Step(Slash | Heavy, Guard);
        Check(r.Hp == Core && r.Team[0].Hp == 77 && r.Team[1].Hp == 96, "shield / guard");
        for (int i = 0; i < BeamPeriod; i++) r.Step(i == BeamPeriod-35 ? Jump : 0, i >= BeamPeriod-60 ? Up : 0);
        Check(r.Team[0].Hp == 77 && r.Team[1].Hp == 96, "jump / leave lane");
        r.Team[0].Hit(100);
        for (int i=0; i<138; i++) r.Step(0, Left | Down);
        for (int i=0; i<65; i++) r.Step(0, Up | Help);
        r.Step(0, 0);
        for (int i=0; i<Revive-1; i++) r.Step(0, Help);
        Check(r.Team[0].Hp == 0, "rescue interrupted");
        r.Step(0, Help);
        Check(r.Team[0].Hp == 60 && r.Team[1].Saves == 1, "rescue completes once");
        var stalled = new BellRaid();
        for (int i=0; i<Shield; i++) stalled.Step(Guard, Guard);
        Check(stalled.Hp == Core && stalled.Team[1].Hp == 49, "shield timeout");
        var timeout = new BellRaid();
        timeout.Time = MaxTime-1;
        timeout.Step(0,0);
        Check(timeout.Over && timeout.Team[1].Hp > 0, "timeout ends live fight");
    }

    static int Play(BellRaid r, int i)
    {
        var p = r.Team[i];
        int x = r.Exposed ? (i == 0 ? 352 : 548) : r.PadX(i);
        int y = r.Exposed ? Y : r.PadY(i);
        int move = (p.X < x-24 ? Right : p.X > x+24 ? Left : 0) | (p.Y < y-12 ? Down : p.Y > y+12 ? Up : 0);
        return move | Slash | Heavy | (r.BeamIn <= 55 ? Jump : 0);
    }

    static void Wire()
    {
        var snapshots = new Queue<string>();
        var commands = new Queue<string>();
        var h = new BellLink(true, snapshots.Enqueue);
        var g = new BellLink(false, commands.Enqueue);
        h.Receive("D|S|1|300|0|0");
        h.Receive("D|I|1|300|512");
        h.Receive("D|I|1|1|2");
        h.Receive("D|I|1|1|1");
        h.Advance(0.1f,0);
        int fx = h.Raid.Team[1].X;
        Check(fx > 588 && h.Raid.Team[0].X == 312, "invalid and duplicate commands");
        h.Advance(.25f,0);
        fx = h.Raid.Team[1].X;
        h.Advance(.25f,0);
        Check(h.Raid.Team[1].X == fx, "missing input release");
        string latest = "";
        for (int frame=0; frame<5400 && !g.Raid.Over; frame++)
        {
            g.Advance(1f/60f,Play(g.Raid,1));
            h.Advance(1f/60f,Play(h.Raid,0));
            // Periodic bursts: up to ~67ms in either direction.
            if (frame % 4 != 0) continue;
            while (commands.Count > 0) h.Receive(commands.Dequeue());
            while (snapshots.Count > 0) { latest = snapshots.Dequeue(); g.Receive(latest); }
        }
        Check(g.Raid.Over && h.Raid.Hp == 0 && g.Raid.Hp == 0 && h.Raid.Time == g.Raid.Time, "synchronized victory");
        Check(g.Raid.Team[1].Damage > 0 && g.Raid.Pairs >= 2, "cooperative pressure");
        g.Retry();
        h.Receive(commands.Dequeue());
        h.Advance(.02f,0);
        Check(h.Round == 1, "no unilateral reset");
        h.Retry();
        h.Advance(.02f,0);
        h.Receive("D|I|1|50000|2");
        h.Advance(.02f,0);
        while (snapshots.Count > 0) g.Receive(snapshots.Dequeue());
        g.Receive(latest);
        g.Receive("D|S|2|10000|invalid");
        Check(h.Round == 2 && g.Round == 2 && g.Raid.Hp == Core && h.Raid.Team[1].X == 588, "stale command and snapshot");
        for (int i=0; i<1200 && !h.Raid.Over; i++) h.Advance(1f/60f,0);
        while (snapshots.Count > 0) g.Receive(snapshots.Dequeue());
        Check(h.Raid.Over && g.Raid.Over && g.Raid.Hp == Core, "synchronized defeat");
        h.Retry();
        g.Retry();
        h.Receive(commands.Dequeue());
        h.Advance(.02f,0);
        g.Receive(snapshots.Dequeue());
        Check(g.Round == 3 && g.Raid.Team[0].Hp == 100 && g.Raid.Pairs == 0, "clean retry after defeat");
    }

    static void Main()
    {
        Rules();
        Wire();
        Console.WriteLine("PASS BellRaid rules, revival, delay, victory, defeat, synchronized retries, stale messages");
    }
}
