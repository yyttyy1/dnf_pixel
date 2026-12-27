using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Combat
{
    // These fixture helpers exist only in the console test assembly.
    public sealed partial class BattleSimulation
    {
        internal void TestPosition(float x, float y = 500) { X = x; Y = y; }
        internal void TestRepeat() => enemies = new[] { enemies[0], enemies[1], enemies[0] };
        internal void TestDamage(bool fatal = false)
        {
            if (fatal) Hp = 1;
            ReceiveEnemyHit(enemies[0], config.EnemyAttack("gate_slam"));
            CheckRoom();
        }
    }
}

static class Check
{
    const string Recall = "summoner_recall", Arc = "summoner_return_arc", Wall = "summoner_step_wall";
    const string Drive = "summoner_drive", Feather = "summoner_feather", Hart = "summon.hit.tidehart";
    static CombatConfig cfg;
    static int checks;
    static SummonGear ledger;
    static readonly List<SummonEvent> signals = new List<SummonEvent>();
    static int Price => Tidehart.EffectiveCost;
    static int PetPrice => ManaRules.PetCost(0,true,false,32);
    static void Need(bool ok,string reason)
    {
        if (!ok) throw new InvalidOperationException(reason);
        checks++;
    }
    static void Tick(BattleSimulation b,int n,CombatCommand cmd=default)
    { for (int i=0;i<n;i++) b.Tick(cmd); }
    static void Press(BattleSimulation b,CombatCommand other=default)
    { b.PressTidehart(); b.Tick(other); }
    static void Fox(BattleSimulation b) => b.Tick(new CombatCommand(chase:true));
    static CombatEvent[] Drain(BattleSimulation b)
    {
        var r = new List<CombatEvent>();
        while(b.TryDrainEvent(out var e)) r.Add(e);
        return r.ToArray();
    }
    static BattleSimulation Room(int level=50,float mp=300,float cd=1,float scale=1,int variants=0)
    {
        var build = new CombatBuild(new[]{"summoner_basic",Arc,Wall,Recall,Drive,Feather}) {
            maxMp=mp, cooldownScale=cd, attackScale=scale, basicHitMpBonus=8,
            chaseHitCooldownRefundMs=1200, perfectBlockBreakBonusPercent=100 };
        var b = new BattleSimulation(cfg,false,build,variants==0 ? new[]{Arc,Wall,Recall} : new[]{Drive,Feather,Wall});
        b.StartRoom(1);
        b.EnableSummoner(run => (ledger = new SummonGear(run,build)).Accept);
        if (level>=0) Need(b.EnableTidehart(level)==(level==50),"level gate");
        if (variants!=0) Need(b.EnablePetVariants(variants),"variants admitted");
        signals.Clear(); b.SummonSignal += signals.Add;
        foreach(var e in b.Enemies) { e.X = b.X+60; e.Y = b.Y; e.Health = 1000; }
        return b;
    }
    static BattleSimulation Mark()
    {
        var b = Room(); Fox(b); Press(b); b.TestPosition(400); return b;
    }
    static void Catalog()
    {
        using var doc = JsonDocument.Parse(File.ReadAllText("skills.json"));
        var row = doc.RootElement.GetProperty(Tidehart.Id);
        foreach (var f in typeof(Tidehart).GetFields().Where(x=>x.IsLiteral && x.FieldType==typeof(int)))
            Need(row.GetProperty(f.Name).GetInt32()==(int)f.GetRawConstantValue(),"P96 field: "+f.Name);
        Need(Price==(ManaRules.Light ? row.GetProperty("LightCost").GetInt32() : ManaRules.Policy=="cd" ? 0 : 36),"price");
        Need(SummonPact.ChoiceSlot(Tidehart.Id)==-1 && SummonPact.ChoiceCount==6,"no seventh slot");
        var sword = new BattleSimulation(cfg,false);
        Need(!sword.EnableTidehart(50) && !sword.PressTidehart(),"sword");
        foreach(int level in new[]{-1,0,49,51})
        {
            var locked = Room(level); Fox(locked); Press(locked);
            Need(!locked.Tide.Enabled && !locked.Tide.Waiting && locked.Mp==300-PetPrice &&
                !locked.EnableTidehart(50),"locked or unsupported");
        }
        var b = Room(); Press(b);
        Need(b.Tide.Cooldown==0 && b.Mp==300 && signals.Count==0,"no partner");
        if (Price>0)
        {
            b = Room(mp:PetPrice+Price-1); Fox(b); Press(b);
            Need(!b.Tide.Waiting && b.Tide.Cooldown==0 && b.Mp==Price-1 && ledger.CommandCount==1,"one short");
        }
        b = Room(mp:Math.Max(1,PetPrice+Price),cd:.8f); Fox(b);
        Need(b.PressTidehart() && !b.PressTidehart(),"duplicate queued edge"); b.Tick(default);
        Need(b.Tide.Waiting && b.Tide.Cooldown==2304 && b.Mp==(Price==0 ? 1:0),"exact payment and scaled rest");
        b.TestPosition(400); Tick(b,34); Press(b);
        Need(b.Tide.Age==35 && b.Tide.Waiting && b.Enemies[0].Health==1000,"35 too soon");
        Press(b); Need(b.Tide.EchoPending && b.Enemies[0].Health==954,"36, no second cost");
        Tick(b,17); Need(b.Enemies[0].Health==954,"no early echo"); Press(b);
        Need(b.Enemies[0].Health==936 && ledger.CommandCount==2 && !b.Tide.EchoPending,"18 echo, no recast");
        Console.WriteLine($"{ManaRules.Policy}: P96 constants, level/role/MP/partner gates; one charge {Price}, CD 2304 at 0.8, 35/36 and 17/18 OK");
    }
    static void Geometry()
    {
        var b = Mark(); Tick(b,35);
        Need(!b.Tide.PreviewValid(327,500) && b.Tide.PreviewValid(328,500) &&
            b.Tide.PreviewValid(760,500) && !b.Tide.PreviewValid(761,500),"span boundaries");
        foreach(int x in new[]{280,327,761})
        {
            b.TestPosition(x); Press(b);
            Need(b.Tide.Waiting && ledger.CommandCount==2,"invalid point remains pending");
        }
        b.TestPosition(760); b.TestRepeat();
        var a = b.Enemies[0]; var z = b.Enemies[1];
        a.X=238; z.X=802; Press(b);
        Need(a.Health==954 && z.Health==954,"caps included; duplicate ignored");
        a.X=263; z.X=776; b.TestPosition(900); Tick(b,18);
        Need(a.Health==954 && z.Health==936,"echo uses frozen banks; current feet");
        var shots = signals.Where(e=>e.Kind==Hart).ToArray();
        Need(shots.Length==2 && shots[0].Amount==92 && shots[1].Amount==18 &&
            shots[0].CommandSequence==shots[1].CommandSequence && shots[0].PetInstanceId>0 &&
            shots.All(e=>e.PetInstanceId==b.Tide.PetInstanceId && e.PetInstanceId!=b.Tide.PartnerInstance) &&
            shots[0].AttackSequence==1 && shots[1].AttackSequence==2,"group ownership");
        Need(Drain(b).Count(x=>x.Type==CombatEventType.Hit && x.TargetId!=null)==3,"target receipts");
        b = Mark(); a=b.Enemies[0]; z=b.Enemies[1];
        a.Y+=42; z.Y+=43; Tick(b,35); Press(b);
        Need(a.Health==954 && z.Health==1000,"radius 42/43");
        a.Y=517; z.Y=516; Tick(b,18);
        Need(a.Health==954 && z.Health==982,"17/16 move out and move in");
        foreach(var end in new[]{(160,500),(280,560),(420,560),(140,440)})
        {
            b=Mark(); b.TestPosition(end.Item1,end.Item2); a=b.Enemies[0]; z=b.Enemies[1];
            a.X=(280+end.Item1)/2; a.Y=(500+end.Item2)/2; z.X=900;
            Tick(b,35); Press(b); Tick(b,18);
            Need(a.Health==936 && z.Health==1000,"reverse/vertical/diagonal");
        }
        b=Mark(); b.Enemies[0].Health=35; b.Enemies[1].Health=64; b.TestRepeat(); Tick(b,35); Press(b); Tick(b,18);
        var deaths = Drain(b).Where(e=>e.Type==CombatEventType.EnemyDied).ToArray();
        Need(deaths.Length==2 && deaths.All(e=>e.SourceId=="player") && b.Phase==BattlePhase.RoomCleared &&
            b.Tide.Phase=="idle" && signals.Where(e=>e.Kind==Hart).Sum(e=>e.Amount)==99,"overkill and owner deaths");
        Console.WriteLine("Geometry: 48/480, caps, duplicate collider, 42/43 and 16/17, moving targets, reverse and diagonal, two deaths OK");
    }
    static void Cancel()
    {
        foreach(bool pending in new[]{false,true})
        foreach(string reason in new[]{"hurt","recall","focus","expiry","replace","dead","retry","leave","dismiss"})
        {
            var b = Mark(); Tick(b,35);
            if(pending) { Press(b); Tick(b,17); }
            int strikes = pending ? 1 : 0;
            long old = b.Summon.RunId;
            float paid = b.Mp;
            switch(reason)
            {
                case "hurt": b.TestDamage(); break;
                case "recall": Press(b,new CombatCommand(equippedSkillId:Recall)); break;
                case "focus": b.PressTidehart(); b.SuspendSummons(); break;
                case "expiry": b.Summon.Remaining[0]=1; Press(b); break;
                case "replace": b.Summon.Instance[0]++; Press(b); break;
                case "dead": b.TestDamage(true); break;
                case "retry": b.RetryRoom(); break;
                case "leave": b.StartRoom(2); break;
                case "dismiss": b.DismissSummons(); break;
            }
            Need(b.Tide.Phase=="idle" && b.Tide.CommandSequence==0 && b.Tide.PartnerSlot==-1 &&
                b.Tide.X1==0 && b.Tide.X2==0 && !b.Tide.Queued,"reset "+reason);
            if(reason=="retry" || reason=="leave")
                Need(b.Summon.RunId!=old && b.Mp==b.MaxMp && b.Tide.Enabled && b.Tide.Cooldown==0,"new room");
            else if(reason=="dead") Need(!b.PressTidehart() && b.Phase==BattlePhase.Defeated,"death");
            else if(reason!="dismiss")
            {
                Need(b.Tide.Cooldown>0 && b.Mp<=paid,"no refund "+reason);
                if(reason=="focus") { Need(old!=b.Summon.RunId,"lost focus"); Fox(b); }
                Press(b); Need(!b.Tide.Waiting,"no recast "+reason);
            }
            Tick(b,24);
            Need(signals.Count(e=>e.Kind==Hart)==strikes,"stale hit "+reason);
        }
        var v = Mark(); v.PressTidehart(); v.ClearPendingInput(); Tick(v,359);
        Need(v.Tide.Waiting && v.Tide.Age==359 && !v.Tide.Queued,"pause clear");
        Press(v); Need(v.Tide.Phase=="fade" && v.Tide.PhaseAge==0,"timeout");
        Tick(v,18); Need(v.Tide.Phase=="idle" && signals.Count==2 && v.Enemies[0].Health==1000,"timeout no attack");
        Tick(v,2499); Fox(v); Press(v);
        Need(v.Tide.Cooldown==1 && !v.Tide.Waiting,"CD-1");
        Press(v); Need(v.Tide.Waiting && v.Tide.Cooldown==2880,"CD exact");
        v=Mark(); Tick(v,358); Press(v); Tick(v,18);
        Need(v.Enemies[0].Health==936,"valid edge at age 359 commits echo");
        Console.WriteLine("Lifecycle: 9 cancellations x 2 phases (recall on exact echo tick), pause/restore, 359/360, CD 2879/2880 OK");
    }
    static void Coexistence()
    {
        var b = Room(); Press(b,new CombatCommand(chase:true));
        Need(b.Summon.Active==1 && !b.Tide.Waiting,"partner first");
        Press(b,new CombatCommand(jump:true)); Tick(b,80);
        Need(!b.Tide.Waiting && !b.IsJumping && signals.Any(e=>e.Kind=="summon.command.jump"),"jump wins; stale edge discarded");
        Press(b,new CombatCommand(traverse:true)); Tick(b,30);
        Need(!b.Tide.Waiting && b.X>400,"blink wins");
        Press(b,new CombatCommand(equippedSkillId:Arc));
        Need(!b.Tide.Waiting && b.Summon.Orders.ArcWindup==18,"order wins");
        b=Mark(); b.Summon.Remaining[0]=100;
        long pet=b.Tide.PartnerInstance;
        b.Tick(new CombatCommand(chase:true,held:SummonHold.Fox));
        Tick(b,34,new CombatCommand(held:SummonHold.Fox)); Press(b,new CombatCommand(held:SummonHold.Fox));
        Need(b.Tide.Waiting && b.Tide.PartnerInstance==pet && b.Summon.Life(0)==1560,"renewal wins");
        b.Tick(new CombatCommand(ward:true)); b.TestDamage();
        Need(b.Tide.Waiting && b.Hp==b.MaxHp && ledger.GuardCount==1,"ward catches, mark persists");
        Press(b); Tick(b,18);
        Need(b.Enemies[0].Health==936 && ledger.GuardCount==1,"no extra block");
        b=Room(scale:1.5f); Fox(b); b.Summon.Bond=100;
        b.Summon.FoxCooldown=400; Press(b);
        b.Tick(new CombatCommand(basicAttack:true,held:SummonHold.Attack));
        Tick(b,35,new CombatCommand(held:SummonHold.Attack));
        b.TestPosition(400); Press(b); Tick(b,18);
        Need(ledger.CommandCount==3 && ledger.PetAttackCount==1 && ledger.ComboCount==1 && b.Summon.Bond==0 &&
            b.Summon.FoxCooldown==344 && b.Mp==300-PetPrice-Price && b.Enemies[0].Health==836.5f,
            "rally plus scaled wave; no artificial refund, bond or combo");
        b=Mark(); var target=b.Enemies[0]; target.State=EnemyState.Warning; target.CurrentAttack=cfg.EnemyAttack("gate_slam");
        Tick(b,35); Press(b); Tick(b,18);
        Need(target.State==EnemyState.Warning && !Drain(b).Any(e=>e.Type==CombatEventType.Interrupted ||
            e.Type==CombatEventType.PerfectBlocked || e.Type==CombatEventType.Swing),"no mechanism activation");
        b=Room(variants:7); b.Tick(new CombatCommand(chase:true,@break:true,guard:true)); Press(b);
        foreach(string id in new[]{Drive,Feather,Wall}) b.Tick(new CombatCommand(equippedSkillId:id));
        Need(b.PetCue(0).Active && b.PetCue(1).Active && b.PetCue(2).Active && b.Tide.Waiting,"three cues and hart");
        Tick(b,32,new CombatCommand(depth:1)); Press(b); Tick(b,18);
        Need(b.PetVariants==7 && !b.PetCue(0).Active && !b.PetCue(1).Active && !b.PetCue(2).Active &&
            b.Summon.Active==3 && signals.Count(e=>e.Kind=="summon.command.tidehart")==1,"three variants close");
        Console.WriteLine("Priority: jump/blink/renewal/F-G-H, perfect defense, 1.5x attack + rally, no gear proc or interruption, P99 mask 7 OK");
    }
    static string Replay(bool observe)
    {
        var b = Room(); var text = new List<string>{"tick,phase,age,ownerX,ownerY,mp,cooldown,enemy0,enemy1,receipts"};
        var stamps = new TideVisual.Stamp[TideVisual.Capacity];
        for(int t=0;t<120;t++)
        {
            if(t==1 || t==37) b.PressTidehart();
            if(observe && t==20) b.ClearPendingInput();
            b.Tick(t==0 ? new CombatCommand(chase:true) : t>1 && t<37 ? new CombatCommand(horizontal:1) : default);
            if(observe)
            {
                int count=TideVisual.Sample(stamps,b);
                if (b.Tide.Phase=="idle") Need(count==0,"idle ink");
                else Need(stamps.Take(count).Count(x=>x.Page=="hart")==1 &&
                    stamps.Take(count).Any(x=>x.Page=="line"),"hart or waterline missing");
            }
            text.Add(FormattableString.Invariant($"{t},{b.Tide.Phase},{b.Tide.Age},{b.X},{b.Y},{b.Mp},{b.Tide.Cooldown},{b.Enemies[0].Health},{b.Enemies[1].Health},{signals.Count}"));
        }
        Need(b.Enemies[0].Health==936 && b.Enemies[1].Health==936 && signals.Count==4,"walk and cast");
        return string.Join("\n",text)+"\n";
    }
    static void CampaignRoute()
    {
        Directory.CreateDirectory("synthetic");
        foreach (int level in new[]{49,50})
        {
            var game = new Campaign(cfg,Path.GetFullPath($"synthetic/合奏{level}.json"),"summoner");
            game.Service.AddExperience(game.P,cfg.progression.Take(level-1).Sum(p=>p.expToNext));
            for(int i=0;i<3;++i) Need(game.SetSkill(Campaign.Slots[i],null,PetVariantBook.Skill(i)),"equip variant");
            game.Chorus.Show(); for (int i=1;i<=3;i++) game.Chorus.Pick(i);
            game.Book.Reset(); game.CloseSite(); game.Refresh();
            game.Selected=game.Options.FindIndex(row=>row.name.StartsWith("C1-01"));
            Need(game.Selected>=0,"C1-01 offer"); game.Confirm(); var b=game.Battle;
            Need(b!=null && game.Running && game.Chorus.Chapter && b.PetVariants==7 && b.Tide.Enabled==(level==50),"chapter admission");
            foreach (var e in b.Enemies) { e.X=b.X+60; e.Y=b.Y; e.Health=5000; EnemyBrain.Interrupt(e,50000); }
            game.Tick(new CombatCommand(chase:true)); float mp=b.Mp;
            b.PressTidehart(); game.Tick(default);
            for(int i=0;i<35;++i) game.Tick(new CombatCommand(horizontal:1));
            b.PressTidehart(); game.Tick(default);
            for(int i=0;i<18;++i) game.Tick(default);
            Console.WriteLine($"C1-01 Lv{level} MP {mp}->{b.Mp} phase {b.Tide.Phase}, scale {b.AttackScale}, HP {b.Enemies[0].Health}");
            Need(b.Mp==mp-(level==50?Price:0) && b.Tide.Phase==(level==50?"echo":"idle") &&
                Math.Abs(b.Enemies[0].Health-(level==50?5000-64*b.AttackScale:5000))<.001f,"P98/P99/P95 chapter result");
        }
        Console.WriteLine("P98 real C1-01 Lv49/50 + P99 mask 7, chapter damage and effective cost OK");
    }
    static void Main()
    {
        cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Catalog(); Geometry(); Cancel(); Coexistence(); CampaignRoute();
        var replay = Replay(false); Need(replay==Replay(true),"replay changed by UI");
        File.WriteAllText("replay.csv",replay);
        Console.WriteLine("120-tick replay twice, clear + P97 live sampling; PASS "+checks);
    }
}
