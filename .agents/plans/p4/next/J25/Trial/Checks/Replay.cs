using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Input
{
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

sealed class Replay
{
    static CombatConfig shared;
    static bool integrated;
    static StreamWriter csv;
    readonly string job, file;
    readonly bool mage;
    Campaign game;
    TrialGate T => game.Trial;
    SummonPact S => T.Caster.Summon;
    CampaignControls controls;
    InputRouter keys;
    string Raw => ProfileCodec.Encode(game.P);
    string Disk => File.ReadAllText(file)+File.ReadAllText(file+".bak");
    int victories;
    public static void Main(string[] args)
    {
        integrated=args.Single()=="integrated";
        shared=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("../Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        using(csv=new StreamWriter("result.csv"){AutoFlush=true})
        {
            csv.WriteLine("job,attempt,step,ticks,hp,mp,core,signal");
            foreach(string id in new[]{"swordsman","summoner"}) new Replay(id).Run();
        }
    }
    Replay(string id) { job=id; mage=id=="summoner"; file=Path.GetFullPath(id+".json"); }
    void Check(bool ok,string why)
    {
        if (!ok) throw new Exception($"{job} {T.Step+1} @{T.LocalTick} {why}: {game.Message} {game.LastSignal}");
    }
    void Load(string path)
    {
        game=new Campaign(shared,path,job);
        keys=new InputRouter(new InputSettingsStore(path+".keys"));
        controls=new CampaignControls(game,keys);
        game.AudioCue=(id,ms)=>{ if(id=="TrialVictory") victories++; };
    }
    // Only the pre-trial prefix is synthetic; the gate, combat and save path are real.
    void Seed(int missing=-1)
    {
        Check(game.Service.TryCommitAtomic(p=>{
            p.world.worldFlags.AddRange(new[]{"choice:C2-A","choice:C3-B","choice:C4-A"});
            foreach(var r in CampaignTables.Ledger.Where(row=>row.Required==1))
            {
                if(missing!=0 || r.RewardId!="c4_q05_close") game.Service.AddExperience(p,r.XP);
                if(!(missing==2 && r.RewardId=="c4_c04_boss" || missing==3 && r.RewardId=="c4_q05_close"))
                    p.claimedRewards.Add(r.RewardId);
                if(r.Kind=="encounter" && !(missing==1 && r.Trigger=="clear:C4-04")) p.world.worldFlags.Add(r.Trigger);
            }
            return null;
        },out string why),why);
        game.Refresh();
    }
    void Frame(InputKey key=None,int x=0,int y=0)
    {
        UnityKeyboardAdapter.Set(x,y,key);
        if(integrated) controls.Frame(CombatFrameClock.TickMs);
        else
        {
            keys.Poll();
            game.Tick(SummonControls.Read(x,y,keys.IsPressed,keys.IsHeld,false));
            keys.ClearUnconsumed();
        }
    }
    void Until(int localTick)
    {
        int step=T.Step;
        while(game.Running && T.Step==step && T.LocalTick<localTick) Frame();
        Check(T.LocalTick==localTick && T.Step==step,"unexpected early transition");
    }
    void Record(string attempt,int step,int ticks) => csv.WriteLine($"{job},{attempt},{step+1},{ticks},{T.Hp},{T.Mp},{T.BossHp},{game.LastSignal}");
    void Enter()
    {
        Check(game.P.level==50 && game.ReadSummit().Ready && game.StartSoloTrial(),"level 50 admission");
        Check(T.Hp==100 && T.Mp==100 && T.BossHp==100 && T.Build.attackScale==1 && T.Step==0 && T.Elapsed==0,"sync");
        Check((T.Caster!=null)==mage && game.Battle==null,"ownership");
    }
    void FailAndRetry()
    {
        var old=T.Caster;
        if(mage)
        {
            Frame(A); Frame(); Frame(A);
            Check(S.Active==1 && S.Bond==0 && T.Marks==0 && S.FoxCooldown>0,"early closed conductor");
            int paid=S.FoxCooldown;
            float mp=T.Mp;
            var pact=S;
            T.SuspendSummons();
            Check(pact.Active==0 && S.Active==0 && S.RunId!=pact.RunId && S.FoxCooldown==paid && T.Mp==mp,"focus reset");
            Frame(D); Frame(); Until(179); Frame(D);
            Check(S.Bond==20 && T.Marks==0 && T.BossHp==100,"pet cannot own mark");
        }
        Until(360);
        Check(game.Defeated && !game.Ended && T.PendingEndingId==null,"timeout is no win");
        if(mage) Check(S.Active+S.Ward+S.Bond==0 && old.Enemies.Length==0,"failed room leak");
        game.Retry();
        Check(game.Running && T.Mp==100 && T.Hp==100 && T.Step==0 && T.Elapsed==0,"retry");
        if(!mage) return;
        Check(old!=T.Caster && S.RunId!=old.Summon.RunId && S.Active+S.Bond+S.FoxCooldown+S.StoneCooldown==0 &&
            S.Gear.Target!=old.Summon.Gear.Target,"pact retry reset");
        game.Tick(new CombatCommand(equippedSkillId:"summoner_drive",secondSkillId:"summoner_recall",thirdSkillId:"swordsman_parry"));
        Check(T.Mp==100 && S.Sequence==0,"forged slots");
        game.Tick(new CombatCommand(traverse:true,traverseX:1, traverseY:0));
        Until(31); Check(T.X==706 && S.BlinkCooldown>0,"blink");
        game.Tick(new CombatCommand(jump:true,updraft:true));
        Check(T.Caster.Windborne && T.Caster.IsJumping,"wind jump");
        var leaving=T.Caster;
        game.Leave();
        Check(!game.InRoom && T.Caster==null && leaving.Enemies.Length==0 && leaving.Summon.Active==0,"leave");
        Enter();
    }
    void Beats(string attempt)
    {
        bool single=attempt=="single";
        if(!single) { Frame(A); Frame(D); }
        for(int i=0;i<2;i++)
        {
            int start=i==0 ? 0 : T.Elapsed;
            int open=CampaignTables.Cues[i].OpenTick;
            Until(open-1); Frame(X);
            Check(T.Marks==1 && T.BossHp==100,"first mark");
            Until(open+42); Frame(X);
            Check(T.Step==i+1 && T.Marks==0,"second mark");
            Record(attempt,i,T.Elapsed-start);
        }
        Check(T.Mp==0 && S.Active==(single ? 0 : 2),"drain trigger");
        var cue=new TrialCues(T,keys,shared);
        Check(cue.Hint.Contains("手击") && cue.Hint.Contains("护阵") && !cue.Advice.Contains("破势"),"class hint");
    }
    void InvalidIntercept()
    {
        Beats("miss");
        Until(46); Frame(X); Until(91); Frame(X);
        Until(170); Frame(Z); Until(180);
        Check(T.Mp>=25 && T.Hp==100 && game.LastSignal.EndsWith(":PerfectBlock"),"ward timing");
        for(int i=0;i<34;i++) Frame(y:1);
        Frame(SKey);
        Check(T.Step==2 && T.BossHp==100 && S.OwlCooldown>0,"off-lane owl");
        int cd=S.OwlCooldown;
        for(int i=0;i<34;i++) Frame(y:-1);
        Frame(SKey);
        Check(T.Step==2 && S.OwlCooldown==cd-35,"duplicate cast");
        Until(840);
        Check(game.Defeated && T.Caster.Enemies.Length==0 && S.Active==0,"drain cleanup");
        game.Retry();
        Check(S.OwlCooldown==0 && T.Elapsed==0,"retry after wrong lane");
    }
    const InputKey SKey=InputKey.S;
    void Mage(string attempt)
    {
        Beats(attempt);
        var gear=(SummonGear)S.Gear.Target;
        int start=T.Elapsed;
        Until(46); Frame(X); Until(91); Frame(X);
        Until(170); Frame(Z); Until(180);
        Check(T.Hp==100 && T.Mp>=32 && gear.GuardCount==1,"ward");
        float mp=T.Mp;
        Frame(SKey);
        int pets=attempt=="single" ? 1 : 3;
        Check(T.Step==3 && S.OwlCooldown>0 && T.Mp==mp-25 && S.Active==pets && gear.PetAttackCount==1 && T.BossHp==77,"owner intercept");
        Record(attempt,2,T.Elapsed-start);
        for(int i=3;i<=4;i++)
        {
            start=T.Elapsed;
            int first=T.TargetX;
            int sign=Math.Sign(T.TargetY-T.Y);
            while(Math.Abs(T.TargetY-T.Y)>2 && game.Running) Frame(y:sign);
            Until(105); Frame(X); Frame();
            Check(T.Marks==1 && T.TargetX!=first,"first mirror");
            int dx=i==3 ? 1 : -1;
            for(int n=0;n<56;n++) Frame(x:dx);
            Frame(x:1); Frame(X); Frame();
            Check(T.Step==i+1 && T.Marks==0,"second mirror");
            Record(attempt,i,T.Elapsed-start);
        }
        start=T.Elapsed;
        int move=Math.Sign(T.TargetY-T.Y);
        while(Math.Abs(T.TargetY-T.Y)>2 && game.Running) Frame(y:move);
        Until(60);
        Check(S.Active==pets && S.Bond==100 && T.BossHp==77,"ready to rally");
        if(attempt=="single")
        {
            int cd=S.OwlCooldown;
            for(int i=0;i<36;i++) Frame(X);
            Check(T.BossHp==32 && S.Bond==0 && S.OwlCooldown==cd-36 && gear.PetAttackCount==2 &&
                gear.ComboCount==1,"45 damage once; no cooldown reset or extra intercept");
            Record(attempt,5,T.Elapsed-start);
            var leaving=T.Caster;
            game.Leave();
            Check(leaving.Enemies.Length==0 && leaving.Summon.Active==0 && !game.Ended,"abandoned at 32");
            Frame(); Enter();
            return;
        }
        if(attempt=="first")
        {
            for(int i=0;i<35;i++) Frame(X);
            Check(T.BossHp==77 && gear.ComboCount==0,"early release");
            T.ClearPendingInput(); Frame();
            Check(T.BossHp==77,"pause release");
            for(int i=0;i<36;i++) Frame(X);
            Check(gear.ComboCount==1 && gear.PetAttackCount==3 && T.BossHp==0,"combo capped to two hits");
        }
        else
        {
            Frame(A);
            Check(T.BossHp==50 && S.FoxCooldown>0 && gear.PetAttackCount==2,"single pursuit");
            int cd=S.FoxCooldown;
            Frame(); Frame(A);
            Check(S.FoxCooldown==cd-2 && T.BossHp==50 && gear.PetAttackCount==2,"pursuit cooldown owner");
            for(int n=0;n<8 && game.Running;n++)
            {
                Frame(X); Frame();
                for(int k=0;k<43 && game.Running;k++) Frame();
            }
        }
        Record(attempt,5,T.Elapsed-start);
        Check(S.Active+S.Bond+S.Burst==0 && T.Caster.Enemies.Length==0,"victory cleanup");
    }
    void Play(string attempt)
    {
        if(mage) Mage(attempt);
        else
        {
            var script=new TrialInputs(attempt=="first"?"plain":"chase");
            var guard=new TrialInputs("guard");
            int seen=0;
            for(int i=0;i<5000 && game.Running;i++)
            {
                int step=T.Step, ticks=T.LocalTick+1;
                seen|=1<<step;
                // The old chase tape assumed MP gear. Use the same frontal guard on a starter weapon.
                var c=(step>=2 ? guard : script).Next(T);
                if(attempt=="again" && step==3 && ticks<=37) c=new CombatCommand(-1);
                game.Tick(new CombatCommand(c.Horizontal,c.Depth,c.BasicAttack,c.Chase,c.Break,c.Guard,c.Jump,
                    "swordsman_parry","swordsman_skyfall","swordsman_whirlwind"));
                if(step!=T.Step || game.Cleared) Record(attempt,step,ticks);
            }
            Check(seen==63,"six stages");
        }
        Check(game.Cleared && T.BossHp==0 && T.ExtraSkills==TrialDecision.PendingReview,"victory");
    }
    void Run()
    {
        for(int i=0;i<4;i++)
        {
            Load(file+".missing"+i); Seed(i);
            var pass=game.ReadSummit();
            Check(!pass.Ready && pass.Rows.Count(r=>!r.done)==1 && !pass.Rows[i].done && !game.StartSoloTrial(),"gate "+i);
        }
        Load(file); Seed(); Enter();
        string original=Raw, disk=Disk;
        FailAndRetry();
        if(mage) { InvalidIntercept(); Mage("single"); }
        Play("first");
        string token=T.PendingEndingId;
        Check(token!=null && victories==0 && !game.Ended && Raw==original && Disk==disk,"uncommitted win");
        using(new FileStream(file+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
        {
            game.Confirm(); game.Confirm();
            Check(game.Pending && T.PendingEndingId==token && Raw==original && Disk==disk,"locked");
        }
        game.Confirm();
        Check(game.Ended && victories==1 && game.Walking && !T.TryRecordEnding(token,out _),"one win");
        var copy=game.P.Clone();
        Check(copy.world.worldFlags.Remove(TrialGate.CompletionFlag) && ProfileCodec.Encode(copy)==original,"only ending");
        string saved=Raw;
        Load(file);
        Check(saved==Raw && game.Ended && game.Rumors.EndingTitle=="留门","read ending");
        disk=Disk; Enter(); Play("again");
        Check(T.PendingEndingId==null,"no repeat token");
        using(new FileStream(file+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)) game.Confirm();
        Check(game.Walking && !game.Pending && Raw==saved && Disk==disk && victories==2,"rematch changed disk");
        Load(file); Check(game.Ended && Raw==saved && Disk==disk,"reload");
        Console.WriteLine($"PASS {job} level 50 six stages, 4 gates, retry, blocked save x2, one flag, rematch, reload");
    }
}
