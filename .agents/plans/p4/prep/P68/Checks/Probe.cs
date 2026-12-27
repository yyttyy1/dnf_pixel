using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.LanternWalk;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

static class Probe
{
    static CombatConfig config;
    static readonly List<string> events = new List<string> { "order,hero,goal,frame,tick,phase,cue,hint" };
    static readonly HashSet<string> keys = new HashSet<string>();
    static readonly List<(int x,int y,InputActionId key,string state)> tape = new List<(int,int,InputActionId,string)>();
    static LanternRun run;
    static M4Game ui;
    static AudioPrefs levels;
    static LanternRoute R => run.Route;
    static LanternDuel D => run.Duel;
    static string hint => LanternGuide.Hint(run.Hint(_=>"F8"),R,D);
    static string scenario;
    static int calls,compared;
    static void Must(bool ok,string message)
    {
        if (!ok) throw new Exception($"{scenario}: {message} @ {run?.Age} {D?.Phase} {D?.Tick} {hint}");
    }
    static void Start(LanternOrder order,bool summoner)
    {
        ui?.sounds.Dispose();
        AudioSource.Plays.Clear();
        ui = new M4Game();
        levels = AudioPrefs.Default;
        run = new LanternRun(order,summoner,config);
        ui.Attach(run);
        calls = 0;
        run.Commit = end => ++calls==1 ? LanternSave.Retry : LanternSave.Saved;
    }
    static void Sync(bool paused=false,bool focused=true)
    {
        Time.realtimeSinceStartupAsDouble += 1.0/120;
        ui.sounds.Sync(Score.None,levels,paused,focused);
    }
    static string Step(int x,int y,InputActionId key)
    {
        int before = AudioSource.Plays.Count;
        run.Frame(CombatFrameClock.TickMs,x,y,k=>k==key,false);
        Sync();
        Must(AudioSource.Plays.Count<=before+1,"duplicate notification played twice");
        if (AudioSource.Plays.Count>before)
        {
            var sound = AudioSource.Plays.Last();
            Must(Math.Abs(sound.gain-levels.SfxGain)<.0001f,"gain");
            keys.Add(sound.id);
            events.Add($"{scenario},{run.Age},{D?.Tick ?? 0},{D?.Phase.ToString() ?? R.Stage.ToString()},{sound.id},{hint}");
        }
        return $"{run.Age}/{R.Attempt}/{R.Stage}/{R.Copper}/{R.Kite}/{R.CartX}/{run.X}/{run.Y}/{run.Facing}/{R.Tick}/{R.Ending}/{R.Sealed}/{calls}/{run.Pending}/{hint}"+
            (D==null ? "" : $"/{D.Hp}/{D.Mp}/{D.Phase}/{D.PhaseTick}/{D.Warning}/{D.SpriteIndex}/{D.EnemyX}/{D.EnemyY}/{D.EnemyFacing}/{D.EnemyHp}/{D.Sealed}/{D.Action}/{D.Segment}");
    }
    static void Frame(int x=0,int y=0,InputActionId key=None,int n=1)
    {
        for (int i=0;i<n;i++) tape.Add((x,y,key,Step(x,y,key)));
    }
    static int Count(string suffix) => AudioSource.Plays.Count(s=>s.id=="Lantern"+suffix);
    static void Lead()
    {
        int dir = R.FirstCopper ? -1 : 1;
        Must(hint.Contains(dir<0 ? "向左" : "向右"),"rail direction");
        Frame(dir,n:176);
        Must(hint.Contains("F8") && R.CanLight,"remapped interaction");
        Frame(key:Interact);
        Frame(-dir,n:352);
        Frame(key:Interact);
        Must(R.InCombat && D.Tick==0 && D.HasDecoy,"start");
        Must(hint.Contains(R.FirstCopper ? "真身：左上" : "真身：右下"),"wrong decoy");
    }
    static void Play(LanternEnding goal)
    {
        // Ordinary axes and basic attack only; wait long enough to force the intended rescue route.
        int wait = goal==LanternEnding.Guarded ? 150 : goal==LanternEnding.Reclaimed ? 278 : 440;
        Frame(n:wait);
        while (R.InCombat && D.Tick<3800)
        {
            if (D.Puppet && D.SafeSide && Math.Abs(D.SafeX-D.X)>2)
            {
                if (D.Warning && Math.Abs(D.SafeX-D.X)>4)
                    Must(hint.Contains(D.SafeX<D.X ? "背侧：左" : "背侧：右"),"unsafe side");
                Frame(Math.Sign(D.SafeX-D.X),Math.Sign(D.SafeY-D.Y));
                continue;
            }
            int dx = Math.Sign(D.EnemyX-D.X), reach = D.Carrying && !run.Summoner ? 18 : 46;
            if (Math.Abs(D.Y-D.EnemyY)>5 || Math.Abs(D.EnemyX-D.X)>reach)
                Frame(Math.Abs(D.EnemyX-D.X)>reach ? dx : 0,Math.Sign(D.EnemyY-D.Y));
            else Frame(dx!=D.Facing ? dx : 0,key:(!D.Puppet || D.Phase==MaskPhase.Open) && D.Action==CombatAction.None ? BasicAttack : None);
        }
        Must(R.Stage==LanternStage.Raising && R.Ending==goal,"ending");
        Must(Count("Dock")==2 && Count("Copper")==1 && Count("Kite")==1 && Count("Wheel")>0,"rail cues");
        Must(Count("Grab")==1 && Count("Theft")== (goal==LanternEnding.Guarded ? 0 : 1),"theft");
        Must(Count("Reclaim")== (goal==LanternEnding.Reclaimed ? 1 : 0),"reclaim");
        Must(Count("Open")>0 && Count("Open")==Count("Raise"),"open window");
        Must(Count("Seal")==Count("Free") && Count("Free")== (goal==LanternEnding.Uncovered ? 1 : 0),"sealed flame");
        int plays = AudioSource.Plays.Count;
        Frame(key:Interact);
        Frame(key:Pause);
        Must(run.Pending && !R.Left && calls==1,"write lock");
        Frame(key:Interact);
        Must(R.Left && calls==2 && AudioSource.Plays.Count==plays && AudioSource.Active.Count==0,"saved return");
    }
    static void Replay(int mode)
    {
        Start(R.Order,run.Summoner);
        levels.Muted = mode==1;
        levels.SfxMuted = mode==2;
        if (mode==3) AudioSettings.outputSampleRate=0;
        if (mode==4) run.Cue=null;
        foreach (var item in tape)
        {
            Must(Step(item.x,item.y,item.key)==item.state,"replay drift "+mode);
            compared++;
        }
        Must(AudioSource.Plays.Count==0,"muted output");
        AudioSettings.outputSampleRate=48000;
        levels = AudioPrefs.Default;
        Sync();
        Must(AudioSource.Plays.Count==0,"stale output on restore");
    }

    static void Conflicts(LanternOrder order,bool hero)
    {
        scenario=$"{order},{(hero ? "Summoner" : "Swordsman")},Clash";
        Start(order,hero);
        Lead();
        Frame(n:206);
        Frame(key:hero ? None : BasicAttack);
        Frame(n:28);
        Frame(key:hero ? BasicAttack : None);
        Must(R.Tick==236 && Count("Theft")==0 && Count("Reclaim")==1 && R.Flame==LanternState.Recovered,"simultaneous theft/reclaim");
        ui.sounds.Queue("UiConfirm",0);
        ui.Leave(R);
        Sync();
        Must(AudioSource.Active.Single().clip.key=="UiConfirm","exit cleared other UI");

        scenario=$"{order},{(hero ? "Summoner" : "Swordsman")},Retry";
        Start(order,hero);
        Lead();
        Frame(n:2400);
        Must(R.Stage==LanternStage.Defeated && Count("Pounce")>0 && AudioSource.Active.Count==0,"idle");
        Frame(key:Retry);
        Lead();
        Must(R.Attempt==2 && Count("Dock")==4 && Count("Copper")==2 && Count("Kite")==2,"retry tones");
        Frame(key:Pause);
        ui.Leave(R);
        Sync();
        Must(R.Left && AudioSource.Active.Count==0,"abort");
    }

    static void EdgeCases()
    {
        scenario="CopperFirst,Swordsman,Edges";
        Start(LanternOrder.CopperFirst,false);
        Frame(1,n:50);
        Must(hint.Contains("灯车：左") && AudioSource.Plays.Count==0,"walked away");
        Frame(-1,n:50);
        Frame(n:80);
        Must(AudioSource.Plays.Count==0,"idle cart");
        levels.Master=25;
        Frame(-1);
        Must(AudioSource.Plays.Single().gain==.2f,"master volume");
        levels.SfxMuted=true;
        Frame(-1,n:36);
        levels.SfxMuted=false;
        Frame();
        Must(Count("Wheel")==1 && AudioSource.Active.Count==0,"stale wheel");
        Frame(-1,n:36);
        Must(Count("Wheel")==2,"wheel resume");
        Sync(paused:true);
        Must(AudioSource.Active.Count==0,"pause");
        ui.sounds.Queue("LanternTheft",0);
        Sync(focused:false);
        Sync();
        Must(Count("Theft")==0,"focus replayed");
        Resources.Missing="LanternCopper";
        Frame(-1,n:103);
        Frame(key:Interact);
        Must(Resources.Warnings==1 && Count("Copper")==0 && R.Copper==LanternState.Burning,"missing clip");
        Resources.Missing=null;
        var mix = new CampaignMixer();
        mix.Update(0,Score.None,AudioPrefs.Default,false,true,true);
        for (int i=0;i<4;i++) Must(mix.Emit("LanternReclaim"),"fill");
        Must(!mix.Emit("LanternWheel") && mix.Emit("LanternRaise",900) && mix.Emit("LanternPounce",600),"priority");
        Must(mix.Voices[0].Impact==.9 && mix.Voices[1].Impact==.6,"warning slots");
    }

    static void Main(string[] args)
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]),new JsonSerializerOptions {IncludeFields=true});
        foreach (var order in new[]{LanternOrder.CopperFirst,LanternOrder.KiteFirst})
        foreach (var hero in new[]{false,true})
        {
            foreach (var goal in new[]{LanternEnding.Guarded,LanternEnding.Reclaimed,LanternEnding.Uncovered})
            {
                scenario=$"{order},{(hero ? "Summoner" : "Swordsman")},{goal}";
                tape.Clear();
                Start(order,hero);
                Lead();
                Play(goal);
                Console.WriteLine($"PASS {scenario} frames={tape.Count} cues={AudioSource.Plays.Count} HP={D.Hp}");
                for (int i=1;i<=4;i++) Replay(i);
            }
            Conflicts(order,hero);
        }
        EdgeCases();
        ui.sounds.Dispose();
        Must(keys.Count==12,"unplayed cue");
        Console.WriteLine($"PASS 12 outcomes x 4 replays: {compared} identical states + hints; {keys.Count} effects reached");
        Console.WriteLine("PASS 4 same-tick rescues, 4 idle losses/retries/aborts, write locks, duplicate callbacks, mixer routing, pause/focus, missing clip");
        File.WriteAllLines("events.csv",events);
    }
}
