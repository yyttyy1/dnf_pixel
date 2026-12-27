// Console fixture only. Real P39 orders and J52 pose selection, no engine or user profile.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Adventure;
using DnfPixel.SummonTactics;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void Shoot(string id) => ReceiveEnemyHit(enemies[0], config.EnemyAttack(id), true);
        internal void Locate(float x,float y,int facing) { X=x; Y=y; Facing=facing; }
    }
}

static class Check
{
    const string Arc = OrderState.Arc, Wall = OrderState.Wall;
    static CombatConfig config;
    static int checks;
    static void Need(bool ok,string reason) { ++checks; if(!ok) throw new Exception(reason); }
    static void Cast(BattleSimulation b,string id) => b.Tick(new CombatCommand(equippedSkillId:id));
    static void Wait(BattleSimulation b,int count) { while(count-->0) b.Tick(default); }
    static BattleSimulation Room(int facing=1, bool pets=true)
    {
        var build=new CombatBuild(new[]{"summoner_basic",Arc,Wall,"summoner_recall"}) { maxMp=300 };
        var b=new BattleSimulation(config,false,build,new[]{Arc,Wall,"summoner_recall"});
        b.StartRoom(1); b.EnableSummoner(); b.Locate(550,500,facing);
        foreach(var e in b.Enemies)
        {
            e.X=b.X+facing*160; e.Y=b.Y; e.Health=999;
            e.State=EnemyState.Recovering; e.StateDurationMs=99999;
        }
        if(pets) b.Tick(new CombatCommand(chase:true,guard:true));
        return b;
    }
    static void Hands(int facing,string id,int start)
    {
        var b=Room(facing); Cast(b,id);
        var s=b.Summon; var a=b.OrderArt;
        var slots=new HashSet<int>();
        for(int i=0;i<60;i++)
        {
            var hand=Signal.Sample(b,out var tick);
            Need(hand==(id==Arc?Signal.ReturnArc:Signal.StepWall) && tick==i,"clock: "+i);
            slots.Add(hand.Slot(tick,facing));
            var pet=id==Arc?a.Fox(s,0,0):a.Stone(s,0,0);
            Need(pet.Visible && pet.Slot>=0 && pet.Slot<16,"pet slot");
            if(i==(id==Arc?18:24)) Need(pet.X==550+facing*(id==Arc?200:80) && pet.Y==500,"landing");
            b.Tick(default);
        }
        Need(slots.OrderBy(x=>x).SequenceEqual(Enumerable.Range(start,id==Arc?10:11)),"native cells");
        Need(Signal.Sample(b,out _)==null,"cast ended");
        if(id==Arc)
        {
            Wait(b,77); Need(a.Fox(s,0,0).Visible,"last pending"); b.Tick(default);
            Need(!a.Fox(s,0,0).Visible && !a.Stroke(s,1).Visible,"timeout cannot trigger return");
        }
        else
        {
            Wait(b,107); Need(a.Barrier(s,true).Visible,"last protected"); b.Tick(default);
            Need(!a.Barrier(s,false).Visible && !a.Barrier(s,true).Visible,"wall expired");
        }
    }
    static void Recall(int facing,bool miss)
    {
        var b=Room(facing); var s=b.Summon; var a=b.OrderArt;
        if(miss) foreach(var e in b.Enemies)e.Y=610;
        Cast(b,Arc); Wait(b,16); Cast(b,Arc);
        Need(!a.Stroke(s,0).Visible && s.Orders.ArcWindup==1,"early press");
        b.Tick(default); float x=s.Orders.ArcX;
        b.Locate(565,540,-facing); float paid=b.Mp; Cast(b,Arc);
        var pet=a.Fox(s,0,0); var line=a.Stroke(s,1);
        Need(b.Mp==paid && pet.X==565 && pet.Y==540 && line.Visible && line.X==(x+565)/2 && line.Y==500,"return endpoints");
        var frames=new HashSet<int>();
        for(int i=0;i<30;i++)
        {
            Need(Signal.Sample(b,out var tick)==Signal.ReturnHook && tick==i,"reel clock");
            frames.Add(Signal.ReturnHook.Slot(i,facing));
            Need(a.Stroke(s,1).Visible==(i<12) && a.Fox(s,0,0).Visible==(i<16),"return trail lifetime");
            b.Tick(default);
        }
        Need(frames.Count==7 && Signal.Sample(b,out _)==null,"early return must not resume old cast");
    }
    static void WallBlock(int facing)
    {
        var b=Room(facing); var s=b.Summon; var a=b.OrderArt;
        Cast(b,Wall); Wait(b,23); Need(!a.Barrier(s,false).Visible,"no early shield");
        b.Tick(default); var wall=a.Barrier(s,false); var zone=a.Barrier(s,true);
        Need(wall.Slot==0 && wall.Visible && zone.X==wall.X-48*facing && zone.Y==500,"zone centre");
        b.Locate(550,512,-facing); Wait(b,12);
        Need(a.Barrier(s,true).X==zone.X && a.Barrier(s,false).Facing==facing,"wall must stay put");
        b.Shoot("thrower_stone");
        for(int i=0;i<16;i++)
        {
            var pieces=a.Barrier(s,false);
            Need(!a.Barrier(s,true).Visible && pieces.Slot==8+i/4 && pieces.X==wall.X,"break only");
            b.Tick(default);
        }
        Need(!a.Barrier(s,false).Visible,"no ghost");
    }
    static string Replay(bool draw)
    {
        var b=Room(); var a=b.OrderArt; var s=b.Summon;
        var trace=new List<string>();
        b.OrderSignal += e=>trace.Add($"{e.Tick}:{e.Phase}:{e.TargetId}:{e.Amount}");
        for(int t=0;t<176;t++)
        {
            if(t==0 || t==32) Cast(b,Arc); else if(t==2) Cast(b,Wall); else b.Tick(default);
            if(draw)
            {
                var x=a.Fox(s,0,0); var w=a.Barrier(s,false); var pose=Signal.Sample(b,out var tick);
                Need(x.Equals(a.Fox(s,0,0)) && w.Equals(a.Barrier(s,false)) && pose==Signal.Sample(b,out int t2) && tick==t2,"pause");
                if(t==30) Need(x.Visible && w.Visible && a.Stone(s,0,0).Visible,"both commands active");
            }
            trace.Add($"{b.Hp}:{b.Mp}:{b.Enemies[0].Health}:{b.Enemies[1].Health}:{b.GetSkillCooldownMs(Arc)}:{b.GetSkillCooldownMs(Wall)}");
        }
        return string.Join("|",trace);
    }
    static void Main()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        foreach(int d in new[]{1,-1})
        {
            Hands(d,Arc,d>0?376:404); Hands(d,Wall,d>0?393:421);
            Recall(d,false); Recall(d,true); WallBlock(d);
        }
        Console.WriteLine("PASS both facings: 60/30/60 hand ticks, arc 18+120, early press, hit/miss diagonal, wall 24+144, block + 16 shards ticks");
        var b=Room(pets:false); Cast(b,Arc); Cast(b,Wall);
        Need(Signal.Sample(b,out _)==null && !b.OrderArt.Barrier(b.Summon,true).Visible,"rejection");
        foreach(var mode in new[]{"retry","focus","leave","replace"})
        {
            b=Room(); Cast(b,Arc); Cast(b,Wall); Wait(b,25); Cast(b,Arc); b.Shoot("thrower_stone");
            Need(b.OrderArt.Stroke(b.Summon,0).Visible && b.OrderArt.Barrier(b.Summon,false).Visible,"setup");
            if(mode=="focus") b.SuspendSummons(); else if(mode=="retry") b.RetryRoom();
            else if(mode=="leave") b.DismissSummons(); else { b.Summon.Instance[0]++; b.Summon.Instance[2]++; }
            Need(!b.OrderArt.Stroke(b.Summon,0).Visible && !b.OrderArt.Barrier(b.Summon,false).Visible,"stale run "+mode);
        }
        b=Room(); Cast(b,Arc); Wait(b,24); b.Shoot("gate_slam");
        Need(Signal.Sample(b,out _)==Signal.HurtGround && !b.OrderArt.Fox(b.Summon,0,0).Visible,"hurt priority");
        Need(Replay(false)==Replay(true),"sampling changed timeline");
        Console.WriteLine("PASS missing pet, simultaneous, hurt, focus/retry/leave/replaced, 176 ticks sampled twice vs unobserved, checks="+checks);
    }
}
