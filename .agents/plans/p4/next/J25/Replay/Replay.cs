using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Input
{
    // Only the physical key state is synthetic. Edges are computed from successive held sets.
    internal static class UnityKeyboardAdapter
    {
        static readonly HashSet<InputKey> previous = new(), held = new();
        internal static void Set(int x, int y, InputKey button)
        {
            previous.Clear(); previous.UnionWith(held); held.Clear();
            if (x != 0) held.Add(x > 0 ? RightArrow : LeftArrow);
            if (y != 0) held.Add(y > 0 ? DownArrow : UpArrow);
            if (button != None) held.Add(button);
        }
        internal static bool IsDown(InputKey key) => held.Contains(key) && !previous.Contains(key);
        internal static bool IsHeld(InputKey key) => held.Contains(key);
        internal static InputKey FromKeyCode(object unused) => throw new NotSupportedException();
    }
}

internal sealed partial class Replay
{
    static CombatConfig cfg;
    static StreamWriter frames, events, rooms, journey, results, mechanics, skills;
    static Queue<string> tape;
    static string stage;
    static StreamWriter Csv(string name, string columns)
    {
        var file = new StreamWriter(name+".csv");
        file.WriteLine(columns);
        return file;
    }
    static int Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("../Campaign.json"),
            new JsonSerializerOptions {IncludeFields=true});
        if (args[0]=="play") tape=new Queue<string>(File.ReadLines("../record/frames.csv").Skip(1));
        stage=args[1];
        using (frames=Csv("frames","route,room,attempt,tick,x,y,key"))
        using (events=Csv("events","route,room,attempt,tick,event,source,target,detail,command,pet,attack,amount"))
        using (mechanics=Csv("mechanics","route,room,attempt,tick,milestone,x,y,bossX,bossY,bossHp,phase,core,detail"))
        using (skills=Csv("skills","route,room,level,tick,action,slot,skill,detail"))
        using (rooms=Csv("rooms","route,room,branch,attempt,level,ticks,hp,commands,petHits,combos,petKills,interrupts,bells,phase2,deaths,clears,run,result"))
        using (journey=Csv("journey","route,step,level,xp,battles,claims,added,reloads,summit"))
        using (results=Csv("results","route,forks,seed,level,xp,battles,claims,reloads,retries,commands,petHits,combos,petKills,interrupts,bells,phase2,lockRetry,result"))
        {
            try
            {
                foreach (var job in new[]{"swordsman","summoner"})
                foreach (var way in new[]{"standard","bridge","clock"}) new Replay(job,way).Journey();
                if (tape?.Count>0) throw new Exception("unused input");
                return 0;
            }
            catch(Exception ex) { Console.Error.WriteLine(ex); return 1; }
        }
    }

    readonly string job, route, id, path, forks;
    readonly bool mage;
    Campaign game;
    CampaignControls controls;
    GameProfile P => game.P;
    int XP => cfg.progression.Where(r=>r.level<P.level).Sum(r=>r.expToNext)+P.experience;
    string Snapshot => ProfileCodec.Encode(P);
    string Receipt => Snapshot+File.ReadAllText(path)+(File.Exists(path+".bak") ? File.ReadAllText(path+".bak") : "");
    BattleSimulation B => game.Battle;
    CombatEnemy Boss => B.Enemies.SingleOrDefault(e=>e.Definition.kind=="boss");
    int reloads,battles,commands,hits,combos,kills,cuts,rings,phases,retries,locks;
    int tick,orders,strikes,rallies,petKills,interrupts,bells,phase2,clears,level;
    float lostHp,reported;
    string attempt,node;
    readonly HashSet<string> dead=new();
    readonly HashSet<long> runs=new();
    readonly HashSet<SummonGear> observers=new();
    readonly HashSet<(long,long,long)> attacks=new();
    readonly Queue<(string source,string kind,float damage,bool group)> pendingHits=new();

    Replay(string job,string route)
    {
        this.job=job; this.route=route; mage=job=="summoner";
        id=job+"-"+route; path=Path.GetFullPath(id+".json");
        forks=route=="standard"?"AAA":route=="bridge"?"BBB":"ABA";
    }
    void Check(bool ok,string reason)
    {
        if (!ok) throw new Exception($"{id} {node} {attempt} t={tick}: {reason}; {game?.Message}; pos={B?.X},{B?.Y}; hp={B?.Hp}; mp={B?.Mp}");
    }
    void Load()
    {
        string before=game==null ? null : Snapshot;
        var reopened = new Campaign(cfg,path,job);
        Check(reopened.P.classId==job && (before==null || ProfileCodec.Encode(reopened.P)==before),"reload mismatch");
        if (before!=null) ++reloads;
        // Bridge keeps its original session all the way. Its separate reader never issues a write.
        if(before!=null && route=="bridge") return;
        game=reopened;
        controls=new CampaignControls(game,new InputRouter(new InputSettingsStore(Path.GetFullPath(id+"-keys.json"))));
        UnityKeyboardAdapter.Set(0,0,None);
        game.Signal=Signal;
    }
    void Milestone(string name,string detail="")
    {
        var e=Boss;
        mechanics.WriteLine($"{id},{node},{attempt},{tick},{name},{B.X},{B.Y},{e?.X},{e?.Y},{e?.Health},{e?.Phase},{B.CourtCoreOpen},{detail}");
    }
    void Signal(CombatEvent e)
    {
        events.WriteLine($"{id},{node},{attempt},{tick},{e.Type},{e.SourceId},{e.TargetId},{e.Detail},,,,{e.Damage}");
        if(e.Type==CombatEventType.Interrupted)
        {
            if(e.SourceId=="world.bell") ++bells;
            if(e.SourceId=="player" && e.TargetId==Boss?.InstanceId && e.Detail!=null)
            {
                if(e.Detail!="rift_rebound" && e.Detail!="court_echo") ++interrupts;
                Milestone("interrupt",e.Detail);
            }
        }
        if(e.Type==CombatEventType.Hit || e.Type==CombatEventType.WallStunned) reported+=e.Damage;
        if(e.Type==CombatEventType.Hit && e.SourceId?.StartsWith("pet.")==true)
        {
            Check(mage && pendingHits.Count>0,"duplicate hit");
            var h=pendingHits.Dequeue();
            Check((h.source,h.kind,h.damage)==(e.SourceId,e.Detail,e.Damage) &&
                (h.group?e.TargetId==null:B.Enemies.Any(a=>a.InstanceId==e.TargetId)),"stale pet hit");
        }
        if(e.Type==CombatEventType.EnteredPhase && e.SourceId==Boss?.InstanceId)
        { Check(phase2==0,"double phase"); phase2=tick; Milestone("phase2"); }
        if(e.Type==CombatEventType.EnemyDied)
        {
            Check(e.SourceId=="player" && dead.Add(e.TargetId) && B.Enemies.Any(a=>a.InstanceId==e.TargetId && !a.IsAlive),"invalid death owner");
            if(e.Detail is "summon.hit.mist" or "summon.hit.ember" or "summon.hit.stone") ++petKills;
        }
        if(e.Type==CombatEventType.RoomCleared) ++clears;
    }
    void OnSummon(SummonEvent e)
    {
        Check(e.RunId==B.Summon.RunId,"stale pact");
        if(e.Kind.StartsWith("summon.command.")) Check(e.CommandSequence==++orders,"command sequence");
        if(e.Kind.StartsWith("summon.hit.") && e.PetInstanceId!=0)
        {
            Check(e.Amount>0 && e.CommandSequence>0 && e.CommandSequence<=orders && e.AttackSequence>0 &&
                attacks.Add((e.RunId,e.PetInstanceId,e.AttackSequence)),"duplicate attack");
            pendingHits.Enqueue(($"pet.{e.Kind.Split('.').Last()}.{e.PetInstanceId}",e.Kind,e.Amount,e.Outcome is "drive" or "feather"));
            ++strikes;
        }
        if(e.Kind=="summon.combo.success") ++rallies;
        SkillEvent(e);
        events.WriteLine($"{id},{node},{attempt},{tick},{e.Kind},,,{e.Outcome},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.Amount}");
    }
    void Begin(string label)
    {
        UnityKeyboardAdapter.Set(0,0,None);
        attempt=label;
        orders=strikes=rallies=petKills=interrupts=bells=phase2=clears=tick=0;
        level=P.level;
        dead.Clear();
        Check(game.Running && B.EncounterId==node && B.ElapsedMs==0 && B.Hp==B.MaxHp && B.Mp==B.MaxMp &&
            mage==(B.Summon!=null),"entry");
        if(node[1]>'1' && (node.EndsWith("03")||node.EndsWith("04")))
            Check(B.EncounterBranch==node.Substring(0,3)+forks[node[1]-'2'],"lost branch");
        ResetMechanics();
        if(!mage) return;
        var s=B.Summon;
        Check(s.Gear?.Target is SummonGear g && observers.Add(g) && runs.Add(s.RunId) &&
            g.CommandCount+g.PetAttackCount+g.GuardCount+g.ComboCount==0 && s.Sequence==0 &&
            s.Active+s.Ward+s.Blink+s.Bond+s.Burst==0 && pendingHits.Count==0 &&
            s.FoxCooldown+s.OwlCooldown+s.StoneCooldown+s.WardCooldown+s.BlinkCooldown==0,"stale state");
#if FULL
        Check(s.Feather+s.Recall+s.Shelter+s.ChoiceTimers.Sum()==0 && s.FeatherCommand==0 &&
            s.FeatherX==0 && s.FeatherY==0,"stale slot");
#endif
        if(label!="retry") B.SummonSignal+=OnSummon;
    }
    void End(bool won)
    {
        string outcome=won?"first":"defeated";
        rooms.WriteLine($"{id},{node},{B.EncounterBranch},{attempt},{level},{tick},{B.Hp},{orders},{strikes},{rallies},{petKills},{interrupts},{bells},{phase2},{dead.Count},{clears},{B.Summon?.RunId},{outcome}");
        if(mage)
        {
            var s=B.Summon;
            Check(s.Active+s.Bond+s.Ward+s.Burst+s.Blink==0 && pendingHits.Count==0,"pact leaked");
#if FULL
            Check(s.Feather+s.Recall+s.Shelter==0 && s.FeatherCommand==0 && s.FeatherX==0 && s.FeatherY==0,"choice leaked");
#endif
            var g=(SummonGear)s.Gear.Target;
            Check(g.CommandCount==orders && g.PetAttackCount==strikes && g.ComboCount==rallies,"gear mismatch");
        }
        if(!won) return;
        ++battles;
        commands+=orders; hits+=strikes; combos+=rallies; kills+=petKills; cuts+=interrupts; rings+=bells;
        if (phase2>0) ++phases;
    }
    void Frame(int x=0,int y=0,InputKey key=None)
    {
        string prefix=$"{id},{node},{attempt},{++tick},";
        if(tape!=null)
        {
            var line=tape.Dequeue();
            Check(line.StartsWith(prefix),"wrong tape row "+line);
            var f=line.Substring(prefix.Length).Split(',');
            x=int.Parse(f[0]); y=int.Parse(f[1]); key=Enum.Parse<InputKey>(f[2]);
        }
        frames.WriteLine($"{prefix}{x},{y},{key}");
        UnityKeyboardAdapter.Set(x,y,key);
        bool bell=game.First.BellAvailable;
        bool combat=mage && game.Running;
        reported=0;
        if(combat) lostHp=B.Enemies.Sum(e=>e.Health);
        controls.Frame(CombatFrameClock.TickMs);
        if(combat)
        {
            lostHp-=B.Enemies.Sum(e=>e.Health);
            Check(pendingHits.Count==0 && Math.Abs(lostHp-reported)<.002f,$"HP delta {lostHp} / hit {reported}");
        }
        if(bell && !game.First.BellAvailable && game.Running)
            Check(key==Z && (!mage || B.Summon.Ward==0),"bell/ward collision");
    }
    bool ClockBoss => route=="clock" && node=="C1-04";
    void Defeat()
    {
        string before=Receipt;
        if(mage)
        {
            Frame(key:D); Frame(key:A); Frame(key:S);
            Check(B.Summon.Active==3 && B.Mp<B.MaxMp,"no pact");
        }
        while(game.Running && tick<30000) Frame();
        Check(game.Defeated && !game.Pending && dead.Count+clears+bells==0 && before==Receipt,"idle advanced");
        End(false);
        Frame(key:R);
        Check(game.Running && before==Receipt && game.First.BellAvailable==ClockBoss,"retry state");
        ++retries;
    }
    void Run()
    {
        while(game.Running && tick<20000)
        {
            bool open=B.CourtCoreOpen;
            float health=B.CourtKeeper?.Health??0;
            if(tape==null) Pilot(); else Frame();
            Observe(open,health);
        }
        Check(tick<20000 && !game.Defeated,"pilot lost or stalled");
    }
    void Fight()
    {
#if FULL
        if(TestChoices && node=="C4-02")
        {
            Begin("withdraw");
            string old=Receipt;
            Frame(key:S); Frame(key:H);
            var s=B.Summon;
            Check(s.Feather==36 && s.FeatherCommand>0 && s.FeatherX>0,"no delayed target");
            skills.WriteLine($"{id},{node},{level},{tick},withdraw,H,feather,{s.FeatherX}:{s.FeatherY}");
            rooms.WriteLine($"{id},{node},{B.EncounterBranch},{attempt},{level},{tick},{B.Hp},{orders},{strikes},{rallies},{petKills},{interrupts},{bells},{phase2},{dead.Count},{clears},{s.RunId},withdraw");
            game.Leave();
            Check(game.Walking && old==Receipt && s.Active+s.Feather==0 && s.FeatherCommand==0 &&
                s.FeatherX==0 && s.FeatherY==0,"stale target after exit");
            Check(game.OpenSite("gate") && game.Objective.StartsWith(node+" "),"lost room");
            game.PickSiteRow(0);
        }
#endif
        if (node=="C1-01")
        {
            Check(game.Trail.Active,"no approach");
            for(int i=0;i<500 && game.Trail.Near!=TrailStop.Stone;++i) game.Trail.Move(1,0);
            Check(game.Trail.Near==TrailStop.Stone,"stone unreachable");
            game.UseTrailStop();
        }
        if(node.EndsWith("04")) { Begin("idle"); Defeat(); Begin("retry"); }
        else Begin("main");
        if(node=="C4-04")
        {
            string before=Receipt;
            using(new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            {
                Run();
                Check(game.Pending && Receipt==before,"write lock ignored");
                game.Confirm();
                Check(game.Pending && Receipt==before,"paid while locked");
            }
            game.Confirm();
            ++locks;
        }
        else Run();
        Check(game.Cleared && !game.Pending && clears==1 && dead.Count==B.Enemies.Count() &&
            bells==(ClockBoss?1:0) && !game.First.UseBell(),"first clear");
        Check(!mage || strikes>0,"no pet hit");
        End(true);
        ValidateMechanics();
        string after=Receipt;
        game.Confirm();
        Check(game.Walking && P.world.worldFlags.Contains("clear:"+node) && Receipt==after,"exit paid twice");
    }
    void Journey()
    {
        Console.WriteLine("START "+id);
        Load();
        Check(P.level==1 && XP==0 && P.encounterCounter==0 && P.claimedRewards.Count==0 &&
            P.inventory.Single().itemId==(mage?"worn_staff":"worn_sword"),"start");
        var required=CampaignTables.Ledger.Where(r=>r.Required==1).ToArray();
        int[] levels={10,20,35,50}, xp={1880,17043,44236,76433};
        int goal=stage=="j23" && mage ? 9 : 36;
        while(P.claimedRewards.Count<goal)
        {
            int prev=P.claimedRewards.Count;
            bool survey=prev==2 && route!="standard";
            if(survey)
            {
                Check(game.OpenSite(route) && game.SiteRoutes && game.Objective.StartsWith("返回"),"repair review");
                game.PickSiteRow(1);
                Load();
                Check(P.world.landmarkChoice==route && XP==150,"repair");
            }
            Prepare();
            Check(game.Walking && game.OpenSite("gate") && game.SiteRoutes,"gate");
            string title=game.Objective;
            node=title.Split(' ')[0];
            bool fight=title.Contains("出发");
            int index=0;
            if(title.Contains("选路"))
            {
                node=node.Substring(0,3)+forks[node[1]-'2'];
                index=game.Options.FindIndex(o=>o.name.StartsWith(node+" "));
                Check(index>=0,"branch unavailable");
            }
            game.PickSiteRow(index);
            if(fight) Fight();
            int next=prev+(survey?4:1);
            Check(game.Walking && !game.Pending && !game.Ended && P.claimedRewards.Count==next &&
                required.Take(next).All(r=>P.claimedRewards.Contains(r.RewardId)) &&
                P.encounterCounter==battles && XP==required.Take(next).Sum(r=>r.XP),"incorrect settlement "+next);
            Load();
            bool ready=game.ReadSummit().Ready;
            Check(ready==(next==36),"summit gate");
            journey.WriteLine($"{id},{next},{P.level},{XP},{battles},{P.claimedRewards.Count},"+
                string.Join("|",required.Skip(prev).Take(next-prev).Select(r=>r.RewardId))+$",{reloads},{ready}");
            if(next%9==0)
            {
                int c=next/9;
                Check(P.level==levels[c-1] && XP==xp[c-1] && battles==4*c-(route=="standard"?0:2),"chapter close");
                if(c<4 && next<goal) Check(game.Options.Any(o=>o.name.StartsWith($"C{c+1}-01 ")),"no next chapter");
            }
        }
        Check(new[]{"C1-02","C1-03"}.All(k=>P.world.worldFlags.Contains("clear:"+k)==(route=="standard")),"backfill counted as fight");
        if(goal==36)
            Check(retries==4 && locks==1 && phases==4 && rings==(route=="clock"?1:0) &&
                Enumerable.Range(2,3).All(c=>P.world.worldFlags.Contains($"choice:C{c}-{forks[c-2]}")) &&
                (!mage || kills>0 && combos>0),"final state");
        if(TestChoices) Check(chosen==4 && cast.Count==4 && sweeps.Count==2,"four choices");
        results.WriteLine($"{id},{forks},{P.seed},{P.level},{XP},{battles},{P.claimedRewards.Count},{reloads},{retries},{commands},{hits},{combos},{kills},{cuts},{rings},{phases},{locks},PASS");
        Console.WriteLine("PASS "+id+" Lv"+P.level);
    }
}
