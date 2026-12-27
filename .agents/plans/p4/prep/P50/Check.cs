using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.MirrorHall;
using DnfPixel.MirrorTrace;
using DnfPixel.SummonTactics;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void Incoming() => ReceiveEnemyHit(Enemies[0], new EnemyAttackDefinition { id="probe", damage=4 });
    }
}

static class Check
{
    const string Storm = "swordsman_edge_storm", Lift = SwordForms.Lift, Far = SwordForms.Arc;
    const string Feather = "summoner_feather", Recall = "summoner_recall", Arc = OrderState.Arc, Wall = OrderState.Wall;
    static CombatConfig config;
    static int count, ticks;
    static readonly List<string> events = new List<string> {
        "case,run,seat,tick,actor,skill,action,command,pet,segment,attack,target,kind,phase,amount" };
    static readonly List<string> results = new List<string> {
        "case,run,seat,ticks,events,hits,free,hp,mp,enemyHp,sameState,sameReceipts" };
    static readonly List<string> preview = new List<string>();
    static void Need(bool ok, string why) { if (!ok) throw new Exception(why); count++; }
    static void Write(string file, IEnumerable<string> lines) => File.WriteAllText(file, string.Join("\n", lines) + "\n");

    static BattleSimulation Room(string[] skills)
    {
        bool mage = skills[0].StartsWith("summoner_");
        var known = mage ? skills.Append("summoner_basic").ToArray() : skills;
        var room = new BattleSimulation(config, false, new CombatBuild(known) {maxMp=400}, skills);
        room.StartRoom(1);
        if (mage) room.EnableSummoner();
        foreach (var e in room.Enemies) { e.X=room.X + (mage ? 60 : 98); e.Y=room.Y; e.Health=10000; }
        return room;
    }

    static string State(BattleSimulation b, string[] skills)
    {
        var s = b.Summon;
        string player = $"{b.Hp}/{b.Mp}/{b.Facing}/{b.X}/{b.Y}/{b.Action}/{b.EquippedSkillId}/{b.SegmentId}/" +
            $"{b.ActionProgress}/{b.HurtMs}/{b.Phase}/{b.Walking}/{b.CanChase}/{b.BasicCooldownMs}/{b.GuardCooldownMs}/" +
            $"{b.ChaseCooldownMs}/{b.BreakCooldownMs}/{b.WindCooldown}/{b.CrossingCooldown}";
        if (s != null) player += $"/{s.WardCooldown}/{s.BlinkCooldown}/{s.FoxCooldown}/{s.OwlCooldown}/{s.StoneCooldown}/" +
            $"{s.Feather}/{s.FeatherX}/{s.FeatherY}/{s.Active}/{s.Bond}/{s.Orders.ArcWindup}/{s.Orders.ReturnTicks}/" +
            $"{s.Orders.WallWindup}/{s.Orders.WallTicks}/{s.Recall}/{s.Shelter}/{s.Life(0)}/{s.Life(1)}/{s.Life(2)}";
        foreach (string id in skills) player += $"/{b.GetSkillCooldownMs(id)}/{b.GetSkillAvailability(id)}";
        foreach (var e in b.Enemies) player += $"/{e.InstanceId}/{e.Health}/{e.State}/{e.X}/{e.Y}/{e.LiftHeight}";
        return player;
    }

    static void Watch(BattleSimulation b,List<string> log)
    {
        b.SummonSignal += e => log.Add($"{e.Kind}/{e.Outcome}/{e.CommandSequence}/{e.PetInstanceId}/{e.AttackSequence}/{e.Amount}");
        b.OrderSignal += e => log.Add($"{e.Phase}/{e.CommandSequence}/{e.PetInstanceId}/{e.AttackSequence}/{e.TargetId}/{e.Amount}");
    }

    static void Drain(BattleSimulation b, List<string> log)
    {
        while (b.TryDrainEvent(out var e)) log.Add($"{e.Type}/{e.SourceId}/{e.TargetId}/{e.Damage}/{e.X}/{e.Y}/{e.Detail}");
    }

    static ReviewTrack Run(string name, string[] ids, int length, Func<int, CombatCommand> input,
        Action<BattleSimulation,int> setup = null, int seat = 0, int run = 0)
    {
        if (run == 0) run = results.Count;
        var off = Room(ids); var on = Room(ids);
        var signals = new List<string>(); var baseline = new List<string>();
        Watch(off,baseline); Watch(on,signals);
        var trace = new TraceRecorder(on,run,seat);
        var mirror = new MirrorRun(2);
        for (int k = 1; k <= length; k++)
        {
            setup?.Invoke(off,k); setup?.Invoke(on,k);
            var cmd = input(k);
            off.Tick(cmd); on.Tick(cmd);
            var pose = mirror.Step(new MirrorInput(moveY:k<=25 ? -1 : 0), new MirrorInput(moveY:k<=25 ? -1 : 0, interact:k==63));
            Need(trace.Mirror(pose) && !trace.Mirror(pose), name+" duplicate frame");
            Drain(off,baseline); Drain(on,signals);
            Need(State(off,ids) == State(on,ids), name+" state "+k);
            Need(baseline.SequenceEqual(signals), name+" receipts "+k);
            baseline.Clear(); signals.Clear(); ticks++;
        }
        var track = trace.Finish();
        Need(track.Frames.Count == length && track.Mirrors.Count == length && trace.Finish() == track, "seal");
        Need(!trace.Mirror(mirror.Retry()), "old attempt");
        Need(track.Events.All(e => e.Seat == seat && e.Run == run), "receipt identity");
        foreach (var f in track.Frames)
            Need(track.Events.Skip(f.FirstEvent).Take(f.EventCount).All(e=>e.Tick==f.Tick), name+" frame index "+f.Tick);
        foreach (var e in track.Events)
            events.Add($"{name},{run},{seat},{e.Tick},{e.Actor},{e.Skill},{e.Action},{e.Command},{e.Pet},{e.Segment},{e.Attack},{e.Target},{e.Kind},{e.Phase},{e.Amount}");
        int free = track.Events.Where(e=>e.Skill==ids[0] && e.Kind=="free").Select(e=>e.Tick).FirstOrDefault();
        results.Add($"{name},{run},{seat},{length},{track.Events.Count},{track.Events.Count(e=>e.Kind=="hit")},{free},{on.Hp},{on.Mp},{on.Enemies.Sum(e=>e.Health)},yes,yes");
        return track;
    }

    static CombatCommand Cast(string id) => new CombatCommand(equippedSkillId:id);
    static IEnumerable<TraceEvent> Hits(ReviewTrack t, string id) => t.Events.Where(e=>e.Skill==id && e.Kind=="hit");

    static void Sword()
    {
        foreach (string id in new[]{Storm,Lift,Far})
        {
            var t = Run(id,new[]{id},130,k=>k==1 ? Cast(id) : new CombatCommand(horizontal:1));
            var hits = Hits(t,id).ToArray();
            Need(hits.Length==(id==Storm?6:2) && hits.All(e=>e.Actor=="owner" && e.Segment==(id==Storm?"wave":"strike")), "sword count "+id);
            Need(hits.GroupBy(e=>e.Attack).All(g=>g.Select(e=>e.Target).Distinct().Count()==2), "per enemy");
            Need(t.Events.Where(e=>e.Kind=="segment").Select(e=>e.Segment).SequenceEqual(config.Skill(id).segments.Select(s=>s.id)), "raw segment order");
            int free=t.Events.Single(e=>e.Kind=="free").Tick;
            Need(t.Frames.First(f=>f.X>t.Frames[0].X).Tick==free && free>hits.Last().Tick, "free tick");
            if (id==Lift) Need(hits[0].Tick==12 && free==51, "near intercept");
            if (id==Far) Need(hits[0].Tick==23 && free==62, "far arc");
            if (id==Storm) Panel(t);
        }
        var interrupted = Run("incoming",new[]{Storm},84,k=>k==1?Cast(Storm):default,(b,k)=>{if(k==12)b.Incoming();});
        Need(interrupted.Events.Any(e=>e.Kind=="cancel" && e.Phase=="hurt") && !Hits(interrupted,Storm).Any(), "incoming stop");
        var chain = Run("chain",new[]{Lift},150,k=>new CombatCommand(basicAttack:k==1,chase:k==40),
            (b,k)=>{ if (k==1 || k==40) foreach(var e in b.Enemies)e.X=b.X+(k==1?50:140); });
        Need(chain.Events.Any(e=>e.Kind=="cancel" && e.Phase=="chain") && Hits(chain,"swordsman_chase").Any(), "chase chain");
    }

    static void Mage()
    {
        CombatCommand Fall(int k) => k switch {1=>new CombatCommand(@break:true),2=>Cast(Feather),3=>new CombatCommand(ward:true),_=>default};
        var f=Run("feather",new[]{Feather},60,Fall,(b,k)=>{
            if (k==1) b.Enemies[1].X=b.X+390;
            if (k==3) { b.Enemies[1].X-=180; b.Enemies[0].X=b.X+390; }
        });
        var mark=f.Events.Single(e=>e.Kind=="lock"); var strike=Hits(f,Feather).Single();
        Need(mark.Tick+36==strike.Tick && strike.Command==mark.Command && strike.Pet==mark.Pet && strike.Attack==2 &&
            strike.Target!=f.Events.First(e=>e.Kind=="hit").Target && mark.X==f.Frames[0].X+390, "feather swapped targets");
        Need(f.Events.Single(e=>e.Skill==Feather && e.Kind=="free").Tick==mark.Tick, "feather movement");
        foreach (string reason in new[]{"hurt","recall","timeout","focus","miss"})
        {
            var c=Run("feather-"+reason,new[]{Feather,Recall},65,k=>k==6 && reason=="recall"?Cast(Recall):k==3?default:Fall(k),
                (b,k)=>{if(k==6) switch(reason){
                    case "hurt": b.Incoming(); break;
                    case "timeout": b.Summon.Remaining[1]=1; break;
                    case "focus": b.SuspendSummons(); break;
                    case "miss": foreach(var e in b.Enemies)e.X+=260; break;
                }});
            Need(!Hits(c,Feather).Any() && c.Events.Any(e=>e.Skill==Feather && e.Phase==reason && (e.Kind=="cancel"||e.Kind=="expire")), "end "+reason);
        }
        CombatCommand Fox(int k) => k switch {1=>new CombatCommand(chase:true),2=>Cast(Arc),3=>new CombatCommand(basicAttack:true),_=>default};
        for (int seat=0;seat<2;++seat)
        {
            var t=Run("return",new[]{Arc},70,k=>k==25?Cast(Arc):Fox(k), seat:seat,run:101);
            var legs=Hits(t,Arc).ToArray();
            Need(legs.Length==4 && legs.Select(e=>e.Command).Distinct().Count()==1 && legs.All(e=>e.Pet==1 && e.Segment==null && e.Actor=="pet"), "return source");
            Need(legs.All(e=>e.Phase=="out" ? e.Tick==20 && e.Attack==1 : e.Phase=="back" && e.Tick==25 && e.Attack==2), "two legs");
            Need(Hits(t,"summoner_basic").All(e=>e.Actor=="owner" && e.Pet==0),"hand");
            if (seat==1) Panel(t);
        }
        var idle=Run("no-return",new[]{Arc},160,Fox);
        Need(idle.Events.Any(e=>e.Tick==140 && e.Kind=="expire" && e.Skill==Arc),"return timeout");
        var wall=Run("wall",new[]{Wall},180,k=>k==1?new CombatCommand(guard:true):k==2?Cast(Wall):default);
        Need(Hits(wall,Wall).Count()==2 && wall.Events.Any(e=>e.Skill==Wall && e.Kind=="expire"), "wall");
        var refused=Run("no-pet",new[]{Arc,Feather},48,k=>Cast(k%2==0?Arc:Feather));
        Need(refused.Events.Count==0,"refusal is not a cast");
    }

    static void Retry()
    {
        var room=Room(new[]{Feather});
        var old=new TraceRecorder(room,301,0);
        room.Tick(new CombatCommand(@break:true)); room.Tick(Cast(Feather));
        room.RetryRoom();
        var now=new TraceRecorder(room,302,0);
        for(int i=0;i<60;i++)room.Tick(default);
        Need(old.Finish().Frames.Count==2 && now.Finish().Events.Count==0, "retry leak");

        var fresh=Room(new[]{Arc});
        var rec=new TraceRecorder(fresh,303,1);
        fresh.Tick(new CombatCommand(chase:true));
        fresh.Tick(Cast(Arc));
        fresh.SuspendSummons();
        fresh.Tick(new CombatCommand(chase:true));
        fresh.Tick(new CombatCommand(chase:true));
        for(int i=0;i<20;i++)fresh.Tick(default);
        var resumed=rec.Finish();
        var a=resumed.Events.First(e=>e.Skill==Arc);
        var b=Hits(resumed,"summoner_ember").Single();
        Need(resumed.Events.Any(e=>e.Kind=="cancel" && e.Skill==Arc) && !Hits(resumed,Arc).Any(),"interrupted order");
        Need(a.Pact!=b.Pact && a.Action!=b.Action && a.Pet==b.Pet && a.Command==b.Command, "focus key reuse");

        var duo=Room(new[]{Arc});
        var pair=new TraceRecorder(duo,304,0);
        var hall=new MirrorRun(2,MirrorMode.Break);
        duo.Tick(new CombatCommand(basicAttack:true,chase:true));
        Need(pair.Mirror(hall.Step(new MirrorInput(attack:true))),"bind mirror");
        hall.Retry(); hall.Step(default);
        duo.Tick(default);
        Need(!pair.Mirror(hall.Step(default)),"attempt rejection");
        var panel=new ReviewPanel(pair.Finish());
        panel.Open();
        Need(panel.Frame.CanMove && !panel.CanMove && panel.MirrorLine().Contains("场地限制"),"room lock");
        Need(panel.Pages==2 && panel.Page==0,"multi event");
        panel.More(); Need(panel.Page==1,"turn page");
        panel.Seek(2); Need(panel.Page==0 && panel.CanMove,"seek clears paging");
        panel.Toggle(); panel.Advance(1.0);
        Need(!panel.Playing && panel.Tick==2,"finish playback");
    }

    static void Panel(ReviewTrack track)
    {
        var panel=new ReviewPanel(track);
        var sounds=new List<ReviewCue>(); panel.Cue+=sounds.Add;
        panel.Open(); panel.Open(); panel.Seek(-5);
        Need(panel.Tick==1 && sounds.Count==1, "panel open");
        panel.Jump(true); Need(panel.Tick>1, "next event"); panel.Jump(false); Need(panel.Tick==1,"previous event");
        panel.ChangeSpeed(); panel.Toggle(); int emitted=sounds.Count;
        panel.Advance(.5); Need(panel.Tick==16 && sounds.Count==emitted, "silent slow motion");
        panel.Toggle(); panel.Advance(1); Need(panel.Tick==16, "pause");
        panel.Seek(int.MaxValue); Need(panel.Tick==track.Frames.Count,"clamp");
        foreach (var hit in track.Events.Where(e=>e.Kind=="hit").GroupBy(e=>e.Tick))
        {
            panel.Seek(hit.Key);
            preview.Add($"席 {track.Seat+1} · 第 {panel.Tick} 拍 · "+(panel.CanMove?"可移动":"暂不可动"));
            preview.Add(panel.MirrorLine());
            foreach(var e in hit) preview.Add(ReviewPanel.Describe(e));
        }
        panel.Close(); panel.Advance(1); Need(!panel.Visible && sounds.Last()==ReviewCue.Close,"close");
    }

    static void Origins()
    {
        var lines=new List<string>{"skill,segment,actor,end,reason"};
        foreach(var skill in config.skills)
            foreach(var part in skill.segments)
                lines.Add($"{skill.id},{part.id},owner,{(part.chain=="end"?"收招":"转下段")}{(skill.interruptible && skill.id.StartsWith("swordsman_") && !new[]{"swordsman_chase","swordsman_break","swordsman_guard"}.Contains(skill.id)?"或受击中止":"")},原载体 {part.carrier}；字段声明不等于目标授权");
        foreach(var skill in SummonGrowth.Project(config,"summoner").skills.Where(s=>s.@class=="summoner"))
        {
            Need(skill.segments.Length==0 && skill.overrideSlots.Length==0,"command has no segments");
            string end=skill.id switch {
                Feather=>"锁点后36拍落地；受击/回哨/宠到期可取消",Arc=>"18拍去程；再按收回或120拍失效；受击/回哨/宠到期可取消",
                Wall=>"24拍踏垒；拦截一次/144拍/宠到期止",Recall=>"增伤命中/360拍/无宠止", "summoner_shelter"=>"360拍/矿甲犰到期止",
                "summoner_ward"=>"护阵108拍止", "summoner_blink"=>"26拍或受击止", "summoner_jump"=>"落地止", "summoner_wind"=>"960拍止",
                "summoner_ember" or "summoner_mist" or "summoner_stone"=>"当拍判定；契约续约或1560拍到期", _=>"当拍判定"
            };
            string actor=skill.id switch {
                "summoner_basic" or "summoner_ward" or "summoner_blink" or "summoner_jump" or "summoner_wind"=>"owner",
                Recall or "summoner_shelter"=>"command", _=>"pet"
            };
            lines.Add($"{skill.id},,{actor},{end}；失焦/重试/离场清空,无 SkillSegment 和字段白名单；手令阶段不可覆盖");
        }
        Write("origins.csv",lines);
    }

    static void Main()
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Sword(); Mage(); Retry(); Origins();
        Write("events.csv",events); Write("results.csv",results); Write("review.txt",preview);
        Console.WriteLine($"P50: {results.Count-1} cases, {ticks} paired ticks, {events.Count-1} events, {count} assertions");
    }
}
