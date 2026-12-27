using System;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Combat.BattleSimulation;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void Place(float x, float y, int facing = 1) { X=x; Y=y; Facing=facing; }
    }
}

public static class KeeperTests
{
    static CombatConfig config;
    static readonly CourtCues cues = new CourtCues(new GameObject("fixture").transform);
    static void Check(bool ok, string test) { if (!ok) throw new Exception(test); }
    static BattleSimulation Room(string branch = "C4-A")
    {
        var row = config.progression.Single(r => r.level == 84);
        var b = new BattleSimulation(config, true, new CombatBuild {
            maxHp=row.baseHp, maxMp=row.baseMp, attackScale=row.baseAttack / config.progression[0].baseAttack });
        b.StartEncounter("C4-04",branch);
        return b;
    }
    static void Wait(BattleSimulation b, Func<bool> reached, int cap=1800)
    {
        while (!b.Finished && cap-- > 0 && !reached()) b.Tick(default);
        Check(reached(), $"timeout {b.ElapsedMs}, {b.CourtKeeper.State}, {b.CourtKeeper.CurrentAttack?.id}");
    }
    static void PhaseTwo(BattleSimulation b, float x, float y)
    {
        var boss = b.CourtKeeper;
        Wait(b,()=>boss.IsWarning);
        boss.Health = boss.MaxHealth * .5f + 1;
        b.Place(boss.X - 45, boss.Y);
        b.Tick(new CombatCommand(basicAttack:true));
        Wait(b,()=>boss.Phase == 2);
        Check(b.CourtWall == null && !b.CourtCoreOpen && boss.State == EnemyState.Staggered, "cancel old cast");
        b.Place(x,y);
        Wait(b,()=>b.CourtEchoPending);
        Check(boss.CurrentAttack.id == "court_seal" && b.CourtEchoX == x && b.CourtEchoY == y, "recorded position");
    }
    static SpriteRenderer Find(string name) => SpriteRenderer.All.Single(s=>s.Visible && s.sprite.texture.name == name);
    static void Cross(BattleSimulation b)
    {
        float prev = b.CourtEchoMs;
        int cap = 370;
        while (b.CourtEchoPending && --cap > 0)
        {
            float dx = b.CourtDialX - b.X, dy = b.CourtDialY - b.Y;
            b.Tick(new CombatCommand(Math.Abs(dx)>3 ? Math.Sign(dx) : 0, Math.Abs(dy)>2 ? Math.Sign(dy) : 0));
            Check(b.CourtEchoMs <= prev + .01f, "countdown reversed");
            prev = b.CourtEchoMs;
            cues.Draw(b,false);
            if (b.CourtOnDial) Find("Charged dial");
        }
        Check(cap>0 && b.CourtCoreOpen && b.CourtCounter=="逆转归位" && b.CourtKeeper.StateDurationMs==2650 &&
              b.CourtWall == null && b.Hp==b.MaxHp, "cross and punish");
        Check(!SpriteRenderer.All.Any(s=>s.Visible && s.sprite.texture.name=="Recorded footprint"), "stale anchor");
        int echo=0, warning=0, interrupt=0;
        while (b.TryDrainEvent(out var e)) if (e.Detail=="court_echo")
        {
            if (e.Type==CombatEventType.EnemyAttack) echo++;
            if (e.Type==CombatEventType.EnemyWarning) warning++;
            if (e.Type==CombatEventType.Interrupted) interrupt++;
        }
        Check(echo==1 && warning==1 && interrupt==1,"unique echo + reward");
        Wait(b,()=>b.CourtKeeper.IsWarning);
        Check(b.CourtKeeper.CurrentAttack.id == "court_drain" && !b.CourtCoreOpen,"reverse order after stagger");
    }
    static void ReadCounter()
    {
        foreach (var option in new[]{"rear", "parry", "break", "dodge"})
        {
            var b = Room();
            var k = b.CourtKeeper;
            Wait(b,()=>k.IsWarning);
            if (option=="parry")
            {
                b.Place(k.X-45,k.Y);
                Wait(b,()=>k.StateDurationMs - k.StateMs < 70);
                b.Tick(new CombatCommand(guard:true));
            }
            else if (option=="rear") b.Place(k.X+45,k.Y,-1);
            else b.Place(k.X-45, Front);
            Wait(b,()=>k.State == EnemyState.Recovering);
            if (option=="rear" || option=="parry")
            {
                Check(b.CourtCoreOpen && k.StateDurationMs==1570 && b.Hp == b.MaxHp,"arc counter "+option);
                continue;
            }
            Check(!b.CourtCoreOpen && b.Hp==b.MaxHp, "ordinary dodge");
            Wait(b,()=>k.CurrentAttack?.id=="court_drain");
            b.Place(k.X-45,k.Y);
            if (option=="break")
            {
                b.Tick(new CombatCommand(@break:true));
                Wait(b,()=>b.CourtCoreOpen);
                Check(k.State==EnemyState.Staggered && k.StateDurationMs==1550, "drain interrupt");
            }
            else
            {
                Wait(b,()=>k.CurrentAttack?.id=="court_seal");
                Wait(b,()=>b.CourtCoreOpen);
                Check(k.StateDurationMs==1920 && b.CourtCounter==null,"ordinary third opening");
            }
        }
    }
    static void EchoTests()
    {
        foreach (var x in new[]{Left,530f,700f,Right})
        foreach (var y in new[]{Back,Front})
        {
            var b=Room(); PhaseTwo(b,x,y);
            cues.Draw(b,false);
            Find("Counter dial");
            var tex = Find("Recorded footprint").sprite.texture;
            for (int j=0;j<tex.height;j++) for (int i=0;i<tex.width;i++)
                Check((tex.pixels[j*tex.width+i].a>0)==CourtContains(i+.5f-80,j+.5f-39,80,39),"footprint geometry");
            int budget=Sprite.All.Count;
            for (int i=0;i<30;i++) cues.Draw(b,true);
            Check(b.CourtEchoMs==2250 && Sprite.All.Count==budget,"paused markers");
            Cross(b);
        }
        foreach (float dx in new[]{0f, -80f, -80.01f, -96f})
        {
            var b=Room(); PhaseTwo(b,500,500);
            // Move away from the separate wall to isolate only the echo's edge.
            b.Place(500+dx*Math.Sign(b.CourtDialX-500),500);
            Wait(b,()=>!b.CourtEchoPending);
            Check(b.Hp==b.MaxHp - (Math.Abs(dx)<=80 ? 86 : 0) && !b.CourtCoreOpen,"outer boundary "+dx);
        }
        var retry=Room(); PhaseTwo(retry,600,550);
        Wait(retry,()=>retry.CourtWall.Active);
        cues.Draw(retry,false);
        retry.RetryRoom(); cues.Draw(retry,true);
        Check(!retry.CourtEchoPending && retry.CourtEchoMs==0 && retry.CourtWall==null && !retry.CourtCoreOpen &&
              !SpriteRenderer.All.Any(s=>s.Visible && s.sprite.texture.name=="Recorded footprint"),"retry");
        retry.StartEncounter("C2-01"); cues.Draw(retry,false);
        Check(!SpriteRenderer.All.Any(s=>s.Visible) && retry.CourtKeeper==null, "switch chapter");
    }
    static void FullRun()
    {
        var idle=Room(); Wait(idle,()=>idle.Finished,18000);
        Check(idle.Phase==BattlePhase.Defeated,"idle victory");
        int wins=0, phases=0, echoes=0; float min=float.MaxValue;
        foreach (var route in new[]{"C4-A","C4-B"}) for(int delay=0; delay<=24; delay++)
        {
            var b=Room(route); var twin=Room(route);
            int won=0;
            for(int i=0;i<14000 && !b.Finished;i++)
            {
                var cmd=i<delay ? default : BattlePilot.Next(b,i-delay);
                b.Tick(cmd); twin.Tick(cmd);
                if (delay==0) cues.Draw(b,false);
                Check((b.Hp,b.Mp,b.X,b.Y,b.Phase,b.CourtCounter)==(twin.Hp,twin.Mp,twin.X,twin.Y,twin.Phase,twin.CourtCounter),"replay drift");
                while(b.TryDrainEvent(out var e))
                {
                    Check(twin.TryDrainEvent(out var f) && f.Equals(e),"event drift");
                    if(e.Type==CombatEventType.EnteredPhase) phases++;
                    if(e.Type==CombatEventType.EnemyAttack && e.Detail=="court_echo") echoes++;
                    if(e.Type==CombatEventType.Victory) won++;
                }
                Check(!twin.TryDrainEvent(out _), "extra events");
            }
            if (b.Phase==BattlePhase.Completed && won==1) wins++;
            min=Math.Min(min,b.Hp);
        }
        Console.WriteLine($"Lv84 both routes, 0-200ms: wins {wins}/50, entered phase {phases}, echoes {echoes}, minHP {min}");
        Check(wins==50 && phases==50 && echoes>0,"pilot survival or missed mechanic");
    }
    public static void Run(CombatConfig cfg)
    {
        config=cfg;
        ReadCounter(); Console.WriteLine("PASS rear, parry, break, ordinary dodge and core window");
        EchoTests(); Console.WriteLine("PASS 8 corners/edges, dial, pulse bounds, pause and retry");
        FullRun();
        cues.Dispose(); cues.Dispose();
        Check(Sprite.All.All(s=>s.destroyed && s.texture.destroyed),"leaked sprite");
        Console.WriteLine("PASS twin replay, visual purity, idle defeat, resources released");
    }
}
