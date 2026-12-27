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
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class Recorded
    {
        internal Campaign game;
        internal InputProfile keys;
        const int title=31, body=23, small=20;
        string Key(InputActionId id) => InputKeyCatalog.DisplayName(keys.GetKey(id));
        readonly List<string> lines = new List<string>();
        int left, right, top, bottom, endX, endY;
        void Panel(int x,int y,int w,int h)
        {
            left=x; right=x+w; top=y; bottom=y+h; endX=endY=0;
            if (x < 0 || y < 0 || right > 1280 || bottom > 720) throw new Exception("panel bounds");
        }
        void Label(int x,int y,int w,string text,int size,int h=42)
        {
            if (x<left || y<top || x+w>right || y+h>bottom || (x<endX && y<endY) || h<size)
                throw new Exception("label collision: "+text);
            endX=x+w; endY=y+h;
            lines.Add(text);
        }
        internal string Draw(bool summit)
        {
            lines.Clear();
            if (!game.InRoom) { SoloDoor(summit,"门前","确认"); if (endY>403) throw new Exception("button collision"); }
            else if (summit) SoloTrialBar(181);
            else for (int i=0;i<3;i++) lines.Add(EchoSlot(i));
            return string.Join(" / ",lines);
        }
    }
}

namespace DnfPixel.Combat
{
    // Test harness only: deliver one frontal attack at a controlled guard tick.
    // Use the encounter's own enemy and attack; no direct edits to guard eligibility.
    public sealed partial class BattleSimulation
    {
        internal void SampleGuardContact()
        {
            var enemy=Enemies.First(e=>e.IsAlive && e.Attacks.Length!=0);
            ReceiveEnemyHit(enemy,enemy.Attacks[0],true);
        }
    }
}

static class Check
{
    static CombatConfig config;
    static InputProfile keys;
    static readonly InputKey[] physical = {InputKey.G,InputKey.F,InputKey.K};
    static readonly List<string> matrix = new List<string>{"job,mode,slot,key,skill,first,retry,seen"};
    static readonly List<string> panels = new List<string>();
    static string context;
    static void Need(bool ok,string why) { if(!ok) throw new Exception(context+": "+why); }
    static string[] Ids(CombatCommand c) => new[]{c.EquippedSkillId,c.SecondSkillId,c.ThirdSkillId};
    static CombatCommand Press(Campaign c,int i,int x=0) => c.Command(x,0,k=>keys.Resolve(physical[i])==k);
    static string[] Slots(Campaign c) => c.P.skillLoadout.Snapshot(c.Service.CreateBuild());
    static Campaign Make(string job, string path)
    {
        var p=RaidProfiles.Create(new ProgressionCatalog(config),job,"C");
        p.skillLoadout=SkillLoadout.Empty;
        new ProfileStorage(path).Save(p);
        return new Campaign(config,path,job);
    }

    static void Layouts(string job)
    {
        var c=Make(job,Path.GetFullPath("synthetic/layout-"+job+".json"));
        var options=c.SkillChoices.Select(x=>x.skill.id).Prepend(null).ToArray();
        int count=0;
        foreach(string a in options) foreach(string b in options) foreach(string d in options)
        {
            var ids=new[]{a,b,d};
            if(ids.Where(s=>s!=null).GroupBy(s=>s).Any(g=>g.Count()>1)) continue;
            var build=c.Service.CreateBuild();
            c.P.skillLoadout=SkillLoadout.Empty;
            for(int i=0;i<3;i++) if(ids[i]!=null)
            {
                Need(c.P.skillLoadout.Change(Campaign.Slots[i],null,ids[i],build,out var next)==null,"layout");
                c.P.skillLoadout=next;
            }
            var old=ProfileCodec.Encode(c.P);
            foreach(bool summit in new[]{false,true})
            {
                var preview=SoloAbility.Preview(c,summit);
                var view=new Recorded{game=c,keys=keys}.Draw(summit);
                for(int i=0;i<3;i++)
                {
                    string id=ids[i];
                    var use=id==null ? SoloUse.Empty : !summit ? SoloUse.Echo :
                        id==SwordForms.Arc || id==SwordForms.Lift ? SoloUse.Core : SoloUse.Disabled;
                    Need(preview[i].Id==id && preview[i].Use==use,"preview silently substituted");
                    Need(view.Contains(preview[i].Caption(physical[i].ToString())),"rebound hint");
                    if(id!=null && use!=SoloUse.Disabled) Need(preview[i].Caption("未绑定").Contains("改键"),"unbound");
                }
            }
            Need(old==ProfileCodec.Encode(c.P),"preview wrote profile");
            count++;
        }
        Need(count==229,"layout count");
        Console.WriteLine(job+": 229 loadouts × two doors, original IDs and key labels retained");
    }

    static string EchoCast(Campaign c,int slot,string id,Recorded recorder)
    {
        var b=c.Battle;
        var s=b.Summon;
        var first=SoloAbility.Echo(c,slot);
        Need(first.Id==id && first.Use==SoloUse.Echo && recorder.Draw(false).Contains(first.Name),"echo HUD");
        var cmd=Press(c,slot);
        Need(Ids(cmd).SequenceEqual(c.Echo.Slots),"wrong echo command");
        float mp=b.Mp;
        if (s!=null)
        {
            int k=SummonPact.ChoiceSlot(id), pet=SummonPact.ChoicePet(k);
            Need(first.Hint.StartsWith("需"),"pet hint "+first.Hint);
            c.Tick(cmd);
            Need(mp==b.Mp && b.GetSkillCooldownMs(id)==0,"unpaid pet cast");
            var key=pet==1 ? Break : pet==2 ? Guard : Chase;
            c.Tick(c.Command(0,0,a=>a==key));
            Need(s.IsActive(Math.Max(0,pet)),"no pet");
            if(id=="summoner_feather")
                for(int i=0;i<80 && b.GetSkillAvailability(id)==SkillAvailability.NeedsTarget;i++)
                    c.Tick(new CombatCommand(1));
            mp=b.Mp;
            Need(b.GetSkillAvailability(id)==SkillAvailability.Ready,"pet not ready: "+b.GetSkillAvailability(id));
        }
        c.Tick(cmd);
        if(id=="swordsman_parry")
        {
            Need(first.Hint.Contains("完美格挡") && b.EquippedSkillId==null && mp==b.Mp,"premature parry");
            c.Tick(c.Command(0,0,key=>key==Guard));
            Need(b.PerfectGuardActive,"guard");
            b.SampleGuardContact();
            for(int i=0;i<90 && b.Action==CombatAction.Guard;i++) c.Tick(default);
            Need(b.GetSkillAvailability(id)==SkillAvailability.Ready && SoloAbility.Echo(c,slot).Hint.StartsWith("可用"),"parry open");
            mp=b.Mp;
            c.Tick(cmd);
        }
        Need(s!=null || b.EquippedSkillId==id,"wrong sword cast");
        Need(b.GetSkillCooldownMs(id)>0 && mp-b.Mp==c.Service.Catalog.Config.Skill(id).mp,"cost/cooldown: "+(mp-b.Mp));
        float paid=b.Mp;
        if(id==OrderState.Arc)
        {
            for(int i=0;i<18;i++) c.Tick(default);
            Need(s.Orders.ReturnTicks==120 && recorder.Draw(false).Contains("再按收回"),"recall hidden");
            c.Tick(cmd); Need(s.Orders.ReturnTicks==0 && b.Mp==paid,"double fee");
        }
        if(id==OrderState.Wall)
        {
            for(int i=0;i<24;i++) c.Tick(default);
            Need(s.Orders.WallTicks==144 && recorder.Draw(false).Contains("到垒后"),"wall hidden");
        }
        return "cast-"+(mp-paid);
    }

    static void Echo(Campaign c,int slot,string id,int index,Recorded ui)
    {
        Need(c.EnterEcho(index),"echo admission: "+c.Message);
        Need(!c.SetSkill(Campaign.Slots[slot],id,null),"live swap");
        var before=Slots(c);
        var first=EchoCast(c,slot,id,ui);
        panels.Add(context+" | "+ui.Draw(false));
        for(int i=0;c.Running && i<48000;i++) c.Tick(default);
        Need(c.Defeated && !c.Cleared,"echo did not fail");
        c.Retry();
        Need(c.Running && c.Battle.Mp==c.Battle.MaxMp && c.Battle.GetSkillCooldownMs(id)==0 &&
            c.Echo.Slots.SequenceEqual(before) && (c.Battle.Summon==null || c.Battle.Summon.Active==0 &&
            c.Battle.Summon.Orders.ReturnTicks==0 && c.Battle.Summon.Orders.WallTicks==0),"stale echo retry");
        string retry=EchoCast(c,slot,id,ui);
        Need(first==retry,"replay mismatch");
        c.Leave();
        Need(c.Walking && Slots(c).SequenceEqual(before),"echo withdrawal");
        matrix.Add($"{c.P.classId},echo{index+1},{slot+1},{physical[slot]},{id},{first},{retry},-");
    }

    static void Trial(Campaign c,int slot,string id,Recorded ui)
    {
        var before=Slots(c);
        Need(c.StartSoloTrial(),"trial admission: "+c.Message);
        var t=c.Trial;
        bool allowed=SwordForms.Includes(id);
        var first=ui.Draw(true);
        panels.Add(context+" | "+first);
        Need(first.Contains(allowed ? "仅留痕开核" : "试炼禁用") && t.EquippedSkills.SequenceEqual(before),"wrong trial row");
        Need(!c.SetSkill(Campaign.Slots[slot],id,null),"live trial swap");
        var other=t.EquippedSkills; other[slot]=null;
        Need(t.EquippedSkills[slot]==id && Ids(Press(c,slot)).All(v=>v==null),"early unlocked");
        c.Tick(new CombatCommand(equippedSkillId:id,secondSkillId:id,thirdSkillId:id));
        Need(t.FormId==null && t.Mp==100,"early charge");
        for(int i=0;i<6000 && c.Running;i++) c.Tick(default);
        Need(c.Defeated && !c.Ended,"trial fail");
        c.Retry();
        Need(c.Running && t.Hp==100 && t.Mp==100 && t.Elapsed==0 && first==ui.Draw(true),"retry");
        int seen=0, cast=0;
        bool open=false, connected=false;
        for(int i=1;i<=8000 && c.Running;i++)
        {
            var f=t.Sample;
            seen|=1<<f.Step;
            bool core=f.Step==5 && f.LocalTick>=f.OpenTick;
            var pilot=RaidPilot.Next(f,0).Combat;
            var cmd=Press(c,slot);
            var req=Ids(cmd);
            Need(req[slot]==(core && allowed ? id : null) && req.Count(s=>s!=null)==(core && allowed ? 1 : 0),"bad trial command");
            if (core && !open)
            {
                open=true;
                if (!allowed)
                {
                    float mp=t.Mp;
                    c.Tick(new CombatCommand(equippedSkillId:id,secondSkillId:id,thirdSkillId:id));
                    Need(t.FormId==null && t.Mp==mp && ui.Draw(true).Contains("试炼禁用"),"disabled cast");
                    continue;
                }
            }
            if(core && allowed && cast==0 && t.Action==CombatAction.None && Math.Abs(t.X-t.TargetX)<103 && Math.Abs(t.Y-t.TargetY)<=32 && t.Mp>=config.Skill(id).mp)
            {
                float mp=t.Mp;
                c.Tick(Press(c,slot,Math.Sign(t.TargetX-t.X)));
                Need(t.FormId==id && mp-t.Mp==config.Skill(id).mp && ui.Draw(true).Contains("冷却"),"trial start");
                cast=i;
            }
            else c.Tick(pilot);
            if(cast>0 && !connected && t.Sample.Seats[0].LiftContacts+t.Sample.Seats[0].ArcContacts>0)
            {
                Need(i-cast+1==(id==SwordForms.Lift?12:23),"impact tick");
                connected=true;
            }
        }
        Need(open && connected==allowed && seen==63 && c.Cleared && !c.Ended && Slots(c).SequenceEqual(before),
            $"trial replay {seen} cast {cast} hit {connected} fail {t.Failure}");
        matrix.Add($"{c.P.classId},trial,{slot+1},{physical[slot]},{id},blocked,{(allowed?"core-hit":"disabled")},{seen}");
    }

    static void Trio(string job,bool mixed)
    {
        context=job+(mixed ? " mixed" : " original");
        string path=Path.GetFullPath("synthetic/"+context+".json");
        var c=Make(job,path);
        var full=RaidProfiles.Create(new ProgressionCatalog(config),job,"C");
        string[] ids=mixed ? new[]{1,0,3}.Select(n=>c.SkillChoices[n].skill.id).ToArray()
            : full.skillLoadout.Snapshot(c.Service.CreateBuild());
        for(int i=0;i<3;i++) Need(ids[i]!=null && c.SetSkill(Campaign.Slots[i],null,ids[i]),"trio equip");
        c=new Campaign(config,path,job);
        var ui=new Recorded{game=c,keys=keys};
        string disk=File.ReadAllText(path);
        string door=ui.Draw(false);
        panels.Add(context+" | "+door);
        Need(c.EnterEcho(0),"trio echo");
        for(int mask=0;mask<8;mask++)
        {
            var down=Campaign.Slots.Where((k,i)=>(mask & (1<<i))!=0).ToArray();
            var input=c.Command(0,0,down.Contains);
            Need(Ids(input).SequenceEqual(ids.Select((s,i)=>(mask & (1<<i))!=0?s:null)),"misrouted simultaneous echo");
        }
        c.Leave();
        panels.Add(context+" | "+ui.Draw(true));
        Need(c.StartSoloTrial(),"trio trial");
        bool open=false;
        int seen=0;
        for(int i=0;i<8000 && c.Running;i++)
        {
            var t=c.Trial;
            var f=t.Sample;
            seen|=1<<f.Step;
            bool core=f.Step==5 && f.LocalTick>=f.OpenTick;
            var command=c.Command(0,0,Campaign.Slots.Contains);
            Need(Ids(command).SequenceEqual(ids.Select(s=>core && SwordForms.Includes(s)?s:null)),"trio slot drift");
            if(core && !open)
            {
                open=true;
                panels.Add(context+" core | "+ui.Draw(true));
                float mp=t.Mp;
                c.Tick(new CombatCommand(equippedSkillId:ids[2],secondSkillId:ids[0],thirdSkillId:ids[1]));
                Need(t.FormId==null && t.Mp==mp,"swapped command charged");
            }
            else c.Tick(RaidPilot.Next(f,0).Combat);
        }
        Need(open && seen==63 && c.Cleared && Slots(c).SequenceEqual(ids) && File.ReadAllText(path)==disk,"trio base clear");
    }

    public static void Main()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Directory.CreateDirectory("synthetic");
        keys=InputProfile.CreateDefault();
        Need(keys.Assign(SkillSlotF,InputKey.G,BindingConflictResolution.Swap).Changed,"F/G");
        Need(keys.Assign(SkillSlotH,InputKey.K,BindingConflictResolution.Swap).Changed,"H/K");
        foreach(string job in new[]{"swordsman","summoner"})
        {
            Layouts(job);
            Trio(job,false); Trio(job,true);
            Console.WriteLine(job+": original and mixed trios, eight input masks each, swapped IDs rejected and base clear");
            for(int n=0;n<6;n++) for(int i=0;i<3;i++)
            {
                string path=Path.GetFullPath($"synthetic/{job}-{n}-{i}.json");
                var c=Make(job,path);
                string id=c.SkillChoices[n].skill.id;
                context=$"{job} {id} {physical[i]}";
                Need(c.SetSkill(Campaign.Slots[i],null,id),"set slot");
                c=new Campaign(config,path,job);
                var original=File.ReadAllText(path);
                var ui=new Recorded{game=c,keys=keys};
                Echo(c,i,id,(n+i)%4,ui);
                Trial(c,i,id,ui);
                Need(File.ReadAllText(path)==original,"unconfirmed write");
            }
            Console.WriteLine(job+": 18 echo retries and 18 trial retries / all six stages");
        }
        File.WriteAllLines("matrix.csv",matrix);
        File.WriteAllLines("hud.txt",panels);
    }
}
