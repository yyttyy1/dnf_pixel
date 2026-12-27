using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.MirrorHall;
using DnfPixel.MirrorTrace;

static class Check
{
    static int checks, frames;
    static readonly List<string> log = new List<string> { "case,deliveryTick,clip,deadlineMs" };
    static void Need(bool value,string message)
    {
        if (!value) throw new Exception(message);
        checks++;
    }

    sealed class Output : IDisposable
    {
        internal readonly CampaignMixer mixer = new CampaignMixer();
        internal readonly MirrorSounds audio;
        internal readonly List<string> heard = new List<string>();
        internal AudioPrefs prefs = AudioPrefs.Default;
        int tick;
        internal Output(string name)
        {
            audio = new MirrorSounds((id,ms) => {
                if (id=="StopMirror") { MirrorSounds.Stop(mixer); return; }
                Need(SoundBank.Info(id).ms > 0, "unknown clip "+id);
                if (!mixer.Emit(id,ms)) return;
                log.Add($"{name},{tick},{id},{ms}");
                heard.Add(id);
            });
            At(0);
        }
        internal void At(int time, bool pause=false, bool focus=true, bool device=true)
        {
            tick=time; mixer.Update(tick/120.0,Score.Field,prefs,pause,focus,device);
        }
        public void Dispose() => audio.Dispose();
    }

    // Ordinary walking, one intentional interaction. P48's second round reverses the lane.
    static MirrorInput Step(MirrorFrame f, int seat)
    {
        int t=f.RoundTick+1;
        if (t==481 || t<=25) return new MirrorInput(0,-1);
        if (t<=60) return default;
        bool solo=f.Seats==1;
        if (solo && t<=206) return new MirrorInput(-f.Screen);
        int turn=solo?207:61;
        if (t==turn) return new MirrorInput(interact:true);
        if (t<=turn+29) return new MirrorInput(0,1);
        if (t>300 && t<=372) return new MirrorInput(solo || seat!=f.Owner?f.Screen:-f.Screen,-1);
        return new MirrorInput(attack:t==373 || t==409);
    }

    static IEnumerable<MirrorFrame> Play(int seats)
    {
        var run=new MirrorRun(seats);
        yield return run.Frame;
        while (!run.Frame.Ended && run.Frame.Tick<1000)
            yield return run.Step(Step(run.Frame,0),Step(run.Frame,1));
        Need(run.Frame.Eligible && run.Frame.Tick==(seats==1?889:853),"manual finish");
    }

    static readonly JsonSerializerOptions json = new JsonSerializerOptions{IncludeFields=true,IgnoreReadOnlyProperties=true};
    static string State(MirrorFrame f) => JsonSerializer.Serialize(f,json);

    static void Game(int seats)
    {
        var baseline=Play(seats).ToList();
        using var live=new Output("live"+seats);
        using var silent=new Output("silent"+seats);
        silent.prefs.SfxMuted=true;
        using var guest=new Output("sixTick"+seats);
        var window=new List<MirrorEvent>();
        foreach (var f in Play(seats))
        {
            frames++;
            int before=live.heard.Count;
            live.At(f.Tick); silent.At(f.Tick);
            foreach (var output in new[]{live,silent})
            {
                output.audio.Push(f); output.audio.Push(f);
                output.audio.Push(baseline[Math.Max(0,f.Tick-2)]);
            }
            Need(live.heard.Count-before<=1,"one per tick");
            Need(!silent.heard.Any() && silent.mixer.Voices.All(v=>v==null),"muted");
            Need(State(baseline[f.Tick])==State(f),"gameplay drift");
            window.AddRange(f.Events);
            if ((f.Tick%6==0 && f.Tick!=66) || f.Ended)
            {
                guest.At(f.Tick);
                window.RemoveAll(e=>e.Tick<f.Tick-12);
                guest.audio.Push(f,window); guest.audio.Push(f,window);
            }
        }
        Need(live.heard.SequenceEqual(guest.heard),"missed snapshot or duplicate");
        Need(live.heard.Count(x=>x=="MirrorRebound")==2 && live.heard.Count(x=>x=="MirrorTurn")==2 &&
            live.heard.Count(x=>x=="MirrorLock")==2 && live.heard.Last()=="MirrorClear", "both sides");
    }

    static void FailureAndRetry()
    {
        var run = new MirrorRun();
        using var output = new Output("miss");
        output.audio.Push(run.Frame);
        for (int t=1;t<=1200 && !run.Frame.Ended;t++)
        {
            output.At(t);
            output.audio.Push(run.Step(default));
        }
        var old = run.Frame;
        Need(old.Ended && !old.Won && output.heard.Last()=="MirrorDefeat" && output.heard.Contains("MirrorMiss"),"failure");
        output.audio.Push(run.Retry());
        int count = output.heard.Count;
        output.audio.Push(old); output.audio.Push(run.Frame);
        Need(output.heard.Last()=="MirrorSample" && output.heard.Count==count,"retry and stale attempt");
        Need(output.mixer.Emit("UiConfirm"),"unrelated menu");
        output.Dispose(); output.audio.Push(run.Retry());
        Need(output.mixer.Voices.Single(v=>v!=null).Id=="UiConfirm","no cross-stop");

        using var drill=new Output("drill");
        var mark=new MirrorRun(1,MirrorMode.Mark);
        for(int i=1;i<=300;i++)
        {
            drill.At(i);
            drill.audio.Push(mark.Step(new MirrorInput(0,i<=25?-1:i>60?1:0)));
        }
        Need(mark.Frame.Won && !mark.Frame.Eligible && drill.heard.Last()=="MirrorRay","no false break");
        using var opening=new Output("break");
        opening.audio.Push(new MirrorRun(1,MirrorMode.Break).Frame);
        Need(opening.heard.Single()=="MirrorBreak","break practice");
        using var late = new Output("stale");
        var pair = Play(2).ToArray();
        late.audio.Push(pair[313],pair[300].Events);
        Need(late.heard.Count==0,"expired recovery window");
    }

    static void Mix()
    {
        using var o=new Output("levels");
        var m=o.mixer;
        foreach (var line in File.ReadLines("bank.csv").Skip(1))
        {
            var row=line.Split(',');
            Need(SoundBank.Info(row[0])==(int.Parse(row[1]),int.Parse(row[2])),"bank mismatch");
        }
        o.At(1,pause:true);
        Need(!m.Emit("MirrorLock") && m.Emit("UiMirrorOpen"),"pause routes");
        o.At(2,focus:false); Need(!m.Emit("UiMirrorPlay"),"unfocused");
        o.At(3,device:false); Need(!m.Emit("MirrorSample"),"device gone");
        o.prefs.Master=50; o.prefs.Sfx=40;
        o.At(4); Need(m.SfxGain==.20f && !m.Voices.Any(v=>v!=null),"restore levels");
        o.prefs.Muted=true; o.At(5); o.audio.Push(new MirrorRun().Frame);
        o.prefs.Muted=false; o.At(6); o.audio.Push(new MirrorRun().Frame);
        Need(o.heard.Count==0,"no mute backlog");
        for (int i=0;i<50;i++)
        {
            foreach (var id in new[]{"MirrorLock","MirrorRebound","MirrorSample","UiMirrorPlay","UiMirrorSeek","UiMirrorOpen"})
                m.Emit(id);
            Need(m.Voices.Count(v=>v!=null && v.Id.StartsWith("Mirror"))<=2 &&
                m.Voices.Count(v=>v!=null && v.Id.StartsWith("UiMirror"))<=2,"voice cap");
        }
    }

    static void Review()
    {
        var config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions{IncludeFields=true});
        var skills=new[]{"swordsman_edge_storm"};
        var room=new BattleSimulation(config,false,new CombatBuild(skills),skills);
        room.StartRoom(1);
        var trace=new TraceRecorder(room,1,0);
        foreach(var frame in Play(2).Skip(1).Take(325))
        {
            room.Tick(new CombatCommand(basicAttack:frame.Tick==1));
            Need(trace.Mirror(frame),"pair recording");
        }
        var panel=new ReviewPanel(trace.Finish());
        using var output=new Output("review");
        output.audio.Bind(panel); output.audio.Bind(panel);
        output.At(0,true); panel.Open(); panel.Open();
        output.At(24,true);
        for (int i=2;i<=280;i++) panel.Seek(i);
        Need(output.heard.Count==2,"scrub gate");
        output.At(48,true); panel.Toggle();
        panel.Advance(20.0/120);
        Need(panel.Tick==300 && panel.MirrorLine().Contains("破屏"),"silent visible rebound");
        output.At(72,true); panel.Toggle();
        output.At(96,true); panel.Close(); panel.Close();
        output.audio.Bind(new ReviewPanel(panel.Track)); panel.Open(); panel.Seek(45);
        Need(string.Join(",",output.heard)=="UiMirrorOpen,UiMirrorSeek,UiMirrorPlay,UiMirrorPause,UiMirrorClose", "review leakage");
    }

    static void Main()
    {
        Game(1); Game(2); FailureAndRetry(); Mix(); Review();
        File.WriteAllText("plays.csv",string.Join("\n",log)+"\n");
        Console.WriteLine($"P69 PASS {checks} assertions; {frames} frames incl. entry; {log.Count-1} cues");
    }
}
