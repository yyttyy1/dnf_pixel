using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.ClaimPrototype;

static class CheckLedger
{
    static CombatConfig config;
    static int checks;
    static void Need(bool ok, string why) { if (!ok) throw new Exception(why); checks++; }
    static FileStream Lock(ProgressionService s) => new FileStream(s.StorageDescription + ".writer",
        FileMode.CreateNew, FileAccess.Write, FileShare.None, 1, FileOptions.DeleteOnClose);
    static void Commit(ProgressionService s, MarketQuote quote)
    {
        Need(quote.Ok, quote.Message);
        Need(MarketLedger.Commit(s,quote,out var msg), msg);
        Need(!MarketLedger.Commit(s,quote,out _), "duplicate");
    }

    static void Prepare(string job)
    {
        string path = Path.GetFullPath(job+".json");
        var campaign = new Campaign(config,path,job);
        var s = campaign.Service;
        var chapter = new ChapterClaims(s, CampaignTables.Ledger.Where(x => x.RewardId.StartsWith("c1_")).ToArray(),
            CampaignTables.Routes, Array.Empty<string>());
        ProgressionResult Fight(string node) => chapter.OnCombat("standard",node,
            new CombatEvent(CombatEventType.RoomCleared,detail:node),"fight_"+node);
        Need(!chapter.OnCombat("standard","C1-01",default,"bad").Ok && campaign.P.gold==0,"no victory");
        var first=Fight("C1-01");
        Need(first.Ok && first.Reward.items.Contains("金币 +30") && campaign.P.gold==30,first.Message);
        Need(!Fight("C1-01").Ok && campaign.P.gold==30,"first replay");
        Need(chapter.Claim("standard","claim:patrol_report","report").Ok && campaign.P.gold==30,"delivery");
        Need(Fight("C1-02").Ok && campaign.P.gold==60,"second");
        Need(chapter.Claim("standard","claim:slope_survey","survey").Ok,"survey");
        Need(s.TryCommitAtomic(p=>{
            p.gold+=1000;
            p.materials.Find(m=>m.itemId=="iron_ore").quantity+=40;
            return null;
        },out var msg),msg);
        var buy=MarketLedger.Buy(s,"iron_ore",3);
        long gold=s.Profile.gold;
        int ores=s.MaterialCount("iron_ore");
        string old=File.ReadAllText(path);
        var twin=new ProgressionService(config,new ProfileStorage(path),job);
        var stale=MarketLedger.Buy(twin,"ash_wood",1);
        Need(!MarketLedger.Commit(twin,buy,out _),"same job across sessions");
        using(Lock(s)) Need(!MarketLedger.Commit(s,buy,out _),"payment locked");
        Need(s.Profile.gold==gold && s.MaterialCount("iron_ore")==ores && old==File.ReadAllText(path),"atomic failure");
        buy.After.gold=123;
        Commit(s,buy);
        Need(!MarketLedger.Commit(twin,stale,out _),"stale concurrent writer");
        Need(s.Profile.gold==gold-72 && s.MaterialCount("iron_ore")==ores+3,"quote immutable");
        Need(!MarketLedger.Buy(s,"iron_ore",1).Ok && !MarketLedger.Buy(s,"ash_wood",0).Ok,"stock");
        Need(!MarketLedger.Sell(s,"bell_cord",1).Ok && !MarketLedger.Sell(s,"iron_ore",ores+3).Ok,"quest and forge");
        Need(!MarketLedger.Salvage(s,s.Profile.inventory[0].instanceId).Ok,"starter locked");
        Commit(s,MarketLedger.Buy(s,"scout_jacket",1));
        string coat = s.Profile.inventory.Last().instanceId;
        var saved = s.Profile.Clone();
        saved.presets.Last().top=coat;
        Need(MarketLedger.Protected(saved,coat)!=null,"inactive preset");
        saved.presets.Last().top=null;
        saved.recipes.Add(new RecipeMark { recipeId="reference",outputInstanceId=coat });
        Need(MarketLedger.Protected(saved,coat)!=null,"recipe proof");
        var salvage=MarketLedger.Salvage(s,coat);
        int wood=s.MaterialCount("ash_wood");
        using(Lock(s)) Need(!MarketLedger.Commit(s,salvage,out _) && s.Profile.inventory.Any(x=>x.instanceId==coat),"salvage lock");
        Commit(s,salvage);
        Need(s.MaterialCount("ash_wood")==wood+2 && !s.Profile.inventory.Any(x=>x.instanceId==coat),"salvage restored");
        Need(AuctionBook.Open(s,null,out msg),msg);
        var board=new AuctionBook(s);
        var row=board.Shelf.First(x=>!x.Equipment);
        var npc=board.Buy(row,1);
        gold=s.Profile.gold;
        Need(AuctionBook.Confirm(s,npc,out msg),msg);
        Need(!AuctionBook.Confirm(s,npc,out _) && s.Profile.gold==gold-row.Unit && !s.Profile.market.Mails.Any(),"npc sink");
        board=new AuctionBook(s);
        var ore=board.Materials.Single(x=>x.ItemId=="iron_ore");
        var post=board.Post(ore,2,ore.Bid);
        Need(AuctionBook.Confirm(s,post,out msg),msg);
        gold=s.Profile.gold;
        using(Lock(s)) Need(!Fight("C1-03").Ok,"win lock");
        Need(s.Profile.market.Orders.Count==1 && s.Profile.market.Mails.Count==0 && s.Profile.gold==gold,"win untouched");
        Need(Fight("C1-03").Ok,"win retry");
        Need(s.Profile.market.Round==1 && s.Profile.market.AuctionSeats==-1 && s.Profile.market.Stock.Count==0 &&
            s.Profile.market.Orders.Count==0 && s.Profile.market.Mails.Single().Gold==2*ore.Bid && s.Profile.gold==gold+30,"round on third");
        var claim=MarketMailBox.ClaimAll(s);
        using(Lock(s)) Need(!MarketLedger.Commit(s,claim,out _) && MarketMailBox.Pending(s.Profile)==1,"claim failed");
        using(File.Open(path+".bak",FileMode.Open,FileAccess.Read,FileShare.None))
            Need(!MarketLedger.Commit(s,claim,out _) && MarketMailBox.Pending(s.Profile)==1,"backup locked");
        Commit(s,claim);
        Need(s.Profile.gold==gold+30+2*ore.Bid && MarketMailBox.Pending(s.Profile)==0,"full amount");
        Need(File.ReadAllText(path)==File.ReadAllText(path+".bak"),"backup mirror");
        File.WriteAllText(job+".stamp",ProfileCodec.Encode(s.Profile));
    }

    static void Migrate(string job)
    {
        string path=Path.GetFullPath("old-"+job+".json");
        var p = new ProgressionService(config,new ProfileStorage(path),job).Profile;
        p.gold=230;
        var legacy=ProfileCodec.Encode(p);
        int start=legacy.IndexOf(",\"market\":",StringComparison.Ordinal);
        legacy=legacy.Remove(start,legacy.IndexOf(",\"inventoryCapacity\":",StringComparison.Ordinal)-start)
            .Replace("\"encounterCounter\":0","\"encounterCounter\":10");
        string text=SaveEnvelope.Create(legacy,6);
        File.WriteAllText(path,text);
        var s = new ProgressionService(config,new ProfileStorage(path),job);
        Need(s.Profile.gold==230 && s.Profile.market.Round==3 && s.Profile.market.Orders.Count==0,"v6 import");
        Need(File.ReadAllText(path)==text && File.ReadAllText(path+".v6.original")==text,"legacy untouched");
        Commit(s,MarketLedger.Buy(s,"ash_wood",1));
        Need(SaveEnvelope.Decode(File.ReadAllText(path),out int version,out _).gold==210 && version==7,"v7 persisted");
        void Reject(string payload)
        {
            try { ProfileCodec.Decode(payload,7); }
            catch(ArgumentException) { checks++; return; }
            throw new Exception("bad market accepted");
        }
        Reject(legacy);
        Reject(ProfileCodec.Encode(s.Profile).Replace("\"seats\":-1","\"seats\":9"));
        Reject(ProfileCodec.Encode(s.Profile).Replace("\"stock\":","\"future\":1,\"stock\":"));
    }

    static void Main(string[] args)
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]),new JsonSerializerOptions { IncludeFields=true });
        if (args[1]=="prepare") { CheckEconomy.Run(config); AuctionTests.Run(); }
        foreach (string job in new[]{"swordsman","summoner"})
        {
            if (args[1]=="prepare") { Prepare(job); Migrate(job); }
            else
            {
                var s=new Campaign(config,Path.GetFullPath(job+".json"),job).Service;
                Need(File.ReadAllText(job+".stamp")==ProfileCodec.Encode(s.Profile),"exact reopen");
                Need(!MarketMailBox.ClaimAll(s).Ok && !MarketMailBox.Claim(s,s.Profile.market.Mails.Single().Id).Ok,"no reclaim");
                File.WriteAllText(job+".json","damaged");
                var recovered=new ProfileStorage(Path.GetFullPath(job+".json")).Load();
                Need(recovered.Status==ProfileLoadStatus.RecoveredBackup &&
                    ProfileCodec.Encode(recovered.Profile)==ProfileCodec.Encode(s.Profile),"recovered receipt");
            }
        }
        Console.WriteLine(args[1]+" passed: "+checks);
    }
}
