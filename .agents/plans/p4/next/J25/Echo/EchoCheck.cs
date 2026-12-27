using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Input
{
    // Only the hardware is replaced. Poll, buffers, command generation and combat are live.
    internal static class UnityKeyboardAdapter
    {
        static readonly HashSet<InputKey> previous = new(), held = new();
        internal static void Set(int x, int y, InputKey key)
        {
            previous.Clear(); previous.UnionWith(held); held.Clear();
            if (x != 0) held.Add(x > 0 ? RightArrow : LeftArrow);
            if (y != 0) held.Add(y > 0 ? DownArrow : UpArrow);
            if (key != None) held.Add(key);
        }
        internal static bool IsDown(InputKey key) => held.Contains(key) && !previous.Contains(key);
        internal static bool IsHeld(InputKey key) => held.Contains(key);
        internal static InputKey FromKeyCode(object unused) => throw new NotSupportedException();
    }
}

internal sealed class EchoCheck
{
    static CombatConfig config;
    static bool joined, replay;
    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("../Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        replay = args[0] == "play";
        joined = args[1] == "joined";
        if (args[1] != "sword") new EchoCheck("summoner").Run();
        new EchoCheck("swordsman").Run();
    }

    readonly string job;
    readonly bool mage;
    Campaign game;
    CampaignControls controls;
    InputRouter keys;
    GameProfile P => game.P;
    BattleSimulation Room => game.Battle;
    EchoLedger Book => P.echo;
    CombatEnemy Boss => Room.Enemies.Single(e => e.Definition.kind == "boss");
    string path, stage;
    StreamWriter frames, events, results;
    Queue<string> tape;
    int tick, assertions, commands, strikes, combos, guards, clears, bossDeaths, bossPetDeaths, petHits, total;
    readonly HashSet<SummonGear> observers = new();
    readonly HashSet<long> runs = new();
    readonly HashSet<(long,long,long)> attacks = new();

    EchoCheck(string name) { job=name; mage=job=="summoner"; path=Path.GetFullPath(job+".json"); }
    void Check(bool ok, string reason)
    {
        if (!ok) throw new Exception($"{job}/{stage}@{tick}: {reason}, {game.Message}, hp={Room?.Hp}, boss={Room?.Enemies[0].Health}");
        ++assertions;
    }
    void Load()
    {
        game = new Campaign(config,path,job);
        keys = new InputRouter(new InputSettingsStore(Path.GetFullPath(job+"-keys.json")));
        controls = new CampaignControls(game,keys);
        game.Signal = e => {
            if (e.Type==CombatEventType.EnemyDied)
            {
                Check(e.SourceId=="player", "non-owner kill");
                if (e.TargetId==Boss.InstanceId)
                {
                    ++bossDeaths;
                    if (e.Detail is "summon.hit.ember" or "summon.hit.mist" or "summon.hit.stone") ++bossPetDeaths;
                }
            }
            if (e.Type==CombatEventType.RoomCleared) ++clears;
            if (e.Type==CombatEventType.Hit && e.SourceId.StartsWith("pet.")) ++petHits;
            events.WriteLine($"{stage},{tick},{e.Type},{e.SourceId},{e.TargetId},{e.Detail},{e.Damage},,,");
        };
    }
    void Seed()
    {
        Load();
        Check(!game.CanEcho && !game.EnterEcho(0), "fresh profile admitted");
        Check(game.Service.TryCommitAtomic(p=> {
            game.Service.AddExperience(p, config.progression.Sum(r=>r.expToNext));
            foreach (var r in CampaignTables.Ledger.Where(x=>x.Required==1))
            {
                p.claimedRewards.Add(r.RewardId);
                if (r.Kind=="encounter") p.world.worldFlags.Add(r.Trigger);
            }
            p.world.worldFlags.AddRange(new[] {"choice:C2-B", "choice:C3-A", "choice:C4-B"});
            p.encounterCounter=16;
            p.seed=114; p.weaponForge.salt=0;
            var gear=CombatBuildFactory.ActivePreset(p);
            void Wear(string slot,string id)
            {
                var item=new ItemInstance {instanceId="fixture_"+slot,itemId=id};
                p.inventory.Add(item); gear.Set(slot,item.instanceId);
            }
            Wear("weapon", CharacterClassCatalog.ForClass(job,"gatebreaker_edge"));
            Wear("top","ashguard_mail"); Wear("shoulder","rail_shoulders");
            foreach (var row in EchoPattern.All) Wear(row.Slot,row.Item);
            return null;
        },out string error), error);
        Load();
        Check(game.CanEcho && P.level==50 && !game.EnterEcho(-1) && !game.EnterEcho(4),"gate or invalid index");
        foreach (var remove in new Action<GameProfile>[] { p=>p.level=49, p=>p.world.worldFlags.Remove("clear:C4-04"),
            p=>p.claimedRewards.Remove("c4_c04_boss"), p=>p.claimedRewards.Remove("c4_q05_close"), p=>p.classId="unknown" })
        {
            var q=P.Clone(); remove(q);
            Check(!EchoLedger.Open(q),"partial eligibility admitted");
        }
        Check(game.PinEcho(EchoPattern.All[1].Item),"pin");
    }

    void OnOrder(SummonEvent e)
    {
        Check(e.RunId==Room.Summon.RunId,"stale run");
        if (e.Kind.StartsWith("summon.command.")) Check(e.CommandSequence==++commands,"duplicate command");
        if (e.Kind=="summon.combo.success") ++combos;
        if (e.Kind=="summon.guard.success") ++guards;
        if (e.Kind.StartsWith("summon.hit.") && e.PetInstanceId!=0)
        {
            Check(e.AttackSequence>0 && attacks.Add((e.RunId,e.PetInstanceId,e.AttackSequence)),"duplicate companion hit");
            ++strikes;
        }
        events.WriteLine($"{stage},{tick},{e.Kind},,,{e.Outcome},{e.Amount},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence}");
    }
    EchoPilot pilot;
    void Begin(int index,string label,bool retry=false)
    {
        pilot=new EchoPilot();
        stage=label; tick=commands=strikes=combos=guards=clears=bossDeaths=petHits=0;
        UnityKeyboardAdapter.Set(0,0,None);
        if (!retry) Check(game.EnterEcho(index),"entry");
        Check(game.Running && Room.EncounterId==EchoLedger.Rooms[index] && Room==game.Echo.Room &&
            Room.EncounterBranch==new[]{"","C2-B","C3-A","C4-B"}[index] && !game.Echo.Counter &&
            Room.ElapsedMs==0 && Room.Hp==Room.MaxHp && Room.Mp==Room.MaxMp && mage==(Room.Summon!=null),"wrong room or stale state");
        Check(!game.PinEcho("") && !game.EnterEcho(index) && !game.Service.SwitchPreset("build_b").Ok &&
            !game.SetSkill(InputActionId.SkillSlotF,null,null),"edited during fight");
        Check(game.Echo.Slots.SequenceEqual(P.skillLoadout.Snapshot(Room.Build)),"slot snapshot");
        if (!mage) return;
        var s=Room.Summon;
        Check(s.Gear?.Target is SummonGear g && observers.Add(g) && runs.Add(s.RunId) &&
            g.CommandCount+g.PetAttackCount+g.GuardCount+g.ComboCount==0 && s.Sequence==0 &&
            s.Active+s.Bond+s.Burst+s.Ward+s.Blink+s.WardCooldown+s.BlinkCooldown+s.FoxCooldown+s.OwlCooldown+s.StoneCooldown==0,
            "pact not reset");
        if (!retry) Room.SummonSignal += OnOrder;
    }
    void Frame(int x=0,int y=0,InputKey key=None)
    {
        string prefix=$"{stage},{++tick},";
        ++total;
        if (tape!=null)
        {
            var line=tape.Dequeue();
            if (!line.StartsWith(prefix)) throw new Exception("unexpected frame: "+line);
            var fields=line.Substring(prefix.Length).Split(',');
            x=int.Parse(fields[0]); y=int.Parse(fields[1]); key=Enum.Parse<InputKey>(fields[2]);
        }
        frames.WriteLine($"{prefix}{x},{y},{key}");
        UnityKeyboardAdapter.Set(x,y,key);
        controls.Frame(CombatFrameClock.TickMs);
    }

    void Pilot(bool tactical)
    {
        if (replay) { Frame(); return; }
        var (x,y,k)=pilot.Keys(game,tick,tactical);
        pilot.Held(k);
        Frame(x,y,k);
    }
    void End(string label)
    {
        if (mage)
        {
            var s=Room.Summon;
            var g=(SummonGear)s.Gear.Target;
            Check(s.Active+s.Bond+s.Burst+s.Ward+s.Blink==0 && commands==g.CommandCount && strikes==g.PetAttackCount &&
                guards==g.GuardCount && combos==g.ComboCount && strikes==petHits,"gear, pet or combat-event mismatch");
        }
        results.WriteLine($"{stage},{Room.EncounterId},{Room.EncounterBranch},{tick},{label},{Room.Hp},{commands},{strikes},{combos},{guards},{bossDeaths},{clears},{game.Echo.Counter},{Book.Wins},{Book.Pieces}");
        Console.WriteLine($"{job} {stage} {label} {tick} ticks hp={Room.Hp} pets={strikes} counters={game.Echo.Counter} wins={Book.Wins}");
    }

    string Snapshot => ProfileCodec.Encode(P);
    string OtherProgress()
    {
        var obj=JsonNode.Parse(Snapshot).AsObject(); obj.Remove("echo");
        return obj.ToJsonString();
    }
    FileStream Lock() => new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None);
    void Leave()
    {
        var old=Room.Summon;
        game.Leave(); controls.Flush();
        Check(game.Walking && game.CanEcho && game.Echo==null && Room==null && game.Service.ActiveAdventures==0 &&
            (!mage || old.Active+old.Bond+old.Ward+old.Burst+old.Blink==0),"withdrawal leaked companion");
    }
    void Interrupted(EchoReceipt win)
    {
        string settled=Snapshot;
        string backup=path+".bak";
        path=Path.GetFullPath(job+"-recovery.json");
        File.Copy(backup,path);
        Load();
        Check(game.Pending && !game.InRoom && !game.EnterEcho(2) && !game.PinEcho("") &&
            Book.Pending.Number==win.Number && Book.Pending.Node==win.Node && Book.Pending.Target==win.Target &&
            Book.Pending.Seed==win.Seed && Book.Pending.Counter==win.Counter,"lost registered receipt");
        using (Lock())
        {
            var locked=Snapshot;
            game.Confirm(); game.Leave();
            Check(game.Pending && locked==Snapshot,"blocked grant changed profile");
        }
        game.Confirm();
        Check(!game.Pending && game.CanEcho && settled==Snapshot,"recovery differs");
    }
    void Challenges()
    {
        string rest=OtherProgress(), initial=Snapshot;
        Begin(3,"withdraw");
        if (mage)
        {
            Frame(key:D); Frame(key:A); Frame(key:S); Frame(key:Z);
            Check(Room.Summon.Active==3 && Room.Summon.Ward>0,"pacts before withdrawal");
        }
        else Frame(key:X);
        Leave();
        Check(initial==Snapshot,"withdrawal paid");
        Begin(0,"defeat");
        if (mage) { Frame(key:A); Frame(key:S); Frame(key:D); }
        while (game.Running && tick<50000) Frame();
        Check(game.Defeated && !game.Pending && bossDeaths+clears==0 && initial==Snapshot,"defeat paid");
        End("defeat");
        Frame(key:R);
        for (int i=0; i<5; ++i)
        {
            int index=i%4;
            Begin(index,"win-"+(i+1),i==0);
            var entry=Snapshot;
            bool phase2=false;
            using (i==1 ? Lock() : null)
            {
                while (game.Running && tick<30000)
                {
                    Pilot(i<4);
                    phase2|=Boss.Phase==2;
                }
                Check(phase2 && !game.Defeated && game.Echo.Victory!=null && bossDeaths==1 && clears==1 &&
                    (!mage || strikes>0) && (i==4 || game.Echo.Counter),"boss fight, phase or counter");
                if (i==1)
                {
                    var receipt=game.Echo.Victory;
                    game.Confirm(); game.Leave(); game.Retry();
                    Check(game.Pending && !game.Cleared && game.InRoom && entry==Snapshot && Book.Pending==null &&
                        game.Echo.Victory==receipt && receipt.Direct,"blocked registration did not freeze win");
                }
            }
            if (i==1) game.Confirm();
            var win=game.Echo.Victory;
            Check(game.Cleared && !game.Pending && Book.Wins==i+1 && Book.Pieces==i+1 && OtherProgress()==rest &&
                (i==0 || Book.Found.SequenceEqual(new[]{EchoPattern.All[1].Item})),"payout or unrelated state changed");
            End("clear");
            string settled=Snapshot;
            game.Tick(default); game.Retry(); game.Confirm();
            Check(game.Walking && game.CanEcho && Room==null && settled==Snapshot,"return after victory");
            if (i==1) Interrupted(win);
            Check(!game.Service.TryCommitAtomic(p=>p.echo.Record(win),out _) &&
                  !game.Service.TryCommitAtomic(p=>p.echo.Grant(win.Number),out _) && settled==Snapshot,"stale settlement");
            Load();
            Check(game.CanEcho && settled==Snapshot,"changed after restart");
        }
        Check(Book.Counters.Count==4 && (!mage || bossPetDeaths>0),"four counters or pet finisher missing");
    }
    void Loadouts()
    {
        const string drive="summoner_drive", recall="summoner_recall", feather="summoner_feather", shelter="summoner_shelter";
        const string whirlwind="swordsman_whirlwind";
        if (!mage || joined)
        {
            Check(game.SetSkill(InputActionId.SkillSlotF,null,mage ? drive : whirlwind),"F binding");
            if (mage) Check(game.SetSkill(InputActionId.SkillSlotG,null,recall) &&
                game.SetSkill(InputActionId.SkillSlotH,null,feather),"G/H bindings");
            Check(keys.Assign(InputActionId.SkillSlotF,K).Changed,"remap");
            Load();
            Begin(0,"slots");
            Frame(key:F);
            string id=mage ? drive : whirlwind;
            Check(Room.GetSkillCooldownMs(id)==0 && Room.EquippedSkillId==null,"old F key triggered");
            if (mage)
            {
                Frame(key:A); Frame(key:S);
                for (int i=0;i<140;++i) Frame(x:1);
            }
            Frame(key:K);
            Check(Room.GetSkillCooldownMs(id)>0 || Room.EquippedSkillId==id,"remapped F did not cast");
            if (mage)
            {
                Frame(key:G); Frame(key:H);
                Check(Room.GetSkillCooldownMs(recall)>0 && Room.GetSkillCooldownMs(feather)>0 && commands==5 &&
                    ((SummonGear)Room.Summon.Gear.Target).CommandCount==5,"three input slots not accepted once each");
            }
            Leave();
            if (mage)
            {
                Check(game.SetSkill(InputActionId.SkillSlotG,recall,shelter),"replace G");
                Load(); Begin(0,"slots-2");
                for (int i=0;i<40;++i) Frame();
                Check(strikes+commands+petHits==0 && Room.GetSkillCooldownMs(feather)==0 &&
                    Room.GetSkillAvailability(recall)==SkillAvailability.NotEquipped,"stale feather or previous slot");
                Frame(key:D); Frame(key:G);
                Check(Room.GetSkillCooldownMs(shelter)>0 && commands==2,"replacement G not cast");
                Leave();
            }
            Console.WriteLine($"PASS {job} slot remap and fresh snapshot after retreat");
        }
        if (!mage) return;
        Begin(0,"gear");
        var build=Room.Build;
        Check(build.chaseHitCooldownRefundMs>0 && build.basicHitMpBonus>0,"missing real gear");
        Frame(key:A); Frame(key:D);
        while (tick<450 && (Math.Abs(Boss.X-Room.X)>88 || Math.Abs(Boss.Y-Room.Y)>15 ||
            Math.Sign(Boss.X-Room.X)!=Room.Facing || Room.HurtMs>0))
            Frame(Math.Sign(Boss.X-Room.X),Math.Sign(Boss.Y-Room.Y));
        Check(tick<450 && Room.Hp>Room.MaxHp*.7f,"failed to approach at high HP");
        float mp=Room.Mp;
        Frame(key:X);
        Check(Room.Mp==mp+8+build.basicHitMpBonus+build.basicHitHighHpBonus,
            $"wrong MP from one hand strike {mp} -> {Room.Mp} ({build.basicHitMpBonus}, {build.basicHitHighHpBonus})");
        Frame(key:A);
        int refund=(int)Math.Round(build.chaseHitCooldownRefundMs/BattleSimulation.TickMs);
        Check(strikes==1 && Room.Summon.FoxCooldown==(int)Math.Round(SummonPact.FoxRest*build.cooldownScale)-refund,
            "pursuit cooldown rebate not applied once");
        int carried=Room.Summon.FoxCooldown;
        var old=Room.Summon;
        Room.SuspendSummons();
        Check(old.Active==0 && Room.Summon.RunId!=old.RunId && Room.Summon.Gear.Target!=old.Gear.Target &&
            Room.Summon.FoxCooldown==carried && Room.Summon.Active==0,"focus restored old run or reset cooldown");
        Leave();
        Check(game.Service.SwitchPreset("build_b").Ok,"change preset");
        Load(); Begin(0,"gear-2");
        Check(Room.Build.chaseHitCooldownRefundMs==0 && Room.Build.basicHitHighHpBonus==0 &&
            Room.Build.attackScale<build.attackScale,"previous preset carried over");
        Leave();
        Check(Book.Wins==5 && Book.Pieces==5,"withdrawal paid");
        Console.WriteLine($"PASS {job} gear MP and pursuit refund, suspend, preset swap");
    }
    void DoorPilot()
    {
        // Reusable by J43 / G09: the same controls expressed directly as CombatCommand.
        var copy=Path.GetFullPath(job+"-door.json");
        File.Copy(path,copy);
        var d=new Campaign(config,copy,job);
        for (int i=0; i<4; ++i)
        {
            Check(d.EnterEcho(i),"door driver entry");
            var ai=new EchoPilot();
            for (int t=0; d.Running && t<30000; ++t) d.Tick(ai.Read(d,t));
            Check(d.Cleared && d.P.echo.Wins==6+i,"door driver defeat or lock: "+i);
            d.Confirm();
        }
        if (mage)
        {
            d.P.unlockedSkills.Remove("summoner_basic");
            Check(!d.EnterEcho(0) && d.Walking && d.Battle==null && d.Service.ActiveAdventures==0,"invalid seat entered");
        }
        Console.WriteLine($"PASS {job} EchoPilot.Read() 4/4 doors");
    }
    void Run()
    {
        if (replay) tape=new Queue<string>(File.ReadLines("../record/"+job+"-frames.csv").Skip(1));
        using (frames=new StreamWriter(job+"-frames.csv"))
        using (events=new StreamWriter(job+"-events.csv"))
        using (results=new StreamWriter(job+"-results.csv"))
        {
            frames.WriteLine("stage,tick,x,y,key");
            events.WriteLine("stage,tick,event,source,target,detail,amount,command,pet,attack");
            results.WriteLine("stage,node,branch,ticks,result,hp,commands,petHits,combos,guards,bossDeaths,clears,counter,wins,pieces");
            Seed(); Challenges(); DoorPilot(); Loadouts();
            Check(tape==null || tape.Count==0,"frames left over");
            Console.WriteLine($"PASS {job} checks={assertions} ticks={total} petFinishers={bossPetDeaths} runs={runs.Count} registrationLock=ok grantLock=ok replayReceipt=blocked");
        }
    }
}
