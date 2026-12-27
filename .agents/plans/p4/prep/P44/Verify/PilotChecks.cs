using System;
using System.IO;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.MistCrossing;
using DnfPixel.Combat;
using DnfPixel.Progression;
using static DnfPixel.MistCrossing.PilotEncounter;

static class PilotChecks
{
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions { IncludeFields=true });
    static readonly List<string> Rows = new List<string> { "job,route,build,signal,ticks,rounds,taken,backHits,signals,newHits,waves,returns" };
    static readonly HashSet<int> Poses = new HashSet<int>();
    static void Need(bool ok, string reason)
    {
        if (!ok) throw new Exception(reason);
    }
    static bool Has(PilotEncounter p, PilotCue q) => (p.Cues & q) != 0;
    static void Press(MistVoyage v)
    {
        v.Input(false, false);
        v.Input(true, true);
    }

    // The single synthetic result is P43's win. Movement, masks, route lock, lamp
    // test, boarding, defeat/retry and victory handoff use the actual P42 code.
    static MistVoyage Board(bool cable)
    {
        var v = new MistVoyage(File.ReadAllBytes("mist-west.bytes"), File.ReadAllBytes("mist-east.bytes"), true);
        int dx = cable ? -176 : 176;
        Need(v.Move(dx,0) && v.Move(0,-56),"walk to encounter");
        Press(v); Press(v);
        var signal = cable ? Signal.ShortFlash : Signal.LongLight;
        Need(v.ResolveCrew(v.Attempt,v.Route,true,signal),"admit route");
        Need(v.Move(0,-48) && v.Move(-dx,0),"walk to lamp");
        Press(v);
        Need(v.LampTested && v.Move(0,-64),"test lamp");
        Press(v); Press(v);
        Need(v.Phase == MistPhase.Pilot && v.Signal==signal,"board");
        return v;
    }

    static void Edges()
    {
        int denied=0;
        foreach (Route r in new Route[] { Route.None,Route.Cable,Route.Reed,(Route)99 })
        foreach (Signal s in new Signal[] { Signal.None,Signal.ShortFlash,Signal.LongLight,(Signal)99 })
            try { _ = new PilotEncounter(r,s); } catch (ArgumentException) { denied++; }
        Need(denied==14,"reject all mismatched pairs");
        foreach (int sign in new[] {-1,1})
        {
            var p = new PilotEncounter(Route.Cable,Signal.ShortFlash);
            for (int i=0;i<=OutAt+40;i++) p.Advance(BossX+sign*80,500,BossHp,false);
            int x=p.CrestX;
            Need(p.Direction==sign && p.Contains(x+21,530) && p.Contains(x-21,470),"on outgoing edge");
            Need(!p.Contains(x+22,500) && !p.Contains(x-22,500) && !p.Contains(x,531) && !p.Contains(x,469),"one pixel out");
            Need(p.Contact(x,500) && !p.Contact(x,500),"out once");
            p.Advance(320,500,BossHp/2,true);
            Need(p.Phase==2 && p.Cues==PilotCue.Change && !p.HasCrest && !p.ShowLane && !p.Used && !p.Contact(x,500),"phase clears crest");
            for (int i=0;i<Shift-1+BackAt+41;i++) p.Advance(BossX+sign*80,500,BossHp/2,true);
            Need(!p.Used && p.Reflecting && p.Direction==-sign,"held through change");
            x=p.CrestX;
            Need(!p.Contains(x,p.GapY-GapHalf) && !p.Contains(x,p.GapY+GapHalf),"gap both edges safe");
            Need(p.Contains(x,p.GapY-GapHalf-1) && p.Contains(x,p.GapY+GapHalf+1) && !p.Contains(x-22,500),"gap +/-1");
            Need(p.Contact(x,500),"return has its own receipt");
            for (int i=0;i<35;i++)
            {
                p.Advance(p.CrestX,500,BossHp/2,false);
                Need(!p.Contact(p.CrestX,500),"no repeated contact while following return");
            }
        }
        foreach (int press in new[] { 0,LockAt-1,LockAt,OutAt-1,OutAt })
        {
            var p = new PilotEncounter(Route.Cable,Signal.ShortFlash);
            int flashes=0, spent=0;
            for (int i=0;i<TurnAt+Opening+OutAt;i++)
            {
                p.Advance(360,500,BossHp,i==press || i==OutAt+10 || i==LockAt+5 && press<LockAt || i>=TurnAt-1);
                if (Has(p,PilotCue.Flash)) flashes++;
                if (Has(p,PilotCue.Spent)) spent++;
            }
            Need(flashes==(press>=LockAt && press<OutAt ? 1 : 0) && flashes+spent==1 && !p.Used,"early/late/held once");
        }
        for (int y=North;y<=South;y++)
        {
            var p = new PilotEncounter(Route.Reed,Signal.LongLight);
            for(int i=-Shift;i<=LockAt;i++) p.Advance(330,y,BossHp/2,i==LockAt);
            Need(p.Lit && p.GapVisible && Math.Abs(p.LaneY-p.GapY)>LaneHalf+GapHalf,"safe through first wave");
            Need(p.GapY-GapHalf>=North && p.GapY+GapHalf<=South,"walkable gap");
        }
        foreach (int press in new[] { LockAt-1,LockAt,TurnAt-1,TurnAt })
        {
            var p = new PilotEncounter(Route.Reed,Signal.LongLight);
            int revealed=0;
            for(int i=-Shift;i<=BackAt;i++)
            {
                p.Advance(330,500,BossHp/2,i==press || press<LockAt && i==LockAt+5);
                if(Has(p,PilotCue.Light|PilotCue.Reveal)) revealed++;
            }
            Need(p.Lit==(press>=LockAt && press<TurnAt) && p.GapVisible && revealed==1,"one reveal per round");
        }
        Console.WriteLine("PASS invalid route pairs, both crest directions, 1px edges, hit once, phase purge, signal edges and hold");
        Console.WriteLine("PASS all 159 foot depths: long light safe at first crest; one reveal even on early/late taps");
    }

    static void ReturnHit()
    {
        var hits = new List<object>();
        foreach(bool defend in new[] {false,true})
        {
            var b = new PilotBattle(Route.Cable, Signal.ShortFlash, false, Config);
            // Isolate the half-health boundary here; the 16 full runs never set HP.
            b.Boss.Health=BossHp/2;
            int hit=0,block=0;
            var p=b.Pilot;
            for(int t=-Shift;t<LandAt;t++)
            {
                b.Step(defend && t==BackAt+11 ? new CombatCommand(-1,guard:true) : default,
                    t==LockAt+1, e=> {
                        if (e.Type==CombatEventType.PlayerHurt && e.Detail=="mist_back") hit++;
                        if (e.Type==CombatEventType.PerfectBlocked || e.Type==CombatEventType.Blocked) block++;
                    });
                if(t>=BackAt && t<BackAt+30) hits.Add(new {defend,t,p.CrestX,p.GapY,p.Direction,b.Room.X,b.Room.Y,b.Room.Hp,cue=p.Cues.ToString()});
            }
            Need(defend ? block==1 && hit==0 && b.Room.Hp==100 : block==0 && hit==1 && b.Room.Hp==68,"return direction and receipts");
        }
        File.WriteAllText("contact.json",JsonSerializer.Serialize(hits));
        Console.WriteLine("PASS actual reflected strike: 32 HP once or one block facing into return");
    }

    static void Retry(bool cable,bool summon)
    {
        using var v=Board(cable);
        var b=new PilotBattle(v.Route,v.Signal,summon,Config);
        var first=b.Room;
        Need(!b.Retry(),"no free reset");
        int old=v.Attempt;
        for(int t=0;t<2400 && b.Result==PilotResult.Fighting;t++) b.Step(default,t<100);
        Need(b.Result==PilotResult.Defeat && b.Boss.Health==BossHp && !b.Pilot.HasCrest,"no auto-clear");
        Need(v.ResolvePilot(old,false),"failure handoff");
        Press(v);
        Need(!v.ResolvePilot(old,true) && v.Attempt==old+1 && v.Phase==MistPhase.Pilot,"stale win");
        Need(b.Retry() && b.Room!=first && b.Pilot.Phase==1 && b.Pilot.Tick==0 && !b.Pilot.Used &&
            b.Pilot.Route==v.Route && b.Pilot.Signal==v.Signal && b.Room.Hp==100 && b.Room.Mp==100 &&
            (!summon || first.Summon.RunId!=b.Room.Summon.RunId),"clean retry");
        var fresh=new PilotBattle(v.Route,v.Signal,summon,Config);
        for (int t=0;t<310;t++)
        {
            var c=new CombatCommand(t<70?1:0, t>=90 && t<120 ? 1:0);
            b.Step(c,t==96); fresh.Step(c,t==96);
            Need(b.Room.X==fresh.Room.X && b.Room.Y==fresh.Room.Y && b.Room.Hp==fresh.Room.Hp &&
                b.Pilot.Cues==fresh.Pilot.Cues && b.Pilot.CrestX==fresh.Pilot.CrestX && b.Pilot.Pose==fresh.Pilot.Pose,"replay");
        }
    }

    static void Play(bool cable, bool summon, bool learned, bool use)
    {
        using var v=Board(cable);
        string[] slots = summon ? new[] { learned ? "summoner_return_arc" : "summoner_drive", "summoner_recall", "summoner_feather" } :
            new[] { learned ? SwordForms.Lift : "swordsman_whirlwind", "swordsman_parry", "swordsman_skyfall" };
        var known=new List<string>(slots);
        if (summon) known.Add("summoner_basic");
        var build = new CombatBuild(known.ToArray()) { maxHp=980, attackScale=10 };
        var b=new PilotBattle(v.Route,v.Signal,summon,Config,build,slots,SummonGear.Attach);
        Need(build.maxHp==980 && build.attackScale==10 && b.Room.AttackScale==1,"snapshot projection");
        int signals=0, back=0, newHits=0, waves=0, returns=0, shifted=0, damage=0, arm=0;
        bool record=!summon && !learned && (use || !cable);
        var film = new List<object>();
        var p = b.Pilot;
        var room = b.Room;
        room.OrderSignal += e => { if (e.Amount>0 && (e.Phase=="out" || e.Phase=="back")) newHits++; };
        while (b.Result==PilotResult.Fighting && p.Tick<18000)
        {
            // No private target data. Read only visible bands and move the feet;
            // allow 18 ticks of human reaction after lock, then walk behind the hull.
            int dy=0, dx=0;
            int age=p.Age;
            bool locked=age>=LockAt+18 && age<p.OpenAt;
            int to=locked ? BossX-68*p.Facing : BossX+68*p.Facing;
            if (p.Stage==PilotStage.Open) to=BossX-68*p.Facing;
            if (Math.Abs(room.X-to)>4) dx=Math.Sign(to-room.X);
            int lane = BossY;
            if (locked)
            {
                if (p.GapVisible) lane=p.GapY;
                else if (p.ShowLane) lane=p.LaneY<BossY ? 557 : 449;
            }
            if (Math.Abs(room.Y-lane)>2) dy=Math.Sign(lane-room.Y);
            bool light=use && (cable || p.Phase==2) && age==LockAt+20;
            int a=age-p.OpenAt;
            if (a>=0 && a<Opening && room.Facing!=p.Facing) dx=p.Facing;
            bool cast=learned && a==62;
            bool basic= a==150 || !learned && a==66 || summon && a==196;
            bool fox=learned && summon && a==48 && !room.Summon.IsActive(0);
            string id=cast || learned && summon && a==93 ? slots[0] : null;
            var cmd=new CombatCommand(dx,dy,basic,chase:fox,equippedSkillId:id);
            b.Step(cmd,light,e=> {
                if(e.Type==CombatEventType.Hit && e.Detail==SwordForms.Lift) newHits++;
                if(e.Type==CombatEventType.EnemyDied) damage++;
            });
            if (Has(p,PilotCue.Change)) shifted++;
            if (Has(p,PilotCue.Flash|PilotCue.Light)) signals++;
            if (Has(p,PilotCue.WaveOut)) waves++;
            if (Has(p,PilotCue.WaveBack)) returns++;
            if (Has(p,PilotCue.Light)) arm=p.Round;
            if (Has(p,PilotCue.Reveal)) Need(arm!=p.Round,"no double reveal");
            if (b.BackHit) back++;
            Poses.Add(p.Pose);
            Need(room.Hp==100,$"unexpected hit {v.Route} {summon} {learned} {use} age={p.Age} lane={p.LaneY} gap={p.GapY} y={room.Y}");
            if (record) film.Add(new { p.Tick,p.Round,p.Age,p.Phase,p.Pose,p.Facing,p.Hint,p.ShowLane,p.LaneY,
                p.CrestX,p.Direction,p.GapY,p.Reflecting,stage=p.Stage.ToString(),cue=p.Cues.ToString(),
                room.X,room.Y,hero=room.Facing,room.Walking,room.SegmentId,room.ActionProgress,room.ElapsedMs,
                hp=b.Boss.Health,b.Damage,b.BackHit,dx,dy,basic,light });
        }
        Need(b.Result==PilotResult.Victory && shifted==1 && damage==1 && returns>0 && back>0,"two phases and one death");
        Need((signals>0)==use && (waves==0)==(cable && use) && (newHits>0)==learned,$"skill and signal evidence {v.Route} {summon} {learned} {use}: {newHits}");
        Need(v.ResolvePilot(v.Attempt,true) && !v.ResolvePilot(v.Attempt,true) && !b.Retry(),"win only once");
        Rows.Add($"{(summon?"summoner":"sword")},{v.Route},{(learned?"learned":"original")},{use},{p.Tick},{p.Round},0,{back},{signals},{newHits},{waves},{returns}");
        if (record) File.WriteAllText((!use?"manual":cable?"flash":"light")+".json",JsonSerializer.Serialize(film));
        v.Recorded(); Press(v);
        Need(v.Exit==Exit.Quay && v.Signal==Signal.None && v.Route==Route.None,"leave clears route");
    }

    static void Main()
    {
        Edges();
        ReturnHit();
        bool[] choices={false,true};
        foreach(bool cable in choices) foreach(bool summon in choices)
        {
            Retry(cable,summon);
            foreach(bool learned in choices) foreach(bool use in choices) Play(cable,summon,learned,use);
        }
        Need(Poses.Count==64,"missing motion poses: "+Poses.Count);
        File.WriteAllText("routes.csv",string.Join("\n",Rows)+"\n");
        Console.WriteLine("PASS P42 x 4 idle loss / retry and replay; 16 owner command victories with 0 damage; all 64 poses; stale attempt refused");
    }
}
