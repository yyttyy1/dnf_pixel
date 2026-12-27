using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.MirrorTrace;
using DnfPixel.P100;
using static DnfPixel.P53.EchoBench;
using static DnfPixel.Input.InputActionId;

static partial class BladeCheck
{
    static int stale, resumed;
    static readonly List<object> rows = new();

    static Beat Step(Lane lane,Trial t,int tick)
    {
        // Enter/leave range between pulses; check live targets, not the initial target list.
        if (t.Name=="moving" && (tick==40 || tick==65)) lane.Battle.Enemies[0].X=tick==40 ? 850 : 370;
        return lane.Step(tick);
    }

    sealed record Checkpoint(int Tick, CastId Cast, Pose Origin, int[] Pending, HitId[] Settled,
        float[] Stops, bool Frozen, float Elapsed, Sample State);

    static Checkpoint Capture(Lane lane,int tick)
    {
        var t=lane.Battle.Trial;
        return new Checkpoint(tick,t.Source,t.Anchor,Enumerable.Range(t.Pulses,3-t.Pulses).ToArray(),
            t.Hits.ToArray(),t.Stops.ToArray(),t.Flight.IsFrozen,t.Flight.ElapsedMs,Sample.Read(lane.Battle));
    }

    // Rebuild privately from the original commands. Never apply HP deltas sent by a peer.
    static void VerifyResume(Trial t,long run,int seat,string owner,Checkpoint saved,List<Beat> history)
    {
        var other=new Lane(t);
        var recorder=new TraceRecorder(other.Battle,run,seat);
        Need(other.Battle.TryWave(owner,t.Level),"rebuild from host");
        foreach(var frame in history)
        {
            var replay=Step(other,t,frame.Tick);
            Need(Dump(replay)==Dump(frame),"replay state "+frame.Tick);
            if (frame.Tick!=saved.Tick) continue;
            var expected=Dump(Capture(other,frame.Tick));
            void Check(Checkpoint point)
            {
                if (Dump(point)!=expected) throw new InvalidOperationException("stale replay");
            }
            Check(saved);
            Reject(()=>Check(saved with { Cast=saved.Cast with { Seat=1-seat } }),"seat");
            Reject(()=>Check(saved with { Cast=saved.Cast with { Owner="foreign" } }),"owner");
            Reject(()=>Check(saved with { Pending=new[]{0,1,2} }),"invented pulse");
            Reject(()=>Check(saved with { Settled=Array.Empty<HitId>() }),"lost hit");
            resumed++;
        }
        recorder.Finish();
    }

    static void Play(Trial t,bool enabled,long run,int seat)
    {
        var lane=new Lane(t);
        var battle=lane.Battle;
        string owner=seat==0 ? "hero-A" : "hero-B";
        var recorder=new TraceRecorder(battle,run,seat);
        if (enabled) Need(battle.TryWave(owner,t.Level) && !battle.TryWave(owner,t.Level),"arm exactly once");
        var trial=battle.Trial;
        var log=new List<Beat>();
        var checkpoints=new List<Checkpoint>();
        for(int tick=1;tick<=t.End;tick++)
        {
            var b=Step(lane,t,tick);
            log.Add(b);
            if (trial?.Flight==null) continue;
            if (tick==32 || tick==57)
            {
                foreach(var key in trial.Hits)
                {
                    Need(!trial.Claim(key) && !trial.Claim(key with { Target="absent" }),"duplicate contact");
                    stale+=2;
                }
                if (t.Name=="chain" || t.Name=="crowd" || t.Name=="release") checkpoints.Add(Capture(lane,tick));
            }
        }
        foreach(var cp in checkpoints) VerifyResume(t,run,seat,owner,cp,log);
        var track=recorder.Finish();
        var events=track.Events;
        int? First(Func<Beat,bool> f) => log.FirstOrDefault(f)?.Tick;
        int? Start(string id) => First(b=>b.Events.Any(e=>e.Type==CombatEventType.ActionStarted && e.Detail==id));
        int? walk=First(b=>b.After.Walking), basic=Start("BasicAttack");
        int? free=First(b=>b.Tick>=t.Start && b.After.Room==BattlePhase.Fighting && b.After.HurtMs<=0 &&
            b.After.Action==CombatAction.None && b.After.Targets.Any(x=>x.Hp>0))+1;
        int? interrupt=First(b=>b.Events.Any(e=>e.Type==CombatEventType.Interrupted && e.TargetId=="player"));
        var cast=events.Single(e=>e.Kind=="accept" && e.Skill==Skill);
        var hits=events.Where(e=>e.Kind=="hit" && e.Skill==Skill).ToArray();
        var pulses=events.Where(e=>e.Kind=="swing" && e.Skill==Skill).Select(e=>e.Tick).ToArray();
        int? transfer=events.Where(e=>e.Kind=="transfer").Select(e=>(int?)e.Tick).SingleOrDefault();
        var after=log.Last().After;
        var mp=log.Where(b=>b.Before.Mp!=b.After.Mp).Select(b=>new {b.Tick,b.After.Mp}).ToArray();
        Need(cast.Tick==t.Start && mp[0].Tick==t.Start && mp[0].Mp==log[0].Before.Mp-60 &&
             events.All(e=>e.Seat==seat && e.Run==run),"charge/owner "+t.Name+Dump(mp));
        Need(hits.All(h=>h.Action==cast.Action && h.Segment==Segment && h.Actor==(enabled ? "entity":"owner")) &&
             hits.Select(h=>(h.Target,h.Attack)).Distinct().Count()==hits.Length,"source/unique");
        foreach(var b in log) foreach(var target in b.Before.Targets)
        {
            float loss=target.Hp-b.After.Targets.Single(e=>e.Id==target.Id).Hp;
            float applied=events.Where(e=>e.Tick==b.Tick && e.Target==target.Id && e.Kind=="hit").Sum(e=>e.Amount);
            Need(Math.Abs(loss-applied)<.001f,"unaccounted damage "+t.Name+" @"+b.Tick);
        }
        if (enabled)
        {
            Need(trial.Transfers==(t.Stone==26 ? 0 : 1) && transfer==(t.Stone==26 ? (int?)null : t.Start+26),"handoff tick");
            if (transfer!=null) Need(trial.Source==new CastId(run.ToString(),seat,owner,(int)cast.Action) &&
                hits.All(h=>h.X==trial.Anchor.X && h.Y==trial.Anchor.Y) && trial.Hits.SetEquals(hits.Select(h=>
                    new HitId(trial.Source,Segment,(int)h.Attack-1,h.Target))),"detached source");
        }
        if (t.Stone!=0) Need(interrupt==t.Stone,"actual stone timing");
        if (t.Name=="chain")
        {
            Need(enabled ? basic==57 && Start("Chase")==88 && mp.Select(x=>x.Mp).SequenceEqual(new float[]{371,383,363}) &&
                 mp[1].Tick==86 && Math.Abs(battle.ChaseCooldownMs-3571.667f)<.01f : basic==null && mp.Length==1,
                 "gear ownership: "+Dump(mp)+" chase "+battle.ChaseCooldownMs);
        }
        if (t.Name=="break" && enabled) Need(Start("Break")==57 && hits.Length==3 &&
            !log[75].Events.Any(e=>e.Type==CombatEventType.Interrupted),"wave treated as break");
        if (t.Name=="moving") Need(hits.Select(e=>e.Attack).SequenceEqual(new long[]{1,3}),"moving target");
        if (t.Name=="retry" || t.Name=="leave")
        {
            Need(t.Name=="retry" ? lane.Session.RetryRoom() : lane.Session.LeaveDungeon(out _),"close");
            if (enabled) Need(trial.Closed && trial.Flight==null && !trial.Claim(trial.Hits.Single()),"late after close");
            if (t.Name=="retry" && enabled)
            {
                lane.PlaceTargets();
                var next=new TraceRecorder(battle,run+1000,seat);
                Need(battle.TryWave(owner,t.Level),"retry arm");
                for(int i=1;i<=120;i++) Step(lane,t,i);
                Need(!battle.Trial.Hits.Overlaps(trial.Hits) && battle.Trial.Hits.Count==3 &&
                    next.Finish().Events.Count(e=>e.Kind=="hit")==3,"late pulse after retry");
            }
        }
        if (enabled && (t.Name=="clear" || t.Name=="defeat"))
            Need(trial.Closed && trial.Flight==null && basic==null && hits.Length==1,"terminal room");
        rows.Add(new {t.Name,enabled,run,seat,owner,cast.Action,cast.Tick,free,walk,basic,interrupt,transfer,
            anchor=trial?.Anchor,pulses,stops=trial?.Stops,mp,after.Actor,after.CooldownMs,battle.ChaseCooldownMs,
            damage=hits.Sum(h=>h.Amount),contacts=events.Where(e=>e.Kind=="hit").Select(e=>new {e.Tick,e.Action,
                e.Actor,e.Skill,e.Segment,e.Attack,e.Target,e.Amount})});
    }

    internal static void Experiment()
    {
        string before=Dump(Config);
        rejected=0;
        var trials=new Trial[]{ new("allHit"),new("allMiss"),new("turn"),new("walk"),new("basic",X:57),
            new("buffer",X:48),new("chain",X:57,End:121,Gear:true),new("break"),new("crowd",Crowd:true),new("moving"),
            new("slotG",SkillSlotG,Level:44),new("remap",SkillSlotH,Start:5),new("spam"),
            new("pre",Stone:26,End:100),new("release",Stone:27,End:100),new("firstHit",Stone:32,End:100),
            new("defeat",Stone:32),new("clear",X:57),new("leave",End:32),new("retry",End:32) };
        long run=100;
        foreach(var t in trials) foreach(bool on in new[]{false,true}) Play(t,on,++run,t.Name=="remap" || t.Name=="crowd" ? 1 : 0);
        var locked=new Lane(new Trial("locked",Level:43));
        using var rec=new TraceRecorder(locked.Battle,++run,0);
        Need(!locked.Battle.TryWave("hero",43) && !locked.Battle.TryWave("hero",50),"unearned");
        Need(Dump(Config)==before && !Authorized && !BladeObserver.DefaultOn,"grant or data change");
        File.WriteAllText("flight.json",Dump(new {stale,resumed,rejected,rows}));
        Console.WriteLine($"PASS {rows.Count} flight controls, {resumed} resumes, {stale} replay attempts");
    }
}
