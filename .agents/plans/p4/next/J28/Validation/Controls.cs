using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Expedition.QuayCommand;

// Replace the two calls to the physical keyboard in the validation assembly only.
static class Keyboard
{
    internal static readonly HashSet<InputKey> Down = new HashSet<InputKey>(), Held = new HashSet<InputKey>();
    internal static void Use(InputKey[] before, InputKey[] next)
    {
        Down.Clear(); Held.Clear();
        foreach (var key in next)
        {
            Held.Add(key);
            if (!before.Contains(key)) Down.Add(key);
        }
    }
}

sealed class Controls : IDisposable
{
    static readonly byte[] Data = File.ReadAllBytes("Project/Assets/Data/Campaign.json");
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(Data,
        new JsonSerializerOptions { IncludeFields = true });
    static readonly InputKey[] Empty = Array.Empty<InputKey>();
    static int checks;
    readonly ExpeditionSeat[] seat = new ExpeditionSeat[2];
    readonly InputRouter[] router = new InputRouter[2];
    readonly ProgressionService[] profile = new ProgressionService[2];
    readonly ExpeditionOwner[] owner = new ExpeditionOwner[2];
    readonly InputKey[][] last = { Empty, Empty };
    readonly List<InputActionId>[] actions = { new List<InputActionId>(), new List<InputActionId>() };
    readonly int host, guest;
    readonly string folder;
    bool world;
    ExpeditionSeat H => seat[host];
    ExpeditionSeat G => seat[guest];

    Controls(int hostSeat, string issue = "ok")
    {
        host = hostSeat;
        guest = host ^ 1;
        folder = issue + hostSeat;
        for (int i = 0; i < 2; i++)
        {
            string player = "player" + i;
            string root = Path.GetFullPath(Path.Combine(folder, player));
            string job = i == 0 ? "swordsman" : "summoner";
            var p = RaidProfiles.Create(new ProgressionCatalog(Config), job, i == 0 ? "A" : "B");
            if (issue == "gate" && i == guest) p.claimedRewards.Remove(CampaignTables.Rules[0].CloseReward);
            var roster = new CharacterRoster(root);
            roster.Create("同名勇士", job, path => new ProfileStorage(path).Save(p));
            var service = new ProgressionService(Config, new ProfileStorage(roster.SavePath(roster.Selected)), job);
            owner[i] = ExpeditionSeat.Selected(roster, player, service);
            profile[i] = service;
            var store = new InputSettingsStore(Path.Combine(root, "input.json"));
            var map = new InputRouter(store);
            Check(map.Assign(InputActionId.MoveRight, i == 0 ? InputKey.J : InputKey.K).Changed, "rebind");
            Check(map.Assign(InputActionId.BasicAttack, InputKey.L).Changed, "attack rebind");
            router[i] = new InputRouter(store);
        }
        for (int i = 0; i < 2; i++)
        {
            bool bad(string fault) => i == guest && issue == fault;
            var other = owner[i ^ 1];
            if (bad("identity")) other = new ExpeditionOwner(other.PlayerId, "default");
            seat[i] = new ExpeditionSeat(i == host, bad("seat") ? guest : host, "room-" + folder,
                bad("version") ? "0.8" : "0.9", bad("table") ? new byte[] { 1 } : Data, Config,
                router[i], profile[i], owner[i], other, i == host ? new ExpeditionLedger(Path.Combine(folder,"journal")) : null, 103);
            seat[i].Controls.LocalAction = actions[i].Add;
        }
        Check(H.Listen() && G.Join("127.0.0.1", H.Link.Port), "open");
    }

    static void Check(bool ok, string what)
    {
        ++checks;
        if (!ok) throw new InvalidOperationException(what);
    }

    void Tick(InputKey[] hostKeys = null, InputKey[] guestKeys = null, bool settings = false, bool focus = true)
    {
        void Move(int i, InputKey[] keys)
        {
            Keyboard.Use(last[i], keys);
            if (world) seat[i].Poll(1d/120, i != guest || focus, i == guest && settings);
            else seat[i].Frame(1d/120, i != guest || focus, i == guest && settings);
            last[i] = keys;
        }
        Move(guest, guestKeys ?? Empty);
        Move(host, hostKeys ?? Empty);
    }

    void Wait(Func<bool> until, string why, InputKey[] guestKeys = null)
    {
        for (int i = 0; !until() && i < 180; i++)
        {
            Tick(null, guestKeys);
            if ((i & 7) == 0) Thread.Sleep(1);
        }
        Check(until(), $"{why} H={H.Link.Error} G={G.Link.Error} {G.Message}");
    }

    void Both(QuayCommand command)
    {
        int count = H.Authority.Accepted + 2;
        Check(H.Send(H.View.Quay.Ticket, command) && G.Send(G.View.Quay.Ticket, command), "send " + command);
        if (command == Open) Check(profile[guest].ActiveAdventures == 1 && !G.Send(Open), "pending gate lock");
        Wait(() => H.Authority.Accepted == count, "accept " + command);
        long min = H.View.Quay.Revision;
        Wait(() => G.View?.Quay.Revision >= min && !G.Link.WaitingRelease && !H.Link.WaitingRelease, "sync " + command);
    }

    void Run()
    {
        Wait(() => H.Link.Joined && G.Link.Joined && !G.Link.WaitingRelease && !H.Link.WaitingRelease, "handshake");
        Check(H.Link.LocalSeat == host && G.Link.LocalSeat == guest && G.View.Quay.Ticket.Seat == guest &&
            H.View.Quay.Ticket.Seat == host && H.Link.PeerId == owner[guest].PlayerId, "fixed roster");
        Tick(null, new[]{InputKey.Z});
        Tick();
        Check(actions[guest].SequenceEqual(new[] { InputActionId.Interact }), "context key");
        actions[guest].Clear();
        world = true;
        Tick(null, new[]{InputKey.Z});
        Tick();
        Check(actions[guest].Count == 0 && !H.Send(G.View.Quay.Ticket, Ready), "world owns input / no cross tickets");
        var lobbyTicket = G.View.Quay.Ticket;
        foreach (var command in new[] { Ready, NearRing, ConfirmRing, Loaded, Arrived, NearGate, Open }) Both(command);
        Check(!G.Send(lobbyTicket, Open), "old lobby ticket");
        Check(profile.All(p => p.ActiveAdventures == 1) && H.Authority.Starts == 1, "both builds locked");
        var first = H.View.Battle.Seats;
        Check(first[0].Job == "swordsman" && first[1].Job == "summoner", "battle roster");
        var right = new[] { host == 0 ? InputKey.J : InputKey.K };
        var move = new[] { guest == 0 ? InputKey.J : InputKey.K };
        for (int k = 0; k < 8; k++) Tick(right, new[] { InputKey.RightArrow });
        var next = H.View.Battle.Seats;
        Check(next[host].X > first[host].X && next[guest].X == first[guest].X, "host move only");
        for (int k = 0; k < 8; k++) Tick(null, move);
        var moved = H.View.Battle.Seats;
        Check(moved[guest].X > first[guest].X && moved[host].X == next[host].X, "guest move only");
        Tick(null, new[] { InputKey.Escape, InputKey.M });
        long before = H.Link.Tick;
        for (int k = 0; k < 16; k++) Tick(right, move, settings: true);
        for (int k = 0; k < 16; k++) Tick(right, move, focus: false);
        Check(H.Link.Tick == before + 32 && H.View.Battle.Seats[guest].X == moved[guest].X &&
            H.View.Battle.Seats[host].X > moved[host].X && actions[guest].SequenceEqual(new[] { InputActionId.Pause, InputActionId.Mute }) &&
            actions[host].Count == 0, "settings and focus local only");
        Tick(null, move);
        Check(G.Link.WaitingRelease, "focus wait");
        Tick();
        Check(!G.Link.WaitingRelease, "release");
        var latest = H.View.Battle;
        string run = H.Link.RunId;
        G.Link.Interrupt();
        var held = new[] { InputKey.R, InputKey.Z, InputKey.LeftArrow, move[0], InputKey.L };
        Wait(() => H.Link.Reconnecting, "drop", held);
        Check(G.CanReturn && H.CanReturn && G.View == null && G.HudView?.Battle != null,
            "frozen HUD is not an active guest ticket");
        for (int k = 0; k < 10; k++) Tick(right, held);
        Check(G.Link.Reconnect() && profile.All(p => p.ActiveAdventures == 1), "keep local lock");
        Wait(() => G.Link.Joined && H.Link.Joined, "rejoin", held);
        Check(G.Link.WaitingRelease && G.Link.RunId == run && G.View.Battle.Elapsed > latest.Elapsed &&
            G.View.Battle.Seats[guest].X == latest.Seats[guest].X && G.View.Battle.Seats[guest].Mp == latest.Seats[guest].Mp &&
            H.Authority.Resumes == 1 && H.Authority.Starts == 1 && !G.Send(Arrived), "resumed state");
        Console.WriteLine($"PASS resume hostSeat={host} guestSeat={guest} sameRun=true elapsed={latest.Elapsed}->{G.View.Battle.Elapsed} guestX={latest.Seats[guest].X:F2}->{G.View.Battle.Seats[guest].X:F2} guestMp={latest.Seats[guest].Mp}->{G.View.Battle.Seats[guest].Mp} waitingRelease={G.Link.WaitingRelease}");
        Tick(null, new[] {InputKey.R});
        Check(G.Link.WaitingRelease && actions[guest].Count == 2, "retry still physically held");
        Tick();
        Check(!G.Link.WaitingRelease && G.Send(Arrived), "fresh map ACK");
        Wait(() => G.View.Quay.Arrived, "arrive");
        for (int k = 0; k < 6; k++) Tick(null, move);
        Check(H.View.Battle.Seats[guest].X > latest.Seats[guest].X, "fresh movement");
        var step = H.Link.Step;
        var inputs = new List<RaidPress>();
        H.Link.Step = (a,b) => {
            inputs.Add(ExpeditionIntent.Decode(guest == 0 ? a : b, G.View.Slots));
            step(a,b);
        };
        Tick(null, new[] { InputKey.X });
        Tick();
        Check(!inputs.Any(i => i.Combat.BasicAttack), "factory X must be unused");
        var chord = new[] { InputKey.L, InputKey.A, InputKey.S, InputKey.D, InputKey.C, InputKey.Q, InputKey.E,
            InputKey.F, InputKey.G, InputKey.H, InputKey.Z, InputKey.UpArrow, move[0] };
        for (int k = 0; k < 10; k++) Tick(null, chord);
        Tick();
        Check(inputs.Count(i => i.Combat.BasicAttack) == 1, "tap delivered once");
        var edge = inputs.Single(i => i.Combat.BasicAttack);
        var c = edge.Combat;
        Check(c.Chase && c.Break && c.Guard && c.Jump && c.Updraft && c.Traverse && c.TraverseX == 1 &&
            c.TraverseY == -1 && c.Ward == (guest == 1) && edge.InteractHeld && G.View.Slots.All(id =>
                string.IsNullOrEmpty(id) || c.Requests(id)), "J26 action and slots");
        Check(guest == 0 ? c.Held == SummonHold.None : (int)c.Held == 15 &&
            inputs.Count(i => (int)i.Combat.Held == 15) > 1, "summon held on repeated frames");
        H.Link.Step = step;
        var x = H.View.Battle.Seats[guest].X;
        long tick = H.Link.Tick;
        int routes = 0;
        Check(H.Return(ExpeditionDestination.Lobby, d => { if (d == ExpeditionDestination.Lobby) routes++; }), "host out");
        Wait(() => G.CanReturn, "guest exit");
        Check(G.Return(ExpeditionDestination.Town, d => { if (d == ExpeditionDestination.Town) routes++; }) &&
            !G.Return(ExpeditionDestination.Lobby, d => routes++) && routes == 2 && profile.All(p => p.ActiveAdventures == 0), "release both");
        Check(!Directory.EnumerateFiles(folder, "*.win", SearchOption.AllDirectories).Any(), "no unpaid victory");
        Console.WriteLine($"PASS J26 input hostSeat={host} guestSeat={guest} tick={tick} guestX={x:F2} seq={H.Link.HostSequence}/{H.Link.GuestSequence} starts=1 resumes=1 exits=2 locks=0");
    }

    bool ImmediateExit(bool hostLeaves, bool silent)
    {
        Wait(() => H.Link.Joined && G.Link.Joined, "immediate join");
        var initiator = hostLeaves ? H : G;
        var other = hostLeaves ? G : H;
        if (silent) initiator.Link.Interrupt(); // physical cut with no farewell
        initiator.Dispose();
        Wait(() => other.CanReturn, "immediate exit");
        bool fallback = other.Link.Reconnecting;
        int selected = 0;
        var output = hostLeaves ? ExpeditionDestination.Town : ExpeditionDestination.Lobby;
        Check(other.Message.Contains("大厅") && other.Message.Contains("本镇") && other.Return(output, d =>
            { if (d == output) selected++; }) && selected == 1 && !other.CanReturn && other.Link.Closed,
            "both paths available on immediate exit");
        Console.WriteLine($"PASS exit hostSeat={host} leftSeat={initiator.Link.LocalSeat} silent={silent} reconnecting={fallback} returnedSeat={other.Link.LocalSeat} destination={output} navigations={selected}");
        return fallback;
    }

    static void Main()
    {
        foreach (string issue in new[] { "version", "table", "seat", "identity", "gate" })
        {
            using var pair = new Controls(0, issue);
            pair.Wait(() => pair.H.Link.Closed && pair.G.Link.Closed, issue);
            Check(pair.H.Authority.Starts == 0 && pair.H.Link.Tick == 0 && pair.H.Link.Error == pair.G.Link.Error,
                "admission " + issue + " " + pair.H.Link.Error + " / " + pair.G.Link.Error);
            Console.WriteLine("PASS admission " + issue + ": " + pair.G.Link.Error);
        }
        foreach (int host in new[] { 0, 1 })
        {
            using var pair = new Controls(host);
            pair.Run();
        }
        int count = 0, fallback = 0;
        foreach (int host in new[] { 0, 1 })
        foreach (bool leave in new[] { true, false })
        foreach (bool silent in new[] { false, true })
        {
            using var pair = new Controls(host, "immediate" + count++);
            if (pair.ImmediateExit(leave, silent)) fallback++;
        }
        Check(fallback >= 4, "unclean disconnect exercised");
        Console.WriteLine($"PASS immediate exit recovery={count} (without farewell={fallback}); fixed seats 0/1, host/guest leave");
        Console.WriteLine("PASS J28 controls checks=" + checks);
    }

    public void Dispose() { H.Dispose(); G.Dispose(); }
}
