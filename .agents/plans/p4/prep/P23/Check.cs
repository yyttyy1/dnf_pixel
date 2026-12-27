using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.Combat.SwordForms;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        // Deterministic incoming hit via the real interruption path, no service mutation.
        internal void Stimulus() => ReceiveEnemyHit(Enemies[0], new EnemyAttackDefinition { id="fixture", damage=1 });
    }
}

static class Check
{
    const string Spin="swordsman_whirlwind", Parry="swordsman_parry", Sky="swordsman_skyfall";
    static CombatConfig cfg;
    static int checks;
    static readonly List<string> log = new List<string> { "skill,mode,firstHit,lastCast,ready,mpSpent,damage,deltaX,lifted" };
    static void Need(bool ok,string reason) { if(!ok) throw new Exception(reason); checks++; }
    static void Deny(Action f) { try { f(); } catch(ArgumentException) { ++checks; return; } throw new Exception("Accepted invalid build"); }
    static int Xp(int level) => cfg.progression.Take(level-1).Sum(x=>x.expToNext);
    static bool Near(float a,float b) => Math.Abs(a-b)<.001f;
    static Campaign Open(string name="sword", string job="swordsman") => new Campaign(cfg,Path.GetFullPath("synthetic/"+name+".json"),job);
    static string[] Slots(Campaign c) => c.P.skillLoadout.Snapshot(c.Service.CreateBuild());
    static Campaign Growth()
    {
        var game=Open();
        Need(game.SkillChoices.Select(v=>v.level).SequenceEqual(new[]{14,15,22,30,32,44}),"menu");
        int total=0;
        foreach(var item in new[]{(15,Lift),(30,Arc)})
        {
            var (level,id)=item;
            game.Service.AddExperience(game.P,Xp(level)-total-1);
            Need(!game.SetSkill(SkillSlotF,null,id) && !game.Service.CreateBuild().HasUnlockedSkill(id),"underlevel");
            game.Service.AddExperience(game.P,1); total=Xp(level);
            var build=game.Service.CreateBuild();
            Need(game.P.level==level && game.P.unlockedSkills.Contains(id) && build.HasUnlockedSkill(id),"not learned");
            Need(Slots(game).All(x=>x==null) && game.P.skillLoadout.PreferredEmptySlot(id,build)==InputActionId.None,"auto slot");
            var forged=game.P.Clone(); forged.level=level-1;
            Need(!new CombatBuildFactory(game.Service.Catalog).Create(forged).HasUnlockedSkill(id),"level bypass");
            Console.WriteLine($"Lv{level} at {total} XP: {id}, locked one XP earlier; no auto-equip");
        }
        game.Service.AddExperience(game.P,Xp(50)-total);
        Need(game.SetSkill(SkillSlotF,null,Spin) && game.SetSkill(SkillSlotG,null,Parry) && game.SetSkill(SkillSlotH,null,Sky),"original");
        Need(!game.SetSkill(Chase,null,Lift) && !game.SetSkill(SkillSlotG,null,Arc) && !game.SetSkill(SkillSlotG,Parry,"summoner_recall"),"bad slots");
        Need(game.SetSkill(SkillSlotG,Parry,Arc) && game.SetSkill(SkillSlotH,Sky,Lift),"manual");
        game=Open();
        Need(Slots(game).SequenceEqual(new[]{Spin,Arc,Lift}),"reload");
        Need(!game.SetSkill(SkillSlotG,Arc,Lift) && !game.SetSkill(SkillSlotG,Parry,Sky),"duplicate/stale");
        var mage=Open("mage","summoner"); mage.Service.AddExperience(mage.P,Xp(50));
        var projected=mage.Service.Catalog.Config.skills;
        Need(projected.Length==21 && projected[8].id=="summoner_basic" && projected[17].id=="summoner_drive" && projected[20].id=="summoner_shelter","summon indices");
        Need(!mage.SetSkill(SkillSlotH,null,Lift) && !mage.SetSkill(SkillSlotG,null,Arc) && !mage.P.unlockedSkills.Contains(Arc),"class");
        Deny(()=>new SwordRoomSeat(mage.Service,"C1-01"));
        Need(game.SetSkill(SkillSlotH,Lift,null) && game.SetSkill(SkillSlotG,Arc,Parry) && game.SetSkill(SkillSlotH,null,Sky),"restore");
        game=Open();
        Need(Slots(game).SequenceEqual(new[]{Spin,Parry,Sky}),"original reload");
        var old=ChapterBattle.Start(game.Service,"C1-01",null);
        Cast(old,Spin);
        Need(old.EquippedSkillId==Spin && old.GetSkillAvailability(Arc)==SkillAvailability.NotEquipped,"original still playable");
        Need(game.SetSkill(SkillSlotF,Spin,Lift) && game.SetSkill(SkillSlotG,Parry,Arc),"switch");
        var build50=game.Service.CreateBuild();
        Deny(()=>new BattleSimulation(cfg,false,build50,new[]{Lift,Lift}));
        Deny(()=>new BattleSimulation(cfg,false,new CombatBuild(),new[]{Arc}));
        Deny(()=>new BattleSimulation(cfg,false,build50,new[]{Lift,Arc,Sky,Parry}));
        Console.WriteLine("Six for three: H/G/F, reload, stale, duplicate, wrong job, A denied; restored original slots and cast spin");
        return Open();
    }

    static void Legacy()
    {
        var game=Open("legacy"); game.Service.AddExperience(game.P,Xp(50));
        game.P.unlockedSkills.RemoveAll(Includes);
        Need(game.SetSkill(SkillSlotF,null,Spin) && game.SetSkill(SkillSlotH,null,Sky),"old setup");
        string file=Path.GetFullPath("synthetic/legacy.json"), before=File.ReadAllText(file);
        game=Open("legacy");
        Need(!game.Service.CreateBuild().HasUnlockedSkill(Lift) && CanStudy(game.P,cfg,Lift) && File.ReadAllText(file)==before,"read grant");
        using (File.Open(file+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            Need(!game.SetSkill(SkillSlotF,Spin,Lift),"write lock");
        Need(!game.P.unlockedSkills.Contains(Lift) && Slots(game)[0]==Spin && File.ReadAllText(file)==before,"rollback");
        Need(!game.SetSkill(SkillSlotF,null,Lift) && !game.P.unlockedSkills.Contains(Lift),"stale grant");
        Need(game.SetSkill(SkillSlotF,Spin,Lift) && game.SetSkill(SkillSlotG,null,Arc),"old opt-in");
        game=Open("legacy");
        Need(Slots(game).SequenceEqual(new[]{Lift,Arc,Sky}) && game.P.unlockedSkills.Count(Includes)==2,"lost old slots");
        Console.WriteLine("Lv50 legacy: no write at read, locked write and stale request rolled back; opt-in persisted, original H preserved");
    }

    static List<CombatEvent> Drain(BattleSimulation b)
    {
        var result=new List<CombatEvent>(); while (b.TryDrainEvent(out var e)) result.Add(e); return result;
    }
    static void Wait(BattleSimulation b,int ticks) { while(ticks-->0) b.Tick(default); }
    static void Cast(BattleSimulation b,string id,int face=1) => b.Tick(new CombatCommand(face,equippedSkillId:id));
    static BattleSimulation Room(float mp=100,float cd=1, bool ai=false)
    {
        var ids=new[]{Lift,Arc};
        return new BattleSimulation(cfg,ai,new CombatBuild(ids){maxMp=mp,cooldownScale=cd},ids);
    }

    static void Matrix(Campaign game, string id)
    {
        bool lift=id==Lift;
        int contact=lift?12:23, finish=lift?51:62, ready=lift?363:663, cost=lift?18:30, damage=lift?12:20;
        var drill=new SwordDrillView(cfg);
        var campaign=ChapterBattle.Start(game.Service,"C1-01",null);
        var host=new SwordRoomSeat(game.Service,"C1-01");
        Need(!host.Step(2,default,0) && !host.Step(1,new CombatCommand(equippedSkillId:Sky),0) && !host.Step(1,default,8),"bad frame");
        var rooms=new[]{drill.Room,campaign,host.Room};
        var start=rooms.Select(b=>b.MaxMp).ToArray();
        foreach(var b in rooms)
        {
            var e=b.Enemies[0]; e.X=b.X+94; e.Y=b.Y; e.Health=10000;
            EnemyBrain.Interrupt(e,10000);
            Drain(b);
        }
        var hits=new int[3]; var spends=new int[3];
        var slot=lift?SkillSlotF:SkillSlotG;
        for (int k=1;k<=ready;++k)
        {
            int dir=k>=2 && k<=contact ? -1 : 0;
            drill.Advance(1f/120,dir,a=>a==slot && k==1);
            campaign.Tick(new CombatCommand(dir,equippedSkillId:k==1?id:null));
            Need(host.Step(k,new CombatCommand(dir),k==1 ? (lift?1:2) : 0),"host step");
            if(k==1) Need(!host.Step(k,default,7),"duplicate tick");
            for (int i=0;i<rooms.Length;i++)
            {
                var b=rooms[i]; var e=b.Enemies[0];
                if (i==0) { hits[i]=drill.View.Damage/damage; spends[i]=(int)((start[i]-b.Mp)/cost); }
                else foreach(var item in Drain(b))
                {
                    if(item.Type==CombatEventType.Hit && item.Detail==id) hits[i]++;
                    if(item.Type==CombatEventType.ActionStarted && item.Detail==id) spends[i]++;
                }
                Need(spends[i]==1 && start[i]-b.Mp==cost && hits[i]==(k>=contact?1:0),$"event {id}/{i}/{k} {spends[i]} {hits[i]}");
                Need(Near(10000-e.Health,(k>=contact?damage:0)*b.AttackScale),$"damage {k}");
                Need((b.EquippedSkillId==id)==(k<finish) && b.Facing==1,$"clock/face {id}/{i}/{k}");
                Need((b.GetSkillAvailability(id)==SkillAvailability.Ready)==(k>=ready),$"ready {id}/{i}/{k} {b.GetSkillCooldownMs(id)}");
                Need(Near(b.GetSkillCooldownMs(id),drill.Room.GetSkillCooldownMs(id)),"CD drift");
                Need(Near(e.X-b.X,94+(!lift&&k>=contact?48:0)),"push");
                if (lift && k==contact+45) Need(e.LiftHeight>54,"no lift");
                if (lift && k==contact+89) Need(e.LiftHeight==0,"no landing");
            }
        }
        foreach(string mode in new[]{"trial-yard","campaign","host"})
            log.Add($"{id},{mode},{contact},{finish-1},{ready},{cost},{damage},{(lift?0:48)},{lift}");
        Console.WriteLine($"{id}: first hit {contact}, free after tick {finish}, ready after tick {ready}; {cost} MP, {damage} base, yard/campaign/host per-tick matched");
    }

    static void Limits(string id)
    {
        bool lift=id==Lift;
        int reach=lift?113:185, contact=lift?12:23, cost=lift?18:30;
        foreach(var row in new[]{(reach,32,true),(reach+1,0,false),(0,33,false),(-1,0,false),(15,-32,true)})
        {
            var b=Room(); var e=b.Enemies[0]; e.X=b.X+row.Item1; e.Y=b.Y+row.Item2;
            Cast(b,id); Wait(b,lift?47:58);
            Need((e.Health<e.MaxHealth)==row.Item3 && b.Mp==100-cost && b.GetSkillCooldownMs(id)>0,"boundary");
            Need((b.EquippedSkillId!=null)==row.Item3,"whiff stop");
        }
        var low=Room(cost-1); Cast(low,id); Wait(low,25);
        Need(low.GetSkillAvailability(id)==SkillAvailability.LowMp && low.Mp==cost-1 && low.GetSkillCooldownMs(id)==0,"low mp");
        var cancel=Room(); cancel.Enemies[0].X=cancel.X+65; Cast(cancel,id); cancel.Stimulus(); Wait(cancel,60);
        Need(cancel.Enemies[0].Health==cancel.Enemies[0].MaxHealth && cancel.Mp==100-cost && cancel.GetSkillCooldownMs(id)>0,"interrupted");
        cancel.RetryRoom(); Need(cancel.Mp==100 && cancel.GetSkillCooldownMs(id)==0 && cancel.Enemies[0].LiftHeight==0,"retry");
        var several=Room(); several.StartRoom(1);
        foreach (var e in several.Enemies)
        {
            e.X=several.X-100; e.Y=several.Y; e.CurrentAttack=e.Attacks[0]; e.State=EnemyState.Warning;
        }
        Cast(several,id,-1); Wait(several,contact-1);
        var ev=Drain(several);
        Need(ev.Count(x=>x.Type==CombatEventType.Hit&&x.Detail==id)==1 && several.Mp==100-cost,"single receipt");
        Need(ev.Count(x=>x.Type==CombatEventType.Interrupted && x.SourceId=="player")== (lift?2:0) && !ev.Any(x=>x.Detail=="Break"),"wrong source");
        Need(several.Enemies.All(e=>e.Health==55-(lift?12:20) && e.X==several.X-100-(lift?0:48)),"multi");
        var boss=Room(); boss.StartRoom(2); var enemy=boss.Enemies[0]; enemy.X=boss.X+70; enemy.CurrentAttack=enemy.Attacks[1]; enemy.State=EnemyState.Warning;
        Cast(boss,id); Wait(boss,contact+15);
        Need(enemy.Health<enemy.MaxHealth && enemy.X==boss.X+70 && enemy.LiftHeight==0 && enemy.IsWarning,"armor");
        var shield=Room(); shield.StartEncounter("C2-01"); var s=shield.Enemies[0]; s.X=shield.X+80;
        Cast(shield,id); Wait(shield,contact);
        Need(s.Health==s.MaxHealth && s.LiftMs==0 && s.X==shield.X+80,"mine guard");
        var court=Room(); court.StartEncounter("C4-01"); var mirror=court.Enemies[0]; mirror.X=court.X+80;
        Cast(court,id); Wait(court,contact);
        Need(mirror.Health==mirror.MaxHealth && mirror.LiftMs==0 && mirror.X==court.X+80,"mirror guard");
        var scaled=Room(cd:.8f); Cast(scaled,id); Wait(scaled,(lift?288:528)-1);
        Need(scaled.GetSkillCooldownMs(id)==0,"scaled cooldown");
        Console.WriteLine(id+": forward/depth ±1, whiff, low MP, interrupt, retry, two targets, armor, rail shield, mirror, 80% CD passed");
    }

    static void Controls(Campaign game)
    {
        var keys=InputProfile.CreateDefault();
        Need(keys.Assign(SkillSlotF,InputKey.G,BindingConflictResolution.Swap).Changed,"swap");
        keys=InputSettingsCodec.Decode(InputSettingsCodec.Encode(keys));
        Need(game.First.EnterChapter("standard","C1-01",out var message),message);
        Need(!game.Service.TrySetSkill(SkillSlotF,Lift,Spin,out _),"in combat");
        var room=game.First.Battle;
        CombatCommand Key(InputKey key) => game.Command(0,0,a=>keys.Resolve(key)==a);
        Need(Key(InputKey.G).EquippedSkillId==Lift && Key(InputKey.F).SecondSkillId==Arc,"input map");
        room.Tick(Key(InputKey.F));
        Need(room.EquippedSkillId==Arc && room.GetSkillCooldownMs(Lift)==0,"real command");
        var yard=new SwordDrillView(cfg); yard.Press(SkillSlotF); yard.Clear();
        yard.Advance(.1f,0,_=>false); Need(yard.Room.Mp==100,"lost focus");
        yard.Advance(.001f,0,k=>k==SkillSlotF); yard.Advance(.1f,0,_=>false);
        Need(yard.Room.Mp==82 && yard.View.Damage==12,"short press");
        var wall=Room(); var e=wall.Enemies[0]; e.X=BattleSimulation.Left+e.Radius+24; Cast(wall,Arc,-1); Wait(wall,23);
        Need(e.Health<e.MaxHealth && e.X==BattleSimulation.Left+e.Radius,"edge clamp");
        var air=Room(cd:0); e=air.Enemies[0]; e.X=air.X+50;
        Cast(air,Lift); Wait(air,50); Cast(air,Lift); Wait(air,51);
        Need(e.Health==46 && e.LiftMs==0,"infinite lift");
        Console.WriteLine("Real admission G/F swap, in-room lock, tap buffering/focus, wall and no chain-lift passed");
    }

    static void Main()
    {
        cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Directory.CreateDirectory("synthetic");
        var game=Growth(); Legacy();
        foreach(string id in new[]{Lift,Arc}) { Matrix(game,id); Limits(id); }
        Controls(game);
        File.WriteAllLines("ticks.csv",log);
        Console.WriteLine("PASS "+checks);
    }
}
