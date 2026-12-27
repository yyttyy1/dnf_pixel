using System;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

static class CheckEconomy
{
    internal static void Run(CombatConfig config)
    {
        int count=0;
        void Need(bool ok,string why) { if (!ok) throw new Exception(why); count++; }
        var budget=config.recipes.SelectMany(x=>x.materialCosts).Concat(config.enhancements.SelectMany(x=>x.materialCosts))
            .Concat(config.ascensions.SelectMany(x=>x.materialCosts)).GroupBy(x=>x.itemId);
        foreach (var g in budget)
            if (MarketEconomy.ConsignUnit(g.Key)>0) Need(MarketEconomy.Reserve(g.Key)==g.Sum(x=>x.quantity),"reserve "+g.Key);
        Need(config.recipes.All(x=>x.goldCost==0) && config.enhancements.All(x=>x.goldCost==0),"forge costs changed");
        Need(MarketEconomy.WinGold("practice")==0 && MarketEconomy.WinGold("echo")==40,"non-chapter");
        long total=0;
        foreach (var row in CampaignTables.Ledger.Where(x=>x.Kind=="encounter"))
        {
            long income=MarketEconomy.WinGold(row.Trigger.Substring(6));
            Need(income>0,row.Trigger);
            total+=income;
        }
        Need(total==840,"chapter budget");
        foreach (var job in new[]{"swordsman","summoner"})
        {
            var p = new GameProfile { classId=job };
            var names = new[]{"c1_q05_chapter_close","c2_q05_close","c3_q05_close"};
            for(int chapter=1;chapter<=4;chapter++)
            {
                Need(MarketEconomy.Chapter(p)==chapter,"chapter gate");
                foreach (var x in MarketEconomy.ShopGoods(p).Concat(MarketEconomy.AuctionGoods(p)))
                {
                    Need(x.Stock>0 && x.Chapter<=chapter && CharacterClassCatalog.ForClass(job,x.ItemId)==x.ItemId,"offer gate");
                    long best=Math.Max(MarketEconomy.SellUnit(x.ItemId),MarketEconomy.ConsignUnit(x.ItemId));
                    var scrap=MarketEconomy.Salvage(x.ItemId);
                    if (scrap!=null) best=Math.Max(best, scrap.Quantity*Math.Max(MarketEconomy.SellUnit(scrap.ItemId),
                        MarketEconomy.ConsignUnit(scrap.ItemId))-scrap.Fee);
                    Need(x.UnitPrice>best,"profitable resale: "+x.ItemId);
                }
                if(chapter<4) p.claimedRewards.Add(names[chapter-1]);
            }
        }
        Console.WriteLine($"economy passed: {count}, chapter gold {total}");
    }
}
