using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.MirrorTrace;
using DnfPixel.Progression;
using DnfPixel.StoneReview;

static class Chorus
{
    static void Need(bool ok,string msg) { if (!ok) throw new Exception(msg); }
    static readonly JsonSerializerOptions json = new JsonSerializerOptions{IncludeFields=true};
    static readonly string[] slots = Enumerable.Range(0,3).Select(PetVariantBook.Skill).ToArray();
    static readonly List<string> rows = new List<string>{"case,mode,run,seat,tick,actor,skill,action,command,pet,segment,attack,target,kind,phase,amount,pact"};
    static readonly List<string> raw = new List<string>{"case,tick,kind,phase,command,pet,attack,amount"};
    static readonly List<string> counts = new List<string>{"case,ticks,offEqualsRaw,offEqualsProbe"};
    static CombatConfig config;

    static void Inventory()
    {
        var cfg = SummonGrowth.Project(config,"summoner");
        var book = new List<object>();
        for (int i=0; i<4; ++i)
        {
            bool hart = i==3;
            string id = hart ? Tidehart.Id : PetVariantBook.Id(i);
            string source = hart ? id : slots[i];
            var result = SegmentDiff.Inspect(cfg,"summoner",id,"");
            Need(result.Reason=="MISSING_SKILL" && !result.Authorized && !result.Proposal && !SkillLoadout.IsChoice(id),id);
            foreach(string label in hart ? new[]{"wave","echo"} : new[]{id})
            {
                var phase = SegmentDiff.Inspect(cfg,"summoner",source,label);
                Need(!phase.Authorized && !phase.Proposal && phase.Reason==(hart?"MISSING_SKILL":"TRACE_LABEL_ONLY"),id+" phase");
            }
            book.Add(new {id,source,name=hart?"引潮鹿":PetVariantBook.Name(i),result.Authorized,
                delay=hart ? Tidehart.DelayTicks : PetVariantBook.Delay(i),power=hart ? Tidehart.MainPower : PetVariantBook.Power(i),
                echo=hart?Tidehart.EchoTicks:0, echoPower=hart?Tidehart.EchoPower:0,
                level=hart?Tidehart.Level:cfg.progression.Single(r=>r.unlocks.Contains("skill."+source)).level,
                mp=hart?Tidehart.EffectiveCost:SummonPact.ChoiceCost(SummonPact.ChoiceSlot(source)),
                cd=hart?Tidehart.CooldownTicks:SummonPact.ChoiceRest(SummonPact.ChoiceSlot(source))});
        }
        File.WriteAllText("forms.json",JsonSerializer.Serialize(book,json));
    }

    static string State(BattleSimulation b)
    {
        var s=b.Summon;
        var t=b.Tide;
        return JsonSerializer.Serialize(new { b.Hp,b.Mp,b.X,b.Y,b.Facing,b.Action,b.Phase,s.Active,s.Bond,s.Sequence,
            s.FoxCooldown,s.OwlCooldown,s.StoneCooldown,s.Feather,s.Shelter,s.Recall,
            t.PhaseAge,t.Age,mode=t.Phase,t.Cooldown,t.CommandSequence,t.PetInstanceId,t.PartnerInstance,
            t.X1,t.Y1,t.X2,t.Y2,forms=Enumerable.Range(0,3).Select(i=>new {cue=b.PetCue(i),life=s.Life(i),cd=b.GetSkillCooldownMs(slots[i])}),
            foes=b.Enemies.Select(e=>new { e.InstanceId,e.Health,e.State,e.X,e.Y }) },json);
    }

    static List<string> Play(string name,int run,int mode,int length)
    {
        bool variants = name.StartsWith("forms");
        var b=new BattleSimulation(config,false,new CombatBuild(slots.Append("summoner_basic").ToArray()){maxMp=500},slots);
        b.StartRoom(1); b.EnableSummoner();
        Need(!b.Tide.Enabled && b.PetVariants==0,"extensions default off");
        Need(b.EnableTidehart(50) && b.EnablePetVariants(7),"private extension gate");
        foreach(var enemy in b.Enemies) { enemy.Health=1000; enemy.X=b.X+(variants?100:60); enemy.Y=b.Y; }
        var replay=new List<string>();
        var log=new List<(int tick,SummonEvent e)>();
        int tick=0;
        b.SummonSignal += e=>{
            Need(e.RunId==b.Summon.RunId,"stale pact");
            string line=$"{name},{tick},{e.Kind},{e.Outcome},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.Amount}";
            if (mode==0) raw.Add(line);
            replay.Add(line); log.Add((tick,e));
        };
        var trace=mode==0 ? null : new TraceRecorder(b,run,0);
        if (mode==2) trace.EnableChorusProbe();
        for (tick=1; tick<=length; tick++)
        {
            CombatCommand input=default;
            if (variants)
            {
                input=tick switch {
                    1=>new CombatCommand(chase:true,@break:true,guard:true,horizontal:-1),
                    2=>new CombatCommand(horizontal:1),
                    >=3 and <=5=>new CombatCommand(equippedSkillId:slots[tick-3]),
                    6=>new CombatCommand(ward:true),
                    >6 and <=31=>new CombatCommand(depth:1),
                    _=>default };
                if (name=="forms-focus" && tick==15) b.SuspendSummons();
            }
            else
            {
                if (tick==1) input=new CombatCommand(chase:true);
                if (tick==2 || tick==38 && name!="timeout") Need(b.PressTidehart(),"tide edge");
                if (tick>2 && tick<38) input=new CombatCommand(horizontal:1);
                if (tick==40 && name=="lost") b.SuspendSummons();
                if (tick==39 && name=="echo-miss") foreach(var enemy in b.Enemies) enemy.Y+=17;
            }
            b.Tick(input);
            while(b.TryDrainEvent(out var e)) replay.Add($"{e.Type}/{e.SourceId}/{e.TargetId}/{e.Damage}/{e.X}/{e.Y}/{e.Detail}");
            replay.Add(State(b));
        }
        var group=log.Where(x=>x.e.Kind.StartsWith("summon.hit.") &&
            (x.e.Outcome.StartsWith("summoner_") || x.e.Kind=="summon.hit.tidehart")).ToArray();
        int n=name switch {"forms"=>3,"hart"=>2,"echo-miss" or "lost"=>1,_=>0};
        Need(group.Length==n,"group count "+name);
        if (trace==null) return replay;
        var track=trace.Finish();
        Need(track.Frames.Count==length && track.Events.All(e=>e.Run==run && e.Seat==0),"run");
        foreach(var e in track.Events)
            rows.Add($"{name},{mode},{run},0,{e.Tick},{e.Actor},{e.Skill},{e.Action},{e.Command},{e.Pet},{e.Segment},{e.Attack},{e.Target},{e.Kind},{e.Phase},{e.Amount},{e.Pact}");
        var panel=new ReviewPanel(track);
        string before=State(b); int receipts=log.Count;
        panel.Open(); panel.Seek(length); panel.Seek(1); panel.Toggle(); panel.Advance(5); panel.Close();
        Need(State(b)==before && log.Count==receipts && !b.TryDrainEvent(out _),"review caused side effect");
        if (mode==1) return replay;
        var hits=track.Events.Where(e=>e.Kind=="hit" && (slots.Contains(e.Skill)||e.Skill==Tidehart.Id)).ToArray();
        Need(hits.Length==2*n,"target count "+name);
        foreach(var g in group)
        {
            var pulse=g.e;
            var accept=track.Events.Single(e=>e.Kind=="accept" && e.Pact==pulse.RunId && e.Command==pulse.CommandSequence);
            int pet=Array.IndexOf(slots,accept.Skill);
            bool hart=accept.Skill==Tidehart.Id;
            int delay=hart?Tidehart.DelayTicks+(pulse.Outcome=="echo"?Tidehart.EchoTicks:0):PetVariantBook.Delay(pet);
            int power=hart?(pulse.Outcome=="echo"?Tidehart.EchoPower:Tidehart.MainPower):PetVariantBook.Power(pet);
            Need(g.tick-accept.Tick==delay && accept.Pet==pulse.PetInstanceId && pulse.Amount==2*power,"source/amount");
            var match=hits.Where(e=>e.Action==accept.Action && e.Tick==g.tick).ToArray();
            Need(match.Length==2 && match.Select(e=>e.Target).Distinct().Count()==2 && match.All(e=>e.Actor=="pet" &&
                e.Pet>0 && e.Pet==pulse.PetInstanceId && e.Pact==pulse.RunId && e.Command==pulse.CommandSequence &&
                e.Attack==pulse.AttackSequence && e.Segment==null && e.Amount==power && e.Phase==pulse.Outcome),"per target");
        }
        if (name=="forms") Need(!track.Events.Any(e=>e.Kind=="expire" && slots.Contains(e.Skill)),"false expiry");
        if (name=="forms-focus") Need(track.Events.Count(e=>e.Phase=="ended_without_hit")==3,"lost forms");
        if (name=="timeout" || name=="lost" || name=="echo-miss")
            Need(track.Events.Count(e=>e.Phase==(name=="timeout"?"timeout":name=="lost"?"cleared":"echo_miss"))==1,"end "+name);
        return replay;
    }

    public static void Run()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),json);
        Inventory();
        int run=700;
        foreach(string name in new[]{"forms","hart","forms-focus","lost","timeout","echo-miss"})
        {
            int ticks=name=="timeout" ? 370 : 90;
            var baseline=Play(name,++run,0,ticks);
            for (int mode=1; mode<=2; mode++) Need(Play(name,run,mode,ticks).SequenceEqual(baseline),"mutation "+name);
            counts.Add($"{name},{ticks},yes,yes");
        }
        File.WriteAllText("forms.csv",string.Join("\n",rows)+"\n");
        File.WriteAllText("signals.csv",string.Join("\n",raw)+"\n");
        File.WriteAllText("lengths.csv",string.Join("\n",counts)+"\n");
        Console.WriteLine("P95: six cases, compared off, P50 and isolated observer; per-target and owner replay");
    }
}
