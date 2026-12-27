// Offline replay fixture. This source is never installed in the game.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Adventure;
using Stamp = DnfPixel.Adventure.TideVisual.Stamp;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void At(float x,float y,int facing=1) { X=x;Y=y;Facing=facing; }
        internal void Hurt() => ReceiveEnemyHit(enemies[0],config.EnemyAttack("thrower_stone"),true);
    }
}

static class Check
{
    static CombatConfig cfg;
    static int checks, samples, peak;
    static readonly Stamp[] pool = new Stamp[TideVisual.Capacity];
    static readonly Dictionary<string,object> proofs = new Dictionary<string,object>();
    static readonly HashSet<int> deer = new HashSet<int>(), chorus = new HashSet<int>();
    static void Need(bool condition,string why) { if (!condition) throw new Exception(why); ++checks; }
    static BattleSimulation Room()
    {
        var slots = Enumerable.Range(0,3).Select(PetVariantBook.Skill).ToArray();
        var build = new CombatBuild(slots.Append("summoner_basic").ToArray()){maxMp=500};
        var b = new BattleSimulation(cfg,false,build,slots);
        b.StartRoom(1); b.EnableSummoner(); b.At(460,495);
        Need(b.EnablePetVariants(7) && b.EnableTidehart(50),"admission");
        foreach (var e in b.Enemies)
        {
            e.X=590; e.Y=495; e.Health=5000; e.State=EnemyState.Recovering; e.StateDurationMs=999999;
        }
        return b;
    }
    static void Pet(BattleSimulation b,int i) => b.Tick(new CombatCommand(chase:i==0,@break:i==1,guard:i==2));
    static void Cast(BattleSimulation b,int i) => b.Tick(new CombatCommand(thirdSkillId:PetVariantBook.Skill(i)));
    static void Press(BattleSimulation b) { Need(b.PressTidehart(),"press"); b.Tick(default); }
    static Stamp[] Read(BattleSimulation b,string key=null)
    {
        var stamps=pool.Take(TideVisual.Sample(pool,b)).ToArray();
        Need(stamps.SequenceEqual(pool.Take(TideVisual.Sample(pool,b))),"paused read");
        peak=Math.Max(peak,stamps.Length); samples++;
        foreach(var mark in stamps)
        {
            Need(mark.ScaleX>0 && float.IsFinite(mark.Angle),"finite");
            if(mark.Page=="hart") deer.Add(mark.Slot);
            if(mark.Page=="chorus") chorus.Add(mark.Slot);
        }
        if(key!=null) proofs.Add(key,new { owner=new[]{b.X,b.Y}, phase=b.Tide.Phase, age=b.Tide.PhaseAge,
            frames=stamps.Select(m=>new{m.Page,m.Slot,m.X,m.Y,m.Angle,m.ScaleX,m.Left,m.Depth}).ToArray() });
        return stamps;
    }
    static void Waves()
    {
        foreach(var (x,y,valid) in new[]{(460,495,false),(507,495,false),(508,495,true),
            (940,495,true),(941,495,false),(735,425,true),(210,540,true),(460,385,true)})
        {
            var b=Room(); Pet(b,0); Press(b); b.At(x,y);
            string name = x==735?"diagonal":x==210?"left":x==460&&y==385?"upright":x==941?"far":null;
            for(int age=0;age<=110;age++)
            {
                var m=Read(b,name!=null&&age==55 ? name : null);
                Need(m.Count(s=>s.Page=="hart")==1,"one actor");
                bool ready=valid&&age>=36;
                Need(m.Count(s=>s.Page=="line"&&s.Slot>=8)==(ready?3:0),"preview gate");
                if(age==110) break;
                b.Tick(default);
            }
            Press(b);
            if(!valid){Need(b.Tide.Waiting,"invalid stays mark");continue;}
            b.At(473,579);
            for(int i=0;i<36;i++)
            {
                string sample = i==0?"start":i==8?"wave":i==18?"echo":i==30?"release":null;
                var stamps=Read(b,name!=null&&sample!=null?name+"-"+sample:null);
                var strip=stamps.First(s=>s.Page=="line");
                Need(strip.Slot/8==(i<18?2:3),"phase");
                double theta=strip.Angle*Math.PI/180;
                Need(Math.Abs(strip.ScaleX*80*Math.Cos(theta)-(x-460))<.001 &&
                     Math.Abs(-strip.ScaleX*80*Math.Sin(theta)-(y-495))<.001,"oriented line");
                Need(strip.X==(460+x)/2f && strip.Y==(495+y)/2f,"line locked");
                Need(stamps.Single(s=>s.Page=="hart").Left==(x<460),"facing");
                b.Tick(default);
            }
            Need(Read(b).Length==0,"echo cleared");
        }
        var timeout=Room(); Pet(timeout,0); Press(timeout);
        for(int i=0;i<360;i++)timeout.Tick(default);
        for(int i=0;i<18;i++)
        {
            var m=Read(timeout,i==9?"timeout":null);
            Need(m.Length==3 && m.All(s=>s.Page!="line" && s.Slot>=18),"timeout cannot echo");
            timeout.Tick(default);
        }
        Need(Read(timeout).Length==0,"timeout cleared");
    }
    static void Variants()
    {
        for(int pet=0;pet<3;pet++)
        {
            var b=Room(); Pet(b,pet); Cast(b,pet);
            for(int age=0;age<PetVariantBook.Delay(pet);age++)
            {
                var cue=b.PetCue(pet);
                Need(cue.Active && cue.Age==age,"cue visible "+pet+":"+age);
                if(age==11) b.At(pet==2?593:460,pet==0?525:495);
                if(age==38) b.At(390,520);
                var stamps=Read(b,age==7||age==28||age==39?"pet"+pet+"-"+age:null);
                Need(stamps.Single(s=>s.Page=="chorus").Slot/8==pet,"correct actor");
                var sides=stamps.Where(s=>s.Page=="edge").ToArray();
                bool locked=pet==0?age>=11:cue.Locked;
                Need(sides.All(s=>s.Slot%2==(locked?1:0)),"lock");
                if(pet==2 && age>=12)
                {
                    Need(cue.GapX==593 && !cue.Contains(593,495),"locked gap");
                    Need(sides.Count(s=>s.Slot>=6)==3,"three notch sides");
                    Need(!sides.Any(s=>s.Angle==90 && s.X==620 && Math.Abs(s.Y-495)<s.ScaleX*60),"notch cut");
                }
                b.Tick(default);
            }
            Need(Read(b).Length==0,"variant expiry");
        }
        var behind=Room(); Pet(behind,1); behind.At(660,495); Cast(behind,1);
        Need(Read(behind).Length==0,"unavailable target produces no ghost");
        var stop=Room(); Pet(stop,0); Press(stop); Cast(stop,0); stop.Hurt();
        Need(Read(stop).Length==0,"hurt interrupts");
        var retry=Room(); Pet(retry,2); Press(retry); Cast(retry,2); retry.StartRoom(1);
        Need(Read(retry).Length==0,"retry clears");
    }
    static string Replay(bool render)
    {
        var b=Room(); var log=new List<string>();
        b.SummonSignal+=e=>log.Add($"{e.Kind},{e.Outcome},{e.CommandSequence},{e.Amount}");
        for(int i=0;i<170;i++)
        {
            if(i<3)Pet(b,i);
            else if(i==3||i==50) Press(b);
            else if(i>=40&&i<43)Cast(b,i-40);
            else { if(i==10)b.At(550,495); if(i==44)b.At(660,538); b.Tick(default); }
            if(render){var marks=Read(b,i==53?"ensemble":null);if(i==53) Need(marks.Count(s=>s.Page=="chorus")==3,"simultaneous");}
            log.Add($"{b.X},{b.Y},{b.Mp},{b.Hp},{b.Tide.Phase},{b.Tide.Cooldown},{b.Enemies[0].Health},{b.Summon.Sequence}");
        }
        return string.Join("\n",log);
    }
    static void Main()
    {
        cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions {IncludeFields=true});
        Waves(); Variants(); Need(Replay(true)==Replay(false),"observer divergence");
        Need(deer.SetEquals(Enumerable.Range(0,24))&&chorus.SetEquals(Enumerable.Range(0,24)),"atlas coverage");
        File.WriteAllText("samples.json",JsonSerializer.Serialize(proofs));
        Console.WriteLine($"PASS {checks} checks; {samples} double-sampled reads; peak {peak}/{pool.Length}; 24/24 deer and 24/24 pet slots");
        Console.WriteLine("Both directions, vertical, diagonal, 47/48/480/481, expiry, hurt, retry, notch pin and 170-tick simultaneous replay agree.");
    }
}
