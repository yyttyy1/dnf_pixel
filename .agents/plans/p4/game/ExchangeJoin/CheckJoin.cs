using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text.Json;
using System.Threading;
using DnfPixel.Adventure;
using DnfPixel.Progression;
using DnfPixel.Combat;

static class CheckJoin
{
    static CombatConfig config;
    static int checks;
    static string mode;
    const string Ore = "iron_ore", Wood = "ash_wood", Loop = "127.0.0.1";
    static void Need(bool ok, string why) { if (!ok) throw new Exception(why); checks++; }
    static string[] Find(string root, string mask) => Directory.GetFiles(root, mask, SearchOption.AllDirectories);
    static string Pending => Find("guest", "*.pending").Single();
    static string PairFile => Find("host", "*.duo").Single();
    static string Port()
    {
        using var socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
        socket.Bind(new IPEndPoint(IPAddress.Loopback, 0));
        return ((IPEndPoint)socket.LocalEndPoint).Port.ToString();
    }

    sealed class Rooms : IDisposable
    {
        internal readonly ExchangeRoom A, B;
        internal readonly ExchangePanel Left, Right;
        internal Rooms(string hostId = "hero", string guestId = "partner")
        {
            A = new ExchangeRoom(config, "host", hostId);
            B = new ExchangeRoom(config, "guest", guestId);
            Left = new ExchangePanel(A);
            Right = new ExchangePanel(B);
            string port = Port();
            Need(A.Connect(true, "甲"+mode, "房间"+mode, "", port, Loop), A.Message);
            Need(B.Connect(false, "乙"+mode, "", Loop, port), B.Message);
            Wait(() => A.Ready && B.Ready && !B.Waiting);
            Need(A.Host && !B.Host && A.View.Seller != B.View.Seller && A.PeerName == "乙"+mode &&
                B.PeerName == "甲"+mode, "bound host/guest");
        }
        internal void Wait(Func<bool> until, bool pollGuest = true)
        {
            var time = Stopwatch.StartNew();
            while (!until())
            {
                A.Tick(.002f);
                if (pollGuest) B.Tick(.002f);
                Left.Update(); Right.Update();
                if (time.ElapsedMilliseconds > 4500 || !A.Active || !B.Active)
                    throw new Exception($"room timeout: A={A.Message} B={B.Message}");
                Thread.Sleep(2);
            }
        }
        internal void Action(ExchangePanel panel, ExchangeOp op, string item, int quantity, bool npc = false)
        {
            var card = Select(panel, op, item, quantity, npc);
            int before = B.Version;
            Need(panel.Review() && !panel.Review() && panel.Confirm() && !panel.Confirm(), "one click cannot pay twice");
            Wait(() => B.Version > before && !B.Waiting);
            Need(panel.Room.View.Accepted, op + ":" + panel.Room.Message);
            Console.WriteLine($"{(panel == Left ? "host" : "guest")} {op} {card.Item} x{quantity}, gold A={A.View.Gold} B={B.View.Gold}, pending A={A.View.Unclaimed} B={B.View.Unclaimed}");
        }
        public void Dispose() { B.Dispose(); A.Dispose(); }
    }

    static ExchangeCard Select(ExchangePanel panel, ExchangeOp op, string item, int quantity, bool npc = false)
    {
        panel.Select(op, 0);
        int index = Array.FindIndex(panel.Rows, row => row.Item == item && row.Npc == npc);
        Need(index >= 0, "card missing "+item);
        panel.Select(op, index);
        if (quantity > 1) panel.Step(quantity - 1);
        Need(panel.CanSubmit && panel.Count == quantity && !panel.Confirm(), "review required "+op);
        return panel.Current;
    }

    static void Prepare()
    {
        var solo = new ProgressionService(config, new ProfileStorage("solo.json"), "swordsman");
        Need(solo.TryCommitAtomic(p => { p.gold = 321; return null; }, out _) && AuctionBook.Open(solo, null, out _), "solo");
        var page = new AuctionBook(solo);
        Need(page.IsOpen && page.Shelf.All(x => x.NpcSeller) && new TradeDesk(solo).Offer.Empty, "solo flow");
        File.Copy("solo.json", "solo.saved");
        using var rooms = new Rooms();
        var a = rooms.A; var b = rooms.B;
        Need(a.View.Gold == 90 && b.View.Gold == 90 && a.View.Cards.Single(c => c.Op == ExchangeOp.Post && c.Item == Ore).Limit == 5,
            "initial provisions");
        rooms.Action(rooms.Left, ExchangeOp.Post, Ore, 4);
        Select(rooms.Right, ExchangeOp.Buy, Ore, 2);
        Need(rooms.Right.Review() && rooms.Right.Total == 18 && rooms.Right.Balance == 72 && rooms.Right.Confirm(), "guest buy");
        Need(b.Waiting && File.ReadAllText(Pending) == b.View.Pending, "pending before ack");
        rooms.Wait(() => a.View.Unclaimed == 1, false);
        Need(b.Waiting && a.View.Gold == 90 && !rooms.Right.Confirm(), "host has committed before guest reads reply");
        b.Leave();
        var watch = Stopwatch.StartNew();
        while (a.Active && watch.ElapsedMilliseconds < 3000) { a.Tick(.002f); Thread.Sleep(2); }
        Need(!a.Active && !a.Ready && !b.Ready && File.Exists(Pending), "disconnect releases both seats");
        File.Copy(PairFile, "before-reconnect.snapshot");
        Console.WriteLine("Dropped response after authoritative purchase, both sessions disconnected.");
    }

    static void Resume()
    {
        using var rooms = new Rooms();
        var a = rooms.A; var b = rooms.B;
        Need(File.ReadAllText(PairFile) == File.ReadAllText("before-reconnect.snapshot") && Find("guest", "*.pending").Length == 0,
            "retry identical after process restart");
        Need(b.View.Gold == 72 && a.View.Gold == 90 && b.View.Accepted && a.View.Unclaimed == 1, "receipt restored");
        rooms.Action(rooms.Left, ExchangeOp.Claim, Ore, 2);
        Need(a.View.Gold == 108 && a.View.Unclaimed == 0 && !a.View.Cards.Any(c => c.Op == ExchangeOp.Claim), "one claim");
        Select(rooms.Right, ExchangeOp.Buy, Ore, 1);
        Need(rooms.Right.Review(), "guest reviewing");
        rooms.Action(rooms.Left, ExchangeOp.Cancel, Ore, 2);
        Need(!rooms.Right.Reviewing && !rooms.Right.Confirm() && b.View.Gold == 72 &&
            a.View.Cards.Single(x => x.Op == ExchangeOp.Post && x.Item == Ore).Limit == 3, "cancel partial and stale review");
        rooms.Action(rooms.Right, ExchangeOp.Post, Wood, 2);
        rooms.Action(rooms.Left, ExchangeOp.Buy, Wood, 1);
        rooms.Action(rooms.Right, ExchangeOp.Cancel, Wood, 1);
        rooms.Action(rooms.Right, ExchangeOp.Claim, Wood, 1);
        Need(b.View.Gold == 80 && a.View.Gold == 100, "reverse fills");
        var npc = b.View.Cards.First(x => x.Op == ExchangeOp.Buy && x.Npc && x.Limit > 0 && (x.Item == Ore || x.Item == Wood));
        rooms.Action(rooms.Right, ExchangeOp.Buy, npc.Item, 1, true);
        Need(b.View.Gold == 80 - npc.Unit && a.View.Unclaimed == 0 && b.View.Unclaimed == 0 && a.View.Gold == 100, "NPC sink");
        File.WriteAllText("expected.txt", b.View.Gold.ToString());
        File.Copy(PairFile, "before-switch.snapshot");
    }

    static void Verify()
    {
        string original = PairFile;
        using (var other = new Rooms(guestId: "other"))
        {
            Need(other.A.View.Gold == 90 && other.B.View.Gold == 90 && Find("host", "*.duo").Length == 2, "guest switch isolates both");
            other.Action(other.Right, ExchangeOp.Post, Wood, 2);
            other.Action(other.Left, ExchangeOp.Buy, Wood, 1);
        }
        using (var other = new Rooms(hostId: "other"))
            Need(other.A.View.Gold == 90 && other.B.View.Gold == 90 && Find("host", "*.duo").Length == 3, "host switch isolated");
        using (var same = new Rooms())
            Need(same.A.View.Gold == 100 && same.B.View.Gold == long.Parse(File.ReadAllText("expected.txt")) &&
                File.ReadAllText(original) == File.ReadAllText("before-switch.snapshot"), "original unchanged after role switches");
        Need(File.ReadAllText("solo.saved") == File.ReadAllText("solo.json"), "solo byte-identical");
        using var practice = new LobbySession(_ => {}, _ => {});
        using var guest = new LobbySession(_ => {}, _ => {});
        string port = Port();
        practice.Open(true, "甲", "练习", "", port, Loop);
        guest.Open(false, "乙", "", Loop, port);
        var clock = Stopwatch.StartNew();
        while (!guest.Joined && clock.ElapsedMilliseconds < 3000) { practice.Tick(.001f); guest.Tick(.001f); Thread.Sleep(1); }
        Need(practice.Joined && guest.Joined && !practice.SendMarket("AX1:"), "legacy lobby independent");
        Console.WriteLine("Role switches and reopening grant no value to prior pair. Solo byte-identical. Original practice handshake OK.");
    }

    static void Main(string[] args)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]), new JsonSerializerOptions { IncludeFields = true });
        mode = args[1];
        if (mode == "prepare") Prepare(); else if (mode == "resume") Resume(); else Verify();
        Console.WriteLine($"{mode}: {checks} checks passed");
    }
}
