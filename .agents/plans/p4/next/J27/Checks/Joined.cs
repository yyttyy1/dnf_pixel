using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

// Fixed player order is never remapped in the combat script. E2 maps transport roles exactly once.
static class Joined
{
    static readonly JsonSerializerOptions json = new JsonSerializerOptions { IncludeFields=true };
    static readonly RaidHudCanvas canvas = new RaidHudCanvas();
    static readonly RaidHudKeys keys = new RaidHudKeys();
    static readonly string[] plans = { "A", "B", "C" };
    static StreamWriter rows, trace;
    static CombatConfig config;
    static int frames, records, largest;

    static void Require(bool pass,string why)
    {
        if (!pass) throw new InvalidOperationException(why);
    }

    static void Main()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),json);
        using (rows=new StreamWriter("matrix.csv"){AutoFlush=true})
        using (trace=new StreamWriter("credits.csv"){AutoFlush=true})
        {
            rows.WriteLine("id,job0,job1,plan0,plan1,host,seen,elapsed,core0,core1,swaps0,swaps1,credits");
            trace.WriteLine("id,tick,sourceStep,currentStep,seat,kind,amount");
            const string s="swordsman", m="summoner";
            int index=0;
            foreach (var jobs in new[]{new[]{s},new[]{m},new[]{s,s},new[]{s,m},new[]{m,s},new[]{m,m}})
                for(int host=0;host<jobs.Length;host++) for(int plan=0;plan<3;plan++)
                    Join(++index,jobs,host,plan);
        }
        RescueEvent();
        Console.WriteLine($"PASS 6 offline + 24 E2 loopback runs; {frames} local same-frame HUDs; {records} credits tallied; max snapshot bytes {largest}");
    }

    static float[] Totals(RaidSeat p) => new float[]{p.Beats,p.Interrupts,p.Swaps,p.Saves,p.Blocks,p.Flanks,p.CoreDamage};

    static void RescueEvent()
    {
        var builds = new[]{"swordsman","summoner"}.Select(id=>new CombatBuild(SummonGrowth.Project(config,id).progression[0].unlocks
            .Where(s=>s.StartsWith("skill.")).Select(s=>s.Substring(6)).ToArray())).ToArray();
        var raid=new EraserRaid(config,1,new[]{"swordsman","summoner"},builds);
        var f=raid.Snapshot();
        while(f.Step<2 && f.State==TrialState.Fighting)
        {
            raid.Step(RaidPilot.Next(f,0),RaidPilot.Next(f,1)); f=raid.Snapshot();
        }
        while (f.State==TrialState.Fighting && f.Seats[0].Hp>0)
        {
            raid.Step(default,new RaidPress(new CombatCommand(jump:f.PulseIn==18))); f=raid.Snapshot();
        }
        Require(f.State==TrialState.Fighting && f.Seats[0].Hp==0 && f.Seats[1].Hp>0,"rescue setup");
        // The last pulse downs the sword while the mage is still jumping. A held key
        // cannot build rescue progress until the rescuer is grounded and free.
        int down=f.Elapsed;
        while(f.Seats[1].Airborne && f.State==TrialState.Fighting)
        {
            raid.Step(default); f=raid.Snapshot();
            Require(f.Seats[0].Rescue==0 && f.Events.Length==0,"airborne rescue");
        }
        int landing=f.Elapsed;
        for(int n=1;n<=119;n++)
        {
            raid.Step(default,new RaidPress(default,true)); f=raid.Snapshot();
            Require(f.State==TrialState.Fighting && f.Seats[0].Rescue==n && f.Seats[0].Hp==0 &&
                f.Events.Length==0 && f.Seats[1].Saves==0,"premature rescue credit "+n);
        }
        raid.Step(default,new RaidPress(default,true));
        f=raid.Snapshot();
        var save=f.Events.Single();
        Require(save.Kind==RaidCreditKind.Save && save.Seat==1 && save.Step==2 && f.Seats[0].Hp==60,"rescue credit");
        var wire=ExpeditionJson<ExpeditionView>.Write(new ExpeditionView { Battle=f });
        Require(ExpeditionJson<ExpeditionView>.Read(wire,out var view) && view.Battle.Events.SequenceEqual(f.Events),"P19 rescue credit");
        f.Events[0]=default;
        Require(raid.Snapshot().Events[0].Kind==RaidCreditKind.Save,"detached events");
        raid.Step(default);
        Require(raid.Snapshot().Events.Length==0 && raid.Snapshot().Seats[1].Saves==1,"replayed rescue");
        Console.WriteLine($"PASS rescue 119/120/121: down {down}, landing {landing}, saved {f.Elapsed}, P19 detached event, credited to fixed rescuer, no duplicate");
    }

    static RaidFrame Decode(ExpeditionLink guest)
    {
        return ExpeditionView.FromGuest(guest)?.Battle ?? throw new InvalidOperationException("P19 guest view");
    }
    static void CheckCredits(int id,RaidFrame before,RaidFrame after,float[,] totals)
    {
        Require(after.Elapsed==before.Elapsed+1,"single host tick");
        foreach(var e in after.Events)
        {
            Require(e.Seat>=0 && e.Seat<after.Seats.Length && e.Step==before.Step && e.Amount>0,"credit attribution");
            totals[e.Seat,(int)e.Kind]+=e.Amount;
            trace.WriteLine($"{id},{after.Elapsed},{e.Step},{after.Step},{e.Seat},{e.Kind},{e.Amount}");
            records++;
        }
        for (int seat=0;seat<after.Seats.Length;seat++)
        {
            var p=Totals(after.Seats[seat]);
            for(int k=0;k<p.Length;k++) Require(Math.Abs(totals[seat,k]-p[k])<.001f,"stale or duplicate credit");
        }
    }

    static void Draw(RaidFrame frame,int i,ExpeditionLink link,bool capture)
    {
        var view=RaidHudAdapter.Project(frame,i,keys,link);
        var p=frame.Seats[i];
        Require(view.IsHost==(link==null || link.Host) && view.Seat==i && view.Player.Summoner==(p.Job=="summoner"),"role / job");
        Require(view.Elapsed==frame.Elapsed && view.Step==frame.Step && view.LocalTick==frame.LocalTick &&
            view.Player.X==p.X && view.Player.Y==p.Y && view.Player.PadX==p.PadX && view.Player.PadY==p.PadY &&
            view.Player.Rescue==p.Rescue && view.Hold==frame.Hold && view.Marks==frame.Marks &&
            view.LaneY==frame.LaneY && view.PulseIn==frame.PulseIn && view.LockedSeat==frame.LockedSeat &&
            view.Player.CoreDamage==p.CoreDamage && view.BossHp==frame.BossHp,"outdated HUD field");
        int width=640,height=360;
        RaidHud.Render(view,width,height,canvas);
        string labels=string.Join("|",canvas.Commands.Where(c=>c.Kind==RaidHudKind.Text).Select(c=>c.Value));
        Require(labels.Contains(frame.Name) && labels.Contains("你  "+view.Player.Job),"missing stage/seat");
        if (frame.State==TrialState.Fighting)
        {
            Require(labels.Contains(link==null ? "单人" : link.Host ? "远征 · 房主" : "远征 · 客机"),"wrong host");
            if (p.PadX!=0) Require(labels.Contains(p.PadX==620 ? "西钟" : "东钟"),"wrong bell");
        }
        if (capture && frame.Step==4 && frame.LocalTick==35)
            File.WriteAllText($"hud-fixed-{link.HostSeat}-{i}.json",JsonSerializer.Serialize(new {width,height,sample=frame,seat=i,commands=canvas.Commands},json));
        frames++;
    }

    static void Join(int id,string[] jobs,int hostSeat,int plan)
    {
        bool duo=jobs.Length==2;
        var catalog=new ProgressionCatalog(config);
        using var admission=new RaidBuildLock(catalog,"J27","trial"+id);
        var entries=new RaidBuildSeat[jobs.Length];
        for(int i=0;i<jobs.Length;i++)
        {
            var profile=RaidProfiles.Create(catalog,jobs[i],plans[(plan+i)%3]);
            Require(profile.level==50 && admission.TryEnter(i,"seat"+i,"J27",profile,out entries[i],out _),"admission "+id);
            var b=entries[i].Build;
            Require(b.maxHp==100 && b.maxMp==100 && b.damageReductionPercent==0 && b.attackScale==1,"normalization");
        }
        Require(admission.Seal(jobs.Length),"lock");
        var room=new EraserRaid(config,(ulong)(plan+1),jobs,entries.Select(e=>e.Build).ToArray());
        var buttons=new[]{new UnityKeyboardAdapter(0),new UnityKeyboardAdapter(1)};
        int seen=0, initial=records;
        var totals=new float[2,7];
        RaidFrame sample=room.Snapshot();
        ExpeditionLink Wire(bool host,int seat) => new ExpeditionLink(host,"0.9","J27","seat"+seat,jobs[seat],ExpeditionIntent.Mask,ExpeditionIntent.Taps,hostSeat);
        using var host=duo ? Wire(true,hostSeat) : null;
        using var guest=duo ? Wire(false,1-hostSeat) : null;
        using var loop=duo ? new ExpeditionLoop(host,guest) : null;
        var links=new ExpeditionLink[2];
        links[hostSeat]=host; links[1-hostSeat]=guest;
        bool active=false;
        void Tick(int a,int b)
        {
            if (!active || sample.State!=TrialState.Fighting) return;
            var before=sample;
            room.Step(ExpeditionIntent.Decode(a,entries[0].Skills),duo?ExpeditionIntent.Decode(b,entries[1].Skills):default);
            sample=room.Snapshot();
            CheckCredits(id,before,sample,totals);
            seen|=1<<sample.Step;
            for(int i=0;i<jobs.Length;i++) Draw(sample,i,links[i],duo && plan==0 && jobs[0]=="swordsman" && jobs[1]=="summoner");
        }
        if (duo)
        {
            host.ValidateBuild=(i,who,job)=>who=="seat"+i && jobs[i]==job ? "" : "seat mismatch";
            host.Step=Tick;
            host.Capture=()=>{
                int i=host.PeerSeat;
                string wire=ExpeditionJson<ExpeditionView>.Write(new ExpeditionView {
                    Quay=new QuaySnapshot { Phase=QuayPhase.Battle, RunId=host.RunId,
                        Ticket=new QuayTicket(host.RoomId,"seat"+i,i,1,1) },
                    Battle=sample, Slots=entries[i].Skills
                });
                largest=Math.Max(largest,Encoding.UTF8.GetByteCount(wire));
                return wire;
            };
            Require(loop.Open("J27"+id),"fixed roster handshake");
            try { RaidHudAdapter.Project(sample,1-hostSeat,keys,host); throw new Exception("accepted other seat"); }
            catch (ArgumentException) { }
        }
        active=true;
        int Button(int i,RaidFrame view) => ExpeditionIntent.Encode(buttons[i].Sample(RaidPilot.Next(view,i)),entries[i].Skills);
        for(int t=0;t<4800 && sample.State==TrialState.Fighting;t++)
        {
            if (!duo) Tick(Button(0,sample),0);
            else
            {
                var last=Decode(guest);
                loop.Tick(Button(host.LocalSeat,sample),Button(guest.LocalSeat,last));
            }
        }
        Require(sample.State==TrialState.Cleared && seen==63,$"case {id} {JsonSerializer.Serialize(sample,json)}");
        if (duo)
        {
            for(int n=0;n<25;n++) loop.Tick();
            var received=Decode(guest);
            Require(received.Elapsed==sample.Elapsed && received.State==sample.State && received.Events.SequenceEqual(sample.Events),"terminal E2");
            Draw(received,guest.LocalSeat,guest,false);
        }
        Require(sample.Seats.All(p=>p.Swaps==2 && p.CoreDamage>0) && sample.Seats.Sum(p=>p.Beats)==4,"contributions");
        var first=sample.Seats[0]; var second=duo ? sample.Seats[1] : null;
        rows.WriteLine($"{id},{jobs[0]},{(duo?jobs[1]:"")},{entries[0].PresetId},{(duo?entries[1].PresetId:"")},{hostSeat},{seen},{sample.Elapsed},{first.CoreDamage},{second?.CoreDamage},{first.Swaps},{second?.Swaps},{records-initial}");
    }
}
