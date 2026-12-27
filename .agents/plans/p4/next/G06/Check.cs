using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using static DnfPixel.Adventure.CampaignTables;

// J16 is compiled unmodified. Chapters stop at the economic boundary (confirmed RoomCleared);
// echo encounters below run the candidate battle simulation through Campaign.Tick.
internal sealed class Stress
{
    static CombatConfig config;
    static StreamWriter journal;
    readonly string route, path;
    Campaign game;
    ProgressionService S => game.Service;
    GameProfile P => game.P;
    EchoLedger E => P.echo;
    string Item(string name) => P.inventory.Single(i => i.itemId == name).instanceId;
    string Encoded => ProfileCodec.Encode(P);
    string Disk(string suffix) => File.Exists(path+suffix) ? Convert.ToBase64String(File.ReadAllBytes(path+suffix)) : "-";
    string State => Encoded + "|" + Disk("") + "|" + Disk(".bak");
    string ExceptEcho() { var data = JsonNode.Parse(Encoded).AsObject(); data.Remove("echo"); return data.ToJsonString(); }

    static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        var optional = config.firstClears.Where(r => r.optionalPool != 0).Select(r => r.nodeId+":"+r.optionalPool);
        Need(string.Join(",", optional) == "C1-01:1,C1-02:2,C1-03:1,C1-04:3", "unexpected optional pools");
        foreach (var row in config.firstClears) row.optionalPool = 0;
        using (journal = new StreamWriter("results.jsonl") {AutoFlush=true})
            foreach (string lane in new[] {"standard", "bridge", "clock"}) new Stress(lane).Run();
    }

    static void Need(bool yes, string message) { if (!yes) throw new Exception(message); }
    static void Ok(ProgressionResult result) => Need(result.Ok, result.Code + " / " + result.Message);
    static CombatEvent Win(string node) => new CombatEvent(CombatEventType.RoomCleared, detail:node);
    Stress(string lane)
    {
        route = lane;
        path = Path.GetFullPath(lane + ".json");
        Need(!File.Exists(path) && !File.Exists(path+".bak"), "fresh synthetic slot only");
        game = new Campaign(config, path);
        Need(S.TryCommitAtomic(p => {
            p.weaponForge.salt = 19; // G01's deterministic double failure. The real 75% / 50% rules stay intact.
            p.seed = Enumerable.Range(100,10000).First(seed => {
                p.seed = seed;
                return !Enumerable.Range(1,14).Any(n => DeterministicRng.Chance(EchoReceipt.SeedFor(p,n),.10f));
            });
            return null;
        }, out var err), err);
        Reload();
    }

    void Reload()
    {
        string original = State;
        game = new Campaign(config, path);
        Need(State == original, route+": reload changed a receipt");
    }

    void Log(string action, string id, int xp=0, int ticks=0)
    {
        var disk = new ProfileStorage(path).Load();
        Need(disk.Status == ProfileLoadStatus.Current && ProfileCodec.Encode(disk.Profile) == Encoded, "disk mismatch: "+id);
        var f = P.weaponForge;
        Need(f.origin == ForgeOrigin.New && (f.ore | f.wood | f.shard) == 0, "new save received credit");
        journal.WriteLine(JsonSerializer.Serialize(new {
            route, action, id, xp, ticks, P.seed, f.salt, P.level, P.experience, P.gold, P.encounterCounter,
            P.claimedRewards, P.world.landmarkChoice, clears=P.world.worldFlags.Where(k=>k.StartsWith("clear:")),
            bag=P.materials.ToDictionary(m=>m.itemId, m=>m.quantity), gear=P.inventory.Select(i=>i.itemId),
            rank=P.inventory.SingleOrDefault(i=>i.itemId=="rail_shoulders")?.rank ?? 0,
            recipes=P.recipes.Select(r=>r.recipeId), forge=f.level, free=f.guaranteed, seq=S.ForgeSequence,
            earned=(int)Refining.Sources(P), refined=(int)P.refining, E.Wins, E.Pieces, E.Rewarded,
            E.Remaining, E.Target, E.Found, E.Bought, pending=E.Pending?.Number ?? 0
        }));
    }

    FileStream Block(string suffix) => new FileStream(path+suffix, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
    void Reject(string test, string id, Func<string> action, string expected)
    {
        string before = State;
        var live = P;
        string actual = action();
        Need(actual == expected && before == State && live == P, $"{route} {test} {id}: expected {expected}, got {actual} or changed save");
        journal.WriteLine(JsonSerializer.Serialize(new {route, test, id, expected, actual}));
    }

    // Exclusive writer contention vs. an independent failure opening the temporary output inside SaveCurrent.
    void Faults(string id, Func<string> action, string expected="SaveFailed")
    {
        foreach (string suffix in new[]{".writer", ".tmp"})
            using (Block(suffix)) Reject(suffix, id, action, expected);
    }

    ProgressionResult Commit(string action, string id, Func<ProgressionResult> txn)
    {
        Faults(action+":"+id, ()=>txn().Code.ToString());
        var result = txn();
        Ok(result);
        Log(action, id, result.Reward?.experience ?? 0);
        return result;
    }

    void Thresholds()
    {
        var test = P.Clone(); // isolated arithmetic probe, never saved, never part of the route
        foreach (var row in config.progression.OrderBy(r => r.level).Take(89))
        {
            int before = row.expToNext - 1;
            Need(S.AddExperience(test, before) == before, "below threshold");
            int level = test.level, remainder = test.experience;
            Need(S.AddExperience(test, 1) == 1, "cross threshold");
            journal.WriteLine(JsonSerializer.Serialize(new {route, probe=row.level, level, remainder, next=test.level, test.experience}));
        }
        Need(S.AddExperience(test, 1) == 0 && test.level == 90 && test.experience == 0, "level cap");
    }

    ChapterClaims First() => new ChapterClaims(S, Ledger.Take(10).ToArray(), Routes, null);
    RegionalClaims RegionsBook() => new RegionalClaims(S, Regions, Nodes, Ledger);
    ProgressionResult Intro() => First().OnCombat("standard", "C1-01", Win("C1-01"), "main:clear:C1-01");
    ChapterIntent firstRegional;
    void Story()
    {
        Log("new", "swordsman");
        Reject("no-seal", "Gate", ()=>S.Refine(P, Refining.Plans[0]).Code.ToString(), "Locked");
        Reject("no-cost", "gatebreaker_edge", ()=>S.Craft("gatebreaker_edge", S.NextForgeRequest).Code.ToString(), "MaterialsInsufficient");
        Reject("no-cost", "repair", ()=>new WorldService(S).Repair("clock", "repair").Code.ToString(), "MaterialsInsufficient");
        Commit("main", "clear:C1-01", Intro);
        Commit("main", "claim:patrol_report", ()=>First().Claim("standard", "claim:patrol_report", "report"));
        S.MaterialBudget("iron_ore", out int held, out int extra);
        Need(held==6 && extra==0, "all six ore must be reserved");
        Reject("reserved", "enhance", ()=>S.Enhance(Item("worn_sword"),0,S.NextForgeRequest).Code.ToString(), "MaterialsInsufficient");
        if (route != "standard")
        {
            var town = new WorldService(S);
            string Repair() => town.Repair(route, "repair").Code.ToString();
            Faults("repair:"+route, Repair);
            Need(Repair()=="Ok", "landmark");
            Log("repair", route);
            Reject("second-choice", route, ()=>town.Repair(route=="bridge"?"clock":"bridge", "other").Code.ToString(), "ChoiceLocked");
        }
        foreach (var key in Routes.Where(x=>x.Route==route && x.Step>2).OrderBy(x=>x.Step).Select(x=>x.Trigger).Distinct())
            Commit("main",key,()=>key.StartsWith("clear:") ? First().OnCombat(route,key.Substring(6),Win(key.Substring(6)),"main:"+key)
                                                          : First().Claim(route,key,"main:"+key));
        var graph = new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink { RewardId=r.RewardId, Trigger=r.Trigger }).ToArray());
        for (int i=0;i<27;++i)
        {
            var step = graph.Read(P).Main.First();
            var intent = new ChapterIntent(step,step.Action==ChapterAction.Fight ? Win(step.NodeId) : (CombatEvent?)null);
            firstRegional ??= intent;
            Commit("main",step.Trigger,()=>RegionsBook().Submit(intent));
            if (step.Trigger == "clear:C4-04")
                Need(P.level==88 && !game.CanEcho && !game.StartSoloTrial(), "premature endgame gate");
        }
        Reload();
        Need(P.recipes.Count==0 && S.ForgeSequence==0 && P.refining==0 && E.Count==0 && game.CanEcho, "pure mainline");
        string before = State;
        Need(game.StartSoloTrial() && game.Running, "trial entry without optional expenses");
        game.Leave();
        Need(before==State && game.Walking, "trial withdrawal");
        Log("gate", "trial-and-echo");
    }

    const string Hammer = "opaque-plus-one";
    // One disposable, depleted branch per component. These saves never feed the positive journey.
    void Missing(string id, MaterialCostData[] bill, Func<ProgressionService,ProgressionResult> attempt)
    {
        string routeState = State;
        foreach (var cost in bill)
        {
            var sample = P.Clone();
            var stack = sample.materials.Single(m=>m.itemId==cost.itemId);
            Need(stack.quantity>=cost.quantity, "missing stock on positive path");
            if ((stack.quantity=cost.quantity-1)==0) sample.materials.Remove(stack);
            var disk = new ProfileStorage(Path.GetFullPath($"negative-{route}-{id}-{cost.itemId}.json"));
            disk.Save(sample);
            disk.Save(sample); // also establish a valid backup
            var probe = new ProgressionService(config,disk);
            string Snapshot() => ProfileCodec.Encode(probe.Profile)+File.ReadAllText(disk.SavePath)+File.ReadAllText(disk.BackupPath);
            string before=Snapshot();
            var code=attempt(probe).Code;
            Need(code==ProgressionCode.MaterialsInsufficient && before==Snapshot() && routeState==State, "partial charge: "+id);
            journal.WriteLine(JsonSerializer.Serialize(new { route, test="short-by-one", id=id+":"+cost.itemId,
                expected="MaterialsInsufficient", actual=code.ToString() }));
        }
    }

    void Evict(string batch)
    {
        string request = batch + ":";
        string weapon = Item("gatebreaker_edge");
        for (int i=1; i<=129; ++i)
        {
            Ok(S.Equip(weapon, "weapon", request+i));
            Log("cache",request+i);
            if (i < 128) continue;
            Reload();
            Need(P.processedRequestIds.SequenceEqual(Enumerable.Range(i-127,128).Select(n=>request+n)), "eviction not reached");
            string test = batch+"-replay-"+i;
            Reject(test, "intro", ()=>Intro().Code.ToString(), "AlreadyClaimed");
            Reject(test, "region", ()=>RegionsBook().Submit(firstRegional).Code.ToString(), "AlreadyClaimed");
            Reject(test, "recipe", ()=>S.Craft("tempered_blade", "forge:1").Code.ToString(), "DuplicateRequest");
            Reject(test, "ascend", ()=>S.Ascend(Item("rail_shoulders"), "rift_temper", "forge:15").Code.ToString(), "DuplicateRequest");
            Reject(test, "hammer", ()=>S.Enhance(Item("worn_sword"),0,Hammer).Code.ToString(), "DuplicateRequest");
            Reject(test, "seal", ()=>S.Refine(P,Refining.Plans[0]).Code.ToString(), "AlreadyCrafted");
            if (route!="standard") Reject(test,"cord",()=>new WorldService(S).Repair(route,"repair").Code.ToString(),"ChoiceLocked");
            if (firstEcho != null)
            {
                Reject(test, "record", ()=>S.TryCommitAtomic(p=>p.echo.Record(firstEcho),out _).ToString(), "False");
                Reject(test, "grant", ()=>S.TryCommitAtomic(p=>p.echo.Grant(firstEcho.Number),out _).ToString(), "False");
                Reject(test, "exchange", ()=>game.BuyEcho(firstEcho.Target).ToString(), "False");
            }
        }
    }

    void Workshop()
    {
        foreach (var row in config.recipes)
        {
            string key = S.NextForgeRequest;
            Missing(row.id,row.materialCosts,s=>s.Craft(row.id,key));
            Commit("craft", row.id, ()=>S.Craft(row.id,key));
        }
        string shoulder = Item("rail_shoulders");
        Commit("equip", "rail_shoulders", ()=>S.Equip(shoulder, "shoulder"));
        Reject("skip", "moon_temper", ()=>S.Ascend(shoulder,"moon_temper",S.NextForgeRequest).Code.ToString(), "Locked");
        foreach (var row in config.ascensions)
        {
            string key = S.NextForgeRequest;
            Missing(row.id,row.materialCosts,s=>s.Ascend(shoulder,row.id,key));
            Commit("ascend", row.id, ()=>S.Ascend(shoulder,row.id,key));
            Reload();
            Need(shoulder == Item("rail_shoulders") && CombatBuildFactory.ActivePreset(P).shoulder==shoulder, "shoulder changed");
        }
        foreach (var plan in FixedOutfit.Plans) Commit("outfit", plan.Id, ()=>S.ApplyOutfit(plan.Id));
        foreach (var plan in Refining.Plans)
        {
            Commit("refine", plan.Node, ()=>S.Refine(P,plan));
            Commit("seal", plan.Node, ()=>S.SetSeal(P,plan,true));
            Need(plan.Equipped(CombatBuildFactory.ActivePreset(P)), "seal transfer");
        }
        Need(CombatBuildFactory.ActivePreset(P).frontSeal==ForgeSeal.Mine &&
            CombatBuildFactory.ActivePreset(P).backSeal==ForgeSeal.Dial,"dual slots");
        foreach (int step in new[]{1,2,2,3,3})
        {
            bool free = P.weaponForge.guaranteed;
            string key = step == 1 ? Hammer : S.NextForgeRequest;
            if (!free) Missing("enhance"+step,config.enhancements.Single(x=>x.toLevel==step).materialCosts,
                s=>s.Enhance(Item("worn_sword"),42,key));
            var result = Commit(free?"free":"paid", step.ToString(), ()=>S.Enhance(Item("worn_sword"),42,key));
            bool success = free || step==1;
            Need(result.EnhancementSucceeded == success && result.Code == (success?ProgressionCode.Ok:ProgressionCode.EnhancementFailed), "wrong forge outcome");
            Reload();
            Need(S.EnhancementLevel(P.inventory.Single(i=>i.itemId=="tempered_blade")) == (success?step:step-1), "unshared forge");
            Reject("immediate",key,()=>S.Enhance(Item("worn_sword"),43,key).Code.ToString(),"DuplicateRequest");
            if (step == 1) Evict("plus1"); // +2 is affordable: the first ticket must not pay for the next level.
        }
        Need(S.ForgeSequence==21 && P.inventory.Count==18 && P.recipes.Count==14, "incomplete workshop");
        Reject("max", "forge", ()=>S.Enhance(Item("worn_sword"),0,S.NextForgeRequest).Code.ToString(), "MaxEnhancement");
    }

    // Adapted from G05's movement and combat input, now using only the inventory won and made above.
    static CombatCommand Pilot(BattleSimulation b)
    {
        var boss = b.Enemies.FirstOrDefault(e => e.IsAlive && e.Definition.kind=="boss");
        if (boss==null) return default;
        float x=boss.X-b.X, y=boss.Y-b.Y;
        bool range = Math.Abs(x)<83 && Math.Abs(y)<22;
        bool smash = b.BreakCooldownMs<=0 && boss.IsInterruptible && range;
        bool guard = boss.IsWarning && !boss.IsInterruptible && boss.WarningProgress>.86f && b.GuardCooldownMs<=0;
        return new CombatCommand(Math.Abs(x)>53 || Math.Sign(x)!=b.Facing ? Math.Sign(x) : 0,
            Math.Abs(y)>7 ? Math.Sign(y) : 0, range&&!smash&&!guard, b.CanChase&&!smash, smash, guard);
    }

    EchoReceipt firstEcho;
    void Fight(int n)
    {
        int boss = (n-1)%4;
        Need(game.EnterEcho(boss) && game.Running, "enter echo "+n);
        int ticks = 0;
        string before = State;
        using (Block(".writer"))
        {
            while (ticks++ < 30000 && game.Running) game.Tick(Pilot(game.Battle));
            Need(game.Echo.Victory!=null && game.Pending && State==before, "expected blocked victory "+n+" / "+game.Message);
            Reject(".writer","record:"+n,()=> { game.Confirm(); return game.Pending.ToString(); },"True");
        }
        var receipt = game.Echo.Victory;
        firstEcho ??= receipt;
        Need(receipt.Number==n && receipt.Target==E.Target && !receipt.Direct, "unexpected direct drop");
        using (Block(".tmp")) Reject(".tmp","record:"+n,()=> { game.Confirm(); return game.Pending.ToString(); },"True");
        Need(game.Echo.Victory==receipt, "receipt changed after blocked writes");
        if (n==1)
        {
            // Simulate a process exit after ONLY the first of PayEcho's two durable calls.
            Need(S.TryCommitAtomic(p=>p.echo.Record(receipt),out var issue), issue);
            Log("pending",receipt.Node);
            Reload();
            Need(game.Pending && E.Pending.Number==n && E.Pending.Seed==receipt.Seed && E.Pending.Target==receipt.Target, "pending restore");
            Faults("grant:"+n,()=> {game.Confirm(); return game.Pending.ToString();}, "True");
        }
        game.Confirm();
        Need(!game.Pending && E.Wins==n && E.Found.Count==0 && E.Pending==null, "lost win "+n);
        if (n<=14 && n%2==0) Need(game.Message.Contains("可兑换"), "no exchange prompt");
        if (game.Cleared) game.Confirm();
        Need(game.Walking, "echo return");
        Log("win",receipt.Node,0,ticks-1);
        Reject("repeat","grant:"+n,()=>S.TryCommitAtomic(p=>p.echo.Grant(n),out _).ToString(), "False");
    }

    void Echoes()
    {
        string snapshot = ExceptEcho();
        for (int n=1;n<=14;++n)
        {
            string id = EchoPattern.All[(n-1)/2].Item;
            if (n%2==1)
            {
                Need(game.PinEcho(id), "pin "+id);
                Log("pin",id);
            }
            Fight(n);
            if (n%2==1) Reject("one-piece",id,()=>game.BuyEcho(id).ToString(),"False");
            else
            {
                Faults("buy:"+id,()=>game.BuyEcho(id).ToString(),"False");
                Need(game.BuyEcho(id), "exchange");
                Log("buy",id);
            }
            Reload();
            Need(E.Count==n/2 && E.Pieces==n%2 && E.Remaining==14-n && snapshot==ExceptEcho(), "changed mainline "+n);
        }
        Need(E.Full && E.Bought.Count==7, "missing patterns");
        Fight(15);
        Need(E.Rewarded==14 && E.Pieces==0 && snapshot==ExceptEcho(), "post-completion income");
    }

    void Run()
    {
        Thresholds();
        Story();
        Console.WriteLine($"{route}: Lv{P.level} / {P.claimedRewards.Count} claims / {P.encounterCounter} rooms / trial open");
        Workshop();
        Console.WriteLine($"{route}: {S.ForgeSequence} forge requests / {P.recipes.Count} recipes / +{P.weaponForge.level}");
        Echoes();
        Evict("full");
        Console.WriteLine($"{route}: {E.Bought.Count} patterns / {E.Rewarded} paid wins / {E.Wins} battles / replay checks passed");
    }
}
