using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using Pair = DnfPixel.Progression.ProgressionService.TradePair;

static class CheckTrade
{
    static CombatConfig config;
    static int checks;
    static void Need(bool ok, string why) { if (!ok) throw new Exception(why); ++checks; }

    static void Seed(ProgressionService s, long coins, string id, int amount)
    {
        Need(s.TryCommitAtomic(p => {
            p.gold = coins;
            p.materials.Add(new MaterialStack { itemId = id, quantity = amount });
            return null;
        }, out string msg), msg);
    }

    static void Solo(bool reopen)
    {
        const string path = "solo.json";
        var service = new ProgressionService(config, new ProfileStorage(path), "swordsman");
        if (!reopen) Seed(service, 80, "iron_ore", 30);
        var before = File.ReadAllText(path);
        string snapshot = ProfileCodec.Encode(service.Profile);
        var d = new TradeDesk(service);
        Need(d.Offer.Empty && d.Current.Money && d.Current.Held == 80, "fresh desk");
        d.Set(99);
        Need(d.Amount == 80 && d.Edit(d.Proposed), "max");
        d.Step(-10);
        Need(d.Edit(d.Proposed) && d.Offer.Coins == 70, "replace coins");
        d.Select(d.Rows.FindIndex(r => r.Id == "iron_ore"));
        Need(d.Current.Held == 30 && d.Current.Available == 30 - MarketEconomy.Reserve(d.Owner, "iron_ore"), "reserve");
        d.Set(8);
        Need(d.Edit(d.Proposed) && d.Offer.Count == 8 && d.Offer.Coins == 70, "add material");
        Need(!d.Edit(new TradeOffer("iron_ore", 30, 0)) && !d.Edit(new TradeOffer("bell_cord", 1, 0)) &&
            !d.Edit(new TradeOffer("watchman_blade", 1, 0)) && !d.Edit(new TradeOffer(null,0,81)), "reject protected");
        Need(d.Offer.Count == 8 && d.Edit(new TradeOffer(null, 0, d.Offer.Coins)) && d.Offer.Coins == 70, "withdraw material");
        Need(d.Edit(default) && d.Offer.Empty, "clear");
        d.Select(d.Rows.Count - 1);
        Need(!string.IsNullOrEmpty(d.Current.Reason) && d.Current.Available == 0, "locked gear");
        var another = new TradeDesk(new ProgressionService(config, new ProfileStorage("other.json"), "swordsman"));
        Need(another.Offer.Empty && another.Owner.gold == 0 && !File.Exists("other.json"), "role isolation");
        Need(snapshot == ProfileCodec.Encode(service.Profile) && before == File.ReadAllText(path) && !File.Exists(path + ".bak"), "no solo writes");
    }

    const string PairPath = "host.duo";
    static Pair Open() => Pair.Open(config, PairPath, "A", "B");
    static readonly TradeOffer ore = new TradeOffer("iron_ore", 3, 7), wood = new TradeOffer("ash_wood", 4, 17);
    static TradeSession Preview(Pair pair)
    {
        var tx = new TradeSession(pair);
        Need(tx.Left.Edit(tx.Left.Read().Ticket, ore) == null && tx.Right.Edit(tx.Right.Read().Ticket, wood) == null, "offer");
        string id = tx.Left.Read().Ticket;
        Need(tx.Left.Lock(id) == null && tx.Right.Lock(id) == null && tx.Left.Read().Review, "lock");
        Need(tx.Left.Confirm(id) != null && tx.Left.Confirm(tx.Left.Read().Ticket) == null, "review before confirm");
        return tx;
    }

    static void Duo(bool reopen)
    {
        if (reopen)
        {
            var current = Open();
            Need(current.Receipt == File.ReadAllText("receipt.txt"), "receipt persisted");
            Need(current.Left.Profile.gold == 110 && current.Right.Profile.gold == 190 &&
                current.Left.MaterialCount("iron_ore") == 27 && current.Right.MaterialCount("iron_ore") == 3 &&
                current.Left.MaterialCount("ash_wood") == 4 && current.Right.MaterialCount("ash_wood") == 36, "exact balances");
            Need(current.Left.Profile.market.Revision == 1 && current.Right.Profile.market.Revision == 1 &&
                current.Left.Profile.market.Orders.Count == 0 && current.Right.Profile.market.Mails.Count == 0, "isolated ledger");
            var next = new TradeSession(current);
            string after = File.ReadAllText(PairPath);
            Need(next.Right.Confirm(File.ReadAllText("old-ticket.txt")) != null && next.Left.Read().Mine.Empty &&
                after == File.ReadAllText(PairPath), "stale restart command");
            bool rejected = false;
            try { Pair.Open(config, PairPath, "B", "A"); } catch (IOException) { rejected = true; }
            Need(rejected, "swapped identities");
            File.WriteAllText("damaged.duo", after.Substring(0, after.Length-4));
            rejected = false;
            try { Pair.Open(config, "damaged.duo", "A", "B"); } catch (IOException) { rejected = true; }
            Need(rejected, "torn envelope");
            return;
        }
        var pair = Pair.Create(config, PairPath, "A", "B", "swordsman", "summoner");
        Seed(pair.Left, 100, "iron_ore", 30);
        Seed(pair.Right, 200, "ash_wood", 40);
        string before = File.ReadAllText(PairPath);
        var a = pair.Left.Profile;
        var b = pair.Right.Profile;
        var test = Preview(pair);
        string stale = test.Left.Read().Ticket;
        Need(test.Left.Confirm(stale) != null && test.Right.Edit(stale, new TradeOffer(null,0,25)) == null, "one approval per seat");
        Need(!test.Left.Read().Confirmed && !test.Left.Read().Locked && !test.Right.Read().Locked &&
            test.Right.Confirm(stale) != null && test.Right.Lock(stale) != null, "revision fence");
        test.Left.Disconnect();
        Need(test.Right.Read().Closed && !test.Right.Read().Paid && test.Right.Read().Mine.Empty &&
            File.ReadAllText(PairPath) == before, "cancel clears offers");
        var lost = Preview(pair);
        lost.Right.Disconnect();
        Need(lost.Left.Read().Closed && !lost.Left.Read().Paid, "lost connection during review");
        var fail = Preview(pair);
        using (new FileStream(PairPath + ".writer", FileMode.CreateNew, FileAccess.Write, FileShare.None, 1, FileOptions.DeleteOnClose))
            Need(fail.Right.Confirm(fail.Right.Read().Ticket) != null, "writer lock");
        Need(pair.Left.Profile == a && pair.Right.Profile == b && before == File.ReadAllText(PairPath), "no partial commit");
        var battle = Preview(pair);
        pair.Right.SetBattleActive(true);
        Need(battle.Right.Confirm(battle.Right.Read().Ticket) != null && !battle.Left.Read().Locked, "battle blocks both sides");
        pair.Right.SetBattleActive(false);
        var race = Preview(Open());
        var changed = Preview(pair);
        var good = Preview(pair);
        string final = good.Right.Read().Ticket;
        File.WriteAllText("old-ticket.txt",final);
        Need(good.Right.Confirm(final) == null && good.Left.Read().Paid && good.Right.Read().Paid, "both committed");
        File.WriteAllText("receipt.txt",pair.Receipt);
        string applied = File.ReadAllText(PairPath);
        Need(good.Right.Confirm(final) != null && good.Left.Confirm(final) != null, "no duplicate");
        Need(changed.Right.Confirm(changed.Right.Read().Ticket) != null && race.Right.Confirm(race.Right.Read().Ticket) != null,
            "stale in-memory and stale independent writers");
        Need(applied == File.ReadAllText(PairPath) && pair.Left.Profile.gold == 110 && pair.Right.Profile.gold == 190,
            "single commit across all pending sessions");
    }

    static void Main(string[] args)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]), new JsonSerializerOptions { IncludeFields=true });
        Solo(args[1] == "reopen");
        Duo(args[1] == "reopen");
        Console.WriteLine($"{args[1]}: {checks} checks passed");
    }
}
