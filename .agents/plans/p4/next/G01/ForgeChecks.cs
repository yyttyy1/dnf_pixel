using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;
using static DnfPixel.Adventure.CampaignTables;

// Resolve three missing hooks in snapshot 462df... only for compiling this test assembly.
namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        partial void ShowBoss1(BattleSimulation battle);
        bool TickAtlas() => throw new NotSupportedException();
        void ReloadRoster() => throw new NotSupportedException();
    }
}

internal sealed class ForgeChecks
{
    static CombatConfig config;
    static void Main(string[] args)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions { IncludeFields = true });
        foreach (var row in config.firstClears) row.optionalPool = 0;
        using (log = new StreamWriter("results.csv"))
        {
            log.WriteLine("route,salt,action,expectedOreWoodShardCord,expectedLevel,expectedFree,expectedSeq,actualOreWoodShardCord,actualLevel,actualFree,actualSeq,status");
            long failed = Enumerable.Range(1,1000).First(n=>!DeterministicRng.Chance(n+209458,.75f) && !DeterministicRng.Chance(n+314187,.5f));
            long won = Enumerable.Range(1,1000).First(n=>DeterministicRng.Chance(n+209458,.75f) && DeterministicRng.Chance(n+314187,.5f));
            foreach (var route in new[]{"standard","bridge","clock"}) new ForgeChecks(route,failed).Run(false);
            new ForgeChecks("bridge",won).Run(true);
            Console.WriteLine($"PASS double-fail salt={failed}, first-try salt={won}");
        }
    }
    static StreamWriter log;
    readonly string route, path;
    ProgressionService s;
    GameProfile p => s.Profile;

    static void Require(bool value, string reason)
    {
        if (!value) throw new InvalidOperationException(reason);
    }

    static void Success(ProgressionResult result) => Require(result.Ok, result.Code + ": " + result.Message);
    static CombatEvent Victory(string node) => new CombatEvent(CombatEventType.RoomCleared, detail: node);

    void Reload() => s = new ProgressionService(config, new ProfileStorage(path));
    string Bag => string.Join("/",new[]{"iron_ore","ash_wood","gate_shard","bell_cord"}.Select(s.MaterialCount));
    string Journal => $"{Bag},+{p.weaponForge.level},{p.weaponForge.guaranteed},{s.ForgeSequence}";
    void Record(string action, string expected)
    {
        var actual = Journal;
        Require(expected == actual, $"{route} {action} expected {expected}, got {actual}");
        log.WriteLine($"{route},{p.weaponForge.salt},{action},{expected},{actual},PASS");
    }

    ForgeChecks(string choice, long salt)
    {
        route = choice;
        path = Path.GetFullPath(choice + "-" + salt + ".json");
        Reload();
        Require(s.TryCommitAtomic(profile => {profile.weaponForge.salt = salt; return null;},out string error),error);
        Require(LegacyBridge.Prepare(s,Ledger,out error),error);
        var first = new ChapterClaims(s,Ledger.Take(10).ToArray(),Routes,null);
        Success(first.OnCombat("standard","C1-01",Victory("C1-01"),"intro"));
        Success(first.Claim("standard","claim:patrol_report","report"));
        Record("patrol", "6/5/0/1,+0,False,0");
        s.MaterialBudget("iron_ore",out int held,out int free);
        Require(held == 6 && free == 0,"first clear should reserve all ore");
        string snap = ProfileCodec.Encode(p);
        Require(s.Enhance(p.inventory[0].instanceId,0,s.NextForgeRequest).Code == ProgressionCode.MaterialsInsufficient
            && ProfileCodec.Encode(p) == snap,"protected first clear");
        if (route != "standard") Require(new WorldService(s).Repair(route,"repair").Ok,"repair");
        foreach (var key in Routes.Where(r => r.Route == route && r.Step > 2).Select(r => r.Trigger).Distinct())
            Success(key.StartsWith("clear:") ? first.OnCombat(route,key.Substring(6),Victory(key.Substring(6)),key) : first.Claim(route,key,key));
        Record("chapter1", (route == "standard" ? "7/8/1/1" : "6/5/1/0") + ",+0,False,0");
        Advance(9);
        Require(p.claimedRewards.Contains("c2_q05_close") && p.encounterCounter == (route == "standard" ? 8 : 6),"C2 settlement");
        Record("chapter2", (route == "standard" ? "12/10/2/1" : "11/7/2/0") + ",+0,False,0");
    }

    void Advance(int count)
    {
        var regional = new RegionalClaims(s,Regions,Nodes,Ledger);
        var graph = new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink { RewardId = r.RewardId, Trigger = r.Trigger }).ToArray());
        for (int i = 0; i < count; ++i)
        {
            var step = graph.Read(p).Main.First();
            Success(regional.Submit(new ChapterIntent(step, step.Action == ChapterAction.Fight ? Victory(step.NodeId) : (CombatEvent?)null)));
        }
    }

    void Attack(int bonus)
    {
        var control = p.Clone();
        control.weaponForge.level = 0;
        var factory = new CombatBuildFactory(s.Catalog);
        float diff = (factory.Create(p).attackScale - factory.Create(control).attackScale) * config.progression[0].baseAttack;
        Require(Math.Abs(diff-bonus) < .001,"wrong weapon attack: " + diff);
        var historical = p.Clone();
        foreach (var item in historical.inventory.Where(i=>s.Catalog.Item(i.itemId).slot == "weapon")) item.enhancement = 2;
        Require(factory.Create(historical).attackScale == factory.Create(p).attackScale,"stacked old attack");
    }

    ProgressionResult Attempt(string request, long seed)
    {
        return s.Enhance(CombatBuildFactory.ActivePreset(p).weapon,seed,request);
    }

    void Locked(string request)
    {
        var disk = File.ReadAllText(path);
        var live = ProfileCodec.Encode(p);
        using (new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
        {
            foreach (long seed in new long[] {10,11}) Require(Attempt(request,seed).Code == ProgressionCode.SaveFailed,"missing save lock");
            Require(live == ProfileCodec.Encode(p) && disk == File.ReadAllText(path), "lock changed inventory or receipt");
        }
        Reload();
        Require(live == ProfileCodec.Encode(p) && request == s.NextForgeRequest,"lock/reload");
    }

    void Run(bool forgeFirst)
    {
        bool direct = route == "standard";
        int ore = direct ? 12 : 11, wood = direct ? 10 : 7, shard = 2, cord = direct ? 1 : 0;
        int level = 0, seq = 0;
        bool free = false;
        void Stamp(string name) => Record(name,$"{ore}/{wood}/{shard}/{cord},+{level},{free},{seq}");
        void Craft(string id, int mine, int timber, int gate)
        {
            string request = s.NextForgeRequest;
            Success(s.Craft(id, request));
            ore -= mine; wood -= timber; shard -= gate; seq++;
            Require(s.Craft(id,request).Code == ProgressionCode.DuplicateRequest,"duplicate craft");
            Stamp(id);
        }
        void Recipes()
        {
            Craft("tempered_blade",2,1,0);
            Craft("ashguard_mail",3,2,0);
            Craft("reckless_boots",1,2,0);
            Craft("gatebreaker_edge",0,0,1);
        }
        if (!forgeFirst) Recipes();
        else
        {
            s.MaterialBudget("iron_ore",out int hold,out int extra);
            Require(hold == 6 && extra == 5,"C2 uncrafted reserve");
        }
        string first = direct ? "opaque-plus-one" : s.NextForgeRequest;
        Require(Attempt("forge:999",0).Code == ProgressionCode.Locked,"future ticket");
        s.SetBattleActive(true);
        Require(Attempt(first,0).Code == ProgressionCode.Locked,"battle transaction");
        s.SetBattleActive(false);
        Stamp("blocked while fighting");

        void Step(bool success, int mine, int timber, int gate)
        {
            string request = level == 0 ? first : s.NextForgeRequest;
            if (level > 0)
            {
                Locked(request);
                Stamp("locked " + request);
            }
            var result = Attempt(request,long.MinValue);
            Success(result);
            Require(result.EnhancementSucceeded == success && result.Code == (success ? ProgressionCode.Ok : ProgressionCode.EnhancementFailed),"wrong result");
            ore -= mine; wood -= timber; shard -= gate; seq++;
            if (success) level++;
            free = !success;
            Reload();
            Require(Attempt(request,long.MaxValue).Code == ProgressionCode.DuplicateRequest,"immediate replay");
            Attack(new[]{0,2,6,13}[level]);
            Stamp(request + (success ? " success" : " failed"));
            if (!success)
            {
                Success(s.SwitchPreset(level == 1 ? "build_b" : "build_c"));
                var weapon = p.inventory.Single(i=>i.itemId == (level == 1 ? "tempered_blade" : "gatebreaker_edge"));
                Success(s.Equip(weapon.instanceId,"weapon"));
                Reload();
                Require(s.EnhancementLevel(weapon) == level && p.weaponForge.guaranteed,"lost shared guarantee");
                Attack(level == 1 ? 2 : 6);
                Stamp("changed to " + weapon.itemId + " / " + p.activePresetId);
            }
        }
        Step(true,1,1,0);
        if (direct)
        {
            var blade = p.inventory.Single(i => i.itemId == "worn_sword");
            for (int i = 1; i <= 129; ++i) Success(s.Equip(blade.instanceId,"weapon","equip:"+i));
            Reload();
            Require(p.processedRequestIds.Count == 128 && !p.processedRequestIds.Contains(first),"recent cache not evicted");
            string snapshot = File.ReadAllText(path);
            Require(Attempt(first,0).Code == ProgressionCode.DuplicateRequest,"replayed +1 after eviction");
            Require(s.Craft("tempered_blade","forge:1").Code == ProgressionCode.DuplicateRequest,"replayed first recipe");
            Require(snapshot == File.ReadAllText(path),"replay wrote");
            Stamp("129 more requests then replay first craft and +1");
        }
        Step(forgeFirst,2,1,0);
        if (!forgeFirst) Step(true,0,0,0);
        Step(forgeFirst,2,0,1);
        if (!forgeFirst) Step(true,0,0,0);
        if (forgeFirst) Recipes();
        Require(Attempt(s.NextForgeRequest,0).Code == ProgressionCode.MaxEnhancement,"above +3");
        Stamp("+3 cap");
        foreach (var id in new[]{"build_a","build_b","build_c"})
        {
            Success(s.SwitchPreset(id));
            Attack(string.IsNullOrEmpty(CombatBuildFactory.ActivePreset(p).weapon) ? 0 : 13);
        }
        Advance(18);
        Require(p.level == 90 && p.claimedRewards.Count == 36 && p.encounterCounter == (direct ? 16 : 14),"chapter 4 settlement");
        foreach (var recipe in config.recipes.Skip(4)) Craft(recipe.id,0,0,0);
        var shoulder = p.inventory.Single(x=>x.itemId == "rail_shoulders").instanceId;
        Success(s.Equip(shoulder,"shoulder"));
        Require(s.Ascend(shoulder,"moon_temper",s.NextForgeRequest).Code == ProgressionCode.Locked,"rank skip");
        foreach (var step in new[]{"rift_temper","moon_temper"})
        {
            string ticket = s.NextForgeRequest;
            Success(s.Ascend(shoulder,step,ticket));
            seq++;
            Reload();
            Require(CombatBuildFactory.ActivePreset(p).shoulder == shoulder &&
                s.Ascend(shoulder,step,ticket).Code == ProgressionCode.DuplicateRequest,"shoulder instance/replay");
            Stamp(step);
        }
        Require(p.inventory.Count == 18 && p.recipes.Count == 14 && s.ForgeSequence == (forgeFirst ? 19 : 21),"journal or inventory cap");
        Require(p.materials.All(m=>direct && new[]{"iron_ore","ash_wood","bell_cord"}.Contains(m.itemId)),"unaccounted materials");
        Stamp("all recipes and ascensions complete");
    }
}
