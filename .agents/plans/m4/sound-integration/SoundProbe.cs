using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Input;

public static class SoundProbe
{
    sealed class MockScreen : ISettingsScreen
    {
        public ScreenMode Current {get; private set;} = new ScreenMode(1280,720);
        public ScreenMode Safe => new ScreenMode(1280,720);
        public bool Fits(ScreenMode s) => s.W<=1920 && s.H<=1080;
        public void Apply(ScreenMode s) => Current=s;
    }
    static readonly Dictionary<string,int> counts=new Dictionary<string,int>();
    public static void Reset() => counts.Clear();
    public static int Count(string key) => counts.TryGetValue(key,out var value)?value:0;
    public static void Record(string key,int ms)
    {
        if (key=="Reset" || key=="StopPulse" || key=="StopPreview") return;
        Check(SoundBank.Info(key).ms>0,"Missing clip: "+key);
        counts[key]=Count(key)+1;
    }
    public static void Finish(string suite)
    {
        Console.WriteLine(suite+" cues: "+string.Join(" ",counts.Select(pair=>pair.Key+"="+pair.Value)));
        if (suite=="campaign")
        {
            Check(Count("RoomClear")==16 && Count("Defeat")==2,"chapter result sounds");
            Check(Count("TrialVictory")==1 && Count("TrialFailure")==1 && Count("TrialStage")==6,"trial/interrupt");
            Check(Count("TrialOpen")>=6 && Count("Hit")>0 && Count("WarningShot")>0,"combat");
        }
        if (suite=="routes") Check(Count("RepairBridge")>0 && Count("RepairClock")>0 && Count("Bell")>0,"route sounds");
        if (suite=="rescue") Check(Count("Rescue")>0,"missing rescue");
        if (suite=="practice") Check(Count("PracticePass")>0 && Count("PracticeMiss")>0 && Count("UiError")>0,"practice sounds");
    }
    static void Check(bool ok,string stage) { if (!ok) throw new Exception(stage); }
    static void Near(double x,double y) => Check(Math.Abs(x-y)<.0001,$"gain {x} expected {y}");
    public static void Run(string dir)
    {
        var store=new PreferenceStore(dir); var display=new MockScreen();
        var s=new SettingsSession(store,display);
        var full=new ScreenMode(1600,900,true);
        string prefs=Path.Combine(dir,"preferences.json"), input=Path.Combine(dir,"input.json"), save=Path.Combine(dir,"save.json");
        File.WriteAllText(save,"opaque");
        using var guard=File.Open(save,FileMode.Open,FileAccess.Read,FileShare.None);
        var keys=new InputRouter(new InputSettingsStore(input));
        Check(keys.Assign(InputActionId.Mute,InputKey.Q).Changed,"mute rebind");
        var bindings=File.ReadAllText(input);
        s.Begin(); s.Draft.Sound.Sfx=75; s.Draft.Sound.Music=50;
        Near(s.Mix.SfxGain,.60); Near(s.Mix.MusicGain,.40);
        s.Draft.Screen=full; Check(!s.Save(0) && s.Testing,"confirm first");
        s.Check(1,true); Check(s.Ready,"display accepted"); s.Check(15,true);
        Check(!s.Testing && display.Current.Same(display.Safe) && s.Mix.Music==50,"timeout");
        s.Draft.Screen=full; s.Test(17); s.Check(18,false); Check(!s.Testing && display.Current.Same(display.Safe),"focus revert");
        s.Draft.Screen=full; s.Test(20); s.Check(21,true); s.Keep(); s.Cancel();
        Check(display.Current.Same(display.Safe) && !File.Exists(prefs),"cancel display");
        s.Begin(); s.Draft.Screen=full; s.Test(23); s.Check(24,true); s.Keep(); s.Draft.Sound.Music=30;
        Check(s.Save(25) && new SettingsSession(store,display).Mix.Music==30,"restart display");
        string old=File.ReadAllText(prefs);
        using (File.Open(prefs,FileMode.Open,FileAccess.ReadWrite,FileShare.None))
        {
            s.Begin(); s.Draft.Sound.Master=1;
            Check(!s.Save(27) && s.Open && s.Mix.Master==80,"locked write"); s.Cancel();
        }
        Check(File.ReadAllText(prefs)==old && s.Toggle() && File.ReadAllText(prefs+".bak")==old,"atomic backup");
        Check(File.ReadAllText(input)==bindings && s.Mix.SfxGain==0 && s.Mix.Music==30,"separate bindings and mute");
        File.WriteAllText(prefs,"{bad"); s=new SettingsSession(store,display);
        Check(s.Mix.Master==80 && File.ReadAllText(prefs)=="{bad" && s.Toggle(),"corrupt");
        Check(File.ReadAllText(Directory.GetFiles(dir,"*.invalid.*").Single())=="{bad","invalid retained");
        string future="{\"version\":2}"; File.WriteAllText(prefs,future);
        Check(!s.Toggle() && File.ReadAllText(prefs)==future && Directory.GetFiles(dir,"*.tmp.*").Length==0,"future");
        Console.WriteLine("PASS settings: save/restart, preview/cancel/focus/timeout, locked write, invalid and newer JSON, isolated input and locked save");
        var m=new CampaignMixer(); var a=AudioPrefs.Default;
        m.Update(0,Score.Town,a,false,true,false); Check(!m.Emit("Swing"),"missing device");
        m.Update(.5,Score.Town,a,false,true,true); Near(m.MusicGain,.48);
        m.Update(.6,Score.Field,a,false,true,true); m.Update(.9,Score.Field,a,false,true,true); m.Update(1.4,Score.Field,a,false,true,true);
        Check(m.Current==Score.Field && m.Emit("Warning",120) && m.Emit("WarningFlash",50) && !m.Emit("WarningShot",350),"warning admission");
        Check(m.Emit("WarningRing",100) && m.Voices.All(v=>v?.Id!="Warning"),"earliest threats");
        for (int i=0;i<4;i++) Check(m.Emit("BreakFailed"),"key event");
        Check(!m.Emit("Hit") && m.Emit("RepairClock"),"B protects against C");
        m.Update(1.44,Score.Field,a,false,true,true); Near(m.MusicGain,.48*.6);
        m.Update(1.62,Score.Field,a,true,true,true); Near(m.MusicGain,.48*.35);
        Check(m.Voices.All(v=>v==null) && m.Emit("UiPreview") && !m.Emit("Swing"),"paused");
        m.Update(1.85,Score.Field,a,false,false,true); Near(m.MusicGain,0); Check(m.Voices.All(v=>v==null),"focus cleared");
        m.Update(2,Score.Field,a,false,true,true); Near(m.MusicGain,.48);
        var at=m.Position;
        m.Update(2.02,Score.Town,a,false,true,true); m.Update(2.12,Score.Field,a,false,true,true);
        Check(m.Current==Score.Field && m.Position>at,"no flash");
        a.Muted=true; m.Update(2.22,Score.Field,a,false,true,true); Near(m.MusicGain,0); Check(!m.Emit("Warning"),"muted");
        a.Muted=false; m.Update(2.4,Score.Boss,a,false,true,false); m.Update(2.8,Score.Boss,a,false,true,false);
        Check(m.Current==Score.Boss && !m.Emit("TrialOpen"),"device lost");
        m.Update(3.2,Score.Boss,a,false,true,true); Near(m.MusicGain,.48);
        Check(m.Voices.All(v=>v==null) && m.Position>0,"no backfill");
        Console.WriteLine("PASS mixer: device loss/reconnect, mute, pause, 2+4 allocation, warning duck, no stale audio or rapid town restart");
    }
}
