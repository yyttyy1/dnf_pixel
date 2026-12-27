using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class Recorded
    {
        internal string PetRow()
        {
            lines.Clear(); TrialSummonBar(game.Trial.Caster);
            return string.Join(" / ",lines);
        }

        internal string PassNote()
        {
            lines.Clear(); Panel(70,42,1140,636); Pass();
            return lines.Single();
        }
    }
}

static partial class SoloReplay
{
    internal static readonly HashSet<InputKey> Down=new HashSet<InputKey>(), Held=new HashSet<InputKey>();
    static readonly List<string> samples=new List<string>();
    static int Fee(int normal,int light) => Policy=="original" ? normal : light;
    static string Save(string name)=>Path.GetFullPath("synthetic/"+name+".json");
    static InputRouter Rebind()
    {
        var store=new InputSettingsStore(Save("改键"));
        var router=new InputRouter(store);
        void Bind(InputActionId action,InputKey key) => Need(router.Assign(action,key,BindingConflictResolution.Swap).Changed && !router.Unsaved,"save binding");
        Bind(SkillSlotF,InputKey.G); Bind(SkillSlotH,InputKey.K); Bind(Break,InputKey.U);
        var reopened=new InputRouter(new InputSettingsStore(store.FilePath));
        Need(reopened.KeyLabel(Break)=="U" && Campaign.Slots.Select(reopened.KeyLabel).SequenceEqual(new[]{"G","F","K"}),"reload bindings");
        return reopened;
    }

    static void KeyFrame(CampaignControls control,InputKey press=InputKey.None,int ticks=1,bool held=false)
    {
        Down.Clear(); Held.Clear();
        if (press!=InputKey.None) { Held.Add(press); if (!held) Down.Add(press); }
        control.Frame(ticks*CombatFrameClock.TickMs);
    }

    // Inject only MP immediately before an edge, as in P107. Every cast goes
    // through production input polling, slot validation and the authoritative room.
    static void Thresholds(InputRouter router)
    {
        var tests=new List<string>{"action,slot,key,mpBefore,cost,mpAfter,accepted,caption"};
        var fees=Policy=="light"?new[]{12,0,16,12,8,10}:new[]{32,12,46,40,20,24};
        for(int k=0;k<6;k++) for(int i=0;i<3;i++)
        {
            string id=SummonPact.ChoiceId(k);
            var slots=new string[3]; slots[i]=id;
            var c=Make(Save("threshold"),slots); var t=c.Trial;
            var control=new CampaignControls(c,router);
            var view=new Recorded{ game=c,keys=router.Profile };
            context="price "+id+" "+i;
            Need(view.Draw(true).Contains($"仅留痕开核 · {fees[k]} 蓝") && c.StartSoloTrial(),"preview");
            Approach(c,slots);
            int pet=SummonPact.ChoicePet(k);
            if (pet==0 || pet==2) KeyFrame(control,router.Profile.GetKey(pet==0 ? Chase:Guard));
            for(int mp=Math.Max(0,fees[k]-1);mp<=fees[k];mp++)
            {
                typeof(BattleSimulation).GetProperty("Mp").SetValue(t.Caster,(float)mp);
                bool paid=mp==fees[k];
                string caption=SoloAbility.Trial(c)[i].Caption(router.KeyLabel(Campaign.Slots[i]));
                Need(caption.Contains(paid?$"可用 · {fees[k]} 蓝":"蓝量不足") && view.Draw(true).Contains(caption),caption);
                KeyFrame(control,physical[i]);
                Need((t.Caster.Summon.ChoiceTimers[k]>0)==paid && t.Mp==(paid?0:mp),"charge "+mp+" -> "+t.Mp);
                tests.Add($"{id},{i+1},{physical[i]},{mp},{fees[k]},{t.Mp},{paid},{caption}");
            }
            c.Leave();
        }
        var c2=Make(Save("stop")); var t2=c2.Trial;
        var ctrl=new CampaignControls(c2,router);
        var ui=new Recorded { game=c2,keys=router.Profile };
        int stop=Fee(25,10);
        string pass=ui.PassNote();
        Need(pass.Contains($"按 U 截令，需 {stop} 蓝") && c2.StartSoloTrial(),"summit guide");
        string row=ui.PetRow();
        Need(row.Contains($"U 铃鸮  召唤并截令{stop}蓝") && row.Contains($"火狐  召唤{Fee(32,8)}蓝") && row.Contains($"矿甲犰  召唤{Fee(22,6)}蓝"),row);
        samples.Add(pass); samples.Add(row);
        while(c2.Running && (t2.Step<2 || t2.LocalTick<t2.Sample.OpenTick)) c2.Tick(RaidPilot.Next(t2.Sample,0).Combat);
        Need(t2.Step==2 && t2.Sample.Seats[0].InterruptCost==stop && c2.Running,"stop admission");
        for(int mp=stop-1;mp<=stop;mp++)
        {
            typeof(BattleSimulation).GetProperty("Mp").SetValue(t2.Caster,(float)mp);
            string note=new TrialCues(t2,router,config).Hint;
            Need(note.Contains(mp<stop ? $"攒到 {stop} 蓝" : "按 U 截令"),note);
            KeyFrame(ctrl,InputKey.U);
            Need(t2.Step==(mp==stop?3:2) && t2.Mp==(mp==stop?0:mp),"stop payment");
            tests.Add($"summoner_mist,-,U,{mp},{stop},{t2.Mp},{mp==stop},{note}");
        }
        Need(t2.Sample.Seats[0].Interrupts==1,"stop counter");
        c2.Leave();
        File.WriteAllLines("thresholds.csv",tests);
        Console.WriteLine($"PASS {tests.Count-1} boundary cases; persisted G/F/K and U; captions, denial, exact payment, interrupt and next phase");
    }

    static void FirstWin(InputRouter router)
    {
        context="rebound edges, retry and first clear";
        var ids=new[]{4,1,2}.Select(SummonPact.ChoiceId).ToArray();
        string path=Save("首胜");
        var c=Make(path,ids); var t=c.Trial;
        var control=new CampaignControls(c,router);
        string prior=File.ReadAllText(path);
        Need(c.StartSoloTrial(),"first attempt");
        long run=t.Caster.Summon.RunId;
        while(c.Running && t.Elapsed<2000) c.Tick(default);
        Need(c.Defeated && t.Failure=="Expired:Beat" && !c.Ended && File.ReadAllText(path)==prior,"defeat");
        KeyFrame(control,router.Profile.GetKey(Retry));
        Need(c.Running && t.Elapsed==0 && t.Caster.Summon.RunId!=run && t.EquippedSkills.SequenceEqual(ids),"retry key");
        int seen=0;
        while(c.Running && t.Elapsed<4000)
        {
            var f=t.Sample;
            seen|=1<<t.Step;
            if(t.Step==5 && t.LocalTick+1==f.OpenTick) break;
            c.Tick(RaidPilot.Next(f,0).Combat);
        }
        Need(seen==63 && t.Caster.Summon.IsActive(1) && !c.Chorus.Supported && t.Caster.PetVariants==0,"summit isolation");
        var view=new Recorded {game=c,keys=router.Profile};
        samples.Add("pre-open | "+view.Draw(true));
        KeyFrame(control,InputKey.K,0); // down with no simulation clock
        KeyFrame(control,InputKey.K,2,true); // one frame crosses opening
        KeyFrame(control,InputKey.K,1,true);
        Need(t.LocalTick>t.Sample.OpenTick && t.Caster.Summon.Feather==0 && t.Caster.Summon.ChoiceTimers[2]==0,"stale opening edge");
        samples.Add("held across open | "+view.Draw(true));
        KeyFrame(control,InputKey.H);
        Need(t.Caster.Summon.Feather==0,"old H fired");
        float before=t.Mp;
        KeyFrame(control,InputKey.K);
        Need(t.Caster.Summon.Feather==36 && before-t.Mp==Fee(46,16),"K after release");
        samples.Add("fresh K | "+view.Draw(true));
        for(int i=0;i<36;i++) KeyFrame(control,InputKey.K,1,true);
        Need(t.Sample.Seats[0].CoreDamage==66,"real K impact");
        Finish(c,true);
        string ticket=t.PendingEndingId;
        Need(ticket!=null && !t.TryRecordEnding("bad",out _) && File.ReadAllText(path)==prior,"pending victory");
        using(new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose))
        {
            KeyFrame(control,router.Profile.GetKey(Interact));
            Need(c.EndingRetry && !c.Ended && t.PendingEndingId==ticket && c.Cleared && File.ReadAllText(path)==prior,"write conflict");
        }
        KeyFrame(control); KeyFrame(control,router.Profile.GetKey(Interact));
        Need(c.Ended && !c.EndingRetry && c.Walking && !t.TryRecordEnding(ticket,out _),"retry acknowledgement");
        string saved=File.ReadAllText(path);
        Need(saved!=prior && File.ReadAllText(path+".bak")==prior,"backup");
        var c2=new Campaign(config,path,"summoner");
        Need(c2.Ended && c2.P.world.worldFlags.Count(f=>f==TrialGate.CompletionFlag)==1 &&
             c2.P.skillLoadout.Snapshot(c2.Service.CreateBuild()).SequenceEqual(ids),"read after win");
        var expected=c.P.Clone(); expected.world.worldFlags.Remove(TrialGate.CompletionFlag);
        Need(ProfileCodec.Encode(expected)==ProfileCodec.Encode(new ProfileStorage(path+".bak").Load().Profile),"unrelated profile mutation");
        Need(c2.StartSoloTrial(),"re-entry");
        Approach(c2,ids);
        while(c2.Running && c2.Trial.Elapsed<5000) c2.Tick(RaidPilot.Next(c2.Trial.Sample,0).Combat);
        Need(c2.Cleared && c2.Trial.PendingEndingId==null,"second ending");
        c2.Confirm();
        Need(c2.Walking && File.ReadAllText(path)==saved && File.ReadAllText(path+".bak")==prior,"duplicate first win");
        var reopened=new Campaign(config,path,"summoner");
        Need(reopened.Ended && ProfileCodec.Encode(reopened.P)==ProfileCodec.Encode(c2.P),"second read");
        Console.WriteLine("PASS genuine input buffer: failed Beat, retry, held K across Core rejected, fresh K hits 66; locked first save, retry, 2 reads, rematch preserves both files");
    }

    static void More()
    {
        var router=Rebind();
        Thresholds(router);
        FirstWin(router);
        File.WriteAllLines("panels.txt",samples);
        Check.Main();
        Isolation.Verify();
    }
}
