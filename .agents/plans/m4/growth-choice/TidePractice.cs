using System;
using System.Linq;
using System.Diagnostics;
using System.Threading;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

// Candidate only. The practice arena cannot call a campaign grant or access storage.
public static class TidePractice
{
    const string Spin="swordsman_whirlwind", Counter="swordsman_parry";
    const InputActionId F=InputActionId.SkillSlotF, G=InputActionId.SkillSlotG;
    public class Stop { public int level; public string node; public string[] claims, skills; }
    public static bool Offered(Stop stop) => stop.node=="C3-04" && stop.level>=51 && stop.level<=60 &&
        stop.claims.Contains("c3_c03_clear") && stop.claims.Contains("c3_q04_record") &&
        !stop.claims.Contains("c3_c04_boss") && new[]{Spin,Counter,"swordsman_guard"}.All(stop.skills.Contains);
    public class Score { public int hits, perfect, hurt, mp, cast; public float cost; public bool passed; }
    static Score Round(CombatConfig config, Stop stop, bool counter, Func<int,char> read)
    {
        if(!Offered(stop)) throw new InvalidOperationException("No safe practice stop");
        var build=new CombatBuild(stop.skills);
        var id=counter?Counter:Spin;
        var slot=counter?G:F;
        var error=SkillLoadout.Empty.Change(slot,null,id,build,out var trial);
        if(error!=null) throw new InvalidOperationException(error);
        var battle=new BattleSimulation(config,counter,build,trial.Snapshot(build));
        battle.StartRoom(1);
        var dummy=battle.Enemies[0];
        foreach(var other in battle.Enemies.Skip(1)) {other.Health=0;other.State=EnemyState.Dead;}
        dummy.Y=battle.Y; dummy.Health=1000;
        dummy.CurrentAttack=config.EnemyAttack("thrower_stone");
        dummy.State=EnemyState.Warning; dummy.StateMs=0; dummy.StateDurationMs=50000;
        var s=new Score();
        for(int t=1;t<=300;t++) {
            // One target passes in front, then behind. Counter practice instead has one fixed incoming hit.
            dummy.X=battle.X+(counter?48:t<135||t>200?200:t<167?48:-48);
            if(counter && t==150) {
                dummy.TargetX=battle.X;dummy.TargetY=battle.Y;dummy.State=EnemyState.Attacking;
                dummy.StateMs=0; dummy.StateDurationMs=dummy.CurrentAttack.activeMs;dummy.AttackResolved=false;
            }
            char key=read(t);
            if(key=='Q') break;
            var action=key=='F'?F:key=='G'?G:InputActionId.None;
            battle.Tick(new CombatCommand(guard:counter && key=='D',equippedSkillId:trial.Resolve(action,build)));
            while(battle.TryDrainEvent(out var e)) {
                if(e.Type==CombatEventType.PerfectBlocked) s.perfect++;
                if(e.Type==CombatEventType.PlayerHurt) s.hurt++;
                if(e.Type==CombatEventType.ActionStarted && e.Detail==id) { s.cast=t; s.cost+=config.Skill(id).mp; }
                if(e.Type==CombatEventType.Hit && e.Detail==id) s.hits++;
            }
            if(counter && t==150) {dummy.State=EnemyState.Warning;dummy.StateMs=0;dummy.StateDurationMs=50000;}
        }
        s.mp=(int)battle.Mp;
        s.passed=s.cast>0 && (counter ? s.perfect==1 && s.hits==1 && s.hurt==0 : s.hits==2);
        return s;
    }
    public static object Check(CombatConfig config, Stop[] stops)
    {
        Score w=null,p=null;
        foreach(var stop in stops) {
            w=Round(config,stop,false,t=>t==120?'F':' ');
            p=Round(config,stop,true,t=>t==144?'D':t==205?'G':' ');
            var early=Round(config,stop,false,t=>t==1?'F':' ');
            var noGuard=Round(config,stop,true,t=>t==205?'G':' ');
            var missed=Round(config,stop,true,t=>t==144?'D':t==250?'G':' ');
            if(!w.passed || !p.passed || early.hits!=0 || noGuard.cast!=0 || noGuard.hurt==0 || missed.perfect!=1 || missed.cast!=0)
                throw new Exception($"bad drill {w.cast} {w.hits} {p.cast} {p.perfect} {p.hits} {early.hits} {noGuard.hurt} {missed.perfect} {missed.cast}");
        }
        var a=stops[0];
        var bad=new[]{new Stop{node="C3-03",level=a.level,claims=a.claims,skills=a.skills},
            new Stop{node=a.node,level=50,claims=a.claims,skills=a.skills},
            new Stop{node=a.node,level=a.level,claims=a.claims.Append("c3_c04_boss").ToArray(),skills=a.skills},
            new Stop{node=a.node,level=a.level,claims=a.claims.Where(c=>c!="c3_q04_record").ToArray(),skills=a.skills},
            new Stop{node=a.node,level=a.level,claims=a.claims,skills=a.skills.Where(s=>s!=Counter).ToArray()}};
        if(bad.Any(Offered)) throw new Exception("gate failed");
        return new {stops=stops.Length,rounds=stops.Length*5,deniedStops=bad.Length,spin=w,counter=p};
    }
    public static void Play(CombatConfig config, Stop stop)
    {
        if(Console.IsInputRedirected) throw new Exception("请用交互终端运行");
        for(;;) {
            Console.WriteLine($"\n潮眼 · 舟册已读 Lv.{stop.level}  |  1 旋风双扫   2 精挡反击   Q 跳过 / 返回\n独立练习，无消耗、无奖励，不改变正式装配。");
            var pick=Console.ReadKey(true).KeyChar;
            if(pick=='q'||pick=='Q') return;
            if(pick!='1' && pick!='2')continue;
            bool counter=pick=='2';
            Console.WriteLine(counter?"1.25 秒落石，约 1.18 秒按 D 精挡，约 1.70 秒按 G 还击。":"木桩 1.13 秒进入、1.67 秒离开。约 1.00 秒按 F，前后两扫都要命中。");
            Console.WriteLine("按回车开始，Q 中止。每轮 2.5 秒。");
            if(Console.ReadKey(true).Key!=ConsoleKey.Enter)continue;
            var clock=Stopwatch.StartNew();
            var result=Round(config,stop,counter,t=>{
                while(clock.Elapsed.TotalSeconds<t/120.0) Thread.Sleep(1);
                if(t%5==0) Console.Write($"\r{t/120.0:0.00}s   "+(counter?(t<130?"蓄力   ":t<=150?"D 精挡 ":t<195?"收势   ":"G 还击 "):(t<100?"靠近   ":t<=140?"F 旋风 ":"过桩   ")));
                return Console.KeyAvailable?char.ToUpperInvariant(Console.ReadKey(true).KeyChar):' ';
            });
            Console.WriteLine($"\n{(result.passed?"达成":"未达成")}  命中 {result.hits}  精挡 {result.perfect}  受击 {result.hurt}  技能耗蓝 {result.cost}");
        }
    }
}
