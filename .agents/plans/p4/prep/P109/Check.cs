using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;

// Test-only main in the same offline assembly as P82's unmodified recorder.
static class SoloReplay
{
    static readonly CombatConfig config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
        new JsonSerializerOptions { IncludeFields=true });
    static readonly InputProfile keys = InputProfile.CreateDefault();
    static readonly InputKey[] physical = { InputKey.G, InputKey.F, InputKey.K };
    static readonly List<string> rows = new List<string> {
        "policy,slot,key,id,attempt,run,command,pet,castTick,mp,cooldown,hits,damage,beats,interrupts,swaps,outcome" };
    static readonly List<string> hud = new List<string>();
    static string context;
    static void Need(bool ok, string why) { if (!ok) throw new Exception(context+": "+why); }
    static string[] Ids(CombatCommand c) => new[]{c.EquippedSkillId,c.SecondSkillId,c.ThirdSkillId};
    static CombatCommand Raw(string[] slots) => new CombatCommand(equippedSkillId:slots[0],secondSkillId:slots[1],thirdSkillId:slots[2]);
    static CombatCommand Press(Campaign c, int i, int dx = 0) => c.Command(dx, 0, a => keys.Resolve(physical[i]) == a);
    static string Panel(Campaign c) => new Recorded { game=c, keys=keys }.Draw(true);

    static Campaign Make(string path, string[] ids = null, string job="summoner")
    {
        var p = RaidProfiles.Create(new ProgressionCatalog(config), job, "C");
        if (ids != null)
        {
            var build = new CombatBuildFactory(new ProgressionCatalog(SummonGrowth.Project(config, job))).Create(p);
            p.skillLoadout = SkillLoadout.Empty;
            for (int i=0; i<3; i++) if (ids[i]!=null)
            {
                Need(p.skillLoadout.Change(Campaign.Slots[i],null,ids[i],build,out var next)==null,"equip");
                p.skillLoadout = next;
            }
        }
        new ProfileStorage(path).Save(p);
        return new Campaign(config,path,job);
    }

    // Feed the real solo route. Closed-phase presses include a raw request on
    // the opening edge and no hand/interrupt, so any credit would be a bypass.
    static void Approach(Campaign c, string[] ids, bool sample=false)
    {
        var t=c.Trial;
        int seen=0;
        while (c.Running && t.Elapsed < 4000)
        {
            var f=t.Sample;
            if (f.Step==5 && f.LocalTick>=f.OpenTick) break;
            bool first=(seen & 1<<f.Step)==0;
            seen |= 1<<f.Step;
            if (first || f.Step==5 && f.LocalTick+1==f.OpenTick)
            {
                Need(Ids(c.Command(0,0,Campaign.Slots.Contains)).All(x=>x==null),"early command");
                if (sample && first) hud.Add(f.Name+" | "+Panel(c));
                c.Tick(Raw(ids));
                Need(t.Sample.Events.Length==0 && t.Sample.Marks==f.Marks && t.Step==f.Step &&
                    t.Sample.BossHp==f.BossHp && t.Mp>=f.Seats[0].Mp,"mechanic bypass");
            }
            else c.Tick(RaidPilot.Next(f,0).Combat);
        }
        var seat=t.Sample.Seats[0];
        Need(seen==63 && c.Running && t.Step==5 && t.LocalTick==t.Sample.OpenTick &&
             seat.Beats==4 && seat.Interrupts==1 && seat.Swaps==2 && seat.CoreDamage==0 && seat.Orders==null,
             $"approach {seen}/{t.Step}/{t.LocalTick}, credit {seat.Beats}/{seat.Interrupts}/{seat.Swaps} {t.Failure}");
        Need(t.EquippedSkills.SequenceEqual(ids),"entry snapshot");
        if (t.Caster!=null) for (int i=0;i<3;i++)
            Need(t.Caster.SummonSlot(i)==ids[i] && t.Caster.GetSkillCooldownMs(ids[i])==0,"carried command");
    }

    static void Finish(Campaign c, bool win)
    {
        while (c.Running && c.Trial.Elapsed<5000) c.Tick(win ? RaidPilot.Next(c.Trial.Sample,0).Combat : default);
        Need((win ? c.Cleared : c.Defeated) && !c.Ended, "ending "+c.Trial.Failure);
    }

    static void Layouts()
    {
        var options=Enumerable.Range(0,6).Select(SummonPact.ChoiceId).Prepend(null).ToArray();
        int n=0;
        foreach (var a in options) foreach (var b in options) foreach (var d in options)
        {
            var ids = new[]{a,b,d};
            if (ids.Where(id=>id!=null).GroupBy(id=>id).Any(g=>g.Count()>1)) continue;
            context="layout "+string.Join("/",ids);
            var c=Make(Path.GetFullPath("synthetic/layout.json"), ids);
            var preview=SoloAbility.Preview(c,true);
            var text=Panel(c);
            for (int i=0;i<3;i++)
                Need(preview[i].Id==ids[i] && preview[i].Use==(ids[i]==null ? SoloUse.Empty : SoloUse.Core) &&
                     text.Contains(preview[i].Caption(physical[i].ToString())) &&
                     (ids[i]==null || preview[i].Caption("未绑定").Contains("请先改键")),"preview");
            Need(!text.Contains("停用") && c.StartSoloTrial(),"door");
            Approach(c,ids);
            for (int mask=0; mask<8; mask++)
            {
                var input=c.Command(0,0,k=>physical.Where((key,i)=>(mask & 1<<i)!=0).Any(key=>keys.Resolve(key)==k));
                Need(Ids(input).SequenceEqual(ids.Select((id,i)=>(mask & 1<<i)!=0 ? id:null)),"input mask");
            }
            Finish(c,true);
            n++;
        }
        Need(n==229,"layouts");
        Console.WriteLine($"{ManaRules.Policy}: {n} admitted, 1832 masks, six-stage base clears");
    }

    static string Cast(Campaign c, int k, int slot, string[] ids, bool retry)
    {
        string id=ids[slot], kind="summon.command."+id.Substring("summoner_".Length);
        var t=c.Trial;
        var battle=t.Caster;
        var s=battle.Summon;
        var signals=new List<SummonEvent>();
        var legs=new List<OrderEvent>();
        battle.SummonSignal+=signals.Add;
        battle.OrderSignal+=legs.Add;
        Approach(c,ids,!retry && k==0 && slot==0);
        Need(!signals.Any(e=>e.Kind==kind),"early cast");
        int pet=SummonPact.ChoicePet(k);
        if (pet==0 || pet==2)
        {
            Need(SoloAbility.Trial(c)[slot].Hint.StartsWith("需"),"missing partner hint");
            c.Tick(Press(c,slot));
            Need(!signals.Any(e=>e.Kind==kind) && s.ChoiceTimers[k]==0,"no pet");
            c.Tick(c.Command(0,0,a=>a==(pet==0 ? Chase:Guard)));
        }
        if (pet>=0) Need(s.IsActive(pet),"summon");
        // The owl and one eligible recall partner already come from the manual interrupt.
        var shifted=new string[3]; shifted[(slot+1)%3]=id;
        float old=t.Mp;
        c.Tick(Raw(shifted));
        Need(t.Mp==old && s.ChoiceTimers[k]==0 && !signals.Any(e=>e.Kind==kind),"shifted id");
        Need(battle.GetSkillAvailability(id)==SkillAvailability.Ready &&
            SoloAbility.Trial(c)[slot].Hint.Contains($"{SummonPact.ChoiceCost(k)} 蓝"),"availability");
        if (!retry) hud.Add(context+" ready | "+Panel(c));
        float before=t.BossHp;
        int cost=SummonPact.ChoiceCost(k);
        int expected=(ManaRules.Light ? new[]{12,0,16,12,8,10} : new[]{32,12,46,40,20,24})[k];
        int cd=(int)Math.Round(SummonPact.ChoiceRest(k)*battle.CooldownScale);
        c.Tick(Press(c,slot));
        int tick=t.Elapsed;
        Need(t.Mp==old-expected && expected==cost && s.ChoiceTimers[k]==cd,"actual cost or timer");
        var cmd=signals.Single(e=>e.Kind==kind);
        Need(cmd.Outcome=="cast" && cmd.RunId==s.RunId && cmd.Amount==cost && cmd.PetInstanceId==
            (pet<0 ? 0:s.Instance[pet]) && cmd.AttackSequence==0,"owner");
        if (!retry) hud.Add(context+" active | "+Panel(c));
        c.Tick(Press(c,slot));
        Need(s.ChoiceTimers[k]==cd-1 && t.Mp==old-cost,"repeat paid");
        int delay=k switch { 2=>36,4=>18,5=>24,_=>1 };
        while (t.Elapsed-tick<delay)
        {
            Need(t.BossHp==before,"premature impact");
            c.Tick(default);
        }
        if (k==4)
        {
            Need(before-t.BossHp==16 && s.Orders.ReturnTicks==120 && Panel(c).Contains("再按收回"),"outbound");
            if (!retry) hud.Add(context+" return | "+Panel(c));
            c.Tick(Press(c,slot));
            c.Tick(Press(c,slot));
            Need(s.Orders.ReturnTicks==0 && s.ChoiceTimers[k]==cd-20 && t.Mp==old-cost,"return fee or timer");
        }
        if (k==5) Need(s.Orders.WallTicks==144 && Panel(c).Contains("垒不挡机关"),"wall");
        if (k==1) Need(s.Recall==359,"recall");
        if (k==3) Need(s.Shelter==359,"shelter");
        var hits=signals.Where(e=>e.CommandSequence==cmd.CommandSequence && e.AttackSequence>0).ToArray();
        int damage=new[]{42,0,66,0,32,18}[k];
        Need(hits.Length==(damage==0 ? 0 : k==4 ? 2:1) && hits.Sum(e=>e.Amount)==damage &&
             hits.All(e=>e.RunId==s.RunId && e.PetInstanceId==cmd.PetInstanceId) &&
             hits.Select(e=>e.AttackSequence).Distinct().Count()==hits.Length,"strike owner or damage");
        Need(before-t.BossHp==damage && t.Sample.Seats[0].CoreDamage==damage && signals.Count(e=>e.Kind==kind)==1,
            "overcount or charge");
        if (k>=4)
        {
            var landed=legs.Where(e=>e.AttackSequence>0).ToArray();
            Need(landed.Select(e=>e.Phase).SequenceEqual(k==4 ? new[]{"out","back"}:new[]{"step"}) &&
                landed.All(e=>e.TargetId=="ENDGAME_TRIAL" && e.CommandSequence==cmd.CommandSequence &&
                    e.RunId==cmd.RunId && e.PetInstanceId==cmd.PetInstanceId) &&
                landed.Select(e=>e.AttackSequence).SequenceEqual(hits.Select(e=>e.AttackSequence)),"leg ownership");
        }
        var seat=t.Sample.Seats[0];
        string fingerprint=$"{cmd.CommandSequence},{cmd.PetInstanceId},{tick},{cost},{cd},{hits.Length},{damage},{seat.Beats},{seat.Interrupts},{seat.Swaps}";
        Finish(c,retry);
        rows.Add($"{ManaRules.Policy},{slot+1},{physical[slot]},{id},{(retry?2:1)},{s.RunId},{fingerprint},{t.State}");
        Need(s.Active==0 && s.Orders.ReturnTicks==0 && s.Orders.WallTicks==0 && s.Feather+s.Recall+s.Shelter==0,"stale pact");
        return fingerprint;
    }

    static Campaign AtCore(params int[] choices)
    {
        var ids=new string[3];
        for (int i=0;i<choices.Length;i++) ids[i]=SummonPact.ChoiceId(choices[i]);
        var c=Make(Path.GetFullPath("synthetic/counter.json"),ids);
        Need(c.StartSoloTrial(),"admit");
        Approach(c,ids);
        return c;
    }

    static void CounterExamples()
    {
        context="base pair of jobs";
        foreach (string job in new[]{"swordsman","summoner"})
        {
            var c=Make(Path.GetFullPath("synthetic/legacy-"+job+".json"),job:job);
            Need(c.StartSoloTrial(),"legacy entry");
            var t=c.Trial;
            if (job=="summoner")
            {
                c.Tick(new CombatCommand(chase:true));
                while (c.Running && t.Elapsed<500) c.Tick(Raw(t.EquippedSkills));
                Need(c.Defeated && t.Failure=="Expired:Beat" && t.Sample.Seats[0].Beats==0,"automatic beat");
                c.Retry();
            }
            var slots=t.EquippedSkills;
            Approach(c,slots);
            if(job=="swordsman") Need(Ids(c.Command(0,0,Campaign.Slots.Contains)).All(id=>id==null),"sword legacy");
            Finish(c,true);
        }
        Console.WriteLine("PASS both default loadouts clear, idle fox and raw order spam cannot leave Beat");
        context="core pulses";
        // No control shortcut: a wall can hit but cannot block the beam. The
        // stone's ordinary 8 mitigation and Shelter's 1/2 multiplier are separate.
        foreach (int k in new[]{5,3,4,2})
        {
            var c=AtCore(k);
            var t=c.Trial;
            var s=t.Caster.Summon;
            if (k!=2) c.Tick(k==4 ? new CombatCommand(chase:true) : new CombatCommand(guard:true));
            while (t.LocalTick<330) c.Tick(default);
            Need(t.Sample.LockedSeat==0,"pulse not armed");
            c.Tick(Press(c,0));
            while (t.LocalTick<359) c.Tick(default);
            Need(t.Sample.LockedSeat==0 && (k==5 ? s.Orders.WallTicks>0 : k==3 ? s.Shelter>0 :
                k==4 ? s.Orders.ReturnTicks>0 : s.Feather>0),"cleared warning");
            c.Tick(default);
            var seat=t.Sample.Seats[0];
            Need(seat.Interrupts==1 && seat.Blocks==0 && t.Hp==(k==3?87:k==5?74:66) &&
                s.Orders.ReturnTicks==0 && s.Feather==0 && t.Caster.HurtMs>0,"pulse bypass");
            Need(seat.CoreDamage==(k==4?16:k==5?18:0),"delayed damage");
            c.Leave();
            Need(!c.InRoom && s.Active==0 && s.Shelter+s.Orders.WallTicks==0,"leave cleanup");
        }

        context="return, focus and recall";
        foreach (int mode in new[]{0,1,2})
        {
            var c=AtCore(4,1,0);
            var t=c.Trial;
            var s=t.Caster.Summon;
            c.Tick(new CombatCommand(chase:true));
            c.Tick(c.Command(0,0,Campaign.Slots.Contains));
            Need(s.Orders.ArcWindup==18 && s.ChoiceTimers[0]+s.ChoiceTimers[1]==0,"priority");
            for(int i=0;i<18;i++) c.Tick(default);
            Need(s.Orders.ReturnTicks==120,"pending");
            if (mode==0)
            {
                float paid=t.Mp;
                t.SuspendSummons();
                var fresh=t.Caster.Summon;
                Need(fresh.RunId!=s.RunId && fresh.Active==0 && fresh.ChoiceTimers[4]==s.ChoiceTimers[4] &&
                    t.Mp==paid && s.Orders.ReturnTicks==0,"focus reset");
                c.Tick(Press(c,0));
                Need(t.Mp==paid && fresh.Sequence==0 && Ids(Press(c,0))[0]==OrderState.Arc,"focus replay");
            }
            if (mode==1)
            {
                c.Tick(Press(c,1));
                Need(s.Recall==360 && s.Orders.ReturnTicks==0,"recall must close arc");
                float mp=t.Mp, hp=t.BossHp;
                c.Tick(new CombatCommand(chase:true));
                Need(s.Recall==0 && hp-t.BossHp==40.5f && mp-t.Mp==(ManaRules.Light?12:20),"boost");
            }
            if (mode==2)
            {
                for(int i=0;i<120;i++) c.Tick(default);
                c.Tick(Press(c,0));
                Need(s.Orders.ReturnTicks==0 && t.Sample.Seats[0].CoreDamage==16,"auto return");
            }
            c.Leave();
        }

        context="partner, target and mana";
        for (int k=0;k<6;k++)
        {
            var c=AtCore(k);
            var t=c.Trial;
            t.SuspendSummons();
            var s=t.Caster.Summon;
            c.Tick(Press(c,0));
            Need(s.Sequence==0 && SoloAbility.Trial(c)[0].Hint.StartsWith("需"),"partner");
            int pet=SummonPact.ChoicePet(k);
            // Suspend keeps the interrupt cooldown paid at 倒流. Wait it out before
            // purchasing the owl again, dodging the first locked lane manually.
            if (pet==1)
            {
                while (s.OwlCooldown>0)
                    c.Tick(t.LocalTick==325 ? new CombatCommand(jump:true) : default);
            }
            c.Tick(c.Command(1,0,a=>a==(pet==1 ? Break:pet==2 ? Guard:Chase)));
            Need(s.Active==1,"re-summon");
            if (k==2)
            {
                c.Tick(Press(c,0));
                Need(s.Feather==0 && SoloAbility.Trial(c)[0].Hint.Contains("面向"),"facing");
                c.Tick(new CombatCommand(-1));
            }
            t.Caster.DrainTrialCaster(); // Controlled zero-resource boundary; normal play above uses only input.
            bool free=ManaRules.Light && k==1;
            Need(free || SoloAbility.Trial(c)[0].Hint.Contains("蓝量不足"),"low MP hint");
            c.Tick(Press(c,0));
            Need(t.Mp==0 && (s.ChoiceTimers[k]>0)==free,"zero MP");
            c.Leave();
        }
        Console.WriteLine("PASS warning pulse, mitigation, hurt cancel, recall boost/expiry, priority, focus, no partner/target/MP, leave");
    }

    public static void Main()
    {
        Directory.CreateDirectory("synthetic");
        Need(keys.Assign(SkillSlotF,InputKey.G,BindingConflictResolution.Swap).Changed,"F/G");
        Need(keys.Assign(SkillSlotH,InputKey.K,BindingConflictResolution.Swap).Changed,"H/K");
        Layouts();
        for (int k=0;k<6;k++) for (int i=0;i<3;i++)
        {
            var ids=new string[3]; ids[i]=SummonPact.ChoiceId(k);
            context=ids[i]+" "+physical[i];
            string file=Path.GetFullPath($"synthetic/order-{k}-{i}.json");
            var c=Make(file,ids);
            string disk=File.ReadAllText(file);
            Need(c.StartSoloTrial() && !c.SetSkill(Campaign.Slots[i],ids[i],null),"entry lock");
            var older=c.Trial.Caster.Summon;
            var snapshot=c.Trial.EquippedSkills;
            snapshot[i]=null;
            var first=Cast(c,k,i,ids,false);
            c.Retry();
            var fresh=c.Trial.Caster.Summon;
            Need(c.Running && fresh.RunId!=older.RunId && fresh.Sequence==0 && fresh.Active==0 &&
                c.Trial.Mp==100 && c.Trial.Hp==100 && c.Trial.Elapsed==0 && fresh.ChoiceTimers.All(t=>t==0) &&
                c.Trial.EquippedSkills.SequenceEqual(ids),"retry reset");
            Need(first==Cast(c,k,i,ids,true),"replay mismatch");
            Need(disk==File.ReadAllText(file),"unconfirmed write");
        }
        Console.WriteLine("PASS 18 paid/zero-cost commands, 18 failures and 18 fresh-pact clears");
        CounterExamples();
        File.WriteAllLines(ManaRules.Policy+".csv",rows);
        File.WriteAllLines(ManaRules.Policy+"-hud.txt",hud);
    }
}
