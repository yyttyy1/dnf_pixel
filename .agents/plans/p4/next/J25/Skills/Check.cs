using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Combat {
    public sealed partial class BattleSimulation {
        // Isolated damage stimulus: run the actual incoming-hit path, with no AI timing assumptions.
        internal void ProbeStrike() => ReceiveEnemyHit(Enemies[0],new EnemyAttackDefinition { id="probe", damage=40 });
        internal void ProbeDial(bool owner) {
            CourtEchoPending=true;
            CourtEchoX=X-160; CourtEchoY=Y;
            CourtDialX=X+(owner?0:78); CourtDialY=Y+(owner?0:16);
            ResolveCourtEcho();
        }
    }
}

static class Check {
    const string F="summoner_drive", G="summoner_recall", H="summoner_feather", T="summoner_shelter";
    static CombatConfig cfg;
    static string[] all={F,G,H,T};
    static List<SummonEvent> log = new List<SummonEvent>();
    static SummonGear gear;
    static int passed;
    static void Need(bool test,string reason) { if(!test) throw new Exception(reason); passed++; }
    static void Deny(Action op) { try { op(); } catch(ArgumentException){ passed++; return; } throw new Exception("invalid admission"); }
    static void Growth() {
        string path=Path.GetFullPath("synthetic/slot.json");
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        var game=new Campaign(cfg,path,"summoner");
        var p=game.P;
        Need(p.unlockedSkills.Count==9 && !p.unlockedSkills.Intersect(all).Any(),"lv1 leak");
        Need(game.SkillChoices.Select(v=>v.level).SequenceEqual(new[]{14,22,32,44}),"skill menu");
        Need(game.SkillChoices.Select(v=>v.skill.id).SequenceEqual(all),"order");
        var levels=new[]{14,22,32,44}; var xp=new[]{7252,20823,38906,62388};
        int sum=0;
        for(int i=0;i<4;i++) {
            var id=all[i];
            game.Service.AddExperience(p,xp[i]-sum-1);
            Need(p.level==levels[i]-1 && !game.Service.CreateBuild().HasUnlockedSkill(id),"early "+id);
            Need(!game.SetSkill(SkillSlotF,null,id),"premature install");
            game.Service.AddExperience(p,1); sum=xp[i];
            Need(p.level==levels[i] && game.Service.CreateBuild().HasUnlockedSkill(id),"late "+id);
            Need(p.unlockedSkills.Count==10+i && !p.unlockedSkills.Any(s=>s.StartsWith("swordsman")),"leak");
            Console.WriteLine($"lv {p.level} at {sum} XP: {id} (threshold-1 locked)");
        }
        Need(game.SetSkill(SkillSlotF,null,F)&&game.SetSkill(SkillSlotG,null,G)&&game.SetSkill(SkillSlotH,null,H),"install");
        Need(!game.SetSkill(SkillSlotF,F,G)&&!game.SetSkill(SkillSlotG,null,T),"duplicate/stale");
        Need(!game.SetSkill(SkillSlotH,H,"swordsman_skyfall"),"wrong class");
        Need(game.SetSkill(SkillSlotG,G,T)&&game.SetSkill(SkillSlotG,T,null)&&game.SetSkill(SkillSlotG,null,G),"four for three");
        game=new Campaign(cfg,path,"summoner");
        var b=game.Service.CreateBuild();
        string[] slots=game.P.skillLoadout.Snapshot(b);
        Need(slots.SequenceEqual(new[]{F,G,H}),"persist");
        Deny(()=>new BattleSimulation(cfg,false,b,new[]{F,G,G}));
        Deny(()=>new BattleSimulation(cfg,false,b,new[]{F,G,H,T}));
        Deny(()=>new BattleSimulation(cfg,false,b,new[]{"swordsman_whirlwind"}));
        Deny(()=>new BattleSimulation(cfg,false,new CombatBuild(new[]{"summoner_basic"}),new[]{F}));
        var keys=InputProfile.CreateDefault();
        Need(keys.Assign(SkillSlotF,InputKey.G,BindingConflictResolution.Swap).Changed,"swap");
        Need(keys.Assign(SkillSlotH,InputKey.K,BindingConflictResolution.Swap).Changed,"remap");
        keys=InputSettingsCodec.Decode(InputSettingsCodec.Encode(keys));
        Need(game.First.EnterChapter("standard","C1-01",out string message),message);
        Need(!game.Service.TrySetSkill(SkillSlotG,G,T,out _),"combat edit");
        CombatCommand Key(InputKey key) => game.Command(0,0,a=>keys.Resolve(key)==a);
        Need(Key(InputKey.G).EquippedSkillId==F && Key(InputKey.F).SecondSkillId==G &&
            Key(InputKey.K).ThirdSkillId==H && !Key(InputKey.H).Requests(H),"rebind on admission");
        var room=game.First.Battle;
        room.Tick(Key(InputKey.A)); room.Tick(Key(InputKey.G));
        Need(room.GetSkillCooldownMs(F)>0 && room.GetSkillCooldownMs(G)==0,"rebound release");
        Console.WriteLine("four-for-three save/reload, cross-class/stale/duplicate/combat denial, Campaign.Command G/F/K remap OK");
    }
    static BattleSimulation Room(float mp=300, float cd=1, params string[] ids) {
        var build=new CombatBuild(all.Append("summoner_basic").ToArray()){maxMp=mp,cooldownScale=cd,chaseHitCooldownRefundMs=1200};
        var b=new BattleSimulation(cfg,false,build,ids.Length==0?new[]{F,G,H}:ids);
        b.StartRoom(1);
        b.EnableSummoner(run=>(gear=new SummonGear(run,build)).Accept);
        log.Clear(); b.SummonSignal+=log.Add;
        foreach(var e in b.Enemies) {e.X=b.X+50; e.Y=b.Y; e.Health=1000;}
        return b;
    }
    static void Wait(BattleSimulation b,int ticks){for(int i=0;i<ticks;i++) b.Tick(default);}
    static void Cast(BattleSimulation b,string id)=>b.Tick(new CombatCommand(equippedSkillId:id));
    static void Drive(){
        var b=Room(300,.8f);
        Need(b.GetSkillAvailability(F)==SkillAvailability.NeedsPartner && b.GetSkillAvailability(T)==SkillAvailability.NotEquipped,"gate");
        Cast(b,F); Cast(b,T);
        Need(log.Count==0 && b.Mp==300,"no free pass");
        b.Tick(new CombatCommand(chase:true));
        b.Enemies[0].X=b.X-230; b.Enemies[1].X=b.X+230;
        b.Tick(new CombatCommand(equippedSkillId:G,secondSkillId:F));
        Need(b.Enemies.All(e=>e.Health==958) && b.Mp==236 && b.Summon.Recall==0,"area and priority");
        Need(b.GetSkillCooldownMs(F)==4800 && b.Summon.FoxCooldown==0 && b.Summon.Bond==0,"independent cooldown");
        Need(log.Count==3 && log[1].Kind=="summon.command.drive" && log[2].Kind=="summon.hit.ember" && log[2].Amount==84,"one receipt");
        Need(gear.CommandCount==2 && gear.PetAttackCount==1,"ledger");
        gear.Accept(log.Last(),true); Need(gear.PetAttackCount==1,"duplicate");
        Cast(b,F); Wait(b,574); Need(b.Mp==236 && b.GetSkillAvailability(F)==SkillAvailability.Cooldown,"cd-1");
        foreach(var e in b.Enemies) e.Health=12;
        Cast(b,F);
        var deaths=new List<CombatEvent>();
        while(b.TryDrainEvent(out var evt)) if(evt.Type==CombatEventType.EnemyDied) deaths.Add(evt);
        Need(deaths.Count==2 && deaths.All(e=>e.SourceId=="player") && b.Summon.Active==0,"attribution");
        Console.WriteLine("drive: 2 x 42, one attack, CD 576 ticks at 0.8, two deaths owner only");
    }
    static void Feather(){
        var b=Room(); b.Tick(new CombatCommand(@break:true));
        var near=b.Enemies[0]; var far=b.Enemies[1]; far.X=b.X+500;
        Cast(b,H); Need(b.Mp==229 && b.Summon.FeatherX==far.X,"feather charge");
        long seq=log.Last().CommandSequence;
        far.X-=200; near.X=b.X+500; float hp=near.Health;
        b.Tick(new CombatCommand(ward:true)); Wait(b,34);
        Need(near.Health==hp && b.Summon.Feather==1,"no early hit");
        b.Tick(default);
        Need(near.Health==hp-66 && log.Last().Outcome=="feather" && log.Last().CommandSequence==seq,"lock point+original seq");
        Need(b.Summon.FeatherX==0 && b.Summon.FeatherY==0 && gear.PetAttackCount==2,"no stale point");
        foreach(string reason in new[]{"recall","hurt","expire","focus","retry","leave"}) {
            b=Room(); b.Tick(new CombatCommand(@break:true)); Cast(b,H);
            var old=b.Summon; float mp=b.Mp; float cd=b.GetSkillCooldownMs(H);
            if(reason=="recall") Cast(b,G);
            if(reason=="hurt") b.ProbeStrike();
            if(reason=="expire") { old.Remaining[1]=1; b.Tick(default); }
            if(reason=="focus") b.SuspendSummons();
            if(reason=="retry") b.RetryRoom();
            if(reason=="leave") b.DismissSummons();
            Need(old.Feather==0 && old.FeatherX==0 && old.FeatherY==0,reason+" reset");
            if(reason=="retry") Need(b.Summon.RunId!=old.RunId && b.Mp==300 && b.GetSkillCooldownMs(H)==0,"retry fresh");
            if(reason=="focus" || reason=="hurt") Need(b.Mp==mp && b.GetSkillCooldownMs(H)==cd,"no refund on "+reason);
            Wait(b,40); Need(!log.Any(e=>e.Outcome=="feather"),reason+" surprise hit");
        }
        Console.WriteLine("feather: 36 ticks, fixed point, original command id, 6 cancellation paths OK");
    }
    static void Support(){
        var b=Room(300,1,G,null,T);
        b.Tick(new CombatCommand(guard:true)); Cast(b,G);
        Need(b.Mp==266 && b.GetSkillCooldownMs(G)==5000 && b.Summon.Recall==360,"recall");
        b.Tick(new CombatCommand(guard:true));
        Need(log.Last().Amount==19.5f && b.Summon.Recall==0,"boost");
        Wait(b,240); b.Tick(new CombatCommand(guard:true)); Need(log.Last().Amount==13,"one boost");
        Cast(b,T); Need(b.Mp==226 && b.Summon.Shelter==360 && b.Summon.Ward==0,"shelter");
        b.ProbeStrike(); Need(b.Hp==84 && b.HurtMs>0 && gear.GuardCount==0,"half damage");
        Wait(b,360); b.ProbeStrike(); Need(b.Hp==52,"expired");
        b=Room(63); b.Tick(new CombatCommand(chase:true)); Cast(b,F);
        Need(b.Mp==31 && b.GetSkillAvailability(F)==SkillAvailability.LowMp && log.Count==1,"low MP");
        b=Room(); b.Tick(new CombatCommand(chase:true));
        b.Tick(new CombatCommand(jump:true,equippedSkillId:F)); Wait(b,80);
        Need(b.GetSkillCooldownMs(F)==0,"jump denied");
        b.Summon.Remaining[0]=100;
        b.Tick(new CombatCommand(chase:true,held:SummonHold.Fox));
        Need(b.Summon.HoldTicks(SummonHold.Fox)==1,"hold probe");
        b.ClearPendingInput(); Need(b.Summon.HoldTicks(SummonHold.Fox)==0,"pause clears");
        Console.WriteLine("recall: 19.5 then 13, shelter: 16 then 32, no phantom guard, low MP and jump/hold cancellation OK");
    }
    static void Areas(){
        var b=Room(); b.StartEncounter("C2-01"); b.Tick(new CombatCommand(@break:true));
        b.Enemies[0].State=EnemyState.Approaching;
        while(b.TryDrainEvent(out _)){}
        for(int i=0;i<200;i++) Need(b.GetSkillAvailability(H)==SkillAvailability.NeedsTarget,"ignored shield");
        Need(!b.TryDrainEvent(out _),"HUD emitted an event");
        float mp=b.Mp; Cast(b,H); Need(b.Mp==mp && b.GetSkillCooldownMs(H)==0,"blocked mark cost");
        b=Room(300,1,T); b.StartEncounter("C4-04","C4-A");
        b.Tick(new CombatCommand(guard:true)); Cast(b,T);
        Need(b.Summon.Shelter>0,"active");
        b.ProbeDial(false); Need(b.CourtResult==CourtEchoResult.Escaped && !b.CourtCoreOpen,"pet dial denied");
        b.ProbeDial(true); Need(b.CourtResult==CourtEchoResult.Reversed && b.CourtCoreOpen,"owner dial");
        Console.WriteLine("200 C2 shield previews, no events or spend; C4 shelter pet cannot open core, owner can");
    }
    static void Main(){
        cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Growth(); Drive(); Feather(); Support(); Areas();
        Console.WriteLine("PASS "+passed);
    }
}
