using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using Pair = DnfPixel.Progression.ProgressionService.TradePair;

static class CheckExchange
{
    static CombatConfig config;
    static int checks, frames;
    const string PathDuo = "auction.duo", A = "岚·甲", B = "铃·乙", Ore = "iron_ore", Wood = "ash_wood";
    static Pair Open() => Pair.Open(config, PathDuo, A, B);
    static string Disk() => File.ReadAllText(PathDuo);
    static void Need(bool ok, string why) { if (!ok) throw new Exception(why); checks++; }

    sealed class Link : IDisposable
    {
        readonly LanPeer host = new LanPeer(), guest = new LanPeer();
        readonly ExchangeSeat seat;
        internal Link(ExchangeSeat seat)
        {
            this.seat = seat;
            Need(host.Host(0, "127.0.0.1") && guest.Join("127.0.0.1", host.Port), "loopback bind");
            Pump(() => host.Connected && guest.Connected);
        }
        void Pump(Func<bool> done)
        {
            var clock = Stopwatch.StartNew();
            while (!done())
            {
                host.Tick(); guest.Tick();
                if (clock.ElapsedMilliseconds > 3500 || host.Error != "" || guest.Error != "")
                    throw new Exception("loopback timeout " + host.Error + guest.Error);
                Thread.Sleep(1);
            }
        }
        internal void Send(ExchangeGuest client, bool drop = false)
        {
            string frame = null;
            Need(client.Retry(guest), "guest send");
            Pump(() => host.TryReceive(out frame));
            Need(seat.Reply(frame, out var reply), "host reply");
            frames++;
            if (drop) { host.Close(); return; }
            Need(host.Send(reply), "host send");
            Pump(() => guest.TryReceive(out frame));
            Need(client.Receive(frame), "guest receive");
        }
        public void Dispose() { guest.Dispose(); host.Dispose(); }
    }

    static void Seed(ProgressionService s, string id, int count, int coins)
    {
        Need(s.TryCommitAtomic(p => {
            p.gold = coins;
            p.materials.Add(new MaterialStack { itemId = id, quantity = count });
            return null;
        }, out var why), why);
    }

    static AuctionBook Page(ExchangeSeat seat) => new AuctionBook(seat.Service, seat);
    static AuctionQuote Post(ExchangeSeat seat, string id, int n, long unit)
    {
        var b = Page(seat);
        return b.Post(b.Materials.Single(r => r.ItemId == id), n, unit);
    }
    static AuctionQuote Buy(ExchangeSeat seat, int n)
    {
        var b = Page(seat);
        return b.Buy(b.Shelf.First(r => !r.NpcSeller), n);
    }
    static AuctionQuote Cancel(ExchangeSeat seat)
    {
        var b = Page(seat);
        return b.Cancel(b.Orders.First());
    }
    static bool Execute(ExchangeSeat seat, AuctionQuote q) => AuctionBook.Confirm(seat.Service, q, out _);
    static ExchangeCard Card(ExchangeGuest guest, ExchangeOp op, string item) =>
        guest.Cards.First(c => c.Op == op && c.Item == item && !c.Npc);

    static void Prepare()
    {
        var pair = Pair.Create(config, PathDuo, A, B, "swordsman", "summoner");
        Seed(pair.Left, Ore, 30, 100);
        Seed(pair.Right, Wood, 40, 200);
        var a = new ExchangeSeat(pair, pair.Left);
        var b = new ExchangeSeat(pair, pair.Right);
        Need(a.Open(out _), "open A");
        Need(!Post(a, Ore, 30, 9).Allowed && !Post(a, Ore, 1, 19).Allowed, "protected crafting reserve + price");
        var post = Post(a, Ore, 5, 9);
        Need(post.Allowed && !post.WillSell && post.Net == 45 && !Execute(b, post), "identity check");
        Need(Execute(a, post) && !Execute(a, post), "post exactly once");
        Need(pair.Left.MaterialCount(Ore) == 25 && Page(a).Orders.Single().Count == 5 &&
            Page(a).Shelf.All(r => r.NpcSeller) && pair.Left.Profile.market.Orders.Count == 0, "escrow isolated");
        var client = new ExchangeGuest();
        using var link = new Link(b);
        link.Send(client);
        var ore = Card(client, ExchangeOp.Buy, Ore);
        Need(client.Accepted && client.Seller == B && ore.Seller == A && ore.Count == 5 && client.Gold == 200 &&
            pair.Right.Profile.market.AuctionSeats == 1, "one occupied seat and peer listing");
        Need(!client.Confirm(ore, 6, 9) && client.Confirm(ore, 2, 9) && !client.Confirm(ore, 2, 9), "lock one request");
        string before = Disk();
        Need(!a.Reply(ExchangeSeat.Request + client.Pending, out _) && !b.Reply("AX1:AAA", out _) &&
            !b.Reply("AX1:" + new string('a', 2049), out _), "wrong seat and bad frames");
        var fake = ExchangeCommand.Parse(client.Pending);
        fake.Unit = 1;
        Need(!b.Apply(fake, out _), "host reprices");
        fake.Item = "bell_cord"; fake.Key = "bell_cord"; fake.Op = ExchangeOp.Post;
        Need(!b.Apply(fake, out _), "no quest material");
        pair.Left.SetBattleActive(true);
        Need(!Execute(b, Buy(b, 2)), "combat blocks settlement");
        pair.Left.SetBattleActive(false);
        using (new FileStream(PathDuo+".writer", FileMode.CreateNew, FileAccess.Write, FileShare.None, 1, FileOptions.DeleteOnClose))
            Need(!Execute(b, Buy(b, 2)) && !Execute(a, Cancel(a)), "writer lock");
        Need(before == Disk() && pair.Right.Profile.gold == 200 && pair.Right.MaterialCount(Ore) == 0 &&
            pair.Left.Profile.market.Mails.Count == 0, "no partial write");
        var rival = Open();
        var stale = new ExchangeSeat(rival, rival.Left);
        var cancel = Cancel(a);
        File.WriteAllText("pending.txt", client.Pending);
        link.Send(client, true);
        Need(client.Pending != "" && !client.Accepted, "ack dropped");
        Need(!Execute(a, cancel) && !Execute(stale, Cancel(stale)), "stale cancel, same and competing host");
        Need(pair.Left.Profile.gold == 100 && pair.Right.Profile.gold == 182 && pair.Right.MaterialCount(Ore) == 2 &&
            Page(a).Orders.Single().Count == 3 && MarketMailBox.Pending(pair.Left.Profile) == 1, "partial fill");
        Console.WriteLine("A ore: 30 -> 25 + 3 escrow, gold 100 + pending 18. B ore: 0 -> 2, gold 200 -> 182. Ack lost.");
    }

    static void Resume()
    {
        var pair = Open();
        var a = new ExchangeSeat(pair, pair.Left);
        var b = new ExchangeSeat(pair, pair.Right);
        string request = File.ReadAllText("pending.txt");
        var client = new ExchangeGuest(request);
        using var link = new Link(b);
        string before = Disk();
        link.Send(client);
        Need(client.Pending == "" && client.Accepted && client.Message == b.Receipt && client.Gold == 182 &&
            Card(client, ExchangeOp.Buy, Ore).Count == 3 && Disk() == before, "durable ack, no double pay");
        var m = pair.Left.Profile.market.Mails.Single();
        Need(m.Gold == 18 && m.Buyer == B && m.ItemId == Ore && m.Count == 2 && !m.Claimed &&
            !MarketMailBox.Claim(pair.Right, m.Id).Ok, "seller alone can collect");
        var claim = MarketMailBox.Claim(pair.Left, m.Id);
        var another = MarketMailBox.ClaimAll(pair.Left);
        Need(MarketLedger.Commit(pair.Left, claim, out _) && !MarketLedger.Commit(pair.Left, another, out _)
            && !MarketMailBox.Claim(pair.Left, m.Id).Ok && pair.Left.Profile.gold == 118, "single claim");
        Need(Execute(a, Cancel(a)) && pair.Left.MaterialCount(Ore) == 28 && !Page(a).Orders.Any(), "return unfilled three");
        link.Send(client);
        Need(!client.Cards.Any(x => x.Op == ExchangeOp.Buy && !x.Npc) && pair.Right.Profile.market.AuctionSeats == 1,
            "cancel cannot refill NPC");
        var wood = Card(client, ExchangeOp.Post, Wood);
        Need(client.Confirm(wood, 4, 8), "post wood");
        link.Send(client);
        Need(client.Accepted && pair.Right.MaterialCount(Wood) == 36 && Execute(a, Buy(a, 4)) &&
            pair.Left.MaterialCount(Wood) == 4 && pair.Left.Profile.gold == 86, "reverse full purchase");
        link.Send(client);
        var mail = Card(client, ExchangeOp.Claim, Wood);
        Need(client.Unclaimed == 1 && mail.Unit == 32 && mail.Seller == A && client.Confirm(mail, 4, 32), "remote claim");
        string claimPacket = client.Pending;
        link.Send(client);
        Need(client.Accepted && client.Gold == 214 && client.Unclaimed == 0, "claim saved");
        before = Disk();
        link.Send(new ExchangeGuest(claimPacket));
        Need(Disk() == before && !b.Apply(ExchangeCommand.Parse(request), out _), "replay exact claim and expired purchase");
        var npc = client.Cards.First(c => c.Npc && c.Limit > 0 && MarketEconomy.ConsignUnit(c.Item) > 0);
        Need(client.Confirm(npc, 1, npc.Unit), "buy NPC");
        link.Send(client);
        Need(client.Accepted && client.Gold == 214 - npc.Unit && pair.Left.Profile.gold == 86 &&
            pair.Left.Profile.market.Mails.Count == 1 && pair.Right.Profile.market.Mails.Count == 1 &&
            pair.Right.Profile.market.Stock[npc.Key] == 1 && pair.Right.MaterialCount(npc.Item) == npc.Owned + 1, "NPC sink");
        File.WriteAllText("npc.txt", npc.Unit.ToString());
        Console.WriteLine($"Restart retry no write. A ore 28, wood 4, gold 86; B wood 36, gold 214 - NPC {npc.Unit} = {client.Gold}. Two claimed mails.");
    }

    static void Verify()
    {
        var pair = Open();
        var a = new ExchangeSeat(pair, pair.Left);
        var b = new ExchangeSeat(pair, pair.Right);
        Need(pair.Right.Profile.gold == 214 - long.Parse(File.ReadAllText("npc.txt")) && pair.Left.Profile.gold == 86 &&
            pair.Left.Profile.market.Mails.Single().Claimed && pair.Right.Profile.market.Mails.Single().Claimed &&
            pair.Right.Profile.market.Stock.Count(x => x.Key.StartsWith("auction:") && x.Value == 1) == 1, "persist NPC, mails");
        Need(Execute(a, Post(a, Ore, 1, 7)), "race order");
        var buy = Buy(b, 1);
        var cancel = Cancel(a);
        long prior = pair.Right.Profile.gold;
        int held = pair.Right.MaterialCount(Ore);
        using var start = new Barrier(3);
        Task<bool> Race(ExchangeSeat seat, AuctionQuote q) => Task.Run(() => {
            if (!start.SignalAndWait(TimeSpan.FromSeconds(3))) throw new Exception("barrier");
            return Execute(seat, q);
        });
        var first = Race(b, buy);
        var second = Race(b, Buy(b, 1));
        var third = Race(a, cancel);
        Task.WaitAll(first, second, third);
        bool sold = first.Result || second.Result;
        Need((first.Result ? 1 : 0) + (second.Result ? 1 : 0) + (third.Result ? 1 : 0) == 1, "exactly one winner");
        var saved = Open();
        Need(saved.Left.MaterialCount(Ore) == (sold ? 27 : 28) && saved.Right.MaterialCount(Ore) == held + (sold ? 1 : 0) &&
            saved.Right.Profile.gold == prior - (sold ? 7 : 0) && MarketMailBox.Pending(saved.Left.Profile) == (sold ? 1 : 0) &&
            !Page(new ExchangeSeat(saved, saved.Left)).Orders.Any(), "post-race ownership invariant");
        Console.WriteLine("Two concurrent buys versus cancel: one winner = " + (sold ? "buy" : "cancel") + "; conservation verified after reload.");
        Refresh();
    }

    static void Refresh()
    {
        var pair = Pair.Create(config, "round.duo", A, B, "swordsman", "summoner");
        var s = pair.Left;
        var rows = CampaignTables.Ledger.Where(x => x.RewardId.StartsWith("c1_")).ToArray();
        var run = new AdventureSession(config, s, true, new WorldService(s));
        Need(run.OpenChapter(rows, CampaignTables.Routes, new ChapterRoomAdapter(), Array.Empty<string>(), out var why), why);
        var chapter = new ChapterClaims(s, rows, CampaignTables.Routes, Array.Empty<string>());
        bool Clear(string node) => chapter.OnCombat("standard", node,
            new CombatEvent(CombatEventType.RoomCleared, detail:node), "fight_"+node).Ok;
        Seed(s, Ore, 30, 0);
        var a = new ExchangeSeat(pair, s);
        var b = new ExchangeSeat(pair, pair.Right);
        Need(a.Open(out _) && Execute(a, Post(a, Ore, 2, 1)), "post below merchant price");
        Need(b.Open(out _) && !Buy(b, 1).Allowed, "insufficient funds");
        string escrow = s.Profile.market.Exchange;
        Need(Clear("C1-01") && !Clear("C1-01") && chapter.Claim("standard", "claim:patrol_report", "report").Ok &&
            Clear("C1-02") && chapter.Claim("standard", "claim:slope_survey", "survey").Ok && Clear("C1-03"), "three distinct wins");
        Need(s.Profile.market.Round == 1 && s.Profile.market.AuctionSeats == -1 && s.Profile.market.Exchange == escrow &&
            s.Profile.gold == 90 && s.Profile.market.Mails.Count == 0 && a.Open(out _) && Page(a).Orders.Single().Count == 2 &&
            s.Profile.market.AuctionSeats == 1, "survive three wins without automatic sale");
        Need(!b.Reply(ExchangeSeat.Request + File.ReadAllText("pending.txt"), out _), "same names, different pair");
        Console.WriteLine("C1-01/02/03: second round, one live player listing reserved, no automatic NPC settlement.");
    }

    static void Main(string[] args)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]), new JsonSerializerOptions { IncludeFields = true });
        if (args[1] == "prepare") Prepare();
        else if (args[1] == "resume") Resume();
        else Verify();
        Console.WriteLine($"{args[1]}: {checks} checks passed, {frames} TCP loopback requests");
    }
}
