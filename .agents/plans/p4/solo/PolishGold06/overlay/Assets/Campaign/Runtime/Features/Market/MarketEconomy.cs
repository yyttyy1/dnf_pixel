using System;
using System.Collections.Generic;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A price is per unit. Shop stock is per round; an auction entry is a single lot.
    internal sealed class MarketGood
    {
        internal readonly string ItemId, Name;
        internal readonly int Chapter, Stock;
        internal readonly long UnitPrice;
        internal readonly bool Equipment, Rare;

        internal MarketGood(string id, string name, int chapter, int stock, long price, bool equipment, bool special = false)
        {
            ItemId = id; Name = name; Chapter = chapter; Stock = stock; UnitPrice = price;
            Equipment = equipment; Rare = special || MarketEconomy.IsRare(id);
        }

        internal MarketGood WithStock(int stock)
        {
            if (stock <= 0 || stock > Stock) throw new ArgumentOutOfRangeException(nameof(stock));
            return new MarketGood(ItemId, Name, Chapter, stock, UnitPrice, Equipment, Rare);
        }
    }

    internal sealed class MarketSalvage
    {
        internal readonly string ItemId, Name;
        internal readonly int Quantity;
        internal readonly long Fee = 0;

        internal MarketSalvage(string id, string name, int quantity)
        { ItemId = id; Name = name; Quantity = quantity; }
    }

    // Pure quotes. Ledger checks the actual instance, ownership, capacity, balance and round on commit.
    internal static class MarketEconomy
    {
        // A zero price closes that channel. Only these materials can enter player listings.
        sealed class Offer
        {
            internal readonly string Id, Name;
            internal readonly int Chapter, Stock, Shop, Auction, Sell, Consign;
            internal readonly MarketSalvage Scrap;
            internal bool Equipment => Scrap != null;

            internal Offer(string id, string name, int chapter, int stock, int shop, int auction, int sell,
                int consign = 0, MarketSalvage scrap = null)
            {
                Id = id; Name = name; Chapter = chapter; Stock = stock; Shop = shop; Auction = auction;
                Sell = sell; Consign = consign; Scrap = scrap;
            }

            internal MarketGood Quote(int stock, long price) => new MarketGood(Id, Name, Chapter, stock, price, Equipment);
        }

        static readonly Offer[] Offers = {
            //                                         chapter, stock, shop, auction, buyback, consignment
            new Offer("iron_ore",       "暮铁矿石",       1, 3, 24, 18,  4,  9),
            new Offer("ash_wood",       "灰纹木料",       1, 3, 20, 16,  3,  8),
            new Offer("rail_copper",    "轨铜",           2, 2, 38, 30,  7, 14),
            new Offer("rift_salt",      "裂谷潮盐",       3, 2, 52, 42, 10, 20),
            new Offer("moon_quartz",    "月庭镜晶",       4, 1,  0, 90, 18, 40),
            // Only common, replaceable gear. The auction pool is shared between classes, so no weapons there.
            new Offer("watchman_blade", "巡林人短刃",     1, 1, 74,  0, 14, scrap: new MarketSalvage("iron_ore", "暮铁矿石", 2)),
            new Offer("watchman_staff", "巡林短杖",       1, 1, 74,  0, 14, scrap: new MarketSalvage("iron_ore", "暮铁矿石", 2)),
            new Offer("scout_jacket",   "山行短衣",       1, 1, 65, 56, 14, scrap: new MarketSalvage("ash_wood", "灰纹木料", 2)),
            new Offer("windstep_boots", "轻履",           1, 1, 60, 50, 12, scrap: new MarketSalvage("iron_ore", "暮铁矿石", 1)),
            new Offer("watch_charm",    "巡山护符",       1, 1, 82, 68, 16, scrap: new MarketSalvage("iron_ore", "暮铁矿石", 2)),
            new Offer("pit_shoulders",  "护灯肩片",       2, 1, 98, 80, 20, scrap: new MarketSalvage("rail_copper", "轨铜", 2)),
        };

        static Offer Find(string id)
        {
            foreach (var row in Offers) if (row.Id == id) return row;
            return null;
        }

        internal static bool IsRare(string itemId) => itemId == "moon_quartz";
        internal static long SellUnit(string itemId) => Find(itemId)?.Sell ?? 0;
        internal static long ConsignUnit(string itemId) => Find(itemId)?.Consign ?? 0;
        internal static long ConsignFee(long gross) => 0; // Seller receives the entire amount by mail.
        internal static MarketSalvage Salvage(string itemId) => Find(itemId)?.Scrap;

        internal static int Chapter(GameProfile p)
        {
            var done = p.claimedRewards;
            if (done.Contains("c3_q05_close")) return 4;
            if (done.Contains("c2_q05_close")) return 3;
            if (done.Contains("c1_q05_chapter_close")) return 2;
            return 1;
        }

        // Called only for a new verified room clear or a paid echo receipt, never for survey XP or old saves.
        internal static long WinGold(string nodeId)
        {
            if (nodeId == "echo") return 80;
            if (nodeId == null || nodeId.Length != 5 || nodeId[0] != 'C' || nodeId[2] != '-' ||
                nodeId[3] != '0' || nodeId[4] < '1' || nodeId[4] > '4') return 0;
            return nodeId[1] switch { '1' => 60, '2' => 90, '3' => 120, '4' => 150, _ => 0 };
        }

        internal static MarketGood[] ShopGoods(GameProfile p)
        {
            int chapter = Chapter(p);
            var rows = new List<MarketGood>();
            foreach (var offer in Offers)
                if (offer.Chapter <= chapter && offer.Shop > 0 &&
                    CharacterClassCatalog.ForClass(p.classId, offer.Id) == offer.Id)
                    rows.Add(offer.Quote(offer.Stock, offer.Shop));
            return rows.ToArray();
        }

        internal static MarketGood[] AuctionGoods(GameProfile p) => AuctionGoods(Chapter(p));
        internal static MarketGood[] AuctionGoods(int chapter)
        {
            if (chapter < 1 || chapter > 4) return Array.Empty<MarketGood>();
            var rows = new List<MarketGood>();
            foreach (var offer in Offers)
                if (offer.Chapter <= chapter && offer.Auction > 0)
                    rows.Add(offer.Quote(offer.Stock, offer.Auction));
            // Before quartz unlocks, the rare roll is one discounted unit of an existing
            // regional material. The NPC bid stays below this price, even after a full payout.
            if (chapter < 4)
            {
                var good = Find(chapter == 1 ? "iron_ore" : chapter == 2 ? "rail_copper" : "rift_salt");
                rows.Add(new MarketGood(good.Id, "特惠·" + good.Name, chapter, 1, good.Auction * 3 / 4, false, true));
            }
            return rows.ToArray();
        }

        internal static MarketGood[] ConsignGoods(GameProfile p)
        {
            int chapter = Chapter(p);
            var rows = new List<MarketGood>();
            foreach (var offer in Offers)
                if (offer.Chapter <= chapter && offer.Consign > 0)
                    rows.Add(offer.Quote(Sellable(p, offer.Id), offer.Consign));
            return rows.ToArray();
        }

        // No gold is owed to the current forge: all 14 recipes, three paid levels and both ranks cost materials.
        internal static long ReserveGold(GameProfile p) => 0;

        // A shortcut awards XP without actually looting 02/03. Count the clear flags, not the reward IDs.
        internal static int ReserveSlots(GameProfile p)
        {
            var flags = p.world.worldFlags;
            int slots = 0;
            if (!flags.Contains("clear:C1-01")) slots++;
            if (!flags.Contains("clear:C1-02")) slots++;
            if (!flags.Contains("clear:C1-03")) slots++;
            if (!flags.Contains("clear:C1-04")) slots += 3;
            if (!flags.Contains("clear:C2-01")) slots++;
            return slots;
        }

        internal static int Reserve(string itemId) => Reserve(null, itemId);

        // Remaining costs of Recipes, Enhancements and Ascensions; verified against the shipped campaign tables.
        // An item drop does not consume a recipe. A failed weapon level has paid for its free guaranteed retry.
        internal static int Reserve(GameProfile p, string itemId)
        {
            int Need(string recipe, int amount) => p != null && p.recipes.Exists(r => r.recipeId == recipe) ? 0 : amount;
            int paid = p == null ? 0 : p.weaponForge.level + (p.weaponForge.guaranteed ? 1 : 0);
            int Rank() => p?.inventory.Find(i => i.itemId == "rail_shoulders")?.rank ?? 0;
            switch (itemId)
            {
                case "iron_ore":
                    return Need("tempered_blade", 2) + Need("ashguard_mail", 3) + Need("reckless_boots", 1)
                        + (paid < 1 ? 1 : 0) + (paid < 2 ? 2 : 0) + (paid < 3 ? 2 : 0);
                case "ash_wood":
                    return Need("tempered_blade", 1) + Need("ashguard_mail", 2) + Need("reckless_boots", 2)
                        + (paid < 1 ? 1 : 0) + (paid < 2 ? 1 : 0);
                case "rail_copper":
                    return Need("rail_trousers", 2) + Need("signal_belt", 2) + Need("pulley_bracelet", 2) + Need("forge_steel", 3);
                case "rift_salt": return Need("tide_ring", 2) + (Rank() < 1 ? 4 : 0);
                case "moon_quartz":
                    return Need("dial_compass", 1) + Need("reflection_stone", 3) + Need("moon_earring", 1) + (Rank() < 2 ? 4 : 0);
                default: return 0;
            }
        }

        internal static int Sellable(GameProfile p, string itemId)
        {
            var offer = Find(itemId);
            if (offer == null || offer.Equipment || offer.Chapter > Chapter(p)) return 0;
            int stock = p.materials.Find(m => m.itemId == itemId)?.quantity ?? 0;
            int reserve = Reserve(p, itemId);
            return stock > reserve ? stock - reserve : 0;
        }
    }
}
