using System;
using System.IO;
using System.Linq;
using DnfPixel.MirrorHall;
using static DnfPixel.MirrorHall.MirrorHallMap;

static class Check
{
    static int n;
    static void Expect(bool ok, string what)
    {
        if (!ok) throw new Exception(what);
        n++;
    }
    static MirrorFrame Walk(MirrorRun r,int ticks,MirrorInput a=default,MirrorInput b=default)
    {
        for (int i=0;i<ticks;i++) r.Step(a,b);
        return r.Frame;
    }

    static MirrorInput Input(MirrorFrame f,int seat)
    {
        int t=f.RoundTick+1, toward=seat==f.Owner ? -f.Screen : f.Screen;
        if (t<=25) return new MirrorInput(0,-1);
        if (t<=60) return default;
        if (f.Seats==1)
        {
            if (t<=206) return new MirrorInput(toward);
            if (t==207) return new MirrorInput(interact:true);
            if (t<=236) return new MirrorInput(0,1);
            toward=-toward;
        }
        else
        {
            if (t==61) return new MirrorInput(interact:true);
            if (t<=90) return new MirrorInput(0,1);
        }
        if (t>300 && t<=372) return new MirrorInput(toward,-1);
        return new MirrorInput(attack:t==373 || t==409);
    }

    static int Play(MirrorRun r,TextWriter log)
    {
        int turns=0, breaks=0, hits=0;
        for (int i=0;i<1300 && !r.Frame.Ended;i++)
        {
            var f=r.Frame;
            // The first tick of each fresh mark always starts with an upward step.
            var a=f.RoundTick==480 ? new MirrorInput(0,-1) : Input(f,0);
            var b=f.RoundTick==480 ? new MirrorInput(0,-1) : Input(f,1);
            f=r.Step(a,b);
            log.WriteLine($"{f.Attempt},{f.Tick},{f.Round},{f.RoundTick},{f.ActiveMask},{f.Owner},{f.MarkX},{f.MarkY},{f.Direction},{f.Screen},{f.Operator},{f.LitTick},{f.BreakTicks},{f.BossHp},{f.First.X},{f.First.Y},{f.First.Hp},{f.Second.X},{f.Second.Y},{f.Second.Hp},{f.Phase},"+
                string.Join("|",f.Events.Select(e=>e.Cue+":"+e.Seat)));
            foreach (var e in f.Events)
            {
                if (e.Cue==MirrorCue.Turn)
                {
                    turns++; Expect(e.Seat==f.DialSeat && f.LitTick==f.Tick,"turn attribution");
                    if (f.Seats==1) Expect(RayTick-f.RoundTick>=90,"ordinary walk margin");
                }
                if (e.Cue==MirrorCue.Break) { breaks++; Expect(f.BreakTicks==180,"open duration"); }
                if (e.Cue==MirrorCue.Hit) hits++;
                Expect(e.Cue!=MirrorCue.Hurt,"manual dodge");
            }
        }
        Expect(r.Frame.Won && r.Frame.Eligible && r.Frame.BrokenMask==3 && r.Frame.BossHp==0,"full clear");
        Expect(turns==2 && breaks==2 && hits==4,"event counts");
        return r.Frame.Tick;
    }

    static void Main(string[] args)
    {
        using var log=new StreamWriter(args[0]);
        log.WriteLine("attempt,tick,round,roundTick,active,owner,markX,markY,direction,screen,operator,litTick,breakTicks,bossHp,x0,y0,hp0,x1,y1,hp1,phase,cues");
        var solo=new MirrorRun();
        int soloTick=Play(solo,log), pairTick=Play(new MirrorRun(2),log);
        Expect(soloTick==889 && pairTick==853,"stable finishing ticks");
        var r=new MirrorRun(2);
        MirrorInput up=new MirrorInput(0,-1), down=new MirrorInput(0,1), turn=new MirrorInput(interact:true);
        Walk(r,25,up,up); Walk(r,34);
        Expect(!r.Frame.Locked && r.Frame.Aimed,"track before lock");
        var locked=r.Step(default);
        Expect(locked.Locked && locked.Events.Single().Cue==MirrorCue.Lock,"lock on 60");
        var dial=r.Step(turn,turn);
        Expect(dial.Events.Count==2 && dial.Events[0].Cue==MirrorCue.Warning && dial.Operator==1,"warning on 61; designated hand only");
        Walk(r,28,new MirrorInput(-1),down);
        Expect(r.Frame.Direction==1 && r.Frame.MarkX==144 && r.Frame.First.X<100 && r.Frame.First.Facing==-1,"immutable print");
        Expect(locked.First.X==144 && locked.Events.Single().Tick==60,"immutable snapshot");
        Walk(r,211);
        Expect(r.Frame.BreakTicks==180,"impact separates open window");
        Walk(r,179); Expect(r.Frame.BreakTicks==1,"last attack tick");
        Walk(r,1); Expect(r.Frame.BreakTicks==0 && r.Frame.Stop==MirrorStop.OutOfTime,"window expiry");
        var next=r.Step(default);
        Expect(next.Round==2 && next.Owner==1 && next.Screen==1 && next.Operator==-1 && !next.Locked,"switch sides");
        r.Retry();
        Expect(!r.Frame.Locked && r.Frame.Tick==0 && r.Frame.BrokenMask==0 && r.Frame.LitTick==-1 && r.Frame.Attempt==2,"clean retry");

        foreach (int leaving in new[]{0,1})
        {
            var leave=new MirrorRun(2);
            Walk(leave,25,up,up); Walk(leave,35);
            Expect(leave.Leave(leaving) && !leave.Leave(1-leaving),"one guest leaves");
            Walk(leave,29,down,down); Walk(leave,211);
            Expect(leave.Frame.Stop==MirrorStop.RightCorner && leave.Frame.Seats==2,"no immediate substitution");
            Walk(leave,91);
            Expect(leave.Frame.Owner==1-leaving && leave.Frame.DialSeat==1-leaving && leave.Frame.Seats==1,"seat survives");
            leave.Retry(); Play(leave,log);
        }

        foreach (int tick in new[]{60,61,299,300})
        {
            var edge=new MirrorRun(2);
            Walk(edge,25,up,up); Walk(edge,tick-26); edge.Step(turn,turn);
            Walk(edge,300-tick,turn,turn);
            Expect((edge.Frame.Operator==1)==(tick==61 || tick==299),"interaction edge "+tick);
        }
        var wrong=new MirrorRun();
        Walk(wrong,25,up); Walk(wrong,34); wrong.Step(new MirrorInput(-1));
        Walk(wrong,240,down);
        Expect(wrong.Frame.Stop==MirrorStop.WrongDirection && wrong.Frame.BossHp==4,"outward ray");
        var idle=new MirrorRun(); Walk(idle,1200);
        Expect(idle.Frame.Ended && !idle.Frame.Eligible && idle.Frame.First.Hp==0,"no automatic victory");
        var mark=new MirrorRun(1,MirrorMode.Mark); Walk(mark,25,up); Walk(mark,35); Walk(mark,240,down);
        Expect(mark.Frame.Won && !mark.Frame.Eligible,"mark drill");
        var reflect=new MirrorRun(1,MirrorMode.Reflect); Walk(reflect,146,new MirrorInput(1)); reflect.Step(turn); Walk(reflect,93,down);
        Expect(reflect.Frame.Won && !reflect.Frame.Eligible,"reflect drill");
        var strike=new MirrorRun(1,MirrorMode.Break); Walk(strike,37,new MirrorInput(attack:true));
        Expect(strike.Frame.Won && !strike.Frame.Eligible,"strike drill");
        Console.WriteLine($"PASS {n} assertions; solo={soloTick}; pair={pairTick}; practice=3; depart=0,1; turn=60/61/299/300");
    }
}
