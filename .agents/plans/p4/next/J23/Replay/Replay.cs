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

internal sealed class Replay
{
    static CombatConfig cfg;
    static StreamWriter frames, events, rooms, ledger, results;
    static Queue<string> tape;
    static StreamWriter Csv(string file, string header)
    {
        var stream = new StreamWriter(file) { AutoFlush = true };
        stream.WriteLine(header);
        return stream;
    }

    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("../Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        if (args.Single() == "play") tape = new Queue<string>(File.ReadLines("../record/frames.csv").Skip(1));
        using (frames = Csv("frames.csv", "route,encounter,case,tick,x,y,key"))
        using (events = Csv("events.csv", "route,encounter,case,tick,event,source,target,detail,sequence,pet,attack,amount"))
        using (rooms = Csv("rooms.csv", "route,encounter,case,ticks,hp,actions,petHits,combos,bells,wall,deaths,clears,result"))
        using (ledger = Csv("ledger.csv", "route,stage,level,xp,claims,clears,inventory,added"))
        using (results = Csv("results.csv", "route,seed,level,xp,clears,claims,reloads,commands,hits,combos,bells,retries,rescueXP,C2,result"))
        {
            foreach (var job in new[]{"summoner", "swordsman"})
            foreach (var way in new[]{"standard", "bridge", "clock"}) new Replay(job,way).Journey();
            if (tape?.Count > 0) throw new Exception("unconsumed replay inputs");
        }
    }

    readonly string job, route, id, path;
    readonly bool mage;
    Campaign game;
    CampaignControls controls;
    GameProfile P => game.P;
    int XP => cfg.progression.Where(r=>r.level<P.level).Sum(r=>r.expToNext)+P.experience;
    string Snapshot => ProfileCodec.Encode(P);
    string Receipt => Snapshot + File.ReadAllText(path) + (File.Exists(path+".bak") ? File.ReadAllText(path+".bak") : "");
    BattleSimulation Btl => game.Battle;
    int reloads, battles, commands, hits, combos, rings, retries;
    int tick, orders, strikes, rallies, bells, walls, deaths, clears;
    string action, node;
    Replay(string job, string route)
    {
        this.job=job; this.route=route; mage=job=="summoner";
        id=job+"-"+route; path=Path.GetFullPath(id+".json");
    }
    void Check(bool ok, string message)
    {
        if (!ok) throw new Exception($"{id} {node} {action} t={tick}: {message}; {game?.Message}");
    }
    void Load()
    {
        var old = game == null ? null : Snapshot;
        game = new Campaign(cfg,path,job);
        Check(P.classId==job && (old==null || Snapshot==old),"profile changed on load");
        if (old!=null) ++reloads;
        controls = new CampaignControls(game,new InputRouter(new InputSettingsStore(Path.GetFullPath(id+"-keys.json"))));
        UnityKeyboardAdapter.Set(0,0,None);
        game.Signal = e => {
            if (e.Type==CombatEventType.Interrupted && e.SourceId=="world.bell") ++bells;
            if (e.Type==CombatEventType.WallStunned && e.Detail=="gate_wall_charge") ++walls;
            if (e.Type==CombatEventType.EnemyDied) ++deaths;
            if (e.Type==CombatEventType.RoomCleared) ++clears;
            events.WriteLine($"{id},{node},{action},{tick},{e.Type},{e.SourceId},{e.TargetId},{e.Detail},,,,{e.Damage}");
        };
    }
    readonly HashSet<long> runs = new();
    readonly HashSet<SummonGear> observers = new();
    void Begin(string label, bool retry=false)
    {
        UnityKeyboardAdapter.Set(0,0,None); // Town selection/retry closes; release prior attempt's last key.
        action=label;
        orders=strikes=rallies=bells=walls=deaths=clears=tick=0;
        Check(game.Running && Btl.EncounterId==node && Btl.ElapsedMs==0,"entry");
        Check(mage==(Btl.Summon!=null) && Btl.Hp==Btl.MaxHp && Btl.Mp==Btl.MaxMp,"class or hp/mp");
        if (!mage) return;
        var s=Btl.Summon;
        Check(s.Gear?.Target is SummonGear gear && observers.Add(gear) &&
            gear.CommandCount+gear.PetAttackCount+gear.GuardCount+gear.ComboCount==0 &&
            runs.Add(s.RunId) && s.Sequence==0 && s.Active+s.Ward+s.Blink+s.Bond+s.Burst==0 &&
            s.FoxCooldown+s.OwlCooldown+s.StoneCooldown+s.WardCooldown+s.BlinkCooldown==0,"stale pact");
        if (!retry) Btl.SummonSignal += OnSummon;
    }
    void OnSummon(SummonEvent e)
    {
        Check(e.RunId==Btl.Summon.RunId,"stale event");
        if (e.Kind.StartsWith("summon.command.")) Check(e.CommandSequence==++orders,"command serial");
        if (e.Kind.StartsWith("summon.hit.") && e.PetInstanceId!=0) ++strikes;
        if (e.Kind=="summon.combo.success") ++rallies;
        events.WriteLine($"{id},{node},{action},{tick},{e.Kind},,,{e.Outcome},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.Amount}");
    }
    void Frame(int x, int y, InputKey key)
    {
        string prefix=$"{id},{node},{action},{++tick},";
        if (tape!=null)
        {
            var line=tape.Dequeue();
            Check(line.StartsWith(prefix),"unexpected input: "+line);
            var fields=line.Substring(prefix.Length).Split(',');
            x=int.Parse(fields[0]); y=int.Parse(fields[1]); key=Enum.Parse<InputKey>(fields[2]);
        }
        frames.WriteLine($"{prefix}{x},{y},{key}");
        UnityKeyboardAdapter.Set(x,y,key);
        bool bell=game.First.BellAvailable;
        controls.Frame(CombatFrameClock.TickMs);
        if (bell && !game.First.BellAvailable && game.Running)
            Check(key==Z && (!mage || Btl.Summon.Ward==0),"bell/ward collision");
    }
    void End(string result)
    {
        rooms.WriteLine($"{id},{node},{action},{tick},{Btl.Hp},{orders},{strikes},{rallies},{bells},{walls},{deaths},{clears},{result}");
        Check(!mage || Btl.Summon.Active+Btl.Summon.Bond+Btl.Summon.Ward+Btl.Summon.Burst==0,"pact leaked");
        if (mage)
        {
            var gear=(SummonGear)Btl.Summon.Gear.Target;
            Check(orders==gear.CommandCount && strikes==gear.PetAttackCount && rallies==gear.ComboCount,"equipment ledger mismatch");
        }
        if (result=="first") { commands+=orders; hits+=strikes; combos+=rallies; rings+=bells; }
    }
    void Defeat()
    {
        string before=Receipt;
        if (mage)
        {
            Frame(0,0,D); Frame(0,0,A); Frame(0,0,S);
            Check(Btl.Summon.Active==3 && Btl.Mp<Btl.MaxMp,"no pact before idle");
        }
        while (game.Running && tick<20000) Frame(0,0,None);
        Check(game.Defeated && !game.Pending && deaths+clears+walls+bells==0 && Receipt==before,"idle advanced");
        End("defeated");
        Frame(0,0,R);
        Check(Receipt==before && game.First.BellAvailable==(route=="clock"),"retry changed save/bell");
        ++retries;
    }
    void Pilot(bool rescue)
    {
        var b=Btl;
        var e=b.Enemies.FirstOrDefault(a=>a.IsAlive);
        if (e==null) { Frame(0,0,None); return; }
        bool boss=node=="C1-04";
        int face=Math.Sign(e.X-b.X),depth=Math.Abs(e.Y-b.Y)>12?Math.Sign(e.Y-b.Y):0;
        float dx=Math.Abs(e.X-b.X),dy=Math.Abs(e.Y-b.Y);
        int walk=dx>62 || face!=b.Facing ? face : 0;
        if (boss && rescue && e.Phase>=2)
        {
            Frame(e.X>BattleSimulation.Width/2?1:-1,
                e.IsWarning||e.IsAttacking ? (e.Y>480?-1:1) : Math.Sign(e.Y-b.Y),None);
            return;
        }
        if (game.First.BellAvailable && !rescue && e.CurrentAttack!=null && (e.IsWarning||e.IsAttacking))
        { Frame(walk,depth,Z); return; }
        if (!mage)
        {
            bool near=dx<=65+e.Radius && dy<25;
            bool cut=b.Action==CombatAction.None && b.HurtMs<=0 && b.BreakCooldownMs<=0 && b.Mp>=25 &&
                e.IsInterruptible && e.StateDurationMs-e.StateMs>370;
            Frame(near || dx>52?face:0,depth,near && cut?S:near && tick%7==0?X:None);
            return;
        }
        var s=b.Summon;
        InputKey key=None;
        bool nearHand=dx<=115 && dy<23;
        if (!s.IsActive(2)) key=D;
        else if (!s.IsActive(0)) key=A;
        else if (!boss && !s.IsActive(1) && dx<600 && dy<80) key=S;
        else if (!boss && s.FoxCooldown==0 && dx<=300 && dy<=40) key=A;
        else if (s.Bond==100 && s.Active>0 && dx<=600 && dy<=70) key=X;
        else if (nearHand && s.StoneCooldown==0 && s.Bond<100) key=D;
        else if (nearHand && s.Hand==0 && tick%5==0 && s.Bond<(boss?80:100)) key=X;
        else if (!game.First.BellAvailable && s.WardCooldown==0 && e.IsWarning && e.StateDurationMs-e.StateMs<100) key=Z;
        if (key!=X && UnityKeyboardAdapter.IsHeld(key)) key=None;
        Frame(walk,depth,key);
    }
    void Enter(string room, bool visit=false)
    {
        node=room;
        Check(game.OpenSite(visit ? "cracked_wall" : "gate"),"site entry");
        game.PickSiteRow(visit?1:0);
        if (node=="C1-01")
        {
            Check(game.Trail.Active,"missing approach");
            for(int i=0; i<500 && game.Trail.Near!=TrailStop.Stone; ++i) game.Trail.Move(1,0);
            game.UseTrailStop();
        }
        Check(game.Running && Btl.EncounterId==node,"entry failed");
    }
    void Run(bool rescue=false)
    {
        while (game.Running && tick<12000)
        {
            if (tape==null) Pilot(rescue && !game.First.HiddenEventResolved);
            else Frame(0,0,None);
        }
        Check(tick<12000 && !game.Defeated,"pilot lost or stalled");
    }
    void Fight(string room)
    {
        Enter(room);
        if (room=="C1-04") { Begin("idle"); Defeat(); Begin("retry",true); }
        else Begin("main");
        Run();
        Check(game.Cleared && !game.Pending && clears==1 && deaths==Btl.Enemies.Count() && walls==0 &&
            bells==(room=="C1-04" && route=="clock" ? 1:0) && !game.First.UseBell(),"first clear");
        Check(!mage || strikes>0 && (room!="C1-04" || rallies==1),"missing pet hit or combo");
        End("first"); ++battles;
        game.Confirm();
        Check(game.Walking && P.world.worldFlags.Contains("clear:"+room),"exit");
    }
    void Visit()
    {
        string before=Receipt;
        Enter("C1-04",true); Begin("repeat"); Run();
        Check(game.Cleared && !game.Pending && clears==1 && walls==0 && Receipt==before,"repeat paid");
        End("repeat"); game.Confirm();
        Check(Receipt==before && game.CanRevisitTower,"lost rescue");
        Enter("C1-04",true); Begin("rescue");
        using (new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
        {
            Run(true);
            Check(game.Pending && !game.First.HiddenEventResolved && Receipt==before,"locked settlement");
            game.Confirm();
            Check(game.Pending && Receipt==before,"locked retry");
        }
        game.Confirm();
        Check(!game.Pending && game.First.HiddenEventResolved && walls==1 && bells==0 && XP==1960 &&
            P.claimedRewards.Count==10 && P.claimedRewards.Contains("c1_h01_lamplighter") && game.TownVisualState.AllLit,
            "rescue");
        string after=Receipt;
        Check(!game.First.RetryReward(out _) && Receipt==after,"stale settlement");
        Run();
        Check(game.Cleared && clears==1 && Receipt==after,"rescue clear paid twice");
        End("rescue"); game.Confirm();
        Load();
        Check(!game.CanRevisitTower && !game.OpenSite("cracked_wall") && game.TownVisualState.LamplighterRescued &&
            Receipt==after && P.encounterCounter==battles,"rescue persistence");
        ledger.WriteLine($"{id},rescue,{P.level},{XP},{P.claimedRewards.Count},{battles},{P.inventory.Count},c1_h01_lamplighter");
    }
    void Gates()
    {
        bool c2=game.Options.Any(o=>o.name.StartsWith("C2-01 "));
        Check(game.FirstChapterOnly==mage && c2!=mage,"C2 offer");
        if(!mage) return;
        var before=Receipt;
        var graph=new ChapterGraph(CampaignTables.Regions,CampaignTables.Nodes,CampaignTables.Ledger.Select(r=>
            new RewardLink{RewardId=r.RewardId,Trigger=r.Trigger}).ToArray());
        var blocked=graph.Read(P);
        Check(blocked.Main.Count+blocked.Side.Count==0 && blocked.LockedReason==CharacterClassCatalog.ChapterLimit,"route graph");
        Check(!game.Options.Any(o=>new[]{"C2-","C3-","C4-"}.Any(p=>o.name.StartsWith(p))) &&
            Enumerable.Range(2,3).All(n=>ChapterBattle.Start(game.Service,$"C{n}-01",null)==null) &&
            !game.StartSoloTrial() && !game.CanEcho && Enumerable.Range(0,4).All(i=>!game.EnterEcho(i)) &&
            game.Walking && !game.InRoom && Receipt==before,"unauthorized route");
    }
    void Journey()
    {
        Console.WriteLine("START "+id);
        Load();
        Check(P.level==1 && XP==0 && P.encounterCounter==0 && P.claimedRewards.Count==0 &&
            P.inventory.Single().itemId==(mage?"worn_staff":"worn_sword"),"start");
        ledger.WriteLine($"{id},fresh,1,0,0,0,1,");
        var rows=CampaignTables.Routes.Where(r=>r.Route==route).OrderBy(r=>r.Step).ToArray();
        int[] xp={60,150,270,420,610,840,1180,1460,1880};
        for (int i=0;i<9;)
        {
            int start=i;
            bool survey=i==2 && route!="standard";
            if(survey)
            {
                Check(game.OpenSite(route) && game.SiteRoutes && game.Objective.StartsWith("返回"),"repair review");
                game.PickSiteRow(1);
                Load();
                Check(P.world.landmarkChoice==route && XP==150,"repair");
            }
            var row=rows[i];
            if (row.Trigger.StartsWith("clear:")) Fight(row.Trigger.Substring(6));
            else
            {
                Check(game.OpenSite("notice_board") && game.SiteCount>=2,"board");
                game.PickSiteRow(1);
            }
            i+=survey?4:1;
            Check(game.Walking && P.claimedRewards.Count==i && rows.Take(i).All(r=>P.claimedRewards.Contains(r.RewardId)) &&
                XP==xp[i-1] && P.encounterCounter==battles && !game.TownVisualState.AllLit,"ledger "+i);
            Load();
            ledger.WriteLine($"{id},{row.Trigger},{P.level},{XP},{i},{battles},{P.inventory.Count},"+
                string.Join("|",rows.Skip(start).Take(i-start).Select(r=>r.RewardId)));
        }
        Check(P.level==10 && XP==1880 && P.claimedRewards.Count==9 && game.TownVisualState.GateLit &&
            battles==(route=="standard"?4:2) && new[]{"C1-02","C1-03"}.All(k=>P.world.worldFlags.Contains("clear:"+k)==(route=="standard")),"chapter close");
        Gates(); Visit(); Gates();
        results.WriteLine($"{id},{P.seed},10,1880,{battles},9,{reloads},{commands},{hits},{combos},{rings},{retries},{XP-1880},{(mage?"closed":"offered")},PASS");
        Console.WriteLine("PASS "+id);
    }
}
