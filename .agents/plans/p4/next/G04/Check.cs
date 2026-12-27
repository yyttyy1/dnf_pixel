using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;
using static DnfPixel.Adventure.CampaignTables;

static class Check
{
    static CombatConfig config;
    static ProgressionService service;
    static GameProfile P => service.Profile;
    static readonly string path = Path.GetFullPath("synthetic.json");
    static Refining gate => Refining.Plans[0];
    static Refining mine => Refining.Plans[1];
    static Refining tide => Refining.Plans[2];
    static Refining dial => Refining.Plans[3];
    static int assertions;
    static void Test(bool success, string name)
    {
        if (!success) throw new Exception(name);
        ++assertions;
    }
    static void Success(ProgressionResult r) => Test(r.Ok, r.Message);
    static void Load() => service = new ProgressionService(config, new ProfileStorage(path));
    static string Bag() => P.gold + "/" + P.itemSequence + "/" + string.Join(",", P.materials.Select(m => m.itemId+":"+m.quantity));
    static void Equip(Refining plan) => Success(service.SetSeal(P, plan, true));
    static CombatEvent Won(string node) => new CombatEvent(CombatEventType.RoomCleared, detail: node);
    static FileStream Lock() => new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None);

    static void RunCampaign()
    {
        Load();
        Test(LegacyBridge.Prepare(service, Ledger, out var error), error);
        Test(!service.Refine(P, gate).Ok && !service.SetSeal(P, gate, true).Ok, "fresh account");
        int sources = 0;
        void Verify(ProgressionResult result, string trigger)
        {
            Success(result);
            var plan = Refining.Plans.SingleOrDefault(x => "clear:" + x.Node == trigger);
            if (plan != null) sources |= (int)plan.Seal;
            var rewards = result.Reward.items.Where(x => x.Contains("炉印")).ToArray();
            Test(plan == null ? rewards.Length == 0 : rewards.Single() == plan.Name + "炉印 ×1", trigger);
            Test((int)Refining.Sources(P) == sources, "source mismatch: " + trigger);
        }
        var first = new ChapterClaims(service, Ledger.Take(10).ToArray(), Routes, null);
        foreach (var step in Routes.Where(s => s.Route == "standard").OrderBy(s => s.Step))
        {
            var key = step.Trigger;
            if (key == "clear:C1-04")
            {
                using (Lock()) Test(first.OnCombat("standard",gate.Node,Won(gate.Node),key).Code == ProgressionCode.SaveFailed
                    && !gate.Earned(P), "blocked award");
            }
            Verify(key.StartsWith("clear:") ? first.OnCombat("standard",key.Substring(6),Won(key.Substring(6)),key)
                : first.Claim("standard",key,key), key);
        }
        Test(!first.OnCombat("standard",gate.Node,Won(gate.Node),"repeat").Ok, "first boss repeat");
        var graph = new ChapterGraph(Regions, Nodes, Ledger.Select(r => new RewardLink {RewardId=r.RewardId, Trigger=r.Trigger}).ToArray());
        var claims = new RegionalClaims(service, Regions, Nodes, Ledger);
        for (int n=0; n<27; ++n)
        {
            var step = graph.Read(P).Main.First();
            var intent = new ChapterIntent(step, step.Action == ChapterAction.Fight ? Won(step.NodeId) : (CombatEvent?)null);
            Verify(claims.Submit(intent),step.Trigger);
            if (step.NodeId.EndsWith("-04")) Test(!claims.Submit(intent).Ok, "repeat: " + step.NodeId);
        }
        Test(P.level == 90 && sources == 15 && P.refining == ForgeSeal.None, "full campaign");
        Console.WriteLine("PASS 36 ledger steps / 4 unique boss seals / writer lock + retries");
    }

    static void Migration()
    {
        string Legacy(GameProfile old)
        {
            var doc = JsonNode.Parse(ProfileCodec.Encode(old)).AsObject();
            doc.Remove("refining");
            doc.Remove("echo");
            return doc.ToJsonString();
        }
        for (int flags=0; flags<16; flags++)
        for (int rewards=0; rewards<16; rewards++)
        {
            var old = P.Clone();
            foreach (var plan in Refining.Plans)
            {
                if ((flags & (int)plan.Seal) == 0) old.world.worldFlags.Remove("clear:"+plan.Node);
                if ((rewards & (int)plan.Seal) == 0) old.claimedRewards.Remove(plan.Reward);
            }
            var migrated = ProfileCodec.Decode(Legacy(old),4);
            Test((int)Refining.Sources(migrated) == (flags & rewards) && migrated.refining == ForgeSeal.None,
                "proof matrix " + flags + "/" + rewards);
            var next = ProfileCodec.Decode(ProfileCodec.Encode(migrated),5);
            Test((int)Refining.Sources(next) == (flags & rewards), "v5 reopen");
        }
        var before = Bag();
        string legacy = SaveEnvelope.Create(Legacy(P),4);
        File.WriteAllText(path, legacy);
        Load();
        Test((int)Refining.Sources(P)==15 && before==Bag() && File.ReadAllText(path)==legacy, "v4 read only");
        Test(!service.Refine(P,mine).Ok && !service.Refine(P,dial).Ok, "opening requirements");
        var initial = P;
        using (Lock()) Test(service.Refine(P,gate).Code == ProgressionCode.SaveFailed && P == initial &&
            File.ReadAllText(path)==legacy, "craft blocked");
        foreach (var plan in Refining.Plans)
        {
            Success(service.Refine(P,plan));
            if (plan == gate) Test(File.ReadAllText(path + ".bak")==legacy, "v4 backup");
            Load();
            Test(plan.Crafted(P) && plan.Earned(P) && service.Refine(P,plan).Code == ProgressionCode.AlreadyCrafted,
                "duplicate craft");
        }
        Test(before==Bag(), "charged recipe materials or gold");
        Console.WriteLine("PASS 256 legacy credential combinations / v4 backup / locked craft / 4 paid once");
    }

    static void Presets()
    {
        void Values(int chase, int guard, int basic, int high)
        {
            var b = service.CreateBuild();
            Test(b.chaseHitCooldownRefundMs==chase && b.perfectBlockBreakBonusPercent==guard &&
                b.basicHitMpBonus==basic && b.basicHitHighHpBonus==high, P.activePresetId);
        }
        var inventory = Bag();
        var prior = P;
        using (Lock()) Test(service.SetSeal(prior,gate,true).Code==ProgressionCode.SaveFailed && P==prior,"locked slot");
        Equip(gate); Equip(tide); Values(200,0,2,0);
        var stale = P;
        var entry = new BattleSimulation(config,false,service.CreateBuild());
        service.SetBattleActive(true);
        Test(!service.SetSeal(P,mine,true).Ok && !service.SetSeal(P,gate,false).Ok && !service.Refine(P,mine).Ok &&
            !service.SwitchPreset("build_b").Ok && P==stale, "room lock");
        service.SetBattleActive(false);
        Success(service.SwitchPreset("build_b")); Values(0,0,0,0);
        Test(!service.SetSeal(stale,mine,true).Ok, "stale preview");
        Equip(gate); Equip(tide); Values(200,0,2,0);
        Equip(mine); Equip(dial); Values(0,10,0,4);
        Test(entry.Build.chaseHitCooldownRefundMs==200 && entry.Build.basicHitMpBonus==2, "snapshot changed");
        Test(!service.SetSeal(P,tide,false).Ok, "removed wrong slot");
        Success(service.SwitchPreset("build_c")); Values(0,0,0,0);
        Equip(gate); Equip(dial); Values(200,0,0,4);
        Success(service.SetSeal(P,gate,false)); Success(service.SetSeal(P,dial,false)); Values(0,0,0,0);
        Load();
        Success(service.SwitchPreset("build_b")); Values(0,10,0,4);
        Success(service.SwitchPreset("build_a")); Values(200,0,2,0);
        Test(inventory==Bag(), "switching consumed materials");
        Console.WriteLine("PASS three independent presets / free swap + remove / stale request / room lock / snapshot");
    }

    static void Battle()
    {
        void CheckHit(int hp, int regain)
        {
            var sim = new BattleSimulation(config, false, service.CreateBuild());
            sim.StartRoom(1);
            typeof(BattleSimulation).GetProperty("Mp").SetValue(sim,10f);
            typeof(BattleSimulation).GetProperty("Hp").SetValue(sim,sim.MaxHp * hp / 100);
            foreach (var enemy in sim.Enemies)
            {
                enemy.X = sim.X + 40; enemy.Y = sim.Y; enemy.Health = 10000;
            }
            sim.Tick(new CombatCommand(basicAttack:true));
            for (int i=0;i<90;i++) sim.Tick(default);
            Test(sim.Enemies.Count(e => e.Health < 10000) >= 2 && sim.Mp == 10 + regain,
                $"sweep: {sim.Enemies.Length} targets {sim.Mp-10} MP at {hp}% HP");
        }
        CheckHit(70,10);
        Equip(dial); CheckHit(70,12); CheckHit(69,8);
        void Wear(string slot, string item)
        {
            Test(service.TryCommitAtomic(p => {
                var next = new ItemInstance { instanceId="item_"+(++p.itemSequence).ToString("D4"), itemId=item };
                p.inventory.Add(next);
                CombatBuildFactory.ActivePreset(p).Set(slot,next.instanceId);
                return null;
            },out string error),error);
        }
        Wear("weapon","tempered_blade"); Wear("bracelet","pulley_bracelet");
        Test(service.CreateBuild().chaseHitCooldownRefundMs==1200,"refund");
        Wear("weapon","gatebreaker_edge"); Wear("necklace","duelist_charm");
        string before=ProfileCodec.Encode(P);
        var preview=mine.Preview(service);
        Test(preview.Contains("实增 +0%") && preview.Contains("溢出 10%") && before==ProfileCodec.Encode(P),preview);
        Equip(mine);
        Test(service.CreateBuild().perfectBlockBreakBonusPercent==100,"guard cap");
        Wear("weapon","watchman_blade"); Wear("necklace","echo_charm"); Wear("ring","tide_ring");
        Wear("magic_stone","reflection_stone");
        Test(service.CreateBuild().basicHitHighHpBonus==12,"high hp cap");
        Equip(tide);
        Test(service.CreateBuild().basicHitMpBonus==8 && service.CreateBuild().basicHitHighHpBonus==8,"basic cap");
        Console.WriteLine("PASS sweep / 70% inclusive / 69% excluded / 1200,100,8,12 caps / preview: " + preview);
    }

    static void BadSaves()
    {
        void Reject(Action<JsonNode> mutate)
        {
            var doc = JsonNode.Parse(ProfileCodec.Encode(P));
            mutate(doc["refining"]);
            try { ProfileCodec.Decode(doc.ToJsonString(), 5); }
            catch (ArgumentException) { ++assertions; return; }
            throw new Exception("accepted malformed save");
        }
        Reject(s => s["slots"][0]["front"]=3);
        Reject(s => s["slots"][0]["back"]=1);
        Reject(s => s["slots"][0]["id"]="build_b");
        Reject(s => s["slots"].AsArray().RemoveAt(2));
        Reject(s => s["sources"]=13);
        Reject(s => s["crafted"]=31);
        Reject(s => s["crafted"]=7);
        Console.WriteLine("PASS reject combined/wrong-slot/unowned seals, invalid sources and duplicated or missing presets");
    }

    static void Main()
    {
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        foreach (var clear in config.firstClears) clear.optionalPool = 0;
        RunCampaign();
        Migration();
        Presets();
        Battle();
        BadSaves();
        Console.WriteLine("PASS assertions=" + assertions);
    }
}
