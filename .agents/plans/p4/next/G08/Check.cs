using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;
using static DnfPixel.Adventure.CampaignTables;

internal static class CheckGrowth
{
    static StreamWriter checks;
    static string scope;
    static CombatConfig Base;
    static readonly string[] Sword = { "worn_sword", "watchman_blade", "tempered_blade", "gatebreaker_edge" };
    static readonly string[] Staff = { "worn_staff", "watchman_staff", "tempered_staff", "gatebreaker_staff" };
    static readonly JsonSerializerOptions Options = new JsonSerializerOptions { IncludeFields = true };
    static string Json(object value) => JsonSerializer.Serialize(value, Options);
    static void Eq(string id, object expected, object actual)
    {
        checks.WriteLine($"{scope},{id},{expected},{actual}");
        if (!Equals(expected,actual)) throw new Exception($"{scope}/{id}: expected {expected}, got {actual}");
    }
    static void Need(bool ok, string message) { if (!ok) throw new Exception(scope + ": " + message); }
    static void Ok(ProgressionResult r) => Need(r.Ok, r.Code+" "+r.Message);
    static CombatEvent Victory(string node) => new CombatEvent(CombatEventType.RoomCleared, detail:node);

    static void Main()
    {
        using (checks = new StreamWriter("checks.csv") { AutoFlush=true })
        {
            checks.WriteLine("scope,case,expected,actual");
            Base = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), Options);
            string original = Json(Base);
            Tables();
            Events();
            foreach (string job in new[] { "swordsman", "summoner" })
            {
                RandomPool(job);
                foreach (string lane in new[] { "standard", "bridge", "clock" }) Workshop(job,lane);
            }
            Eq("shared-tables-unchanged", true, original == Json(Base));
        }
    }

    static void Tables()
    {
        scope = "projection";
        var c = SummonGrowth.Project(Base,"summoner");
        Eq("sword-shared", true, ReferenceEquals(Base,SummonGrowth.Project(Base,"swordsman")));
        Eq("staff-idempotent", true, ReferenceEquals(c,SummonGrowth.Project(c,"summoner")));
        Eq("no-sword", 0, c.items.Count(i=>Sword.Contains(i.id)));
        Eq("weapon-count", 4, c.items.Count(i=>i.slot=="weapon"));
        Eq("recipes", 14, c.recipes.Length);
        Eq("slots", 12, c.equipmentSlots.Length);
        Eq("skills", 9, c.skills.Count(s=>s.@class=="summoner"));
        Eq("wrong-skills", 0, c.progression.SelectMany(r=>r.unlocks).Count(t=>t.StartsWith("skill.swordsman_")));
        Eq("deferred-choices", 0, c.progression.Skip(1).SelectMany(r=>r.unlocks).Count(t=>t.StartsWith("skill.")));
        Eq("planned-gates", "14|22|32|44", string.Join("|", c.progression.Where(r=>SummonGrowth.PlannedChoice(r.level)!=null).Select(r=>r.level)));
        int xp = 0;
        using (var file = new StreamWriter("levels.csv"))
        {
            file.WriteLine("level,totalXp,shared,liveSkills,plannedLocked");
            for (int i=0; i<c.progression.Length; ++i)
            {
                var src = Base.progression[i]; var row = c.progression[i];
                Need(row.level==i+1 && row.id==src.id && row.expToNext==src.expToNext && row.baseHp==src.baseHp &&
                    row.baseMp==src.baseMp && row.baseAttack==src.baseAttack, "progression drift at "+row.level);
                string shared = string.Join("|",row.unlocks.Where(t=>!t.StartsWith("skill.")));
                string skills = string.Join("|",row.unlocks.Where(t=>t.StartsWith("skill.")).Select(t=>t.Substring(6)));
                file.WriteLine($"{row.level},{xp},{shared},{skills},{SummonGrowth.PlannedChoice(row.level)}");
                xp += row.expToNext;
            }
        }
        Eq("xp", 76433, xp);
        using (var file = new StreamWriter("weapons.csv"))
        {
            file.WriteLine("classId,sourceItemId,itemId,visualId,name,level,attack,recipe,source");
            for (int i=0; i<4; ++i)
            {
                var a=Base.items.Single(x=>x.id==Sword[i]); var b=c.items.Single(x=>x.id==Staff[i]);
                Need(a.requiredLevel==b.requiredLevel && a.rarity==b.rarity && a.kind==b.kind && a.slot==b.slot &&
                    a.recipeId==b.recipeId && Json(a.effectIds)==Json(b.effectIds) && Json(a.baseStats)==Json(b.baseStats), b.id);
                string src = new[] {"starter","C1-04|pool1","iron_ore:2|ash_wood:1","gate_shard:1"}[i];
                file.WriteLine($"summoner,{a.id},{b.id},{b.id},{b.name},{b.requiredLevel},{b.baseStats.Single().value},{b.recipeId},{src}");
            }
        }
        foreach (var src in Base.recipes)
        {
            var r=c.recipes.Single(x=>x.id==src.id);
            Eq("recipe-"+r.id,true, r.outputItem==CharacterClassCatalog.ForClass("summoner",src.outputItem) &&
                r.unlockFlag==src.unlockFlag && r.repeatable==src.repeatable && r.goldCost==src.goldCost && Json(r.materialCosts)==Json(src.materialCosts));
        }
    }

    static void Events()
    {
        scope="commands";
        var b=new CombatBuild { basicHitMpBonus=6,basicHitHighHpBonus=8,chaseHitCooldownRefundMs=1000,perfectBlockBreakBonusPercent=100 };
        var g=new SummonGear(1,b);
        void Send(string name,int n,string kind,string outcome,int amount=1,int pet=0,int attack=0,
            int mp=0,int refund=0,int power=0,bool high=true,int run=1)
        {
            var v=g.Accept(new SummonEvent(run,n,pet,attack,"summon."+kind,outcome,amount),high);
            Eq(name,$"{mp}|{refund}|{power}",$"{v.Mp}|{v.RefundMs}|{v.InterceptPercent}");
        }
        Send("orphan",1,"hit.basic","success");
        Send("hand",1,"command.basic","cast",0);
        Send("no-damage",1,"hit.basic","success",0);
        Send("hand-high",1,"hit.basic","success",mp:14);
        Send("double-order",1,"command.basic","cast",0);
        Send("multi-target",1,"hit.basic","success");
        Send("hand-2",2,"command.basic","cast",0);
        Send("hand-low",2,"hit.basic","success",mp:6,high:false);
        Send("first-fox",3,"command.ember","summon",32,1);
        Send("natural",3,"hit.ember","auto",9,1,1);
        Send("renew",4,"command.ember","renew",32,1);
        Send("pursuit",5,"command.ember","pursuit",20,1);
        Send("replayed-attack",5,"hit.ember","pursuit",27,1,1);
        Send("foreign-pet",5,"hit.ember","pursuit",27,2,1);
        Send("first-hit",5,"hit.ember","pursuit",27,1,2,refund:1000);
        Send("other-target",5,"hit.ember","pursuit",27,1,2);
        Send("other-segment",5,"hit.ember","pursuit",27,1,3);
        Send("ward",6,"command.ward","cast",0);
        Send("normal-guard",6,"guard.success","success",16);
        Send("same-ward",6,"guard.success","perfect",16);
        Send("owl-first",7,"command.mist","cast_and_summon",25,3);
        Send("ward-2",8,"command.ward","cast",0);
        Send("jump",9,"command.jump","cast",0);
        Send("delayed-guard",8,"guard.success","perfect",16);
        Send("combo",10,"command.rally","cast",0);
        Send("combo-pet-a",10,"hit.ember","rally",45,1,4);
        Send("combo-pet-b",10,"hit.mist","rally",45,3,1);
        Send("combo-landing",10,"combo.success","success",90);
        Send("combo-replay",10,"combo.success","success",90);
        Send("renew-owl",11,"command.mist","renew",28,3);
        Send("stale-run",12,"command.mist","intercept",25,3,run:2);
        Send("intercept",12,"command.mist","intercept",25,3,power:100);
        Send("intercept-repeat",12,"command.mist","intercept",25,3);
        Send("intercept-next",13,"command.mist","intercept",25,3);
        Send("ward-3",14,"command.ward","cast",0);
        Send("precise-guard",14,"guard.success","perfect",16);
        Send("first-empowered",15,"command.mist","cast_and_summon",25,4,power:100);
        Send("ward-4",16,"command.ward","cast",0);
        Send("guard-before-retry",16,"guard.success","perfect",16);
        Eq("distinct-orders",16,g.CommandCount);
        Eq("distinct-hits",6,g.PetAttackCount);
        Eq("guard-success",4,g.GuardCount);
        Eq("combo-success",1,g.ComboCount);
        g=new SummonGear(2,b);
        Send("retry-new-room",1,"command.mist","cast_and_summon",25,1,run:2);
        Send("retry-stale-guard",16,"guard.success","perfect",16);
        Eq("retry-no-leak",0,g.GuardCount);
    }

    static void Battle(ProgressionService s)
    {
        scope="j21-runtime";
        BattleSimulation Build(string id)
        {
            Ok(s.ApplyOutfit(id));
            var b=new BattleSimulation(s.Catalog.Config,false,s.CreateBuild());
            SummonGear.Attach(b);
            b.Enemies[0].X=b.X+45;
            b.Enemies[0].Health=10000;
            return b;
        }
        var a=Build("build_a");
        a.Tick(new CombatCommand(chase:true));
        Eq("first-fox-cost",32f,a.MaxMp-a.Mp);
        a.Tick(new CombatCommand(chase:true));
        Eq("pursuit-cost",52f,a.MaxMp-a.Mp);
        Eq("cooldown-with-gear",216,a.Summon.FoxCooldown);
        var c=Build("build_c");
        c.Tick(new CombatCommand(chase:true));
        c.Tick(new CombatCommand(basicAttack:true));
        Eq("high-hand-restored",22f,c.Mp-(c.MaxMp-32));
        long old=c.Summon.RunId;
        c.RetryRoom();
        Eq("retry-run-replaced",true,c.Summon.RunId!=old);
        Eq("retry-pets-cleared",0,c.Summon.Active);
        c.Enemies[0].Health=10000; // Retry spawns a fresh target; keep the room active through focus loss.
        c.Tick(new CombatCommand(@break:true));
        Eq("first-owl-one-payment",25f,c.MaxMp-c.Mp);
        Eq("first-owl-one-order",1L,c.Summon.Sequence);
        long beforeFocus=c.Summon.RunId;
        Eq("active-before-focus",true,c.RoomActive);
        c.SuspendSummons();
        Eq("focus-new-ledger",true,c.Summon.RunId!=beforeFocus);
        Eq("focus-keep-price",25f,c.MaxMp-c.Mp);
        Eq("focus-no-repeat",true,c.Summon.OwlCooldown>0 && c.Summon.Active==0);
    }

    static ProgressionService New(string job, CombatConfig config)
    {
        var path = Path.GetFullPath(scope+".json");
        Need(!File.Exists(path), "fresh synthetic slot required");
        var s = new ProgressionService(config,new ProfileStorage(path),job);
        Need(LegacyBridge.Prepare(s, Ledger.Take(10).ToArray(), out string error), error);
        Eq("starter",job=="summoner"?Staff[0]:Sword[0],s.Profile.inventory.Single().itemId);
        Eq("presets",3,s.Profile.presets.Count);
        Eq("no-legacy-credit",ForgeOrigin.New,s.Profile.weaponForge.origin);
        Eq("first-actions",job=="summoner"?9:4,s.Profile.unlockedSkills.Count);
        return s;
    }

    static ChapterClaims First(ProgressionService s) => new ChapterClaims(s,Ledger.Take(10).ToArray(),Routes,null);
    static void RandomPool(string job)
    {
        scope=job+"-pool";
        var s=New(job,Base);
        var target=job=="summoner"?Staff[1]:Sword[1];
        var pool=s.Catalog.Config.dropTable.Where(d=>d.room==1 && !d.guarantee).ToArray();
        Eq("weight",60f,pool.Single(d=>d.entry==target).weight);
        s.Profile.seed=Enumerable.Range(1,100).First(seed=> {
            s.Profile.seed=seed;
            return ProgressionService.PickDrop(pool,s.NextEncounterSeed(1)+7919L).entry==target;
        });
        var book=new ForgeBook(s);
        Eq("initial-source",1,book.Sources(s.Profile.inventory.Single().itemId).Length);
        Eq("fixed-and-random",3,book.Sources(target).Length);
        var first=First(s);
        Ok(first.OnCombat("standard","C1-01",Victory("C1-01"),"win"));
        Eq("random-win",1,s.Profile.inventory.Count(i=>i.itemId==target));
        Eq("no-reroll",ProgressionCode.AlreadyClaimed,first.OnCombat("standard","C1-01",Victory("C1-01"),"again").Code);
        Eq("random-once",1,s.Profile.inventory.Count(i=>i.itemId==target));
    }

    // Route settlement tests consume the actual claims and forge services at their confirmed-victory boundary.
    static void Workshop(string job,string lane)
    {
        scope=job+"-"+lane;
        var input=JsonSerializer.Deserialize<CombatConfig>(Json(Base),Options);
        foreach (var r in input.firstClears) r.optionalPool=0;
        var s=New(job,input);
        var weapons=job=="summoner"?Staff:Sword;
        s.Profile.weaponForge.salt=19;
        var first=First(s);
        Ok(first.OnCombat("standard","C1-01",Victory("C1-01"),"first"));
        Ok(first.Claim("standard","claim:patrol_report","report"));
        s.MaterialBudget("iron_ore",out int held,out int free);
        Eq("reserved-ore",6,held);
        Eq("spendable-ore",0,free);
        Eq("protect-recipes",ProgressionCode.MaterialsInsufficient,s.Enhance(s.Profile.inventory[0].instanceId,0,s.NextForgeRequest).Code);
        if (lane!="standard") Need(new WorldService(s).Repair(lane,"repair").Code.ToString()=="Ok","route repair");
        foreach (var key in Routes.Where(x=>x.Route==lane && x.Step>2).OrderBy(x=>x.Step).Select(x=>x.Trigger).Distinct())
            Ok(key.StartsWith("clear:") ? first.OnCombat(lane,key.Substring(6),Victory(key.Substring(6)),key) : first.Claim(lane,key,key));
        Eq("first-level",10,s.Profile.level);
        Eq("guaranteed",1,s.Profile.inventory.Count(i=>i.itemId==weapons[1]));
        var graph=new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink {RewardId=r.RewardId,Trigger=r.Trigger}).ToArray());
        var region=new RegionalClaims(s,Regions,Nodes,Ledger);
        for (int i=0; i<27; ++i)
        {
            var step=graph.Read(s.Profile).Main.First();
            Ok(region.Submit(new ChapterIntent(step,step.Action==ChapterAction.Fight ? Victory(step.NodeId):(CombatEvent?)null)));
        }
        Eq("final-level",50,s.Profile.level);
        Eq("skills",job=="summoner"?9:8,s.Profile.unlockedSkills.Count);
        var c=s.Catalog.Config;
        foreach (var row in c.recipes)
        {
            var key=s.NextForgeRequest;
            var result=s.Craft(row.id,key); Ok(result);
            Eq("output-"+row.id,row.outputItem,result.Item.itemId);
            string state=ProfileCodec.Encode(s.Profile);
            Need(s.Craft(row.id,key).Code==ProgressionCode.DuplicateRequest &&
                s.Craft(row.id,s.NextForgeRequest).Code==ProgressionCode.AlreadyCrafted &&
                state==ProfileCodec.Encode(s.Profile),"duplicate craft "+row.id);
        }
        string Item(string id)=>s.Profile.inventory.Single(i=>i.itemId==id).instanceId;
        foreach (var step in c.ascensions) Ok(s.Ascend(Item(step.item),step.id,s.NextForgeRequest));
        foreach (var plan in FixedOutfit.Plans)
        {
            Ok(s.ApplyOutfit(plan.Id));
            var build=s.CreateBuild();
            if (plan.Id=="build_a") Eq("A",1000f,build.chaseHitCooldownRefundMs);
            if (plan.Id=="build_b") Eq("B",100f,build.perfectBlockBreakBonusPercent);
            if (plan.Id=="build_c") Eq("C",22f,8+build.basicHitMpBonus+build.basicHitHighHpBonus);
        }
        int idx=0;
        foreach (int expected in new[]{1,1,2,2,3})
        {
            bool guaranteed=s.Profile.weaponForge.guaranteed;
            var prices=c.enhancements.Single(r=>r.fromLevel==s.Profile.weaponForge.level).materialCosts;
            var prior=prices.ToDictionary(x=>x.itemId,x=>s.MaterialCount(x.itemId));
            string key=s.NextForgeRequest;
            var result=s.Enhance(Item(weapons[idx%4]),0,key); Ok(result);
            Eq("forge-"+(++idx),expected,s.Profile.weaponForge.level);
            foreach (var cost in prices) Eq("cost-"+idx+"-"+cost.itemId,guaranteed?0:cost.quantity,prior[cost.itemId]-s.MaterialCount(cost.itemId));
            Need(s.Enhance(Item(weapons[0]),1,key).Code==ProgressionCode.DuplicateRequest,"replay");
        }
        Eq("shared-upgrades",4,s.Profile.inventory.Count(i=>weapons.Contains(i.itemId) && s.EnhancementLevel(i)==3));
        Eq("foreign-gear",0,s.Profile.inventory.Count(i=>(job=="summoner"?Sword:Staff).Contains(i.itemId)));
        Eq("full-workshop",21,s.ForgeSequence);
        var copy=new ProgressionService(input,new ProfileStorage(Path.GetFullPath(scope+".json")),job);
        Eq("reload",true,ProfileCodec.Encode(copy.Profile)==ProfileCodec.Encode(s.Profile));
        if (job=="summoner" && lane=="standard") Battle(copy);
    }
}
