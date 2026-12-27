using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;

internal sealed class MotionCheck
{
    readonly SummonTownMotion m = new SummonTownMotion();
    readonly TownProbe draw = new TownProbe();
    readonly HashSet<(string,int)> seen = new HashSet<(string,int)>();
    readonly List<string> trace = new List<string>{"state,page,slot,face,x,y"};
    double x,y;
    const double Scale=7d/16;

    void Need(bool ok,string why)
    {
        if (!ok) throw new InvalidDataException($"J38 {why}: {m.State}, {m.Page}/{m.Slot}, {m.Face}, {x}/{y}");
    }
    bool Move(double dx,double dy) {x+=dx; y+=dy; return true;}
    void Tick(int horizontal=0,bool fast=false,int vertical=0,double ms=2.5)
    {
        var before = (m.State,m.Page,m.Slot,m.Face);
        m.Advance(ms,horizontal,vertical,fast,Move);
        if (before==(m.State,m.Page,m.Slot,m.Face)) return;
        trace.Add(FormattableString.Invariant($"{m.State},{m.Page},{m.Slot},{m.Face},{x:F6},{y:F6}"));
        Need(m.Face==1 || m.Face==-1,"facing");
        int count=m.Page switch { "motion"=>32,"idle"=>60,"bridge"=>64,_=>0 };
        Need(m.Slot>=0 && m.Slot<count,"out of range");
        if (seen.Add((m.Page,m.Slot))) draw.Sample(m);
    }
    void Until(string state,int dir=0,bool fast=false,int face=0)
    {
        for (int n=0;n<800;n++)
        {
            Tick(dir,fast);
            if (m.State==state && (face==0 || m.Face==face)) return;
        }
        Need(false,"did not reach "+state);
    }
    void Loop(int dir,bool fast)
    {
        int row = (fast ? 16 : 0) + (dir>0 ? 0 : 8);
        Need(m.Slot>=row && m.Slot<row+8,"wrong row");
        var origin=x;
        int start=m.Slot;
        for (int n=1;n<=8;n++)
        {
            int target = row+(start-row+n)%8;
            double prev=x;
            for (int j=0;j<(fast?12:35);j++) Tick(dir,fast);
            Need(m.Slot==target,"loop order");
            Need(x-prev==dir*Scale*(fast?6:3+target%2),"stride");
        }
        Need(x-origin==dir*Scale*(fast?48:28),"cycle total");
    }

    void Sequence(int dir)
    {
        m.Reset(dir); x=y=0;
        Until("start",dir);
        Until("walk",dir);
        Need(x==Scale*(dir>0?18:0) && m.Slot==(dir>0?1:8),"start landing");
        Loop(dir,false);
        new TownProbe().Sample(m,1);
        new TownProbe().Sample(m,2);
        Until("accelerate",dir,true);
        double first=x;
        Until("run",dir,true);
        Need(x-first==dir*Scale*16 && m.Slot==(dir>0?16:28),"acceleration");
        Loop(dir,true);
        double v=x;
        Until("brake",dir);
        Until("walk",dir);
        Need(x-v==dir*Scale*17,"brake stride");
        Console.WriteLine($"J38 side {dir}: same-heading braking from run support = {(x-v)/Scale*dir} source px");
        Need(m.Slot==(dir>0?4:8),"braking support");
        Until("turn",-dir);
        Until("walk",-dir,false,-dir);
        Need(m.Slot==(dir>0?8:4),"turn landing");
        double stopped=x;
        Until("stop");
        Until("idle");
        Need(x==stopped && y==0 && m.Slot==0,"stop drift");
    }

    void Interrupts()
    {
        m.Reset();
        for (int i=0;i<120;i++) Tick(ms:50);
        Need(m.State=="idle" && m.Slot==0 && seen.Count==60,"six-second idle loop");
        for (int i=0;i<12;i++) Tick(0,false,1,50);
        Need(m.State=="walk" && x==0 && y>0,"vertical motion");
        double depth=y;
        m.Reset();
        for (int i=0;i<12;i++) Tick(1,false,0,50);
        Need(Math.Abs(depth-x*.68)<1e-9,"depth ratio");
        Until("run",1,true);
        Until("turn",-1);
        Until("walk",1,false,1);
        Until("run",1,true);
        double stopped=x;
        Until("idle");
        Need(stopped==x,"release drift");
        int blocked=0;
        for (int i=0;i<60;i++) m.Advance(50,1,0,true,(dx,dy)=>{blocked++; return false;});
        Need(blocked==1 && m.State=="idle","wall latch");
        Until("walk",-1,false,-1);
        Tick(-1,false,0,25000);
        Need(m.Slot==8,"50 ms cap");
    }

    void World(CombatConfig config)
    {
        var input=new InputRouter(new InputSettingsStore(Path.GetFullPath("synthetic/motion-input.json")));
        byte[] Mask(string name)=>File.ReadAllBytes("Project/Assets/Resources/TownV02/"+name+".bytes");
        foreach (var job in new[]{"swordsman","summoner","swordsman"})
        {
            var campaign=new Campaign(config,Path.GetFullPath($"synthetic/{job}/save.json"),job);
            var world=new CampaignControls(campaign,input).OpenWorld(Mask("broken"),Mask("repaired"));
            Need((world.SummonMotion!=null)==(job=="summoner"),"world seat");
            double start=world.Nav.X;
            var move=typeof(WorldDriver).GetMethod("MoveWalker",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
            Func<double,double,bool> step=(dx,dy)=>world.Nav.Move(dx,dy,false,false);
            for (int i=0;i<12;i++) move.Invoke(world,new object[]{50f,1,0,step});
            Need(world.Nav.X>start && (world.SummonMotion?.State??world.Motion.Frame.State)=="walk","world navigation");
            world.Frame(50,true);
            Need((world.SummonMotion?.State??world.Motion.Frame.State)=="idle","menu freeze");
        }
    }

    public static void Run(CombatConfig config)
    {
        var probe=new MotionCheck();
        try
        {
            probe.Interrupts();
            probe.Sequence(1);
            probe.Sequence(-1);
            probe.Need(probe.seen.Count==136,"expected 60 idle + 32 motion + 44 bridge interiors");
            probe.World(config);
            Console.WriteLine("J38 PASS: 136 runtime slots, 3-layer path + UV capture, missing sheet fallbacks, bilateral cycles, turns, depth, release, reversal, wall, frame cap, sword/staff/sword world freeze with candidate masks");
        }
        finally { File.WriteAllLines("motion.csv",probe.trace); }
    }
}
