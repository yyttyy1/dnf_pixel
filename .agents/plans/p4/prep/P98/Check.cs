using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;
using Hart = DnfPixel.Combat.Tidehart;

namespace DnfPixel.Input
{
    internal sealed partial class RecordedBindings
    {
        internal RecordedBindings(InputRouter input) { Router=input; }
        internal bool Capturing => releaseKey && captureAction==InputActionId.Tidehart && rows[selection].Id==captureAction;
        internal void Capture(InputKey key) => HandleCapturedKey(key);
        internal bool Conflict => conflictAction!=InputActionId.None && choice==2;
        internal void Cancel() => CancelCapture("取消");
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedBook
    {
        void Portrait(int pet,int x,int y) => Box(x,y,64,64,"#"+pet);
        internal string Capture(string id,bool battle=false)
        {
            click=null; boxes.Clear(); text.Clear(); draw.Clear();
            if (battle) SummonBar(game.Battle.Summon); else Skills();
            File.AppendAllText("panels.jsonl",JsonSerializer.Serialize(new{id,battle,draw})+"\n");
            return string.Join("\n",text);
        }
    }
}

static class Check
{
    internal static HashSet<InputKey> Held = new HashSet<InputKey>(), Down = new HashSet<InputKey>();
    static CombatConfig config;
    static int serial;
    static void Need(bool ok,string reason) { if (!ok) throw new Exception(reason); }
    static void Invalid(string json)
    {
        try { InputSettingsCodec.Decode(json); } catch(ArgumentException) { return; }
        throw new Exception("Invalid input accepted");
    }
    static void Keyboard()
    {
        var file="synthetic/旧按键.json";
        var old=Old.InputProfile.CreateDefault();
        old.Assign(Old.InputActionId.SkillSlotG,Old.InputKey.LeftControl);
        File.WriteAllText(file,Old.InputSettingsCodec.Encode(old));
        InputRouter Read()=>new InputRouter(new InputSettingsStore(file));
        var r=Read();
        Need(!r.RecoveredFromInvalid && r.Profile.GetKey(InputActionId.Tidehart)==InputKey.None &&
            r.Profile.GetKey(SkillSlotG)==InputKey.LeftControl,"old settings changed");
        foreach(var k in new[]{InputKey.C,InputKey.E,InputKey.Z,InputKey.A,InputKey.F,InputKey.LeftControl})
        {
            var owner=r.Profile.Resolve(k);
            Need(r.Assign(InputActionId.Tidehart,k).NeedsConflictChoice,"silently stolen "+k);
            Need(!r.Assign(InputActionId.Tidehart,k,BindingConflictResolution.Cancel).Changed && r.Profile.Resolve(k)==owner,"cancel");
        }
        Need(!r.Assign(InputActionId.Tidehart,InputKey.Digit1).Changed,"reserved key");
        Need(r.Assign(InputActionId.Tidehart,InputKey.K).Changed,"assign");
        var text=File.ReadAllText(file);
        var restored=Old.InputSettingsCodec.Decode(text);
        Need(restored.GetKey(Old.InputActionId.SkillSlotG)==Old.InputKey.LeftControl,"old settings downgrade");
        Need(Read().Profile.Resolve(InputKey.K)==InputActionId.Tidehart,"reload");
        Invalid(text.Replace("\"summoner_tidehart\":\"K\"","\"summoner_tidehart\":\"C\""));
        Invalid(text.Replace("\"summoner_tidehart\":\"K\"","\"summoner_tidehart\":\"bad\""));
        Invalid(text.Replace("\"bindings\":[","\"bindings\":[{\"action\":\"summoner_tidehart\",\"key\":\"K\"},"));
        Need(r.Assign(InputActionId.Tidehart,InputKey.LeftControl,BindingConflictResolution.Swap).Changed &&
            Read().Profile.GetKey(SkillSlotG)==InputKey.K,"swap");
        Need(r.RestoreDefaults() && Read().Profile.GetKey(InputActionId.Tidehart)==InputKey.None,"restore");
        Need(InputActionCatalog.All.Count(a=>a.Listed)==20,"overlay exceeds 2 x 10");
        Console.WriteLine("v1 old → chorus → old: remaps preserved; 6 collisions, cancel, swap, digit guard, restore, malformed and duplicate rejected");
    }

    static Campaign Open(int level=50,string job="summoner")
    {
        var game=new Campaign(config,Path.GetFullPath($"synthetic/角色{++serial}.json"),job);
        game.Service.AddExperience(game.P,config.progression.Take(level-1).Sum(p=>p.expToNext));
        return game;
    }
    static string[] Slots(Campaign game)=>game.P.skillLoadout.Snapshot(game.Service.CreateBuild());
    static void Equip(Campaign c)
    {
        for (int i=0;i<3;i++) Need(c.SetSkill(Campaign.Slots[i],null,PetVariantBook.Skill(i)),"equip "+i);
    }
    static bool Press(Campaign c,params InputActionId[] actions)=>c.Book.Read(a=>actions.Contains(a));
    static void Enter(Campaign c)
    {
        c.Book.Reset(); c.CloseSite(); c.Refresh();
        c.Selected=c.Options.FindIndex(row=>row.name.StartsWith("C1-01"));
        Need(c.Selected>=0,"first offer"); c.Confirm();
        Need(c.Battle!=null && c.Running,"C1-01: "+c.Message);
        foreach(var e in c.Battle.Enemies) { e.X=c.Battle.X+55; e.Y=c.Battle.Y; e.Health=5000; EnemyBrain.Interrupt(e,50000); }
    }
    static void Frame(CampaignControls controls,InputKey down=InputKey.None,InputKey held=InputKey.None,float ms=CombatFrameClock.TickMs)
    {
        Down.Clear(); Held.Clear(); Down.Add(down); Held.Add(held); controls.Frame(ms);
    }
    static void AgreedParams()
    {
        using var json=JsonDocument.Parse(File.ReadAllText("skills.json"));
        var data=json.RootElement;
        foreach(var field in typeof(Hart).GetFields().Where(f=>f.IsLiteral && f.FieldType==typeof(int)))
            Need(data.GetProperty(Hart.Id).GetProperty(field.Name).GetInt32()==(int)field.GetRawConstantValue(),field.Name);
        for (int i=0;i<3;i++)
        {
            var row=data.GetProperty(PetVariantBook.Id(i));
            Need(row.GetProperty("Name").GetString()==PetVariantBook.Name(i) && row.GetProperty("DelayTicks").GetInt32()==PetVariantBook.Delay(i)
                && row.GetProperty("Replaces").GetString()==PetVariantBook.Skill(i),"variant mismatch");
        }
        for (int i=0;i<SummonPact.ChoiceCount;i++)
        {
            var row=data.GetProperty(SummonPact.ChoiceId(i));
            Need(row.GetProperty("Cost").GetInt32()==SummonPact.ChoiceCost(i) && row.GetProperty("CooldownTicks").GetInt32()==SummonPact.ChoiceRest(i),"order mismatch");
        }
        Console.WriteLine("P96: tide constants, 3 variant names/IDs/delays and 6 original fees/cooldowns agree");
    }

    static void Book(InputRouter keys)
    {
        var sword=Open(50,"swordsman"); Press(sword,BasicAttack);
        Need(!sword.Chorus.Open && !new RecordedBook(sword,keys).Draw().Contains("契灵合奏"),"sword exposed");
        var c=Open(49);
        var ui=new RecordedBook(c,keys);
        Need(c.OpenSite("dojo"),"dojo closed"); if(c.SiteTab==0) c.PickSiteRow(0);
        Need(c.SiteTab==3,"skill panel");
        ui.Draw("契灵合奏");
        Need(ui.Capture("locked").Contains("还差 1 级"),"lock reason");
        Press(c,MoveDown,Interact); Press(c,Interact);
        Need(!c.Chorus.Selected(0) && c.Message.Contains("请先") && !c.Chorus.Open,"unequipped");
        Press(c,BasicAttack); Press(c,MoveUp); Press(c,Interact);
        Need(!c.Chorus.Open && c.SkillChoices[c.Book.Cursor].skill.id==PetVariantBook.Skill(2),"wrong book row");
        Press(c,BasicAttack);
        Need(!Press(c,Pause) && !c.Chorus.Open,"back to book");
        Enter(c);
        Need(!c.Battle.Tide.Enabled && ui.Capture("level49",true).Contains("Lv.50 解锁"),"49 enabled");
        c=Open(); Equip(c); ui=new RecordedBook(c,keys);
        var before=Slots(c);
        Press(c,BasicAttack); Need(ui.Capture("unbound").Contains("已解锁 · 请绑定"),"unbound guide");
        int count=0;
        var overlay=new RecordedBindings(keys);
        overlay.Opened+=()=>count++;
        c.Chorus.Bind=overlay.BindTidehart;
        Press(c,Interact); Need(overlay.Capturing,"keyboard route");
        overlay.Capture(InputKey.Escape); Need(!overlay.Capturing && overlay.IsOpen,"Esc cancel"); overlay.CloseSettings();
        ui.Draw("设置合奏键"); Need(overlay.Capturing,"mouse route"); overlay.Capture(InputKey.C);
        Need(overlay.Conflict && keys.Profile.Resolve(InputKey.C)==Jump,"capture conflict"); overlay.Cancel(); overlay.CloseSettings();
        Press(c,Interact); overlay.LostFocus(); Need(!overlay.Capturing,"focus cancel"); overlay.CloseSettings();
        ui.Draw("设置合奏键"); overlay.Capture(InputKey.K); overlay.CloseSettings();
        Need(count==4 && keys.Profile.Resolve(InputKey.K)==InputActionId.Tidehart,"capture route");
        keys.Assign(SkillSlotG,InputKey.LeftControl);
        Console.WriteLine("capture handlers: keyboard and mouse, Esc, held-release fence, C conflict defaults to cancel, lost focus, K accepted");
        for(int i=0;i<3;i++) { Press(c,MoveDown); Press(c,Interact); Need(c.Chorus.Selected(i),"enable"); }
        string page=ui.Capture("selected");
        Need(page.Contains("按 K") && page.Contains("左Ctrl · 变招") && Slots(c).SequenceEqual(before),"live remaps/slots");
        ui.Draw("恢复原招"); Need(!c.Chorus.Selected(0),"click restore"); ui.Draw("启用变招");
        ui.Draw("返回技能页"); Need(!c.Chorus.Open && ui.Capture("main").Contains("章节 · 离轨"),"return");
        ui.Draw("下一页"); Need(ui.Capture("page2").Contains("章节 · 留隙"),"variant note");
        ui.Draw("上一页");
        Need(c.SetSkill(SkillSlotF,before[0],null) && !c.Chorus.Selected(0),"stale preference");
        Need(c.SetSkill(SkillSlotF,null,before[0]),"re-equip");
        c.Book.Review(0); Press(c,BasicAttack); Need(!c.Chorus.Open && c.Book.Reviewing,"hid confirmation");
        Press(c,Pause);
        Enter(c); Need(c.Battle.PetVariants==6,"removed variant restored");
        c.Chorus.Show(); c.Chorus.Pick(1); Need(!c.Chorus.Open && c.Battle.PetVariants==6,"combat mutation");
        Console.WriteLine("book: sword hidden; Lv49/50, unbound, study/equip guard, keyboard and click, swap back, lock in battle, no slot mutation");
    }

    static void HartRoom(InputRouter keys)
    {
        var c=Open(); Enter(c); var b=c.Battle;
        var controls=new CampaignControls(c,keys); var ui=new RecordedBook(c,keys);
        Need(b.Tide.Enabled && b.PetVariants==0,"opt-in by level");
        Frame(controls,InputKey.K);
        Need(!b.Tide.Waiting && ui.Capture("empty",true).Contains("先召"),"no partner accepted");
        Frame(controls,InputKey.A); float initial=b.Mp;
        Frame(controls,InputKey.K,ms:1); Need(!b.Tide.Waiting,"subtick early");
        Frame(controls); Need(b.Tide.Waiting && b.Tide.Age==0,"subtick lost");
        Need(ui.Capture("first",true).Contains("换位"),"mark hud");
        for(int i=0;i<45;i++) Frame(controls,held:InputKey.K);
        Need(b.Tide.Waiting && ui.Capture("short",true).Contains("移开"),"held leaked");
        Frame(controls,InputKey.Escape); var age=b.Tide.Age;
        Frame(controls,InputKey.K,ms:90); Frame(controls,InputKey.Escape);
        Need(!controls.Paused && b.Tide.Age==age,"pause leaked");
        for(int i=0;i<75;i++) Frame(controls,held:InputKey.RightArrow);
        Need(b.Tide.Waiting && ui.Capture("second",true).Contains("再按踏浪"),"valid waterline");
        Frame(controls,InputKey.K); Need(b.Tide.EchoPending && ui.Capture("wave",true).Contains("窄线回响"),"second press");
        for(int i=0;i<Hart.EchoTicks;i++) Frame(controls);
        Need(b.Tide.Phase=="echo" && b.Mp==initial-Hart.EffectiveCost && ui.Capture("echo",true).Contains("冷却"),"echo fee");
        c=Open(); Enter(c); controls=new CampaignControls(c,keys); b=c.Battle;
        Frame(controls,InputKey.A); Frame(controls,InputKey.K); b.SuspendSummons(); controls.Flush();
        Need(!b.Tide.Waiting && b.Tide.Cooldown>0,"focus loss");
        Frame(controls,InputKey.K); Need(!b.Tide.Waiting,"focus compensation");
        c=Open(); Equip(c); c.Chorus.Show(); c.Chorus.Pick(1); c.Chorus.Close();
        c.P.world.worldFlags.Add("clear:C4-04"); c.P.claimedRewards.Add("c4_c04_boss"); c.P.claimedRewards.Add("c4_q05_close");
        Need(c.EnterEcho(0) && !c.Battle.Tide.Enabled && c.Battle.PetVariants==0,"echo opt-in");
        Need(new RecordedBook(c,keys).Capture("unsupported",true).Contains("仅单人章节"),"echo warning");
        Console.WriteLine("real CampaignControls: K short tap, no partner, hold, pause/unpause, distance gate, bank 2, echo, exactly one fee, focus cancel, echo mode off");
    }

    static void Variants(InputRouter keys)
    {
        for (int mask=0;mask<8;mask++)
        {
            var c=Open(); Equip(c); c.Chorus.Show();
            for(int i=0;i<3;i++) if ((mask&(1<<i))!=0) c.Chorus.Pick(i+1);
            Enter(c); var b=c.Battle;
            Need(b.PetVariants==mask,"mask "+mask);
            if(mask!=1 && mask!=2 && mask!=4) continue;
            int pet=mask==1 ? 0 : mask==2 ? 1 : 2;
            var ui=new RecordedBook(c,keys); var controls=new CampaignControls(c,keys);
            Frame(controls,new[]{InputKey.A,InputKey.S,InputKey.D}[pet]);
            var key=keys.Profile.GetKey(Campaign.Slots[pet]);
            Frame(controls,key);
            string row=ui.Capture("pet"+pet,true);
            Need(b.PetCue(pet).Active && row.Contains(PetVariantBook.Name(pet)) &&
                row.Contains(new[]{"纵移出轨","再按移灯","离开旧印"}[pet]),"cue "+row);
            if(pet==1)
            {
                float old=b.Mp; Frame(controls,InputKey.G);
                Need(!b.PetCue(1).Locked,"old key"); Frame(controls,key);
                Need(b.PetCue(1).Locked && b.Mp==old && ui.Capture("latched",true).Contains("落点已锁"),"relock");
            }
            if(pet==2)
            {
                for(int i=0;i<PetVariantBook.GapLock;i++) Frame(controls);
                Need(ui.Capture("gap",true).Contains("缺口已锁"),"gap");
            }
        }
        Console.WriteLine("P99: 8 masks in C1-01, real pet casts and live cues, rebound owl target lock, no second fee, gap lock at tick 36");
    }

    static void Reprice()
    {
        int expected = ManaRules.Light ? 16 : 0;
        serial = ManaRules.Light ? 100 : 200;
        var c=Open(); Equip(c);
        var keys=new InputRouter(new InputSettingsStore("synthetic/合奏.json"));
        var ui=new RecordedBook(c,keys);
        c.Chorus.Show(); Need(ui.Draw().Contains($"{expected} 蓝 · 冷却"),"book price");
        c.Chorus.Close(); Enter(c); var controls=new CampaignControls(c,keys);
        Frame(controls,InputKey.A);
        Need(ui.Capture(ManaRules.Policy,true).Contains($"按一次留岸 · {expected} 蓝"),"bar price");
        var mp=c.Battle.Mp;
        Frame(controls,InputKey.K);
        Need(c.Battle.Tide.Waiting && mp-c.Battle.Mp==expected,"charge");
        Console.WriteLine($"{ManaRules.Policy}: skill book, battle bar and first charge = {expected} MP");
    }

    static void Main(string[] args)
    {
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Directory.CreateDirectory("synthetic");
        if(args.Length==1) { Reprice(); return; }
        AgreedParams(); Keyboard();
        var keys=new InputRouter(new InputSettingsStore("synthetic/合奏.json"));
        Book(keys); HartRoom(keys); Variants(keys);
        Console.WriteLine("PASS P98 chorus page and controls");
    }
}
