using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        // Deliver the fixture's one guard contact through production block handling.
        internal void Contact() => ReceiveEnemyHit(Enemies[0],Enemies[0].Attacks[0]);
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal void ObserveFixture(CombatEvent e) { stepSounds.Clear(); ObserveAudio(e); }
        internal void WarningFixture(BattleSimulation b) { Battle = b; }
    }
}

internal static class Probe
{
    static void Require(bool pass, string label)
    {
        if (!pass) throw new InvalidOperationException(label);
    }
    public class Motions { public BattleHeroArt.Motion[] clips; }
    static CombatConfig config;
    static Motions motions;
    static void Main()
    {
        var serializer = new JavaScriptSerializer { MaxJsonLength = 5000000 };
        config=serializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"));
        motions=serializer.Deserialize<Motions>(File.ReadAllText("Assets/Resources/P4/j14/motions.json"));
        foreach (int facing in new[]{-1,1})
        {
            Cast("whirlwind",facing,63,32,2); Cast("whirlwind",facing,-63,32,2);
            Cast("whirlwind",facing,20,33,0); Cast("parry",facing,62,0,1);
            Cast("parry",facing,-62,0,0); Cast("skyfall",facing,116,0,1);
            Cast("skyfall",facing,12,0,0); Cast("edge_storm",facing,108,0,3);
            Cast("edge_storm",facing,222,0,1); Cast("edge_storm",facing,-62,0,0);
        }
        Console.WriteLine("20 mirrored 120 Hz casts: event frame, hit-stop, blind spot, miss, depth 32/33 and guard prerequisite passed");
        foreach (var item in config.items.Reverse()) Require(ItemIcons.Tile(item.id)>=0,item.id);
        Require(ItemIcons.Tile("unknown")==-1 && ItemIcons.Tile("gatebreaker_edge")==3 && ItemIcons.Tile("moon_earring")==23,"icon pins");
        CheckEffects(); CheckSettings(); CheckMixer();
    }

    static void Cast(string skill,int facing,int range,int depth,int count)
    {
        string id="swordsman_"+skill;
        var build=new CombatBuild(new[]{id,"swordsman_guard"});
        var battle=new BattleSimulation(config,false,build,new[]{id});
        var enemy=battle.Enemies[0];
        if (skill=="parry")
        {
            Require(battle.GetSkillAvailability(id)==SkillAvailability.NeedsPerfectBlock,"guard prerequisite");
            enemy.X=battle.X+50*facing;
            battle.Tick(new CombatCommand(horizontal:facing,guard:true));battle.Contact();
            for (int i=0;i<70 && battle.Action!=CombatAction.None;i++)battle.Tick(default);
            Require(battle.GetSkillAvailability(id)==SkillAvailability.Ready,"perfect block window");
        }
        enemy.X=battle.X+range*facing;enemy.Y=battle.Y+depth;
        int hits=0;bool started=false;int hold=-1;
        for(int i=0;i<180;i++)
        {
            battle.Tick(i==0?new CombatCommand(horizontal:facing,equippedSkillId:id):default);
            if (battle.Action==CombatAction.None) break;
            Require(battle.EquippedSkillId==id && battle.Facing==facing,id+" facing");started=true;
            var m=motions.clips.Single(x=>x.skill==id && x.segment==battle.SegmentId);
            int frame=m.FrameAt(battle.ActionProgress);
            if (hold>=0) { Require(frame==hold,"hit stop");hold=-1; }
            while (battle.TryDrainEvent(out var ev))
            {
                if (ev.Type!=CombatEventType.Hit)continue;
                var seg=config.Skill(id).segments.Single(x=>x.id==m.segment);
                var contact=seg.events.Single(x=>Math.Abs(x.at-battle.ActionProgress)<.0001f);
                Require(Math.Abs(m.ms[frame-m.start]-contact.at*m.duration)<.001f,"motion/impact clock");
                Require(ev.Detail==id,"wrong hit");hold=frame;hits++;
            }
        }
        Require(started && hits==count && battle.Action==CombatAction.None,$"{skill}, facing {facing}, dx {range}, dy {depth}: {hits}/{count}");
    }

    static void CheckEffects()
    {
        var game=new Campaign(config,Path.GetFullPath("mock/profile.json"));
        var cues=new List<(string id,int ms)>();game.AudioCue=(id,ms)=>cues.Add((id,ms));
        game.ResultSound(false,"CraftSuccess","request");
        game.ResultSound(true,"CraftSuccess","request");
        game.ResultSound(true,"CraftSuccess","request");
        game.ObserveFixture(new CombatEvent(CombatEventType.BreakFailed,"player",detail:"armored"));
        game.ObserveFixture(new CombatEvent(CombatEventType.Interrupted,"enemy","player",detail:"swordsman_parry"));
        game.SetSkill(InputActionId.SkillSlotF,null,"swordsman_skyfall");
        Require(cues.Select(x=>x.id).SequenceEqual(new[]{"UiError","CraftSuccess","BreakFailed","UiError"}),"failure or replay sounded as success");
        var b=new BattleSimulation(config,false);game.WarningFixture(b);
        var enemy=b.Enemies[0];enemy.State=EnemyState.Warning;
        foreach(var a in config.enemyAttacks.Concat(new[]{new EnemyAttackDefinition{id="mine_vent",warningMs=960}}))
        {
            enemy.CurrentAttack=a;enemy.StateDurationMs=a.id=="gate_slam"?960:a.warningMs;enemy.StateMs=17;
            game.ObserveFixture(new CombatEvent(CombatEventType.EnemyWarning,enemy.InstanceId,detail:a.id));
            var last=cues.Last();Require(last.ms==enemy.StateDurationMs-17 && SoundBank.Info(last.id).rank==0,"warning "+a.id);
        }
        Require(SoundBank.Resolve("Warning","court_echo")=="WarningRing" && SoundBank.Resolve("Warning","mine_vent")=="WarningWall","dynamic warnings");
        Console.WriteLine("Cue routing: failure, retry, duplicate, interrupted hero, 19 live countdowns and echo mapping passed");
    }

    sealed class Screen : ISettingsScreen
    {
        public ScreenMode Current{get; private set;}=new ScreenMode(960,540);
        public ScreenMode Safe=>new ScreenMode(960,540);
        public bool Fits(ScreenMode s)=>s.W<=1920 && s.H<=1080;
        public void Apply(ScreenMode s)=>Current=s;
    }
    static void CheckSettings()
    {
        var display=new Screen();var store=new PreferenceStore("mock");var session=new SettingsSession(store,display);
        session.Begin();session.Toggle();session.Draft.Screen=new ScreenMode(1920,1080,true);
        session.Test(0);session.Check(.5,true);Require(session.Ready,"screen ready");
        session.Check(15,true);Require(!session.Testing && display.Current.Same(display.Safe),"timeout revert");
        session.Draft.Screen=new ScreenMode(1280,720);session.Test(16);session.Check(17,false);
        Require(!session.Testing && display.Current.Same(display.Safe),"focus revert");
        session.Cancel();Require(!session.Mix.SfxMuted,"draft cancel");
        session.Begin();session.Toggle();session.Draft.Screen=new ScreenMode(1280,720);Require(!session.Save(20),"untested mode");
        session.Check(21,true);session.Keep();Require(session.Save(22),"persist");
        var reload=new SettingsSession(store,display);Require(reload.Mix.SfxMuted && display.Current.W==1280,"reload");
        string path="mock/preferences.json";const string next="{\"version\":98}";File.WriteAllText(path,next);
        reload.Begin();reload.Toggle();Require(!reload.Save(23) && reload.Mix.SfxMuted && File.ReadAllText(path)==next,"write refusal rollback");
        Console.WriteLine("Settings: preview, timeout, focus, cancel, save/load, failed-write rollback passed");
    }
    static void CheckMixer()
    {
        var m=new CampaignMixer();var mix=AudioPrefs.Default;
        m.Update(0,Score.Field,mix,false,true,true);m.Update(.5,Score.Field,mix,false,true,true);
        Require(m.Emit("WarningWall",960) && m.Emit("WarningRing",1200) && m.Emit("WarningFlash",370),"warning priority");
        Require(!m.Voices.Any(v=>v?.Id=="WarningRing"),"nearest two retained");
        mix.SfxMuted=true;m.Update(.55,Score.Field,mix,false,true,true);
        Require(m.MusicGain>0 && !m.Emit("Warning") && m.Voices.All(x=>x==null),"sfx-only mute");
        mix.SfxMuted=false;mix.Muted=true;m.Update(.7,Score.Field,mix,false,true,true);
        Require(m.MusicGain==0 && m.SfxGain==0,"mute all");
        mix.Muted=false;m.Update(.8,Score.Boss,mix,false,true,false);
        Require(!m.Emit("Hit") && m.MusicGain==0,"no device");
        m.Update(1.2,Score.Boss,mix,false,true,true);m.Update(1.6,Score.Boss,mix,false,true,true);
        Require(m.Current==Score.Boss && m.MusicGain>0 && m.Voices.All(x=>x==null),"scene resumes without stale cues");
        m.Update(1.7,Score.Boss,mix,true,true,true);Require(!m.Emit("Hit") && m.Emit("UiPreview"),"pause/settings");
        m.Update(1.8,Score.Boss,mix,false,false,true);Require(m.Voices.All(x=>x==null) && m.SfxGain==0,"focus mute");
        Console.WriteLine("Mixer: warning priority, SFX mute, master mute, no device, scene resume, pause, focus passed");
    }
}
