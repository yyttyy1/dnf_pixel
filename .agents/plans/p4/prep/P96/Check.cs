using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Globalization;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;

// Only this console fixture drives combat. All costs, hits, timers and gear receipts come from the integrated copy.
static class Check
{
    const string Drive="summoner_drive", Feather="summoner_feather", Recall="summoner_recall",
        Shelter="summoner_shelter", Arc=OrderState.Arc, Wall=OrderState.Wall;
    static readonly string[][] Sets = {new[]{Drive,Recall,Feather},new[]{Arc,Recall,Wall},new[]{Drive,Feather,Wall},new[]{Arc,Shelter,Feather},new[]{Drive,Feather,Wall}};
    static readonly string[] Names = {"old","swap","attack","defense","variants"};
    static readonly string[] Keys = {"summoner_ember","summoner_mist","summoner_stone"};
    static CombatConfig cfg;
    static Dictionary<string,JsonElement> catalog;
    static bool light;
    static string Mode => light?"light":"original";
    static int Num(string id,string field) => catalog[id].GetProperty(field).GetInt32();
    static int Price(string id,string field="Cost") => Num(id,(light?"Light":"")+field);
    static void Need(bool ok,string label) { if(!ok) throw new InvalidOperationException(label); }
    static CombatBuild Build(bool gear=false) => new CombatBuild(cfg.skills.Where(s=>s.id.StartsWith("summoner_")).Select(s=>s.id).ToArray()) {
        basicHitMpBonus=gear?4:0, basicHitHighHpBonus=gear?6:0, highHpThresholdPercent=75,
        chaseHitCooldownRefundMs=gear?600:0, perfectBlockBreakBonusPercent=gear?50:0 };

    static void Catalog()
    {
        var commands=cfg.skills.Where(s=>s.id.StartsWith("summoner_")).ToArray();
        Need(commands.Length==15 && catalog.Count==19,"catalog size");
        foreach(var skill in commands) {
            var id=skill.id; var n=SummonPact.ChoiceSlot(id);
            Need(catalog[id].GetProperty("Name").GetString()==skill.name && (!light || n>=0?Price(id)==skill.mp:true) &&
                Num(id,"CooldownTicks")==Math.Round(skill.cooldown*120) &&
                cfg.progression.Single(p=>p.unlocks.Contains("skill."+id)).level==Num(id,"Level"),"catalog "+id);
            if(n>=0) Need(SummonPact.ChoicePower(n)==Num(id,"Power") && SummonPact.ChoicePet(n)==Num(id,"Pet"),id);
        }
        foreach(string id in Keys) Need(Num(id,"LifeTicks")==SummonPact.Duration && Num(id,"RenewTicks")==SummonPact.Renewal && Num(id,"HoldTicks")==SummonPact.Confirm,id);
        foreach(var field in typeof(Tidehart).GetFields().Where(f=>f.IsLiteral && f.FieldType==typeof(int)))
            Need(Num(Tidehart.Id,field.Name)==(int)field.GetRawConstantValue(),field.Name);
        foreach(var row in catalog.Values.Where(r=>r.TryGetProperty("Replaces",out _))) {
            var basis=catalog[row.GetProperty("Replaces").GetString()];
            foreach(string k in new[]{"Level","CooldownTicks","Cost","LightCost"}) Need(row.GetProperty(k).GetInt32()==basis.GetProperty(k).GetInt32(),k);
        }
        for(int n=0;n<3;n++) {
            string id=PetVariantBook.Id(n);
            Need(Num(id,"Mask")==1<<n && catalog[id].GetProperty("Replaces").GetString()==PetVariantBook.Skill(n)
                && Num(id,"Power")==PetVariantBook.Power(n) && Num(id,"DelayTicks")==PetVariantBook.Delay(n),id);
        }
    }

    static BattleSimulation Dummy(int set, bool gear, out SummonGear ledger,int mp=100)
    {
        var build=Build(gear);
        build.maxMp=mp;
        var b=new BattleSimulation(cfg,false,build,Sets[set]);
        SummonGear meter=null;
        b.EnableSummoner(run=>(meter=new SummonGear(run,build)).Accept);
        ledger=meter;
        Need(b.EnableTidehart(50),"enable");
        if(set==4) Need(b.EnablePetVariants(7),"enable forms");
        b.PlacePosts((post,loss,id)=>{});
        b.Enemies[0].X=b.X+68; b.Enemies[0].Health=50000;
        b.Enemies[1].X=1100; b.Enemies[1].Y=580;
        return b;
    }

    static CombatCommand Pet(int n, SummonHold held=0) => new CombatCommand(chase:n==0,@break:n==1,guard:n==2,held:held);
    static CombatCommand Slot(string id) => new CombatCommand(equippedSkillId:id);
    static void Skip(BattleSimulation b,int t) { for(int i=0;i<t;i++) b.Tick(default); }
    static void Probe()
    {
        for(int n=0;n<3;n++) {
            var b=Dummy(0,false,out _);
            string id=Keys[n]; var target=b.Enemies[0];
            float spent=0;
            b.SummonSignal+=e=>{if(e.Kind.StartsWith("summon.command.")) spent+=e.Amount;};
            b.Tick(Pet(n));
            Need(spent==Price(id,"FirstCost") && target.Health==50000-(n==1?Num(id,"Power"):0),"buy "+id);
            float idle=target.Health;
            Skip(b,1200);
            Need(target.Health==idle,"passive damage");
            float hp=target.Health;
            var hold=(SummonHold)(2<<n);
            b.Tick(Pet(n,hold)); for(int i=1;i<36;i++) b.Tick(new CombatCommand(held:hold));
            Need(b.Summon.Life(n)==1560 && spent==Price(id,"FirstCost")+Price(id,"RenewCost") && hp==target.Health,"renew "+id);
            float mp=b.Mp;
            b.Tick(Pet(n));
            Need(b.Mp==mp-Price(id) && target.Health==hp-Num(id,"Power"),"order "+id);
        }
        Console.WriteLine("PASS receipts: summon, 36-tick renewal, direct command, passive damage = 0");
    }

    static void RecallCost()
    {
        Need(ManaRules.RecallBoostCost==Price(Recall,"BoostCost"),"surcharge table");
        foreach(int spare in new[]{0,3,4,12}) foreach(bool miss in new[]{false,true}) {
            var b=Dummy(0,false,out _,Price(Keys[2],"FirstCost")+spare);
            b.Tick(Pet(2));
            float charge=0;
            b.SummonSignal+=e=>{if(e.Kind.StartsWith("summon.command.")) charge+=e.Amount;};
            b.Tick(Slot(Recall));
            bool recalled=spare>=Price(Recall), boosted=recalled && spare>=Price(Recall)+Price(Recall,"BoostCost");
            Need((b.Summon.Recall>0)==recalled,"recall gate");
            var target=b.Enemies[0];
            if(miss) target.X=900;
            b.Tick(Pet(2));
            float expected=(recalled?Price(Recall):0)+(boosted&&!miss?Price(Recall,"BoostCost"):0);
            Need(charge==expected && b.Mp==spare-expected && 50000-target.Health==(miss?0:boosted?19.5f:13),"recall price");
            b.Tick(new CombatCommand(ward:true));
            b.Tick(new CombatCommand(traverse:true));
            Need(b.Summon.Ward>0 && b.Summon.Blink>0 && b.Mp==spare-expected,"defensive escape");
        }
        Console.WriteLine("PASS recall + stone at 0/3/4/12 MP: hit/miss, ledger, ward and blink");
    }

    static void MovingPost()
    {
        // After the first lock, move the post before or after the re-target window.
        foreach(int dx in new[]{80,81,110,111}) foreach(int moved in new[]{12,25})
        foreach(int type in new[]{0,1,2}) {
            var b=Dummy(type==0?2:4,false,out _);
            b.Tick(Pet(1)); var target=b.Enemies[0]; float hp=target.Health,mp=b.Mp;
            b.Tick(Slot(Feather));
            for(int t=1;t<=48;t++) {
                if(t==moved) target.X+=dx;
                b.Tick(t==moved && type==2?Slot(Feather):default);
            }
            bool hit=type==0?dx<=110:dx<=80 || type==2 && moved<24;
            Need(hp-target.Health==(hit?(type==0?66:70):0) && mp-b.Mp==Price(Feather),"latch window");
        }
        Console.WriteLine("PASS moving post: feather vs latch, 80/81/110/111 displacement at tick 12/25 with or without retarget");
    }

    // Place the keeper 68 units from a single post; move along the same path even with the upgrade off.
    static CombatCommand Rotation(BattleSimulation b,int t,int set,bool deer)
    {
        int bank=(t+2880-190)%2880;
        int x=bank<25 || bank==76?1:bank>=50 && bank<76?-1:0;
        if(bank==0 || bank==40) {
            if(deer) Need(b.PressTidehart(),"queue tide");
            return new CombatCommand(x);
        }
        if(t<=3) return Pet(t-1);
        int renew=(t+1320-1205)%1320;
        if(t>=1205 && renew<36)
            return new CombatCommand(x,chase:renew==0,@break:renew==0,guard:renew==0,held:SummonHold.Fox|SummonHold.Owl|SummonHold.Stone);
        int a=t%480;
        if(a>=310 && a<346) return new CombatCommand(x,basicAttack:a==310,held:SummonHold.Attack);
        int p=t%48;
        if(p==8) return new CombatCommand(x,basicAttack:true);
        if(t%480==44) return new CombatCommand(x,chase:true);
        if(t%960==55) return new CombatCommand(x,@break:true);
        if(t%240==60) return new CombatCommand(x,guard:true);
        if(p==12 || p==24 || p==36) {
            string id=Sets[set][p/12-1];
            if(id==Recall && (a>=170 && a<=260 || t%1200<65)) return new CombatCommand(x);
            return new CombatCommand(x,equippedSkillId:id);
        }
        return new CombatCommand(x);
    }

    static string Sustain(int set,bool gear,bool deer)
    {
        var b=Dummy(set,gear,out var ledger);
        int paid=0,renew=0,casts=0,waves=0,echoes=0,starved=0;
        float[] forms=new float[3];
        float tide=0,rally=0,loss=0,min=100;
        b.SummonSignal+=e=>{
            if(e.Kind.StartsWith("summon.command.")) paid+=(int)e.Amount;
            if(e.Kind=="summon.command.tidehart") { casts++; Need(e.Amount==Price(Tidehart.Id),"tide price"); }
            if(e.Outcome=="renew") renew++;
            if(e.Kind.StartsWith("summon.hit.")) loss+=e.Amount;
            if(e.Kind=="summon.hit.tidehart") {
                tide+=e.Amount;
                if(e.Outcome=="wave") waves++; else if(e.Outcome=="echo") echoes++;
            }
            if(e.Outcome=="rally") rally+=e.Amount;
            for(int n=0;n<3;n++) if(e.Outcome==PetVariantBook.Id(n)) forms[n]+=e.Amount;
        };
        var result=new List<string>();
        for(int t=1;t<=7200;t++) {
            var cmd=Rotation(b,t,set,deer);
            // Move just out of the fox's line for the comparison pair, including when its order fails.
            if(set==2 || set==4) {
                int p=(t+720-12)%720;
                int y=p<20?1:p>=36 && p<56?-1:0;
                if(y!=0) cmd=new CombatCommand(cmd.Horizontal,y,cmd.BasicAttack,cmd.Chase,cmd.Break,cmd.Guard,equippedSkillId:cmd.EquippedSkillId,held:cmd.Held);
            }
            if(cmd.EquippedSkillId!=null && b.GetSkillAvailability(cmd.EquippedSkillId)==SkillAvailability.LowMp) starved++;
            b.Tick(cmd);
            min=Math.Min(min,b.Mp);
            Need(b.RoomActive && b.Mp>=0 && b.Mp<=100,"bad room or MP");
            if(t==1200 || t==7200) {
                Need(Math.Abs(50000-b.Enemies[0].Health-loss)<.01f && b.Enemies[1].Health==5000,"single dummy only");
                Need(waves<=casts && echoes<=casts && tide==46*waves+18*echoes,"pulse count");
                Need(rally<=ledger.ComboCount*135,"rally duplicated");
                result.Add($"{Mode},{Names[set]},{gear},{deer},{t/120},{loss},{loss*120/t:F2},{paid},{b.Mp:F2},{min:F2},{starved},{renew},{casts},{waves},{echoes},{tide},{ledger.ComboCount},{rally},{ledger.PetAttackCount},{forms[0]},{forms[1]},{forms[2]}");
            }
        }
        return string.Join("\n",result);
    }

    static CombatCommand Plan(RangeDrill r,int strategy,int set,bool deer)
    {
        int t=r.Time+1;
        if(strategy==0) return default;
        if(t<=3) return Pet(t-1);
        if(strategy==1) return default;
        var b=r.Arena;
        if(strategy==2) {
            if(t%12!=0) return default;
            int key=(t/12)%8;
            if(key==7) { if(deer) b.PressTidehart(); return default; }
            return key==0?new CombatCommand(basicAttack:true):key<4?Pet(key-1):Slot(Sets[set][key-4]);
        }
        var target=r.Near.IsAlive?r.Near:r.Far;
        float dx=target.X-b.X,dy=target.Y-b.Y;
        int x=dx>58 || dx<0 || b.Facing<0?Math.Sign(dx):0;
        int y=Math.Abs(dy)>2?Math.Sign(dy):0;
        if(t<=82 && deer) {
            if(t==12 || t==82) b.PressTidehart();
            return new CombatCommand(dx>7?1:0,y);
        }
        var rail=b.PetCue(0);
        if(rail.Active) return new CombatCommand(0,Math.Abs(b.Y-rail.Y)>26?0:rail.Y>500?-1:1);
        if(r.VolleyIn==10 && b.Summon.WardCooldown==0 && b.Summon.Orders.WallTicks==0) return new CombatCommand(x,y,ward:true);
        if(t%6==0 && Math.Abs(dy)<24) {
            foreach(string id in Sets[set]) {
                if(b.GetSkillAvailability(id)!=SkillAvailability.Ready) continue;
                if(id==Recall && (b.Summon.Feather>0 || b.Summon.Orders.ArcWindup>0 || b.Tide.EchoPending)) continue;
                if(id==Wall && (r.Mode==RangeMode.Escort ? r.VolleyIn<35 || r.VolleyIn>60 : dx>80)) continue;
                if(id==Arc && dx>190 || id==Drive && dx>225) continue;
                return new CombatCommand(x,y,equippedSkillId:id);
            }
            if(dx<130 && b.Summon.Hand==0) return new CombatCommand(x,y,basicAttack:true);
            if(dx<150 && b.Summon.StoneCooldown==0) return new CombatCommand(x,y,guard:true);
            if(b.Summon.FoxCooldown==0 && b.Mp>=Price(Keys[0])) return new CombatCommand(x,y,chase:true);
        }
        return new CombatCommand(x,y);
    }

    static string Range(RangeMode mode,int strategy,int set,bool deer)
    {
        var r=new RangeDrill(cfg,Build(),Sets[set],mode,103);
        if(set==4) Need(r.Arena.EnablePetVariants(7),"range forms");
        if(deer) Need(r.Arena.EnableTidehart(50),"range tide");
        int hits=0; float sum=0,tide=0;
        r.Contact+=h=>{
            hits++; sum+=h.Amount;
            if(h.Source=="summon.hit.tidehart") tide+=h.Amount;
            Need(h.Command>0 && h.Run==r.Arena.Summon.RunId,"lost owner");
        };
        while(!r.Done) r.Tick(Plan(r,strategy,set,deer));
        Need(hits==r.Hits && Math.Abs(r.Damage-sum)<.01f && Math.Abs(r.Arena.Mp-(100-r.Spent+r.Recovered))<.01f,"range accounting");
        Need(strategy>1 || !r.Passed && (strategy!=0 || r.Damage==0 && r.Commands==0),"idle clear");
        Need(strategy!=3 || r.Passed,$"{Mode} {Names[set]} {mode} {deer} {r.Damage} {r.EscortLoss} {r.LastHit}");
        string plan=new[]{"none","threeThenStop","mash","respond"}[strategy];
        return $"{Mode},{mode},{Names[set]},{deer},{plan},{r.Passed},{r.Time},{r.Damage},{tide},{r.Spent},{r.Recovered},{r.Arena.Mp},{r.OwnerLoss},{r.EscortLoss},{r.ShiftHits},{r.Hits},{r.Commands},{r.LastHit}";
    }

    static void Coverage()
    {
        using var file=new StreamWriter("coverage.csv");
        file.WriteLine("mana,skill,step,positions,accepted,hit,full,damage,spent");
        foreach(string id in new[]{Drive,Feather,Wall,Arc,PetVariantBook.Id(0),PetVariantBook.Id(1),PetVariantBook.Id(2),Tidehart.Id})
        foreach(bool step in new[]{false,true}) {
            int count=0,accepted=0,hit=0,full=0;
            float damage=0,paid=0;
            bool tide=id==Tidehart.Id;
            bool variant=catalog[id].TryGetProperty("Replaces",out var link);
            string key=variant?link.GetString():id;
            int power=tide?Num(id,"MainPower")+Num(id,"EchoPower"):Num(id,"Power")+(id==Arc?16:0);
            foreach(int x in new[]{-160,-40,0,49,68,100,160,230,300,360,420})
            foreach(int y in new[]{-65,-42,-24,-16,0,16,24,42,65}) {
                var b=Dummy(variant?4:id==Arc?1:2,true,out var gear);
                b.Tick(Pet(tide?0:Num(key,"Pet")));
                var e=b.Enemies[0];
                e.X=b.X+x; e.Y=b.Y+y;
                float before=e.Health;
                int baseHits=gear.PetAttackCount,issued=0;
                b.SummonSignal+=ev=>{
                    if(ev.Kind.StartsWith("summon.command.")) {
                        issued++; paid+=ev.Amount; Need(ev.Amount==Price(id),"wrong price "+id);
                    }
                    if(ev.Kind=="summon.hit.tidehart") Need(ev.PetInstanceId>0 && ev.AttackSequence==(ev.Outcome=="wave"?1:2),"tide ownership");
                };
                if(tide) b.PressTidehart();
                b.Tick(tide?default:Slot(key));
                for(int n=1;n<=115;n++) {
                    if(tide && n==90) b.PressTidehart();
                    b.Tick(new CombatCommand(step&&tide&&n<=83?1:0,step&&!tide&&n<=24?1:0,
                        equippedSkillId:id==Arc && n==48 || id==PetVariantBook.Id(1) && n==12?key:null));
                }
                int landed=(int)(before-e.Health);
                Need(issued<=1 && landed<=power && (!tide || gear.PetAttackCount==baseHits),"duplicate receipt "+id);
                Need((!tide && id!=PetVariantBook.Id(0)) || step || landed==0,"motion required");
                count++; accepted+=issued; damage+=landed;
                if(landed>0) hit++;
                if(landed==power) full++;
            }
            Need(!step || full>0,"never hits "+id);
            file.WriteLine($"{Mode},{id},{step},{count},{accepted},{hit},{full},{damage},{paid}");
        }
    }

    static void Main()
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        light=ManaRules.Light;
        catalog=JsonSerializer.Deserialize<Dictionary<string,JsonElement>>(File.ReadAllText("skills.json"));
        cfg=SummonGrowth.Project(JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true}),"summoner");
        Catalog(); Probe(); RecallCost(); MovingPost();
        using var ranges=new StreamWriter("ranges.csv");
        using var sustain=new StreamWriter("sustain.csv");
        ranges.WriteLine("mana,mode,set,deer,plan,passed,ticks,damage,tide,spent,recovered,endMp,ownerLoss,lampLoss,shifts,hits,commands,lastHit");
        sustain.WriteLine("mana,set,gear,deer,seconds,damage,dps,spent,endMp,minMp,slotLowMp,renewals,casts,waves,echoes,tide,combos,rally,gearPetHits,rail,latch,gap");
        Coverage();
        for(int set=0;set<Sets.Length;set++) foreach(bool deer in new[]{false,true}) {
            foreach(bool gear in new[]{false,true}) {
                var first=Sustain(set,gear,deer);
                Need(first==Sustain(set,gear,deer),"rotation replay");
                sustain.WriteLine(first);
            }
            foreach(var mode in Enum.GetValues<RangeMode>()) for(int plan=0;plan<=3;plan++) {
                var first=Range(mode,plan,set,deer);
                Need(first==Range(mode,plan,set,deer),"range replay");
                ranges.WriteLine(first);
            }
        }
        Console.WriteLine("PASS "+Mode+": same rotation at 10s + 60s, three drills, replayed twice");
    }
}
