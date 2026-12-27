using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using M4.SoloTrial;
using static DnfPixel.Expedition.QuayCommand;

sealed partial class Controls
{
    static bool Light => ManaRules.Light;
    static int Fee(int original, int light) => Light ? light : original;
    static readonly List<string> rows = new List<string> { "job,id,slot,before,after,cost,hud" };
    static void SetMp(RaidFighter fighter,int mp)
    {
        // Only the pre-input boundary condition is injected; all fees, clocks and
        // command acceptance are determined by the installed player and caster.
        object actor = (object)fighter.Sword ?? fighter.Caster;
        actor.GetType().GetProperty("Mp").SetValue(actor,(float)mp);
    }

    static RaidFighter Fighter(string job,string[] slots,int owner=0)
    {
        var locked=Enter(job,slots);
        return new RaidFighter(Config,CampaignTables.Rules[0],job,locked.Build,locked.Skills,owner);
    }

    static void Step(RaidFighter f,CombatCommand c=default,Mechanic phase=Mechanic.Core) =>
        f.Tick(c,phase,600,500,true,true,false,500);

    static void Thresholds()
    {
        int stop=Fee(25,10);
        var router = new InputRouter(new InputSettingsStore(Path.GetFullPath("thresholds/input.json")));
        Check(router.Assign(InputActionId.SkillSlotH,InputKey.U).Changed,"U rebind");
        foreach (var job in new[]{Sword,Mage})
        {
            bool mage=job==Mage;
            var local=SummonGrowth.Project(Config,job);
            foreach (int seat in new[]{-1,0})
            foreach (int amount in new[]{stop-1,stop})
            {
                var f=Fighter(job,Set(job),seat);
                SetMp(f,amount);
                var p=f.Read(0,0,false);
                var sample = new RaidFrame { State=TrialState.Fighting, Step=2, LocalTick=1, OpenTick=1,
                    LastTick=840, TargetX=600, TargetY=500, LockedSeat=-1, Seats=new[]{p} };
                var hud=RaidHudAdapter.Project(sample,0,new RaidHudKeys { Break="K" });
                var sink=new RaidHudCanvas();
                RaidHud.Render(hud,1280,720,sink);
                var line=sink.Commands.Single(e=>e.Kind==RaidHudKind.Text && (e.Value.Contains("回蓝至") || e.Value.Contains("打断脉冲"))).Value;
                Check(p.InterruptCost==stop && hud.Player.Cost==stop && hud.Player.Mp==amount &&
                    line.Contains(amount<stop ? "回蓝至 "+stop : "K "+(mage?"截令":"破势")),"stop cue "+line);
                if (Light) Check(sink.Commands.Any(e=>e.Value==(mage?"截令":"破势")+" 10蓝"),"interrupt strip");
                Step(f,new CombatCommand(@break:true),Mechanic.Drain);
                var after=f.Read(0,0,false);
                Check(after.Mp==(amount<stop ? amount : 0) && (after.InterruptCooldown>0)==(amount>=stop),"stop paid "+job);
                rows.Add($"{job},stop,{(seat<0?"solo":"pair")},{amount},{after.Mp},{stop},{line}");
            }
            var ids=mage ? Enumerable.Range(0,6).Select(SummonPact.ChoiceId).ToArray() : new[]{SwordForms.Lift,SwordForms.Arc};
            int[] prices=mage ? (Light ? new[]{12,0,16,12,8,10} : new[]{32,12,46,40,20,24}) :
                (Light ? new[]{8,10} : new[]{18,30});
            for (int k=0;k<ids.Length;k++)
            for (int slot=0;slot<3;slot++)
            for (int amount=Math.Max(0,prices[k]-1);amount<=prices[k];amount++)
            {
                string id=ids[k];
                var slots=new string[3]; slots[slot]=id;
                var f=Fighter(job,slots);
                if (mage)
                {
                    int pet=SummonPact.ChoicePet(k);
                    Step(f,new CombatCommand(chase:pet<=0,@break:pet==1,guard:pet==2),Mechanic.Beat);
                }
                SetMp(f,amount);
                var sample=new RaidFrame { State=TrialState.Fighting, Step=5, OpenTick=60, LocalTick=60,
                    Seats=new[]{f.Read(0,0,false)}, TargetX=600, TargetY=500, LastTick=960, LockedSeat=-1 };
                var view=new ExpeditionView { Battle=sample, Slots=slots };
                string hint=ExpeditionForms.Hints(view,0,router,local);
                var keys=new RaidHudKeys { SlotHint=hint };
                var commands=new RaidHudCanvas();
                RaidHud.Render(RaidHudAdapter.Project(sample,0,keys),640,360,commands);
                string expected=amount==prices[k] ? amount+"蓝" : "缺蓝";
                Check(commands.Commands.Any(e=>e.Value==hint) && hint.Contains(router.KeyLabel(Campaign.Slots[slot])+" "+local.Skill(id).name+expected),hint);
                var intent=ExpeditionIntent.Decode(1<<(21+slot),ExpeditionForms.Playable(job,slots));
                Step(f,intent.Combat);
                var after=f.Read(0,0,false);
                bool accepted=mage ? after.Orders.Cooldowns[slot]>0 : after.FormId==id;
                Check(accepted==(amount==prices[k]) && after.Mp==(accepted ? 0 : amount),$"{id} charge {amount} -> {after.Mp}");
                rows.Add($"{job},{id},{slot},{amount},{after.Mp},{prices[k]},{hint}");
            }
        }
        File.WriteAllLines("thresholds.csv",rows);
        Console.WriteLine($"PASS actual hotbar cues + thresholds: {rows.Count-1} rows, remapped H"+(Light?", free recall":""));
    }

    static void RangeAndRecall()
    {
        var entry=Enter(Sword,SwordSet);
        var room = new RangeDrill(Config,entry.Build,SwordSet,RangeMode.Relay,103);
        room.Tick(new CombatCommand(thirdSkillId:SwordForms.Lift));
        Check(room.Spent==Fee(18,8) && room.Recovered==0 && room.Arena.Mp==100-room.Spent,"post fee");
        for (int i=1;i<120;++i) room.Tick(default);
        Check(room.Recovered==Fee(0,2) && room.Arena.Mp==100-room.Spent+room.Recovered,"post recovery");
        var f=Fighter(Mage,MageSet);
        Step(f,new CombatCommand(chase:true));
        Step(f,new CombatCommand(secondSkillId:"summoner_recall"));
        Check(f.Caster.Mp==Fee(56,92),"recall amount");
        var receipts=new List<SummonEvent>();
        f.Caster.SummonSignal+=e=>receipts.Add(e);
        Step(f,new CombatCommand(chase:true));
        Check(f.Caster.Mp==Fee(36,80) && receipts.Count(e=>e.Kind=="summon.command.ember")==1 &&
            receipts.First().Amount==Fee(20,12) && f.Caster.Summon.Recall==0,"single paid boost");
        Console.WriteLine("PASS range gross + recovered, paid recall receipt and remaining MP");
    }

    void Recover(string job)
    {
        OpenRoom();
        int price=job==Mage ? Fee(32,8) : Fee(25,10);
        var press=new[]{job==Mage ? InputKey.A : InputKey.S};
        Tick(null,press); Tick();
        Wait(()=>Mine.Mp==100-price && Remote.Mp==Mine.Mp,"paid before loss");
        Check(Frame.Elapsed<120 && Mine.InterruptCost==Fee(25,10),"early tick");
        string run=H.Link.RunId;
        var before=Mine;
        G.Link.Interrupt();
        Wait(()=>H.Link.Reconnecting,"loss",press);
        while (Frame.Elapsed<132) Tick(null,press);
        Check(G.Link.Reconnect(),"reconnect");
        Wait(()=>G.Link.Joined && H.Link.Joined,"resumed",press);
        int after=100-price+Fee(0,2);
        var hud=RaidHudAdapter.Project(G.View.Battle,guest,new RaidHudKeys(),G.Link);
        Check(Frame.Elapsed<240 && H.Link.RunId==run && G.Link.WaitingRelease && H.Authority.Resumes==1 && H.Authority.Starts==1 &&
            Mine.Mp==after && Remote.Mp==after && hud.Player.Mp==after && hud.Player.Cost==Fee(25,10) &&
            (job==Mage ? Remote.Orders.Pact==before.Orders.Pact && Remote.FoxLife<before.FoxLife :
             Remote.InterruptCooldown>0 && Remote.InterruptCooldown<before.InterruptCooldown),"resume ledger");
        Tick(null,press); Tick();
        Check(!G.Link.WaitingRelease && G.Send(Arrived),"release and re-enter");
        Wait(()=>G.View.Quay.Arrived,"returned");
        Check(Mine.Mp==after && Remote.Mp==after,"no double payment");
        Drive(false);
        Wait(()=>G.View.Battle?.State==TrialState.Cleared,"after recovery clear");
        Check(profile.All(p=>p.ActiveAdventures==0),"unfreeze");
        Console.WriteLine($"PASS TCP host={host} guest={job} MP {before.Mp}->{after} across 120, rejoin, release, clear");
    }

    internal static void RunPolicy()
    {
        Thresholds(); RangeAndRecall();
        foreach(int i in new[]{0,1}) foreach(string job in new[]{Sword,Mage})
        {
            string[] jobs={Sword,Mage}; jobs[i]=job==Mage ? Sword : Mage; jobs[1-i]=job;
            using var pair=new Controls(i,"recover"+job,jobs,jobs.Select(Set).ToArray());
            pair.Recover(job);
        }
    }

    internal static void Original() => Main();
}

static class Harness
{
    static void Main(string[] args)
    {
        if (args[0]=="compare")
        {
            foreach(bool host in new[]{true,false})
                Peer.Compare(args[1]+(host?"-host":"-guest"),args[2],host,args[3]=="shared",args[4]);
            return;
        }
        if (args[0]=="pair") Controls.Original();
        else if (args[0]=="solo") Check.Main();
        else Controls.RunPolicy();
    }
}
