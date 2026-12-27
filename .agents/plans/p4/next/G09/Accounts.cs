using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using static DnfPixel.Adventure.CampaignTables;

// This fixture consumes ChapterClaims/RegionalClaims at the confirmed victory boundary.
// Echo battles are simulated by the actual candidate. No unearned endgame state is injected.
internal sealed class Accounts
{
    static readonly JsonSerializerOptions Fields = new JsonSerializerOptions { IncludeFields = true };
    static CombatConfig config;
    static StreamWriter rows, seats, faces;
    static bool full;
    static string Json(object value) => JsonSerializer.Serialize(value, Fields);
    internal static void Need(bool ok, string reason) { if (!ok) throw new InvalidDataException(reason); }
    static void Ok(ProgressionResult r) => Need(r.Ok, r.Code+": "+r.Message);
    static CombatEvent Clear(string node) => new CombatEvent(CombatEventType.RoomCleared, detail:node);
    static string Bytes(string file) => File.Exists(file) ? Convert.ToBase64String(File.ReadAllBytes(file)) : "-";
    static string Disk(string file) => Bytes(file)+"|"+Bytes(file+".bak");

    readonly string job, lane, plan, path;
    Campaign game;
    GameProfile P => game.P;
    ProgressionService S => game.Service;
    EchoLedger E => P.echo;
    string Id(string item) => P.inventory.Single(i=>i.itemId==item).instanceId;
    string Encode => ProfileCodec.Encode(P);
    string State => Encode+"|"+Disk(path);
    bool Limited => job=="summoner" && !full;
    ChapterClaims First => new ChapterClaims(S,Ledger.Take(10).ToArray(),Routes,null);

    static void Main(string[] args)
    {
        full=args.Single()=="full";
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), Fields);
        Need(string.Join(",",config.firstClears.Where(r=>r.optionalPool!=0).Select(r=>r.nodeId+":"+r.optionalPool))==
            "C1-01:1,C1-02:2,C1-03:1,C1-04:3", "unexpected optional pools");
        foreach (var r in config.firstClears) r.optionalPool=0;
        string original=Json(config);
        var probe=new Campaign(config,Path.GetFullPath("practice.json"),"summoner");
        Partners.Run(probe.Service.Catalog.Config,probe.Service.CreateBuild());
        using (rows=new StreamWriter("ledger.jsonl"){AutoFlush=true})
        using (seats=new StreamWriter("seats.csv"){AutoFlush=true})
        using (faces=new StreamWriter("faces.csv"){AutoFlush=true})
        {
            seats.WriteLine("lane,plan,v5Level,v6Level,claims,crafted,gear,rank,forge,refined,patterns,faces,originalReadOnly,oldDuringNew,newDuringOld,reroll,migrationReload,staffGate");
            faces.WriteLine("job,lane,plan,preset,item,before,reverse,restored,activeOnly");
            foreach (string lane in new[]{"standard","bridge","clock"})
                foreach (var plan in FixedOutfit.Plans) Pair(lane,plan.Id);
        }
        Need(original==Json(config),"shared config changed");
    }

    Accounts(string job,string lane,string plan,string path)
    {
        this.job=job; this.lane=lane; this.plan=plan; this.path=path;
        game=new Campaign(config,path,job);
        Need(P.classId==job && P.inventory.Count==1 && P.presets.Count==3 && P.materials.Count==0 && P.claimedRewards.Count==0 &&
            P.level==1 && S.ForgeSequence==0 && P.weaponForge.origin==ForgeOrigin.New && E.Count==0,"not an empty seat");
        Need(S.TryCommitAtomic(p=>{ p.weaponForge.salt=19; p.seed=103; return null; },out var why),why);
        Reload();
        if(lane=="standard" && plan=="build_a")
        {
            var c=S.Catalog.Config;
            File.WriteAllText(job+".json",Json(new {c.recipes,c.ascensions,c.enhancements,c.firstClears,c.items,c.progression}));
        }
    }

    void Reload()
    {
        string before=State;
        game=new Campaign(config,path,job);
        Need(State==before,"reload changed profile: "+path);
    }

    void Log(string action,string id,int ticks=0)
    {
        var disk=new ProfileStorage(path).WithCatalog(S.Catalog).Load();
        Need(disk.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(disk.Profile)==Encode, "disk drift "+id);
        var f=P.weaponForge;
        Need(f.origin==ForgeOrigin.New && (f.ore|f.wood|f.shard)==0 && P.gold==0 && f.salt==19 && P.seed==103,"unearned credit");
        rows.WriteLine(Json(new {job,lane,plan,action,id,ticks,P.level,P.experience,P.encounterCounter,P.claimedRewards,
            P.world.landmarkChoice,clears=P.world.worldFlags.Where(v=>v.StartsWith("clear:")),
            bag=P.materials.ToDictionary(m=>m.itemId,m=>m.quantity),gear=P.inventory.Select(i=>i.itemId),
            rank=P.inventory.SingleOrDefault(i=>i.itemId=="rail_shoulders")?.rank??0,
            recipes=P.recipes.Select(r=>r.recipeId),forge=f.level,free=f.guaranteed,seq=S.ForgeSequence,
            earned=(int)Refining.Sources(P),refined=(int)P.refining,E.Wins,E.Pieces,E.Rewarded,E.Target,E.Found,E.Bought}));
    }

    void Story()
    {
        Log("start",job);
        foreach(string key in Routes.Where(x=>x.Route==lane).OrderBy(x=>x.Step).Select(x=>x.Trigger).Distinct())
        {
            if(key=="claim:route_survey")
            {
                Need(new WorldService(S).Repair(lane,"repair").Code.ToString()=="Ok","repair");
                Log("repair",lane);
            }
            Ok(key.StartsWith("clear:") ? First.OnCombat(lane,key.Substring(6),Clear(key.Substring(6)),"story:"+key)
                                        : First.Claim(lane,key,"story:"+key));
            Log("story",key);
        }
        Need(P.level==10 && P.claimedRewards.Count==9,"C1 close");
        var early=S.Catalog.Config.recipes.Single(r=>r.id==(plan=="build_a"?"tempered_blade":plan=="build_b"?"gatebreaker_edge":"echo_charm"));
        Ok(S.Craft(early.id,S.NextForgeRequest));
        Ok(S.Equip(Id(early.outputItem),S.Catalog.Item(early.outputItem).slot));
        Log("craft",early.id);
        Reload();
        var graph=new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink {RewardId=r.RewardId,Trigger=r.Trigger}).ToArray());
        if (Limited)
        {
            string before=State;
            Need(!graph.Read(P).Main.Any() && !game.CanEcho && !game.EnterEcho(0) && !game.StartSoloTrial() &&
                !game.PinEcho(EchoPattern.All[0].Item) && !game.BuyEcho(EchoPattern.All[0].Item),"J23 staff gate");
            foreach (string id in new[]{"C2-01","C3-01","C4-01"}) Need(ChapterBattle.Start(S,id,null)==null,"unlocked "+id);
            Need(!S.ApplyOutfit(plan).Ok && before==State,"incomplete preset committed");
            return;
        }
        for(int i=0;i<27;i++)
        {
            var step=graph.Read(P).Main.First();
            var region=new RegionalClaims(S,Regions,Nodes,Ledger);
            Ok(region.Submit(new ChapterIntent(step,step.Action==ChapterAction.Fight ? Clear(step.NodeId):(CombatEvent?)null)));
            Log("story",step.Trigger);
            if (P.claimedRewards.Count%9==0) Reload();
        }
        Need(P.level==50 && P.claimedRewards.Count==36 && game.CanEcho,"50/36 and echo admission");
    }

    void Workshop()
    {
        var c=S.Catalog.Config;
        foreach(var row in c.recipes)
        {
            if(P.recipes.Any(m=>m.recipeId==row.id)) continue;
            var key=S.NextForgeRequest;
            var r=S.Craft(row.id,key); Ok(r);
            Need(r.Item.itemId==row.outputItem,"wrong recipe output");
            Log("craft",row.id);
            string before=State;
            Need(S.Craft(row.id,key).Code==ProgressionCode.DuplicateRequest && State==before,"craft replay");
        }
        string shoulder=Id("rail_shoulders");
        Ok(S.Equip(shoulder,"shoulder"));
        foreach(var row in c.ascensions)
        {
            Ok(S.Ascend(shoulder,row.id,S.NextForgeRequest));
            Log("ascend",row.id);
            Need(CombatBuildFactory.ActivePreset(P).shoulder==shoulder && Id(row.item)==shoulder,"shoulder reference");
        }
        foreach(int target in new[]{1,2,2,3,3})
        {
            bool free=P.weaponForge.guaranteed;
            var r=S.Enhance(Id(CharacterClassCatalog.WeaponItemId(job)),0,S.NextForgeRequest); Ok(r);
            Need(r.EnhancementSucceeded==(free || target==1),"double first failure");
            Log(free?"free":"paid",target.ToString());
        }
        Need(P.inventory.Count(i=>CharacterClassCatalog.CanUseWeapon(job,i.itemId) && S.EnhancementLevel(i)==3)==4,"shared forge");
        foreach(var plate in Refining.Plans){Ok(S.Refine(P,plate)); Log("refine",plate.Node);}
        foreach(var outfit in FixedOutfit.Plans)
        {
            Ok(S.ApplyOutfit(outfit.Id));
            var b=S.CreateBuild();
            Need(outfit.Id=="build_a" ? b.chaseHitCooldownRefundMs==1000 : outfit.Id=="build_b" ?
                b.perfectBlockBreakBonusPercent==100 : 8+b.basicHitMpBonus+b.basicHitHighHpBonus==22,"core build "+outfit.Id);
            foreach(string id in new[]{"rail_shoulders","ashguard_mail","windstep_boots"})
            {
                string slot=S.Catalog.Item(id).slot;
                if(string.IsNullOrEmpty(CombatBuildFactory.ActivePreset(P).Get(slot))) Ok(S.Equip(Id(id),slot));
            }
        }
        Ok(S.ApplyOutfit(plan));
        foreach(var plate in Refining.Plans) Ok(S.SetSeal(P,plate,true));
        Log("preset",plan);
        Reload();
    }

    // Sword input follows the G06 echo fixture. Both professions keep the build earned here.
    static CombatCommand Pilot(BattleSimulation b)
    {
        var boss=b.Enemies.FirstOrDefault(e=>e.IsAlive && e.Definition.kind=="boss");
        if (boss==null) return default;
        float x=boss.X-b.X,y=boss.Y-b.Y;
        int dx=Math.Abs(x)>53 || Math.Sign(x)!=b.Facing ? Math.Sign(x) : 0;
        int dy=Math.Abs(y)>7 ? Math.Sign(y) : 0;
        bool range=Math.Abs(x)<83 && Math.Abs(y)<22;
        bool smash=b.BreakCooldownMs<=0 && boss.IsInterruptible && range;
        bool guard=boss.IsWarning && !boss.IsInterruptible && boss.WarningProgress>.86f && b.GuardCooldownMs<=0;
        return new CombatCommand(dx,dy,range&&!smash&&!guard,b.CanChase&&!smash,smash,guard);
    }

    string WithoutEcho()
    {
        var obj=JsonNode.Parse(Encode).AsObject();
        obj.Remove("echo"); return obj.ToJsonString();
    }

    void Echoes()
    {
        string original=WithoutEcho();
        for(int n=1;n<=15;n++)
        {
            string item=n==15 ? "" : EchoPattern.All[(n-1)/2].Item;
            if (n<15 && n%2==1) {Need(game.PinEcho(item),"pin"); Log("pin",item);}
            int index=(n-1)%4,ticks=0;
            Need(game.EnterEcho(index) && game.Running && (game.Battle.Summon!=null)==(job=="summoner"),"echo admission");
#if G09_FULL
            var staffPilot=new EchoPilot();
            while(ticks<30000 && game.Running){game.Tick(job=="summoner" ? staffPilot.Read(game,ticks) : Pilot(game.Battle)); ticks++;}
#else
            while(ticks<30000 && game.Running){game.Tick(Pilot(game.Battle)); ticks++;}
#endif
            var receipt=game.Echo.Victory;
            Need(receipt!=null && receipt.Number==n && !receipt.Direct && receipt.Target==item &&
                game.Cleared && E.Wins==n && E.Found.Count==0 && E.Pending==null,
                $"{job} {lane} {plan} echo {n} {game.Battle.Phase} ticks {ticks}: {game.Message}");
            game.Confirm();
            Need(game.Walking && original==WithoutEcho(),"echo side effects");
            Log("win",receipt.Node,ticks);
            string before=State;
            Need(!S.TryCommitAtomic(p=>p.echo.Grant(n),out _) && State==before,"echo replay");
            if (n==15) break;
            if (n%2==1) Need(!game.BuyEcho(item) && State==before,"one shard purchase");
            else
            {
                Need(game.BuyEcho(item),"exchange"); Log("buy",item);
                before=State;
                Need(!game.BuyEcho(item) && State==before,"double purchase");
            }
            Need(E.Pieces==n%2 && E.Count==n/2,"echo balance");
        }
        Need(E.Full && E.Rewarded==14 && E.Pieces==0 && E.Bought.Count==7,"seven patterns");
        Reload();
    }

    string Stats()
    {
        var b=S.CreateBuild();
        return string.Join("|",new[]{b.attackScale,b.cooldownScale,b.chaseHitCooldownRefundMs,b.perfectBlockBreakBonusPercent,
            b.basicHitMpBonus,b.basicHitHighHpBonus,b.damageTakenPercent});
    }

    void Reverse()
    {
        foreach(var outfit in FixedOutfit.Plans)
        {
            string id=outfit.Id;
            Ok(S.ApplyOutfit(id));
            foreach(var face in EchoPattern.All)
            {
                if(!face.Equipped(P)) Ok(S.Equip(Id(face.Item),face.Slot));
                string before=Stats();
                int sameElsewhere=E.Faces.Count(kv=>kv.Key!=id && kv.Value.Contains(face.Item));
                Need(game.TurnEcho(id,face.Item,true),"turn "+face.Item);
                string reverse=Stats();
                Need(E.Faces.Count(kv=>kv.Key!=id && kv.Value.Contains(face.Item))==sameElsewhere,"cross preset");
                Need(game.TurnEcho(id,face.Item,false) && before==Stats(),"restore "+face.Item);
                faces.WriteLine($"{job},{lane},{plan},{id},{face.Item},{before},{reverse},{Stats()},yes");
            }
            int offset=id=="build_a" ? 0 : id=="build_b" ? 2 : 4;
            foreach(var face in EchoPattern.All.Skip(offset).Take(2)) Need(game.TurnEcho(id,face.Item,true),"persist pair");
            string snapshot=State;
            Need(!game.TurnEcho(id,"moon_earring",true) && State==snapshot && E.Used(id)==2,"third face");
        }
        Ok(S.ApplyOutfit(plan));
        Reload();
        Need(E.Faces.Count==3 && E.Faces.Values.Sum(x=>x.Count)==6 && P.activePresetId==plan,"face reload");
        Log("faces",plan);
    }

    // Encode a completed, paid swordsman as its historical v5 equivalent. The level-90 payload
    // intentionally has no profession key. All receipts, instances and faces come from this run.
    static void Pair(string lane,string plan)
    {
        string root=Directory.CreateDirectory(lane+"-"+plan).FullName;
        var sword=new Accounts("swordsman",lane,plan,Path.Combine(root,"source.json"));
        sword.Story(); sword.Workshop(); sword.Echoes(); sword.Reverse();
        var roster=new CharacterRoster(root);
        string old=roster.SavePath(CharacterRoster.Original);
        var raw=JsonNode.Parse(sword.Encode).AsObject();
        raw.Remove("classId"); raw["level"]=90;
        byte[] original=Encoding.UTF8.GetBytes(SaveEnvelope.Create(raw.ToJsonString(),5));
        File.WriteAllBytes(old,original);
        Need(ProfileCodec.Encode(roster.Preview(CharacterRoster.Original,config))==sword.Encode &&
            original.SequenceEqual(File.ReadAllBytes(old)),"read-only v5 preview");
        var migrated=new Campaign(config,old);
        string archive=old+".v5.original";
        Need(ProfileCodec.Encode(migrated.P)==sword.Encode && File.GetAttributes(archive).HasFlag(FileAttributes.ReadOnly),"v5 migration");
        string paid=Disk(old);
        var prior=new ChapterClaims(migrated.Service,Ledger.Take(10).ToArray(),Routes,null);
        Need(!prior.OnCombat(lane,"C1-04",Clear("C1-04"),"after-migration").Ok &&
            !migrated.Service.TryCommitAtomic(p=>p.echo.Grant(15),out _) && !migrated.BuyEcho("moon_earring") &&
            !migrated.Service.Craft("tempered_blade",migrated.Service.NextForgeRequest).Ok && !migrated.Service.Refine(migrated.P,Refining.Plans[0]).Ok &&
            Disk(old)==paid && ProfileCodec.Encode(migrated.P)==sword.Encode,"migration replay");
        roster.CreateCampaign("新席","summoner",config);
        string newId=roster.Selected, next=roster.SavePath(newId);
        var staff=new Accounts("summoner",lane,plan,next);
        string empty=staff.State;
        Need(!staff.game.CanEcho && !staff.game.BuyEcho("rail_trousers") && !staff.S.ApplyOutfit(plan).Ok &&
            !staff.S.Craft("gatebreaker_edge",staff.S.NextForgeRequest).Ok && !staff.S.Refine(staff.P,Refining.Plans[0]).Ok &&
            staff.State==empty && Disk(old)==paid,"new seat borrowed rights");
        staff.Story();
        if(full){staff.Workshop(); staff.Echoes(); staff.Reverse();}
        Need(Disk(old)==paid && ProfileCodec.Encode(roster.Preview(CharacterRoster.Original,config))==sword.Encode,"new consumed old");
        string saved=staff.State;
        roster.Select(CharacterRoster.Original);
        migrated=new Campaign(config,old);
        string other=plan=="build_a" ? "build_c" : "build_a";
        Ok(migrated.Service.ApplyOutfit(other));
        Need(migrated.P.activePresetId==other && Disk(old)!=paid && saved==staff.State,"old consumed new");
        Ok(migrated.Service.ApplyOutfit(plan));
        Need(ProfileCodec.Encode(new Campaign(config,old).P)==sword.Encode && original.SequenceEqual(File.ReadAllBytes(archive)) &&
            Directory.GetFiles(root,"*.original").Length==1,"double migration");
        roster.Select(newId); staff.Reload();
        Need(new CharacterRoster(root).Selected==newId && saved==staff.State,"switch persistence");
        seats.WriteLine($"{lane},{plan},90,{migrated.P.level},{migrated.P.claimedRewards.Count},{migrated.P.recipes.Count},{migrated.P.inventory.Count},"+
            $"{migrated.P.inventory.Single(x=>x.itemId=="rail_shoulders").rank},{migrated.P.weaponForge.level},{(int)migrated.P.refining},"+
            $"{migrated.P.echo.Count},{migrated.P.echo.Faces.Values.Sum(v=>v.Count)},yes,unchanged,unchanged,denied,identical,{staff.P.level}");
        Console.WriteLine($"PASS {lane}/{plan}: sword {sword.P.level} -> v5 -> v6 / staff {staff.P.level}");
    }
}
