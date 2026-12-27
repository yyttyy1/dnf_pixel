using System;
using System.IO;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.LanternWalk;
using static DnfPixel.Input.InputActionId;

static class LinkedProbe
{
    static CombatConfig config;
    static LanternRun run;
    static LanternRoute R => run.Route;
    static LanternDuel D => run.Duel;
    static void Check(bool ok,string name)
    {
        if (!ok) throw new Exception($"{name} {R.Order} {run.Summoner} {R.Stage} {D?.Phase} tick {R.Tick} at {run.X},{run.Y} vs {D?.EnemyX},{D?.EnemyY}");
    }
    static void Frame(int x=0,int y=0, InputActionId key=None, int count=1)
    {
        for (int i=0;i<count;i++) run.Frame(CombatFrameClock.TickMs,x,y,a=>a==key,false);
    }
    static void Start(bool summoner,LanternOrder order)
    {
        run = new LanternRun(order,summoner,config);
        Guide();
    }
    static void Guide()
    {
        int dir = R.FirstCopper ? -1 : 1;
        Frame(dir,count:176);
        run.Frame(0,0,0,a=>a==Interact,false); // Poll at >120 fps. Don't lose a short tap.
        Frame();
        Frame(-dir,count:352);
        Frame(key:Interact);
        Check(D!=null && R.InCombat && D.Tick==0 && R.TargetX==D.X && D.Y==224,"begin duel");
    }
    static void Battle(LanternEnding target)
    {
        int next = 0;
        int first = target==LanternEnding.Guarded ? 158 : target==LanternEnding.Reclaimed ? 237 : 429;
        string id = run.RunId;
        while (R.InCombat && D.Tick<4000)
        {
            int t=D.Tick+1;
            int dx=0,dy=0;
            InputActionId key=None;
            if (t>=first && (!D.Puppet || D.SafeSide))
            {
                int dst = D.Puppet ? D.SafeX : D.Carrying ? D.EnemyX : D.EnemyX+(D.X < D.EnemyX ? -24 : 24);
                int dist = dst-D.X;
                if (Math.Abs(dist)>8) dx=Math.Sign(dist);
                dy=Math.Sign(D.EnemyY-D.Y);
                if (t>=next && Math.Abs(D.X-D.EnemyX)<=(D.Carrying ? 14 : 52) && Math.Abs(D.Y-D.EnemyY)<=(D.Carrying ? 6 : 20) &&
                    (!D.Puppet || D.Phase==MaskPhase.Open && (D.X-D.EnemyX)*D.EnemyFacing < -10))
                { dx=Math.Sign(D.EnemyX-D.X); key=BasicAttack; next=t+76; }
            }
            Frame(dx,dy,key);
            Check((uint)D.SpriteIndex<64,"atlas");
        }
        Check(R.Ending==target && R.Stage==LanternStage.Raising && D.Ending==R.Ending,"expected "+target+", got "+R.Ending);
        int writes=0;
        run.Commit=e=>run.RunId==id && e==target && ++writes==2 ? LanternSave.Saved : LanternSave.Retry;
        Frame(key:Interact);
        Frame(key:Pause);
        Check(!R.Left && run.Pending && writes==1,"write lock");
        Frame(key:Interact); Frame(key:Interact);
        Check(R.Left && !run.Pending && writes==2 && R.Stage==LanternStage.Returned,"return");
        Console.WriteLine($"PASS {R.Order} {(run.Summoner?"summoner":"swordsman")} {target} {R.Tick} ticks; HP {D.Hp}");
    }

    static void Main(string[] args)
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]),new JsonSerializerOptions{IncludeFields=true});
        foreach (bool summoner in new[]{false,true}) foreach(var order in new[]{LanternOrder.CopperFirst,LanternOrder.KiteFirst})
        {
            foreach(var end in new[]{LanternEnding.Guarded,LanternEnding.Reclaimed,LanternEnding.Uncovered})
            { Start(summoner,order); Battle(end); }
            Start(summoner,order);
            var old=D;
            Frame(count:2400);
            Check(R.Stage==LanternStage.Defeated && R.Ending==LanternEnding.None && D.Hp==0,"defeat");
            Frame(key:Retry);
            Check(D==null && R.Attempt==2 && R.Aid==LanternAid.None,"clear duel");
            Guide();
            Check(!ReferenceEquals(old,D) && D.Hp==D.MaxHp && !R.Resolve(1,1,LanternBeat.Cleared),"new duel");
            Frame(key:Pause);
            Check(R.Left && R.Stage==LanternStage.Aborted && R.Ending==LanternEnding.None,"leave");
        }
        Console.WriteLine("PASS: 12 real duels + 4 defeats/retries/aborts (J26 + P46 + P47)");
    }
}
