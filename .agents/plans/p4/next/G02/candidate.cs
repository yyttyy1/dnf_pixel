using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;
using static DnfPixel.Adventure.CampaignTables;

public static class G02Replay
{
    static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
    }

    static void Rejected(Action action, string label)
    {
        try { action(); }
        catch (ArgumentException) { return; }
        catch (InvalidOperationException) { return; }
        catch (IOException) { return; }
        throw new Exception("Unexpected acceptance: " + label);
    }

    static readonly string[] ids = { "iron_ore", "ash_wood", "gate_shard" };
    static readonly List<string> rows = new List<string> {
        "case,expected_stock,actual_stock,expected_credit,actual_credit,expected_state,actual_state"
    };

    static void Record(ProgressionService s, string name, string stock, string credit, string state)
    {
        var p = s.Profile;
        var f = p.weaponForge;
        string items = string.Join("/",ids.Select(s.MaterialCount));
        string limits = string.Join("/",ids.Select(x => LegacyForge.Credit(p,s.Catalog,x)));
        string status = $"{f.origin}:+{f.level}:{(f.guaranteed ? "free" : "paid")}:{s.ForgeSequence}";
        string row = $"{name},{stock},{items},{credit},{limits},{state},{status}";
        Check(items == stock && limits == credit && limits == $"{f.ore}/{f.wood}/{f.shard}" && status == state,row);
        var disk = SaveEnvelope.Decode(File.ReadAllText(s.StorageDescription), out int version, out _);
        Check(version == 4 && ProfileCodec.Encode(p) == ProfileCodec.Encode(disk), "disk diverged: " + name);
        rows.Add(row);
    }

    static void Locked(ProgressionService s, Func<ProgressionResult> operation)
    {
        string payload = ProfileCodec.Encode(s.Profile), bytes = File.ReadAllText(s.StorageDescription);
        using (new FileStream(s.StorageDescription+".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
            Check(operation().Code == ProgressionCode.SaveFailed,"write lock was not enforced");
        Check(ProfileCodec.Encode(s.Profile) == payload && bytes == File.ReadAllText(s.StorageDescription),"partial commit");
    }

    static void ExistingSeats(CombatConfig config, string dir)
    {
        var source = File.ReadAllBytes(Path.Combine(dir,"sources","tier2.json"));
        var other = File.ReadAllBytes(Path.Combine(dir,"sources","tier0.json"));
        var root = Directory.CreateDirectory(Path.Combine(dir,"existing-slots")).FullName;
        var roster = new CharacterRoster(root);
        string path = roster.SavePath(CharacterRoster.Original);
        string archive = path + ".v3.original";
        File.WriteAllBytes(path,source);
        var before = new ProfileStorage(path).WithCatalog(new ProgressionCatalog(config)).Load();
        Check(!File.Exists(archive) && before.Profile.weaponForge.origin == ForgeOrigin.Pending,"preview mutated slot");
        new WardrobeStore(path).Save(3);
        Check(new BountyBook(config,path,before.Profile).Save(0),"v3 sidecar setup");
        var sidecars = new[]{path+".bounties",path+".wardrobe"}.ToDictionary(x=>x,File.ReadAllBytes);
        using (new FileStream(path+".tmp",FileMode.CreateNew,FileAccess.Write,FileShare.None))
            Rejected(()=>new Campaign(config,path),"migration publication lock");
        Check(File.ReadAllBytes(path).SequenceEqual(source) && File.ReadAllBytes(archive).SequenceEqual(source) &&
            File.GetAttributes(archive).HasFlag(FileAttributes.ReadOnly),"failed migration lost source");
        var stamp = File.GetLastWriteTimeUtc(archive);
        var slot = new Campaign(config,path).Service;
        Record(slot,"v3-failed-retry", "0/0/0","8/5/2","Active:+2:paid:0");
        Check(slot.SaveNow(out _) && slot.SaveNow(out _),"rotate backups");
        SaveEnvelope.Decode(File.ReadAllText(path+".bak"),out var backupVersion,out _);
        Check(backupVersion == 4 && File.GetLastWriteTimeUtc(archive)==stamp &&
            File.ReadAllBytes(archive).SequenceEqual(source) && Directory.GetFiles(root,"*.v3.original*").Length==1,
            "rotating backups changed archive");

        roster.Create("旧席二",file=>{Directory.CreateDirectory(Path.GetDirectoryName(file)); File.WriteAllBytes(file,other);});
        string second = roster.SavePath(roster.Selected);
        var secondSeat = new Campaign(config,second).Service;
        Record(secondSeat,"v3-second-slot","0/0/0","11/7/2","Active:+0:paid:0");
        Check(File.ReadAllBytes(second+".v3.original").SequenceEqual(other) &&
            new WardrobeStore(second).Load(out _)==0 && !new BountyBook(config,second,secondSeat.Profile).Claimed(0),
            "leaked sidecar into another slot");
        roster.Select(CharacterRoster.Original);
        var reload = new CharacterRoster(root);
        Check(reload.SavePath(reload.Selected)==path,"slot changed");
        slot = new Campaign(config,path).Service;
        Record(slot,"v3-return-original","0/0/0","8/5/2","Active:+2:paid:0");
        Check(new WardrobeStore(path).Load(out _)==3 && new BountyBook(config,path,slot.Profile).Claimed(0) &&
            sidecars.All(kv=>File.ReadAllBytes(kv.Key).SequenceEqual(kv.Value)),"sidecars changed");

        string conflict = Path.Combine(root,"conflict.json");
        File.WriteAllBytes(conflict,source);
        File.WriteAllBytes(conflict+".v3.original",other);
        File.SetAttributes(conflict+".v3.original", FileAttributes.ReadOnly);
        Rejected(()=>new Campaign(config,conflict),"archive conflict");
        Check(File.ReadAllBytes(conflict).SequenceEqual(source) && File.ReadAllBytes(conflict+".v3.original").SequenceEqual(other)
            && !File.Exists(conflict+".bak"),"conflicting original overwritten");

        string recovery = Path.Combine(root,"recovered.json");
        File.WriteAllText(recovery,"broken synthetic primary");
        File.WriteAllBytes(recovery+".bak",source);
        var restored = new Campaign(config,recovery).Service;
        Record(restored,"v3-from-backup","0/0/0","8/5/2","Active:+2:paid:0");
        Check(File.ReadAllBytes(recovery+".v3.original").SequenceEqual(source) &&
            File.ReadAllBytes(recovery+".bak").SequenceEqual(source),"wrong archive source after fallback");

        string changed = Path.Combine(root,"changed.json");
        File.WriteAllText(changed,"broken synthetic primary");
        File.WriteAllBytes(changed+".bak",source);
        var pending = new ProgressionService(config,new ProfileStorage(changed));
        File.WriteAllBytes(changed+".bak",other);
        Check(!LegacyBridge.Prepare(pending,Ledger,out _) && File.ReadAllText(changed)=="broken synthetic primary" &&
            File.ReadAllBytes(changed+".v3.original").SequenceEqual(source) && File.ReadAllBytes(changed+".bak").SequenceEqual(other),
            "stale backup unexpectedly committed");
    }

    public static void Run(CombatConfig config, string dir)
    {
        string sources = Path.Combine(dir,"sources");
        var bytes = Directory.GetFiles(sources).ToDictionary(x=>x,File.ReadAllBytes);
        string copy = Directory.CreateDirectory(Path.Combine(dir,"copies")).FullName;
        string Source(string name) => Path.Combine(sources,name+".json");
        string Copy(string name)
        {
            string path = Path.Combine(copy,name+".json");
            File.Copy(Source(name),path);
            return path;
        }
        ProgressionService Open(string name) => new Campaign(config,Copy(name)).Service;
        var catalog = new ProgressionCatalog(config);
        ExistingSeats(config,dir);
        var c1 = Ledger.Where(x=>x.RewardId.StartsWith("c1_")).ToArray();
        var preview = new LegacyImport(Source("v2"),catalog);
        Check(preview.Before.materials.Count == 0 && preview.Before.inventory.Count == 2,"preview altered source");
        string migrated = ProfileCodec.Encode(preview.After);
        var roster = new CharacterRoster(Path.Combine(dir,"slots"));
        var paths = new List<string>();
        foreach (var name in new[]{"迁移甲", "迁移乙"})
        {
            var again = new LegacyImport(Source("v2"),catalog);
            Check(ProfileCodec.Encode(again.After) == migrated,"repeat preview");
            again.Publish(roster,name);
            string path = roster.SavePath(roster.Selected);
            paths.Add(path);
            var slot = new Campaign(config,path).Service;
            Check(ProfileCodec.Encode(slot.Profile) == migrated,"repeat publish");
            Check(slot.Profile.inventory.Count == 2 && slot.Profile.claimedRewards.Count == 2 &&
                slot.Profile.inventory[0].enhancement == 1 && slot.Profile.inventory[1].enhancement == 2,
                "legacy grants or instance provenance changed");
            Record(slot,"v2-import-"+paths.Count,"3/5/0","0/0/0","Waiting:+2:paid:0");
        }
        Check(paths.Distinct().Count() == 2,"duplicate slot");
        string freshPath = Path.Combine(copy,"fresh.json");
        var fresh = new Campaign(config,freshPath).Service;
        Check(fresh.TryCommitAtomic(p=> {
            p.claimedRewards.AddRange(new[]{"c2_c04_boss","c2_q05_close"});
            p.world.worldFlags.Add("clear:C2-04"); return null;
        },out _),"new character control");
        Record(fresh,"new-at-close","0/0/0","0/0/0","New:+0:paid:0");
        Check(!LegacyForge.TryQuote(fresh.Profile,catalog,null,out _),"new seat subsidy");

        for (int n=0; n<4; ++n)
        {
            var s = Open("tier"+n);
            string due = new[]{"11/7/2","10/6/2","8/5/2","6/5/1"}[n];
            Record(s,"tier"+n,"0/0/0",due,$"Active:+{n}:paid:0");
            float attack = s.CreateBuild().attackScale * config.progression[0].baseAttack;
            Check(Math.Abs(attack - (s.LevelData.baseAttack + 2 + new[]{0,2,6,13}[n])) < .01,"double-stacked tier");
            Check(!LegacyForge.TryQuote(s.Profile,catalog,"rail_trousers",out _) &&
                !LegacyForge.TryQuote(s.Profile,catalog,"echo_charm",out _) &&
                LegacyForge.Credit(s.Profile,catalog,"bell_cord") == 0,"cross-material spending");
            string original = File.ReadAllText(s.StorageDescription);
            Check(LegacyBridge.Prepare(s,c1,out _) && File.ReadAllText(s.StorageDescription)==original,"migration stacked");
            var reopened = new Campaign(config,s.StorageDescription).Service;
            Check(File.ReadAllText(s.StorageDescription) == original && reopened.Profile.weaponForge.level == n,"reopening rewrote grant");
        }
        foreach (var name in new[]{"wrong-class","unknown"})
        {
            var path = Copy(name);
            Rejected(()=>new Campaign(config,path),name);
            Check(File.ReadAllBytes(path).SequenceEqual(bytes[Source(name)]),"failed migration changed copy");
        }
        foreach (var name in new[]{"missing-clear","missing-boss"})
            Record(Open(name),name,"0/0/0","0/0/0","Waiting:+3:paid:0");
        var owned = Open("owned");
        Record(owned,"owned-and-crafted","0/0/0","1/2/1","Active:+3:paid:0");
        Check(!owned.Craft("tempered_blade","duplicate").Ok && !owned.Craft("ashguard_mail","marked").Ok,
            "credited duplicate");
        var extra = Open("extra");
        Record(extra,"extra-before","3/3/0","0/0/1","Active:+3:paid:0");
        Check(extra.Craft("tempered_blade","spare").Ok,"real surplus should be spendable");
        Record(extra,"extra-after","1/2/0","0/0/1","Active:+3:paid:1");

        string target = Copy("before-close");
        using (new FileStream(target+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            Rejected(()=>new Campaign(config,target),"migration writer lock");
        Check(File.ReadAllBytes(target).SequenceEqual(bytes[Source("before-close")]),"failed migration published");
        var svc = new Campaign(config,target).Service;
        Record(svc,"before-close","6/2/0","0/0/0","Waiting:+1:paid:0");
        Check(!svc.Enhance("item_0001",0,"too-early").Ok,"early redemption");
        var region = new RegionalClaims(svc,Regions,Nodes,Ledger);
        var graph = new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink{RewardId=r.RewardId,Trigger=r.Trigger}).ToArray());
        var delivery = new ChapterIntent(graph.Read(svc.Profile).Main.Single(),null);
        Check(delivery.Trigger == "claim:mine_close","incorrect close step");
        Locked(svc,()=>region.Submit(delivery));
        Record(svc,"close-locked","6/2/0","0/0/0","Waiting:+1:paid:0");
        Check(region.Submit(delivery).Ok && !region.Submit(delivery).Ok,"replayed delivery");
        Record(svc,"close-once","6/2/0","4/4/2","Active:+1:paid:0");
        var claims = new ChapterClaims(svc,c1,Routes,Array.Empty<string>());
        var win = new CombatEvent(CombatEventType.RoomCleared,detail:"C1-03");
        var backfill = claims.OnCombat("standard","C1-03",win,"return");
        Check(backfill.Ok && backfill.Reward.experience == 0 && !claims.OnCombat("standard","C1-03",win,"again").Ok,
            "backfill did not use first-win rules: "+backfill.Message);
        Record(svc,"backfill-C1-03","7/3/0","3/3/2","Active:+1:paid:0");

        var snapshot = ProfileCodec.Encode(svc.Profile);
        Check(LegacyForge.TryQuote(svc.Profile,catalog,null,out var payable) && payable.Length==1 &&
            payable[0].itemId=="iron_ore" && payable[0].quantity==1 && ProfileCodec.Encode(svc.Profile)==snapshot,
            "quote bypassed reserve or mutated state");
        Locked(svc,()=>svc.Enhance("item_0001",0,"forge:1"));
        Record(svc,"enhance-locked","7/3/0","3/3/2","Active:+1:paid:0");
        Check(svc.Enhance("item_0001",99,"forge:1").Code==ProgressionCode.EnhancementFailed,"first failure");
        Record(svc,"pay-plus2-fail","6/3/0","2/2/2","Active:+1:free:1");
        for (int i=0;i<129;i++) Check(svc.Equip("item_0002","weapon","equip:"+i).Ok,"eviction");
        svc = new Campaign(config,target).Service;
        Check(!svc.Profile.processedRequestIds.Contains("forge:1") &&
            svc.Enhance("item_0002",1,"forge:1").Code==ProgressionCode.DuplicateRequest,"permanent receipt failed");
        Record(svc,"replay-after-129","6/3/0","2/2/2","Active:+1:free:1");
        Check(svc.Enhance("item_0002",1,"forge:2").EnhancementSucceeded,"free +2");
        Record(svc,"free-plus2","6/3/0","2/2/2","Active:+2:paid:2");
        Check(svc.Enhance("item_0001",0,"forge:3").Code==ProgressionCode.EnhancementFailed,"second failure");
        Record(svc,"pay-plus3-fail","6/3/0","0/2/1","Active:+2:free:3");
        svc = new Campaign(config,target).Service;
        Check(svc.Enhance("item_0002",0,"forge:4").EnhancementSucceeded,"free +3");
        Record(svc,"free-plus3","6/3/0","0/2/1","Active:+3:paid:4");
        Locked(svc,()=>svc.Craft("tempered_blade","forge:5"));
        Record(svc,"craft-locked","6/3/0","0/2/1","Active:+3:paid:4");
        void Craft(string recipe,string stock,string credit,string state)
        {
            var result = svc.Craft(recipe,svc.NextForgeRequest);
            Check(result.Ok,recipe+": "+result.Message);
            Record(svc,recipe,stock,credit,state);
        }
        Craft("tempered_blade","4/3/0","0/1/1","Active:+3:paid:5");
        Craft("ashguard_mail","1/2/0","0/0/1","Active:+3:paid:6");
        Craft("reckless_boots","0/0/0","0/0/1","Active:+3:paid:7");
        Craft("gatebreaker_edge","0/0/0","0/0/0","Settled:+3:paid:8");
        svc = new Campaign(config,target).Service;
        Check(!svc.Craft("tempered_blade","forge:5").Ok && !svc.Enhance("item_0001",0,"forge:9").Ok,
            "reclaimed after settlement");
        Record(svc,"settled-reopen","0/0/0","0/0/0","Settled:+3:paid:8");
        var payload = ProfileCodec.Encode(svc.Profile);
        Rejected(()=>ProfileCodec.Decode(payload.Replace("\"origin\":4","\"origin\":1"),4),"v4 forged pending");
        Rejected(()=>ProfileCodec.Decode(payload.Replace("\"ore\":0","\"ore\":1"),4),"settled balance");
        Rejected(()=>ProfileCodec.Decode(payload.Replace("\"weaponForge\":","\"missing\":"),4),"missing forge");
        Check(Directory.GetFiles(sources).Length == bytes.Count && bytes.All(x=>x.Value.SequenceEqual(File.ReadAllBytes(x.Key))),
            "source files changed");
        File.WriteAllText(Path.Combine(dir,"actual.csv"),string.Join("\n",rows)+"\n",new UTF8Encoding(false));
        Console.WriteLine("Checks passed; source files unchanged: "+bytes.Count);
    }
}
