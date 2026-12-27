using System;
using System.Text;
using DnfPixel.Adventure;
using static DnfPixel.Adventure.BellRaid;

// One process per seat. The controller supplies only a scenario and clock;
// movement, attacks and rescue always use this process's own view of the fight.
sealed class Seat
{
    const string Loop = "127.0.0.1";
    const float Dt = 1f / 60;
    readonly LobbySession room;
    BellLink link;

    Seat()
    {
        room = new LobbySession(on => link = on ? new BellLink(room.Host, room.SendDuel) : null,
            packet => link.Receive(packet));
    }

    static int Walk(Fighter p, int x, int y)
    {
        int input = 0;
        if (p.X < x - 27) input |= Right;
        if (p.X > x + 27) input |= Left;
        if (p.Y < y - 15) input |= Down;
        if (p.Y > y + 15) input |= Up;
        return input;
    }

    int Play(string scenario)
    {
        if (scenario == "idle" || link.Waiting || link.Raid.Over) return 0;
        int slot = room.Host ? 0 : 1;
        var r = link.Raid;
        var me = r.Team[slot];
        var ally = r.Team[1 - slot];
        if (me.Hp == 0) return 0;
        if (ally.Hp == 0) return Walk(me, ally.X, ally.Y) | Help;
        // Wait for four beams and shield expiry. The designated survivor blocks.
        if (scenario != "attack" && me.Saves + ally.Saves == 0)
            return scenario == (slot == 0 ? "down0" : "down1") ? 0 : Guard;
        int input = r.Exposed ? Walk(me, X + (slot == 0 ? -65 : 65), Y) | Slash | Heavy
                              : Walk(me, r.PadX(slot), r.PadY(slot));
        if (r.BeamIn <= 48) input |= Jump;
        return input;
    }

    void Command(string line, string name)
    {
        string[] a = line.Split(' ');
        switch (a[0])
        {
            case "host": room.Open(true, name, "J24", null, a[1], Loop); break;
            case "join": room.Open(false, name, null, Loop, a[1]); break;
            case "ready": room.Toggle(); break;
            case "start": room.Start(); break;
            case "back": room.Return(); break;
            case "leave": room.Disconnect("left"); break;
            case "retry": link.Retry(); break;
            case "idle": case "down0": case "down1": case "attack":
                room.Tick(Dt);
                if (link != null) link.Advance(Dt, Play(line));
                break;
            default: throw new ArgumentException(line);
        }
        if ((link != null) != room.Fighting) throw new InvalidOperationException("battle teardown");
        string state = !room.Active ? "off" : !room.Joined ? "joining" : !room.Fighting ? "hall" :
            link.Waiting ? "waiting" : link.Raid.Over ? "over" : "playing";
        var s = new StringBuilder().Append(state).Append(' ').Append(room.Host ? 0 : 1)
            .Append(' ').Append(room.HostReady ? 1 : 0).Append(room.GuestReady ? 1 : 0)
            .Append(' ').Append(room.Joined ? room.HostName + room.GuestName : "-")
            .Append(' ').Append(string.IsNullOrEmpty(room.Message) ? 0 : room.Message.Contains("超时") ? 2 : 1);
        if (link != null)
        {
            var r = link.Raid;
            s.Append(' ').Append(string.Join(" ", link.Round, r.Time, r.Hp, r.Pairs, r.Votes, r.Timer,
                r.Hold, r.Lane, r.Flash, r.Exposed ? 1 : 0));
            foreach (var p in r.Team)
                s.Append(' ').Append(string.Join(" ", p.Hp, p.Damage, p.Saves, p.Rescue, p.X, p.Y,
                    p.Swing, p.Smash, p.Leap, p.Hurt, p.Input));
        }
        Console.WriteLine(s);
    }

    static void Main(string[] args)
    {
        var seat = new Seat();
        using (seat.room)
        {
            string line;
            while ((line = Console.ReadLine()) != null) seat.Command(line, args[0]);
        }
    }
}
