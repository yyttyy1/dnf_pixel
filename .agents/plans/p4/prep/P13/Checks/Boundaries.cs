using System;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using M4.SoloTrial;

static partial class Replay
{
    static RaidPress X => new RaidPress(new CombatCommand(basicAttack:true));
    static RaidPress S => new RaidPress(new CombatCommand(@break:true));
    static RaidPress Z => new RaidPress(new CombatCommand(ward:true), true);
    static RaidPress Jump => new RaidPress(new CombatCommand(jump:true));
    static RaidPress Move(int x=0, int y=0) => new RaidPress(new CombatCommand(x,y));
    static string Json(RaidFrame f) => JsonSerializer.Serialize(f,new JsonSerializerOptions{IncludeFields=true});
    static void At(EraserRaid r, int tick)
    {
        var f = r.Snapshot();
        for(int i=f.LocalTick;i<tick;i++) r.Step(default);
        var n = r.Snapshot();
        Assert(n.Step==f.Step && n.LocalTick==tick,$"expected step {f.Step} tick {tick}: {Json(n)}");
    }
    static void To(EraserRaid r, int stage)
    {
        var f = r.Snapshot();
        while(f.State==TrialState.Fighting && f.Step<stage && f.Elapsed<5000)
        {
            r.Step(RaidPilot.Next(f,0),f.Seats.Length==1?default:RaidPilot.Next(f,1));
            f = r.Snapshot();
        }
        Assert(stage==6 ? f.State==TrialState.Cleared : f.Step==stage && f.State==TrialState.Fighting,
            $"cannot reach stage {stage} {Json(f)}");
    }
    static void Boundaries()
    {
        LastTicks();
        GuardAndInterrupt();
        WrongPad();
        PickUp(Sword); PickUp(Mage);
        RescueClock();
        CoreCounter();
        RejectAndRetry();
    }

    static void LastTicks()
    {
        var r = Create(Mage);
        At(r,178); r.Step(X);
        Assert(r.Snapshot().Marks==0 && r.Snapshot().Seats[0].Feedback=="未开窗","early hit");
        At(r,220); r.Step(X); At(r,359); r.Step(X);
        Assert(r.Snapshot().Step==1 && r.Snapshot().LocalTick==0,"last beat before timeout");
        At(r,101); r.Step(X); At(r,263); r.Step(X);
        Assert(r.Snapshot().Step==2 && r.Snapshot().Seats[0].Mp==0,"last second beat and resource reset");
        To(r,5);
        var f=r.Snapshot();
        Assert(f.BossHp==77,"single owl interruption");
        for(int i=0;i<38;i++) r.Step(Move(y:Math.Sign(500-r.Snapshot().Seats[0].Y)));
        for(int k=0;k<6;k++)
        {
            At(r,74+45*k);
            r.Step(new RaidPress(new CombatCommand(-1,basicAttack:true)));
        }
        Assert(r.Snapshot().BossHp==5,$"sliver before final hit {Json(r.Snapshot())}");
        At(r,959); r.Step(X);
        var win = r.Snapshot();
        Assert(win.LocalTick==960 && win.State==TrialState.Cleared && win.Seats[0].CoreDamage==77,"last possible core hit overkill cap");
        r.Step(X); r.ClearSeat(0);
        Assert(Json(win)==Json(r.Snapshot()) && !r.Retry(),"immutable win");
        var late=Create(Mage);
        At(late,180); late.Step(X); At(late,360); late.Step(X);
        Assert(late.Snapshot().Failure=="Expired:Beat" && late.Snapshot().Marks==1,"one tick too late");
        Console.WriteLine("PASS early/open/last/late beats; core tick 960, overkill, terminal freeze");
    }

    static void GuardAndInterrupt()
    {
        var r = Create(Mage,Mage);
        To(r,2);
        At(r,45); r.Step(X,X); At(r,59); r.Step(default);
        var f=r.Snapshot();
        Assert(f.LockedSeat==0 && f.LaneY==500 && f.PulseIn==120,"lock window");
        for(int i=0;i<32;i++) r.Step(Move(y:1));
        At(r,170); r.Step(default,Z); At(r,180);
        f=r.Snapshot();
        Assert(f.Seats[0].Hp==100 && f.Seats[0].Feedback=="脱线" && f.Seats[1].Blocks==1 &&
               f.Seats[1].Feedback=="精挡" && f.Seats[1].Mp==24,"lock fixed, dodge, frontal ward");
        At(r,181); Assert(r.Snapshot().Seats[1].Mp==24,"one pulse one refund");

        r=Create(Mage,Mage); To(r,2);
        At(r,45); r.Step(X,X); At(r,90); r.Step(X,X); At(r,170); r.Step(Z,Z); At(r,180);
        r.Step(S,S); f=r.Snapshot();
        Assert(f.Step==3 && f.BossHp==177 && f.Seats.Sum(p=>p.Interrupts)==1 &&
               f.Seats.All(p=>p.Mp==7 && p.InterruptCooldown>0),"simultaneous breaks resolve one shared interrupt");

        r=Create(Mage); To(r,2);
        At(r,45); r.Step(X); At(r,90); r.Step(X); At(r,170); r.Step(Z); At(r,180);
        for(int i=0;i<30;i++) r.Step(Move(y:-1));
        r.Step(S); f=r.Snapshot();
        Assert(f.Step==2 && f.BossHp==100 && f.Seats[0].InterruptCooldown>0,"off-lane owl consumes but cannot interrupt");
        for(int i=0;i<30;i++) r.Step(Move(y:1));
        r.Step(S);
        Assert(r.Snapshot().Step==2 && r.Snapshot().Seats[0].Mp==7,"duplicate command on cooldown");
        Console.WriteLine("PASS lane lock, dodge, precision ward, simultaneous interrupt, off-line owl, duplicate lockout");
    }

    static void WrongPad()
    {
        var r=Create(Mage,Mage);
        At(r,180);
        RaidPress stone=new RaidPress(new CombatCommand(guard:true));
        r.Step(stone,stone); r.Step(default); r.Step(stone,stone);
        Assert(r.Snapshot().Marks==0 && r.Snapshot().Seats.All(p=>p.StoneLife>0 && p.Bond==20),"pet hits no beats");
        r.Step(new RaidPress(new CombatCommand(-1,basicAttack:true)),default);
        Assert(r.Snapshot().Marks==0,"back turned");
        r.Step(Move(1)); To(r,3);
        for(int i=0;i<150;i++)
        {
            var cmd=RaidPilot.Next(r.Snapshot(),0);
            r.Step(cmd,cmd);
        }
        var f=r.Snapshot();
        Assert(f.Marks==1 && f.Hold==0 && !f.Seats[1].Lit && f.Seats[0].Marked,"two on one bell cannot charge");
        while(f.Hold<35 && f.Step==3 && f.State==TrialState.Fighting)
        {
            r.Step(RaidPilot.Next(f,0),RaidPilot.Next(f,1));
            f=r.Snapshot();
        }
        Assert(f.Hold>=35,"double hold started");
        r.Step(Jump); f=r.Snapshot();
        Assert(f.Hold==0 && !f.Seats[0].Lit && f.Marks==2,"jump resets hold but keeps marks");
        To(r,4); var n=r.Snapshot();
        Assert(n.Seats[0].PadX==f.Seats[1].PadX && n.Seats[1].PadX==f.Seats[0].PadX && n.TargetY!=f.TargetY && n.Marks==0,
            "return mirror swaps jobs and lane");
        Console.WriteLine("PASS pet/back-side misses, wrong bell, jump resets hold, mirrored handoff");
    }

    static void PickUp(string down)
    {
        var r=Create(Mage,down);
        To(r,2);
        At(r,45); r.Step(X,down==Mage ? Z : X);
        At(r,100); r.Step(X);
        At(r,170); r.Step(Z); At(r,340); r.Step(Jump); At(r,520); r.Step(Jump); At(r,540);
        var f=r.Snapshot();
        Assert(f.Seats[0].Hp==100 && f.Seats[1].Hp==0,"one standing");
        float mp=f.Seats[1].Mp;
        var keys=new UnityKeyboardAdapter(0);
        At(r,590);
        for(int i=0;i<3;i++) r.Step(keys.Sample(Z),X);
        Assert(r.Snapshot().Seats[1].Rescue==3,"beside ally hold begins");
        r.Step(keys.Sample(default));
        Assert(r.Snapshot().Seats[1].Rescue==0,"release resets rescue");
        for(int i=0;i<3;i++) r.Step(keys.Sample(Z));
        r.ClearSeat(0);
        Assert(r.Snapshot().Seats[1].Rescue==0,"connection clear resets rescue");
        for(int i=0;i<119;i++) r.Step(keys.Sample(Z),S);
        Assert(r.Snapshot().Seats[1].Rescue==119 && r.Snapshot().Seats[1].Hp==0,"not a tick early");
        r.Step(keys.Sample(Z)); f=r.Snapshot();
        Assert(f.Seats[1].Hp==60 && f.Seats[1].Mp==mp && f.Seats[0].Saves==1 && f.Seats[1].Rescue==0,"revive once, no mana refill");
        r.Step(S); Assert(r.Snapshot().Step==3,"helper retains mana to break");
        To(r,6);
        Assert(r.Snapshot().Seats[0].Saves==1,"revive and finish");
        Console.WriteLine($"PASS revive {down}: key release/connection clear, 119/120 ticks, MP and kill");
    }

    static void RescueClock()
    {
        var r=Create(Mage,Sword); To(r,2);
        At(r,45); r.Step(X); At(r,90); r.Step(X); At(r,170); r.Step(Z); At(r,340); r.Step(Jump);
        At(r,420); r.Step(S); Assert(r.Snapshot().Step==3,"delay interrupt");
        At(r,330); r.Step(Jump); At(r,360);
        var f=r.Snapshot();
        Assert(f.Seats[1].Hp==0 && f.LastTick>=f.LocalTick+f.RescueRequired+f.HoldRequired+120,"late knockdown rescue grace");
        To(r,5); f=r.Snapshot();
        Assert(f.Seats[0].Saves==1 && f.LastTick==960,"recover both bells, no carried time");
        Console.WriteLine("PASS late Fold rescue and return to both posts");
    }

    static void CoreCounter()
    {
        var r=Create(Mage,Mage); To(r,2);
        At(r,45); r.Step(X,X); At(r,90); r.Step(X,X); At(r,170); r.Step(Z,Z); At(r,180); r.Step(S);
        To(r,5);
        for(int i=0;i<90;i++)
        {
            var f=r.Snapshot();
            RaidPress Position(int j) => Move(Math.Sign(680-f.Seats[j].X),Math.Sign(500-f.Seats[j].Y));
            r.Step(Position(0),Position(1));
        }
        At(r,120); r.Step(new RaidPress(new CombatCommand(-1,basicAttack:true)),new RaidPress(new CombatCommand(-1,basicAttack:true)));
        Assert(!r.Snapshot().Flank && r.Snapshot().ExtraTicks==0,"same side no extension");
        At(r,359); var before=r.Snapshot(); r.Step(default,S); var after=r.Snapshot();
        Assert(before.LockedSeat==0 && after.Seats[1].Interrupts==1 && after.Seats[1].Hp==before.Seats[1].Hp &&
               after.ExtraTicks==120 && after.PulseIn==360,$"counter on impact tick {Json(after)}");
        Console.WriteLine("PASS same side no flank; core interrupt on exact pulse tick");
    }

    static void RejectAndRetry()
    {
        void Reject(Action a)
        {
            try { a(); } catch(ArgumentException) { checks++; return; }
            throw new Exception("invalid admission");
        }
        Reject(()=>Create(Mage,Sword,Mage));
        Reject(()=>new EraserRaid(config,0,new[]{Mage},new[]{Build(Sword)}));
        var build=Build(Sword); build.attackScale=100;
        Reject(()=>new EraserRaid(config,0,new[]{Sword},new[]{build}));
        var r=Create(Mage,Sword); var first=r.Snapshot(); string initial=Json(first);
        first.Seats[0].Hp=1; first.BossHp=0; first.Step=5;
        Assert(Json(r.Snapshot())==initial && !r.Retry(),"detached frame");
        To(r,2); At(r,540);
        Assert(r.Snapshot().Failure=="Defeated" && r.Snapshot().Seats.All(p=>p.Hp==0),"all down");
        Assert(r.Retry() && Json(r.Snapshot())==initial,"retry restores everything");
        To(r,6);
        Console.WriteLine("PASS reject >2, unnormalized, wrong class; detached snapshots; wipe, retry to clear");
    }
}
