using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using static DnfPixel.Input.InputActionId;

static class Check
{
    static CombatConfig config;
    static readonly string[] jobs = { "swordsman", "summoner" };
    static readonly int[] levels = { 14, 15, 22, 30, 32, 44 };
    static readonly string[][] choices = {
        new[] { "swordsman_whirlwind", SwordForms.Lift, "swordsman_parry", SwordForms.Arc,
            "swordsman_skyfall", "swordsman_edge_storm" },
        new[] { "summoner_drive", OrderState.Arc, "summoner_recall", OrderState.Wall,
            "summoner_feather", "summoner_shelter" }
    };
    static readonly string[] files = { "synthetic/剑士.json", "synthetic/召唤师.json" };
    static readonly List<string> layouts = new List<string> { "classId,reserved.skill.f,reserved.skill.g,reserved.skill.h,masks" };
    static readonly InputKey[] physical = { InputKey.G, InputKey.F, InputKey.K };
    static InputProfile keys;
    static void Need(bool ok, string reason) { if (!ok) throw new Exception(reason); }
    static void Deny(Action illegal, string reason)
    {
        try { illegal(); } catch (ArgumentException) { return; }
        throw new Exception(reason);
    }
    static Campaign Open(int job, string stem = "") => new Campaign(config,Path.GetFullPath(stem+files[job]),jobs[job]);
    static int Xp(int level) => config.progression.Take(level-1).Sum(x=>x.expToNext);
    static string[] Slots(Campaign c) => c.P.skillLoadout.Snapshot(c.Service.CreateBuild());
    static void Growth(int job)
    {
        var c = Open(job,"growth-");
        Need(c.SkillChoices.Select(v=>v.level).SequenceEqual(levels),"levels");
        Need(c.SkillChoices.Select(v=>v.skill.id).SequenceEqual(choices[job]),"class order");
        if (job==1)
        {
            var rows=c.Service.Catalog.Config.skills;
            Need(rows.Length==23 && rows[8].id=="summoner_basic" && rows[17].id=="summoner_drive" &&
                rows[20].id=="summoner_shelter" && rows[21].id==OrderState.Arc && rows[22].id==OrderState.Wall,"command ABI");
        }
        int total=0;
        for(int i=0;i<levels.Length;i++)
        {
            int threshold=Xp(levels[i]); string id=choices[job][i];
            c.Service.AddExperience(c.P,threshold-total-1);
            Need(!c.SetSkill(SkillSlotF,null,id) && !c.SetSkill(SkillSlotF,null,id,true),"early grant: "+id);
            c.Service.AddExperience(c.P,1); total=threshold;
            var build=c.Service.CreateBuild();
            Need(build.HasUnlockedSkill(id) && Slots(c).All(x=>x==null),"level up displaced a slot");
            var preferred=i switch {0=>SkillSlotF,2=>SkillSlotG,4=>SkillSlotH,_=>InputActionId.None};
            Need(c.P.skillLoadout.PreferredEmptySlot(id,build)==preferred,"new skill auto-slot");
            Need(!c.SetSkill(SkillSlotH,null,choices[1-job][i],true),"wrong class study");
        }
        Console.WriteLine($"{jobs[job]}: 6 XP gates (-1/at), stable IDs, no displacement; 15/30/44 manual only");
    }

    static void Matrix(int job)
    {
        var c=Open(job); c.Service.AddExperience(c.P,Xp(50));
        var build=c.Service.CreateBuild();
        var ids=choices[job].Prepend(null).ToArray();
        int[] count=new int[4];
        foreach(string a in ids) foreach(string b in ids) foreach(string d in ids)
        {
            var expected=new[] {a,b,d};
            int used=expected.Count(x=>x!=null);
            if (expected.Where(x=>x!=null).Distinct().Count()!=used) continue;
            var loadout=SkillLoadout.Empty;
            for(int i=0;i<3;i++) if(expected[i]!=null)
                Need(loadout.Change(Campaign.Slots[i],null,expected[i],build,out loadout)==null,"valid loadout");
            c.P.skillLoadout=loadout;
            Need(c.Service.SaveNow(out var why),why);
            c=Open(job);
            Need(Slots(c).SequenceEqual(expected),"reloaded slot order");
            var room=Open(job);
            Need(room.First.EnterChapter("standard","C1-01",out why),why);
            for(int mask=0;mask<8;mask++)
            {
                var cmd=room.Command(0,0,action=>Enumerable.Range(0,3).Any(i=>(mask&(1<<i))!=0 && keys.Resolve(physical[i])==action));
                var actual=new[] {cmd.EquippedSkillId,cmd.SecondSkillId,cmd.ThirdSkillId};
                for(int i=0;i<3;i++) Need(actual[i]==((mask&(1<<i))==0?null:expected[i]),"mask input");
            }
            count[used]++;
            layouts.Add(jobs[job]+","+string.Join(",",expected)+",8");
        }
        Need(count.SequenceEqual(new[]{1,18,90,120}),"layout cardinality");
        Console.WriteLine($"{jobs[job]}: 1 + 18 + 90 + 120 = 229 saved/reopened loadouts; 1832 rebound action masks in C1-01");
    }

    static void Legacy(int job)
    {
        const string stem="legacy-";
        var c=Open(job,stem);
        var id=choices[job];
        var original=new[]{id[0],id[2],id[4]};
        c.Service.AddExperience(c.P,Xp(50));
        c.P.unlockedSkills.RemoveAll(s=>s==id[1] || s==id[3]);
        for(int i=0;i<3;i++) Need(c.SetSkill(Campaign.Slots[i],null,original[i]),"legacy setup");
        string path=stem+files[job];
        string before=File.ReadAllText(path);
        c=Open(job,stem);
        var book=c.Book;
        bool Press(params InputActionId[] actions) => book.Read(a=>actions.Contains(a));
        Need(book.Pages==2 && book.Page==0 && !book.Reviewing,"page init");
        Need(!c.Service.TrySetSkill(SkillSlotF,id[0],id[1],out _) && !c.SetSkill(Chase,null,id[1],true),"implicit study");
        Need(!c.SetSkill(SkillSlotF,id[0],id[2]) && !c.SetSkill(SkillSlotF,null,id[1],true),"duplicate or stale");
        Need(!c.SetSkill(SkillSlotF,id[0],choices[1-job][1]),"wrong class");
        Press(MoveUp); Need(book.Page==1 && book.Cursor==5,"page wrap");
        Press(MoveDown); Press(MoveDown,Interact);
        Need(!book.Reviewing && book.Cursor==1,"navigation ate confirm");
        Press(Interact); Need(book.Reviewing && book.Study && book.Previous==id[0],"review study");
        Press(Pause,Interact); Need(!book.Reviewing && !book.Confirm(),"cancel");
        Need(File.ReadAllText(path)==before && Slots(c).SequenceEqual(original),"read mutated");
        book.Review(1);
        using(File.Open(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            Need(!book.Confirm(),"writer allowed");
        Need(File.ReadAllText(path)==before && !c.P.unlockedSkills.Contains(id[1]) && Slots(c).SequenceEqual(original),"rollback");
        book.Review(1); Need(book.Confirm() && !book.Confirm(),"study replay");
        Need(File.ReadAllText(path+".bak")==before && !c.P.unlockedSkills.Contains(id[3]),"two commits or overgrant");
        string accepted=File.ReadAllText(path);
        File.WriteAllText(path,"truncated");
        c=Open(job,stem); book=c.Book;
        Need(Slots(c).SequenceEqual(original) && !c.P.unlockedSkills.Contains(id[1]),"invalid backup");
        book.Review(1); Need(book.Confirm() && File.ReadAllText(path)==accepted,"recovered replay diverged");
        Press(keys.Resolve(InputKey.F)); Need(book.Slot==1,"rebound G selects second");
        book.Turn(1); Need(book.Page==1,"next page");
        book.Review(3); Need(book.Study,"old level 30");
        Need(c.SetSkill(SkillSlotG,id[2],id[5]) && !book.Confirm() && !c.P.unlockedSkills.Contains(id[3]),"stale review");
        book.Review(3); Press(Interact);
        c=Open(job,stem); book=c.Book;
        Need(Slots(c).SequenceEqual(new[]{id[1],id[3],id[4]}) && c.P.unlockedSkills.Count(x=>id.Contains(x))==6,"study persistence");
        book.Review(-1); Need(book.Confirm() && Slots(c)[0]==null,"unload");
        book.Review(0); Need(book.Confirm(),"restore F");
        Press(MoveRight); book.Review(2); Need(book.Confirm(),"restore G");
        Need(Press(Pause) && Slots(Open(job,stem)).SequenceEqual(original),"restore original");
        var stale=Open(job,stem);
        stale.Book.Review(1);
        Need(c.SetSkill(SkillSlotH,id[4],id[5]) && !stale.Book.Confirm() && Slots(Open(job,stem))[2]==id[5],"stale save");
        var payload=ProfileCodec.Encode(c.P);
        string second="\"reserved.skill.g\":\""+id[2]+"\"";
        Need(payload.Contains(second),"physical key serialized");
        foreach(string bad in new[]{second.Replace(id[2],id[0]),second.Replace("reserved.skill.g","G"),second.Replace(id[2],choices[1-job][1])})
            Deny(()=>ProfileCodec.Decode(payload.Replace(second,bad),SaveEnvelope.CurrentVersion),"bad persisted slot");
        var forged=c.P.Clone(); forged.level=10;
        Deny(()=>c.Service.Catalog.ValidateProgress(forged),"early loadout accepted");
        var absent=Open(job,"missing-"); absent.Service.AddExperience(absent.P,Xp(50));
        absent.P.unlockedSkills.Remove(id[2]);
        Need(!absent.SetSkill(SkillSlotH,null,id[2]) && !absent.SetSkill(SkillSlotH,null,id[2],true),"old skill granted");
        Console.WriteLine($"{jobs[job]}: Lv50 cancel, writer lock, stale request/save, explicit study+equip, backup replay byte equal, restore, malformed slots rejected");
    }

    static void Roster()
    {
        var roster=new CharacterRoster("synthetic/roster");
        var a=new Campaign(config,roster.SavePath(CharacterRoster.Original),jobs[0]);
        a.Service.AddExperience(a.P,Xp(50)); Need(a.SetSkill(SkillSlotG,null,SwordForms.Arc),"sword seat");
        roster.CreateCampaign("露灯",jobs[1],config);
        var second=roster.Selected;
        var b=new Campaign(config,roster.SavePath(second),jobs[1]);
        b.Service.AddExperience(b.P,Xp(50)); Need(b.SetSkill(SkillSlotF,null,OrderState.Arc),"mage seat");
        foreach(var seat in new[]{ CharacterRoster.Original, second, CharacterRoster.Original })
        {
            roster.Select(seat);
            roster=new CharacterRoster("synthetic/roster");
            var c=new Campaign(config,roster.SavePath(roster.Selected),roster.Get(roster.Selected).ClassId);
            Need(Slots(c).SequenceEqual(seat==second ? new[]{OrderState.Arc,null,null}:new[]{null,SwordForms.Arc,null}),"cross-seat leak");
        }
        Console.WriteLine("CharacterRoster: sword > summoner > sword, isolated slots and skills");
    }

    static void Hud(int job)
    {
        var c=Open(job,"hud-");
        var input=new InputRouter(new InputSettingsStore(Path.GetFullPath($"synthetic/keys{job}.json")));
        Need(input.Assign(SkillSlotF,InputKey.G,BindingConflictResolution.Swap).Changed,"HUD remap");
        var ui=new RecordedBook(c,input);
        Need(c.OpenSite("dojo"),"dojo closed");
        if(c.SiteTab==0) c.PickSiteRow(0);
        Need(c.SiteTab==3,"book not reachable");
        string first=ui.Draw();
        foreach(var label in new[]{"等级不足 · 差 13 级","到级自动学会","耗蓝","基础冷却","1 / 2"})
            Need(first.Contains(label),"missing HUD: "+label);
        if (job==1)
        {
            c.Service.AddExperience(c.P,Xp(15));
            Need(c.SetSkill(SkillSlotF,null,choices[job][0]),"initial drive");
            c.Book.Select(1); c.Book.Read(a=>a==MoveDown);
            ui.Capture();
            Need(c.SetSkill(SkillSlotF,choices[job][0],null),"remove drive");
            c.Book.Reset();
        }
        ui.Draw("下一页"); Need(ui.Draw().Contains(job==1 ? "等级不足 · 差 29 级" : "等级不足 · 差 43 级"),"HUD next");
        c.Service.AddExperience(c.P,Xp(50));
        Need(ui.Draw().Contains("已学未装"),"learned status");
        c.P.unlockedSkills.Remove(choices[job][3]);
        Need(c.SetSkill(SkillSlotF,null,choices[job][2]),"legacy replacement");
        ui.Capture();
        ui.Draw("补学并装配"); Need(ui.Draw().Contains("取消则保留原配"),"study confirmation");
        ui.Capture();
        ui.Draw("取消"); Need(!c.P.unlockedSkills.Contains(choices[job][3]),"mouse cancel wrote");
        ui.Draw("补学并装配"); ui.Draw("确认保存");
        Need(ui.Draw().Contains("已装第 1 槽 · 按 G 施放"),"key prompt");
        Need(ui.Draw(guide:true).Contains("1/2"),"guide page");
        Need(ui.Draw("翻页",true).Contains("G "+c.SkillChoices[3].skill.name),"guide key mismatch");
        ui.Draw("卸下此槽"); ui.Draw("确认保存");
        ui.Draw("上一页"); ui.Draw("装到所选槽"); ui.Draw("确认保存");
        Need(Slots(c)[0]==choices[job][0],"mouse install");
        c.CloseSite();
        Console.WriteLine($"{jobs[job]}: dojo, mouse/guide flips, rectangle bounds, lock reason, learned, explicit cancel/study, live key, unequip, replace");
    }

    static void Orders()
    {
        Campaign c=Open(1,"order-");
        c.Service.AddExperience(c.P,Xp(50));
        Need(c.SetSkill(SkillSlotF,null,OrderState.Arc) && c.SetSkill(SkillSlotH,null,OrderState.Wall),"order admission");
        c=Open(1,"order-");
        CombatCommand Key(InputKey down=InputKey.None, InputKey held=InputKey.None) =>
            c.Command(0,0,a=>down!=InputKey.None && keys.Resolve(down)==a,a=>held!=InputKey.None && keys.Resolve(held)==a);
        Need(c.First.EnterChapter("standard","C1-01",out var reason),reason);
        Need(!c.Service.TrySetSkill(SkillSlotF,OrderState.Arc,null,out _),"live combat mutation");
        var b=c.First.Battle;
        foreach (var e in b.Enemies) { e.X=b.X+40; e.Y=b.Y; e.Health=5000; EnemyBrain.Interrupt(e,50000); }
        var s=b.Summon;
        var events=new List<SummonEvent>(); b.SummonSignal+=events.Add;
        var art=b.OrderArt;
        string Hint(string id) => SkillBook.Prompt(id,s.Orders);
        b.Tick(Key(InputKey.A));
        float mp=b.Mp;
        b.Tick(Key(InputKey.G));
        Need(Hint(OrderState.Arc)=="火狐冲出" && art.Fox(s,0,0).Visible,"arc cue");
        for(int i=0;i<18;i++) b.Tick(Key(held:InputKey.G));
        Need(s.Orders.ReturnTicks==120 && Hint(OrderState.Arc).Contains("再按收回") && b.GetSkillCooldownMs(OrderState.Arc)>0,"held recast or hidden prompt");
        b.Tick(Key(InputKey.H));
        Need(s.Orders.ReturnTicks==119,"old key leaked");
        b.Tick(Key(InputKey.G));
        Need(Hint(OrderState.Arc)==null && art.Hook(s,out int t) && t==0 && b.Mp==mp-20 &&
             events.Count(e=>e.Kind=="summon.command.return_arc")==1,"rebound return spent twice");
        b.Tick(Key(InputKey.D)); b.Tick(Key(InputKey.K));
        Need(Hint(OrderState.Wall)=="矿甲犰筑垒" && art.Stone(s,0,0).Visible,"wall cast");
        for(int i=0;i<24;i++) b.Tick(default);
        Need(s.Orders.WallTicks==144 && Hint(OrderState.Wall).Contains("到垒后") && art.Barrier(s,false).Visible,"wall cue");
        // Fresh copy for renewal, no accidental carry-over from a spent order.
        c=Open(1,"order-"); Need(c.First.EnterChapter("standard","C1-01",out reason),reason);
        b=c.First.Battle; s=b.Summon;
        foreach(var e in b.Enemies) EnemyBrain.Interrupt(e,50000);
        b.Tick(Key(InputKey.A)); s.Remaining[0]=120;
        for(int i=1;i<=35;i++) b.Tick(Key(i==1 ? InputKey.A : InputKey.None,InputKey.A));
        Need(s.HoldTicks(SummonHold.Fox)==35 && s.Life(0)<120,"early renewal");
        b.Tick(Key(held:InputKey.A));
        Need(s.Life(0)==SummonPact.Duration && b.GetSkillCooldownMs(OrderState.Arc)==0 && s.Orders.ArcWindup==0,"renewal alias");
        b.Tick(Key(InputKey.C)); Need(b.IsJumping,"jump alias");
        c=Open(1,"order-");
        c.P.world.worldFlags.Add("clear:C4-04"); c.P.claimedRewards.Add("c4_c04_boss"); c.P.claimedRewards.Add("c4_q05_close");
        Need(c.EnterEcho(0) && c.Battle.SummonSlot(0)==OrderState.Arc && c.Battle.SummonSlot(2)==OrderState.Wall &&
            Key(InputKey.K).ThirdSkillId==OrderState.Wall && !c.SetSkill(SkillSlotF,OrderState.Arc,null),"echo snapshot");
        Console.WriteLine("P39+P60: real C1 commands, G recall edge, K wall, visible poses, 36-tick renewal, C jump, locked echo snapshot");
    }

    static void Main()
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        keys=InputProfile.CreateDefault();
        Need(keys.Assign(SkillSlotF,InputKey.G,BindingConflictResolution.Swap).Changed,"swap F/G");
        Need(keys.Assign(SkillSlotH,InputKey.K,BindingConflictResolution.Swap).Changed,"rebind H");
        keys=InputSettingsCodec.Decode(InputSettingsCodec.Encode(keys));
        for(int j=0;j<2;j++) { Growth(j); Legacy(j); Hud(j); Matrix(j); }
        Roster();
        Orders();
        File.WriteAllLines("layouts.csv",layouts);
        Console.WriteLine("PASS double-class skill book");
    }
}
