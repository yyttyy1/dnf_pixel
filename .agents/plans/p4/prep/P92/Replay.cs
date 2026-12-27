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
using static DnfPixel.Input.InputKey;

// Console fixture, never installed. The J25 policy calls Frame; the J30 keyboard boundary
// exposes a single button plus two held axes to the candidate's real InputRouter.
internal sealed partial class Replay
{
    static readonly JsonSerializerOptions Json=new(){IncludeFields=true};
    static readonly CombatConfig Config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Project/Assets/Data/Campaign.json"),Json);
    static readonly byte[] Broken=TownCanvas.Bytes("broken"), Repaired=TownCanvas.Bytes("repaired");
    static string mode;
    static StreamWriter fights, log;
    static StreamWriter FileOf(string name,string header)
    {
        var f=new StreamWriter(mode+"-"+name+".csv"){NewLine="\n",AutoFlush=true}; f.WriteLine(header); return f;
    }
    static void Main(string[] args)
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        mode=args[0];
        if(!ManaRules.Light || ManaRules.BreakCost!=10) throw new Exception("expected P94_LIGHT");
        using(fights=FileOf("rooms","job,lane,sample,node,variation,level,ticks,edges,warning,interrupt,blocked,hurt,cart,ore,hpMax,hpEnd,mpMin,mpEnd,phase2,rearDown,firstWarn,counter,result"))
        using(log=FileOf("walk","job,lane,activity,label,walkTicks,menuActions,chars,choices,claims,wins"))
        foreach(var job in new[]{"swordsman","summoner"}) foreach(var lane in new[]{"A","B"})
        {
            var run=new Replay(job,lane,"main"); run.Journey();
            Console.WriteLine(mode+" "+job+" "+lane+" done");
        }
    }

    readonly string job,lane,path;
    readonly bool mage;
    readonly bool TestChoices=false;
    readonly HashSet<int> cast=new();
    Campaign game;
    CampaignControls controls;
    InputRouter keys;
    WorldDriver world;
    GameProfile P=>game.P;
    BattleSimulation B=>game.Battle;
    string Receipt=>ProfileCodec.Encode(P);
    string node="town", variation;
    int tick,phase2,interrupts,warns,blocks,hurt,cart,ore,rearDown,edges,firstWarn;
    float mpMin;
    Replay(string job,string lane,string id,string copy=null)
    {
        this.job=job; this.lane=lane; mage=job=="summoner";
        path=Path.GetFullPath($"{mode}-{job}-{lane}-{id}.json");
        if(copy!=null) File.Copy(copy,path);
        Open();
    }
    void Open()
    {
        string before=game==null?null:Receipt;
        game=new Campaign(Config,path,job); game.Signal=ObserveEvent;
        keys=new InputRouter(new InputSettingsStore(path+".input"));
        controls=new CampaignControls(game,keys); world=controls.OpenWorld(Broken,Repaired);
        UnityKeyboardAdapter.X=UnityKeyboardAdapter.Y=0;
        UnityKeyboardAdapter.Down=UnityKeyboardAdapter.Held=None;
        Check(game.Walking && P.classId==job && (before==null || before==Receipt),"reopen");
    }
    void Check(bool ok,string detail)
    {
        if(!ok) throw new Exception($"{job}/{lane}/{node}/{variation} @{tick}: {detail}: {game?.Message}, {game?.Objective}, HP {B?.Hp}");
    }
    void Milestone(string name,string detail="") { }
    void ObserveEvent(CombatEvent e)
    {
        switch(e.Type)
        {
            case CombatEventType.EnemyWarning: if(++warns==1) firstWarn=tick; break;
            case CombatEventType.EnteredPhase: phase2=tick; break;
            case CombatEventType.Interrupted: if(e.SourceId=="player") ++interrupts; break;
            case CombatEventType.Blocked: if(e.Detail=="mine.guard") ++blocks; break;
            case CombatEventType.PlayerHurt: ++hurt; if(e.Detail=="mine_cart") ++cart; if(e.Detail=="mine_ore") ++ore; break;
        }
    }
    void Input(int x,int y,InputKey key,bool town=false)
    {
        UnityKeyboardAdapter.X=x; UnityKeyboardAdapter.Y=y;
        UnityKeyboardAdapter.Down=key==UnityKeyboardAdapter.Held?None:key;
        UnityKeyboardAdapter.Held=key;
        if(town) world.Frame(CombatFrameClock.TickMs,false);
        else controls.Frame(CombatFrameClock.TickMs);
    }
    void Frame(int x=0,int y=0,InputKey key=None)
    {
        ++tick;
        if(firstWarn>0 && tick<=firstWarn+slip) { x=y=0; key=None; }
        if(variation=="drift" && tick<=96) { x=0; y=lane=="A"?-1:1; key=None; }
        if(variation=="skip" && key!=None && !skipped) { key=None; skipped=true; }
        if(variation=="breakShield" && !mage && B.Action==CombatAction.None && B.HurtMs<=0 && B.BreakCooldownMs<=0)
        {
            var shield=B.Enemies.FirstOrDefault(e=>B.MineShieldFacingPlayer(e) && Math.Abs(e.X-B.X)<78 && Math.Abs(e.Y-B.Y)<24);
            if(shield!=null) { key=S; x=Math.Sign(shield.X-B.X); }
        }
        Input(x,y,key);
        if(UnityKeyboardAdapter.Down!=None) ++edges;
        if(node=="C2-03" && B.MineSlinger==null && rearDown==0) rearDown=tick;
        mpMin=Math.Min(mpMin,B.Mp);
    }
    int slip;
    bool skipped;
    bool Fight(string sample,string variant,int delay=0)
    {
        node=B.EncounterId; variation=variant; slip=delay; skipped=false;
        tick=phase2=interrupts=warns=blocks=hurt=cart=ore=rearDown=edges=firstWarn=0;
        ResetMechanics();
        Check(game.Running && B.Hp==B.MaxHp && B.Mp==B.MaxMp && B.ElapsedMs==0 && (B.Summon!=null)==mage,"room entry");
        mpMin=B.Mp; int lv=P.level;
        var old=Receipt;
        var echo=game.Echo==null?null:new EchoPilot();
        while(game.Running && tick<30000)
        {
            bool open=B.CourtCoreOpen; float health=B.CourtKeeper?.Health??0;
            if(variant=="idle") Frame();
            else if(echo!=null)
            {
                var (x,y,k)=echo.Keys(game,tick,variant=="counter"); Frame(x,y,k); echo.Held(UnityKeyboardAdapter.Held);
            }
            else Pilot();
            Observe(open,health);
        }
        Check(!game.Running && !game.Pending && (game.Cleared||game.Defeated),"stalled");
        bool win=game.Cleared;
        Check(win || old==Receipt,"paid defeat");
        if(win && node.EndsWith("04")) Check(phase2>0,"missing phase");
        fights.WriteLine($"{job},{lane},{sample},{node},{variant},{lv},{tick},{edges},{warns},{interrupts},{blocks},{hurt},{cart},{ore},{B.MaxHp},{B.Hp},{mpMin},{B.Mp},{phase2},{rearDown},{firstWarn},{(game.Echo?.Counter==true?1:0)},{(win?"win":"loss")}");
        return win;
    }
    void Select(int index)
    {
        Check(game.OpenSite("gate") && game.SiteRoutes,"gate");
        game.PickSiteRow(index);
        if(game.Trail.Active)
        {
            for(int i=0;i<5000 && game.Trail.Near!=TrailStop.Stone;++i) Input(1,0,None,true);
            Check(game.Trail.Near==TrailStop.Stone,"white stone"); Input(0,0,Z,true);
        }
    }
    void Cases(int index)
    {
        if(node=="C2-03")
        {
            var exit=new Replay(job,lane,"withdraw",path);
            exit.Select(index);
            for(int i=0;i<120;i++) exit.Input(1,0,i==0?A:None);
            float time=exit.B.ElapsedMs;
            exit.Input(0,0,Escape);
            for(int i=0;i<120;i++) exit.Input(0,0,i%2==0?X:None);
            Check(exit.controls.Paused && exit.B.ElapsedMs==time,"pause leak");
            exit.game.Leave(); exit.Open();
            Check(exit.Receipt==Receipt,"abandonment changed inventory");
            exit.Select(index); Check(exit.Fight("reentry","pause-exit"),"reentry locked");
            Check(exit.P.claimedRewards.Count==P.claimedRewards.Count+1,"withdraw duplicates");
        }
        var tests=new List<(string id,int duration)>{("skip",0),("delay36",36),("delay72",72),("delay120",120),("idle",0)};
        if(node=="C2-03") tests.Add(("drift",0));
        if(node=="C2-03" && !mage) tests.Add(("breakShield",0));
        if(node=="C2-03" || node=="C2-04") { tests.Add(("shoulders",0)); tests.Add(("gear72",72)); }
        foreach(var (id,duration) in tests)
        {
            var f=new Replay(job,lane,node+"-"+id,path);
            if(id=="shoulders" || id=="gear72") f.Equip("pit_shoulders");
            f.Select(index);
            bool win=f.Fight(id=="idle"?"idle":id=="breakShield"||id=="gear72"||id=="shoulders"?"method":"mistake",id,duration);
            if(id=="idle") Check(!win,"idle won");
            if(!win)
            {
                var old=f.Receipt;
                f.Input(0,0,R); Check(f.game.Running && f.Receipt==old,"retry");
                Check(f.Fight("recovery",id+"-retry"),"clean retry failed");
                f.game.Confirm(); f.Open();
                Check(f.P.claimedRewards.Count==P.claimedRewards.Count+1,"duplicate payment");
            }
        }
    }
    void Journey()
    {
        while(P.claimedRewards.Count<36)
        {
            int prev=P.claimedRewards.Count;
            var title=game.Objective; node=title.Split(' ')[0];
            int index=title.Contains("选路") ? game.Options.FindIndex(o=>o.name.StartsWith(node.Substring(0,3)+lane+" ")):0;
            Check(index>=0,"missing fork");
            if(title.Contains("出发") && (node.EndsWith("04")||node.StartsWith("C2-"))) Cases(index);
            Select(index);
            if(game.InRoom)
            {
                Check(Fight("story","clean"),"pilot lost"); game.Confirm();
            }
            Check(game.Walking && !game.Pending && P.claimedRewards.Count==prev+1,"ledger");
        }
        Check(P.level==50 && P.encounterCounter==16 && game.CanEcho,"main route");
        Open();
        if(mode=="light") Session();
    }
    void Equip(string item)
    {
        var instance=P.inventory.First(i=>i.itemId==item);
        Check(game.Service.Equip(instance.instanceId,game.Service.Catalog.Item(item).slot).Ok,"equip "+item);
    }
    void Session()
    {
        if(lane=="A") { Challenge(); Relax(); }
        else { Relax(); Challenge(); }
    }
}
