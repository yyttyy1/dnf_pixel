using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;

// Test assembly only. No gameplay code or global event queue is replaced.
internal sealed class J02
{
    internal sealed class Move
    {
        public int n, phase, first, track, warn, locked, active, check, lastCheck, response, counter, end;
        public string attack, kind, aim, action, result, cancel;
        public bool Special => kind is "bell" or "vent" or "stamp" or "echo";
        public string Csv() => $"{n},{phase},{attack},{kind},{first},{track},{warn},{locked},{aim},{active},{check},{lastCheck},{response},{action},{counter},{result},{end},{cancel}";
    }
    internal static string Dir;
    internal static J02 Current;
    internal readonly List<Move> moves = new();
    readonly List<string> inputs = new();
    readonly BattleSimulation b;
    readonly CombatEnemy boss;
    readonly string prefix;
    Move main, echo;
    int previous, change, dead, held, heldSince, phaseTicks, stagger, startHp, level;
    string input;
    float priorLure;
    internal int t, bell, wall, ring;
    internal string Mode;
    internal static void Init(string path)
    {
        Dir = path;
        const string key = "run,mode,node,branch,";
        File.WriteAllText(Path.Combine(Dir,"moves.csv"),key+"seq,phase,attack,kind,first,track,warning,lock,aim,activation,check,lastCheck,response,action,counter,result,end,cancel\n");
        File.WriteAllText(Path.Combine(Dir,"rooms.csv"),key+"level,attackScale,maxHp,ticks,phase2,bossDied,phaseTicks,staggerTicks,ordinaryP2,specialP2,specialWarn,specialChecked,specialCounter,bell,wall,tower,rescue,reason\n");
        File.WriteAllText(Path.Combine(Dir,"input.csv"),key+"first,count,key,x,y\n");
    }
    internal J02(Campaign g,string id,string mode,string way)
    {
        Current = this;
        b = g.Battle;
        boss = b.Enemies.Single(e=>e.Definition.kind=="boss");
        prefix = $"{id},{mode},{b.EncounterId},{(b.EncounterId=="C1-04" ? way : b.EncounterBranch)},";
        Mode = mode;
        level = g.P.level;
        startHp = (int)b.MaxHp;
    }
    internal void Before(InputKey key,int x,int y)
    {
        ++t;
        if (boss.Phase==2 && boss.IsAlive)
        {
            ++phaseTicks;
            if (boss.State==EnemyState.Staggered) ++stagger;
        }
        previous = boss.Phase;
        priorLure = b.BellStep==GateBellStep.Lure && boss.State!=EnemyState.Staggered ? b.BellTimerMs : 0;
        string next = $"{key},{x},{y}";
        if (input != next)
        {
            Flush();
            heldSince = t;
            held = 0;
            input = next;
        }
        ++held;
    }
    void Flush()
    {
        if (held>0) inputs.Add($"{prefix}{heldSince},{held},{input}");
    }
    Move Begin(string attack,string kind)
    {
        var m = new Move {n=moves.Count+1,phase=boss.Phase,attack=attack,kind=kind,first=t};
        moves.Add(m);
        return m;
    }
    void Close(ref Move m,string reason=null)
    {
        if (m==null) return;
        m.end=t;
        m.cancel ??= reason;
        m=null;
    }
    static string Point(float x,float y) => FormattableString.Invariant($"{x:0.0}/{y:0.0}");
    void Lock(Move m)
    {
        m.locked=t;
        m.aim=m.kind switch {
            "bell" => Point(b.BellX,b.BellY)+"@"+Point(boss.ChargeDirection,boss.ChargeAxisY),
            "quake" => Point(b.BellFissureX,boss.Y),
            "stamp" or "flood" => Point(b.RiftAimX,b.RiftAimY),
            "echo" => Point(b.CourtEchoX,b.CourtEchoY)+"->"+Point(b.CourtDialX,b.CourtDialY),
            "vent" => Point(boss.TargetX,boss.TargetY)+(b.MineInnerVent?"/inner":"/outer"),
            _ when boss.CurrentAttack?.shape=="line" => Point(boss.ChargeDirection,boss.ChargeAxisY),
            _ => Point(boss.TargetX,boss.TargetY)
        };
    }
    void Warn(string id)
    {
        if (id=="court_echo") {echo.warn=t; return;}
        if (id=="gate_wall_charge" && main?.kind=="bell" && main.warn==0)
        {
            main.warn=t;
            Lock(main);
            return;
        }
        Close(ref main);
        string kind = id switch {
            "gate_slam" when b.BellStep==GateBellStep.Quake => "quake",
            "mine_vent" => "vent",
            "rift_reflux" => b.RiftStamp ? "stamp" : "flood",
            _ => "ordinary"
        };
        main=Begin(id,kind);
        main.warn=t;
        if (id=="rift_reflux") main.track=t;
        else Lock(main);
        if (id=="court_seal" && b.CourtEchoPending)
        {
            echo=Begin("court_echo","echo");
            Lock(echo);
        }
    }
    // Called from the corresponding actual hit test. Lines can sweep over many ticks.
    internal static void BellContact(CombatEnemy enemy)
    {
        // If the keeper is already against an edge, interception can precede the first sweep.
        if (Current?.main?.check==0 && Current.boss==enemy) Impact(enemy,"gate_wall_charge");
    }
    internal static void Impact(CombatEnemy enemy,string id)
    {
        var tr=Current;
        if (tr==null || enemy!=tr.boss) return;
        var m=id=="court_echo" ? tr.echo : tr.main;
        if (m?.attack!=id) throw new InvalidDataException($"Unmatched hit test {id} at {tr.prefix}{tr.t}");
        if (m.check==0) m.check=tr.t;
        m.lastCheck=tr.t;
        if (m.response!=0) return;
        string action=tr.b.IsJumping ? "jump" : tr.b.GuardActive ? "guard" : tr.b.Walking ? "move" : tr.b.Action.ToString();
        m.action=action+"@"+Point(tr.b.X,tr.b.Y);
        m.response=tr.t;
        m.result="no-hit";
    }
    void Counter(Move m,string result)
    {
        if (m==null) throw new InvalidDataException("Missing move for "+result);
        m.counter=t;
        m.result=result;
    }
    internal void Signal(CombatEvent e)
    {
        bool source=e.SourceId==boss.InstanceId, target=e.TargetId==boss.InstanceId;
        if (!source && !target) return;
        string id=e.Detail;
        var m = id=="court_echo" ? echo : main;
        switch (e.Type)
        {
            case CombatEventType.EnteredPhase:
                change=t;
                Close(ref main,"phase-change");
                Close(ref echo,"phase-change");
                break;
            case CombatEventType.EnemyWarning: Warn(id); break;
            case CombatEventType.EnemyAttack:
                if (m?.attack!=id) throw new InvalidDataException($"Unmatched activation {id}");
                m.active=t;
                break;
            case CombatEventType.EnemyDied: dead=t; break;
            case CombatEventType.PlayerHurt:
            case CombatEventType.PerfectBlocked:
            case CombatEventType.Blocked when target && e.SourceId=="player":
                m.result=e.Type.ToString();
                m.response=t;
                m.action=(e.Type==CombatEventType.PlayerHurt ? "hit" : e.Type.ToString())+"@"+Point(e.X,e.Y);
                break;
            case CombatEventType.WallStunned:
                if (id=="gate_wall_charge") {wall=t; Counter(main,"wall");}
                else Counter(main,id);
                break;
            case CombatEventType.Interrupted when target:
                if (e.SourceId=="world.gate_chime")
                {
                    bell=t;
                    Counter(main,main.result=="wall" ? "wall+bell" : "bell");
                }
                else if (id=="court_echo" || id=="rift_rebound") Counter(m,id);
                else if (m!=null)
                {
                    if (e.SourceId=="world.bell") ring=t;
                    m.cancel=e.SourceId=="world.bell" ? "tower-bell" : "break";
                    Counter(m,m.cancel);
                    m.response=t;
                    m.action=m.cancel;
                }
                break;
        }
    }
    internal void After()
    {
        if (previous==1 && boss.Phase==2 && change==0) throw new InvalidDataException("No phase signal");
        if (!boss.IsAlive || b.Hp<=0)
        {
            string reason=!boss.IsAlive ? "boss-death" : "player-death";
            Close(ref main,reason);
            Close(ref echo,reason);
            return;
        }
        if (b.BellStep==GateBellStep.Lure)
        {
            if (main==null) main=Begin("gate_wall_charge","bell");
            if (main.track==0 && b.BellTimerMs<priorLure) main.track=t;
        }
        if (main?.attack=="rift_reflux" && b.RiftSealed && main.locked==0) Lock(main);
        if (main?.attack=="court_arc" && b.CourtCounter!=null && main.counter==0) Counter(main,b.CourtCounter);
        if (boss.State==EnemyState.Approaching && b.BellStep!=GateBellStep.Lure)
        {
            Close(ref main);
            Close(ref echo);
        }
    }
    internal string Finish(Campaign g,string reason)
    {
        Close(ref main,reason);
        Close(ref echo,reason);
        Flush();
        Current=null;
        foreach (var m in moves)
        {
            if (m.end<m.first || (m.check>0 && (m.locked==0 || m.active==0 || m.check<m.active || m.lastCheck>m.end)) ||
                (m.check==0 && m.cancel==null)) throw new InvalidDataException(prefix+m.Csv());
        }
        var p=moves.Where(m=>m.phase==2).ToList();
        var s=p.Where(m=>m.Special).ToList();
        int ordinary=p.Count(m=>!m.Special && m.kind!="quake");
        int count=s.Count(m=>m.result is "bell" or "mine.recoil" or "rift_rebound" or "court_echo");
        string row=FormattableString.Invariant($"{prefix}{level},{b.AttackScale:0.000},{startHp},{t},{change},{dead},{phaseTicks},{stagger},{ordinary},{s.Count},{s.Count(m=>m.warn>0)},{s.Count(m=>m.check>0)},{count},{bell},{wall},{ring},{g.First.HiddenEventResolved},{reason}");
        File.AppendAllLines(Path.Combine(Dir,"input.csv"),inputs);
        File.AppendAllLines(Path.Combine(Dir,"moves.csv"),moves.Select(m=>prefix+m.Csv()));
        File.AppendAllText(Path.Combine(Dir,"rooms.csv"),row+"\n");
        return string.Join(";",moves.Select(m=>m.Csv()));
    }
}
