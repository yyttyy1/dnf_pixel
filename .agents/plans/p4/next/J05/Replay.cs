// Offline fixture. Never include this file in the game assembly.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;
using K = DnfPixel.Input.InputKey;
using Pad = DnfPixel.Input.UnityKeyboardAdapter;

namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        public static K Down;
        public static int X, Y;
        internal static K[] Extra = Array.Empty<K>();
        public static bool IsDown(K key) => key != K.None && (Down == key || Extra.Contains(key));
        public static bool IsHeld(K key) => key == K.LeftArrow ? X < 0 : key == K.RightArrow ? X > 0 :
            key == K.UpArrow ? Y < 0 : key == K.DownArrow && Y > 0;
    }
}

public sealed partial class RescueProbe
{
    StreamWriter trace;
    int lure, ticks;
    void Observe()
    {
        var b = g.Battle;
        if (b.BellStep == GateBellStep.Lure) ++lure;
        ++ticks;
#if MOBILITY
        Check(b.WindCooldown == 0 && b.Crossing == 0 && b.CrossingCooldown == 0, "unrequested mobility");
#endif
        trace.Write($"{way},{b.EncounterId},{b.X:R},{b.Y:R},{b.Hp:R},{b.Mp:R},{b.JumpHeight:R},{b.Action},{b.BellStep}");
        foreach (var e in b.Enemies) trace.Write($",{e.X:R},{e.Y:R},{e.Health:R},{e.Phase},{e.State},{e.CurrentAttack?.id}");
        trace.WriteLine();
    }

    internal static void Chapter(CombatConfig config, string dir)
    {
        using var log = File.CreateText(Path.Combine(dir, "trace.txt"));
        foreach (string route in new[]{ "standard", "bridge", "clock" })
        {
            var run = new RescueProbe(config, dir, route, route, Array.Empty<string>()) {trace=log};
            run.FirstChapter();
            run.Choose("交付首章委托");
            run.Load();
            int fights = route == "standard" ? 4 : 2;
            run.Check(run.P.level == 10 && run.XP == 1880 && run.P.claimedRewards.Count == 9 &&
                run.P.encounterCounter == fights && run.g.Objective.StartsWith("C2-01") && run.lure > 0,
                "chapter, route, or Boss1 lost");
            Console.WriteLine($"PASS {route}: {fights} rooms {run.ticks} ticks, Boss1 Lure {run.lure} ticks, Lv10 XP1880 9 grants");
        }
    }
}

namespace DnfPixel.Adventure
{
    // run.py copies TickSummon / OnApplicationFocus / Fence from the snapshot into this partial.
    // Unity callbacks are invoked directly; external audio, screen and key capture are inert.
    public sealed partial class M4Game
    {
        sealed class NoUi { internal void Check(double time, bool on) {} internal void LostFocus() {} }
        readonly NoUi prefs = new NoUi(), bindings = new NoUi();
        const double Now = 0;
        bool release, danger, focused = true;
        int pauseRow;
        void SyncSound() {}
        internal readonly Campaign game;
        internal readonly InputRouter keys;
        internal readonly CampaignControls controls;
        readonly WorldDriver world;
        internal FamiliarTrial Trial => summonTrial;
        internal BattleSimulation B => game.Battle;
        internal M4Game(CombatConfig config, string path, string legacy=null)
        {
            game = new Campaign(config, path + ".profile");
            if (legacy != null) File.Copy(legacy, path + ".keys");
            keys = new InputRouter(new InputSettingsStore(path + ".keys"));
            controls = new CampaignControls(game, keys);
            byte[] mask = new byte[TownWalkV02.Width*TownWalkV02.Height];
            mask[728*1536+720] = 255;
            byte[] fixedMask = (byte[])mask.Clone();
            fixedMask[466*1536+190] = 255;
            world = controls.OpenWorld(mask,fixedMask);
        }
        internal void Focus(bool on) => OnApplicationFocus(on);
        internal void Frame(K key=K.None, int x=0, int y=0, float ms=CombatFrameClock.TickMs, K other=K.None)
        {
            Pad.Down=key; Pad.X=x; Pad.Y=y; Pad.Extra=new[]{other};
            controls.Frame(ms);
            Pad.Extra=Array.Empty<K>();
        }
        internal void Summon(K key=K.None, int x=0, K other=K.None)
        {
            Pad.Down=key; Pad.X=x; Pad.Y=0; Pad.Extra=new[]{other};
            if (focused) TickSummon(1f/120f); // J07 parent must provide this gate
            Pad.Extra=Array.Empty<K>();
        }
    }
}

public static class J05
{
    static CombatConfig config;
    static string folder;
    static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
    static M4Game Scene(string name, string legacy=null) => new M4Game(config, Path.Combine(folder,name),legacy);
    static float JumpArc(BattleSimulation b, bool wind)
    {
        var pose = new BattleHeroPose();
        float peak = 0, last = 0;
        int air = 0;
        b.Tick(new CombatCommand(jump:true));
        while (b.IsJumping && air < 150)
        {
            pose.Sample(b);
            Check(pose.Clip == "jump" && pose.Ms > last && pose.Ms <= 560, "jump pose/time");
            last = pose.Ms;
            peak = Math.Max(peak,b.JumpHeight);
            ++air;
            b.Tick(new CombatCommand(jump:air==20));
        }
        Check(!b.IsJumping && b.JumpHeight == 0 && Math.Abs(peak-(wind?104:48)) < .02 &&
            Math.Abs(air-(wind?96:67)) <= 1,"jump arc/double jump");
        Console.WriteLine($"PASS {(wind?"high":"normal")} jump: peak {peak:F2}, airborne samples {air}, pose {last:F2} ms");
        return peak;
    }
    static void JumpTests()
    {
        var b = new BattleSimulation(config,false);
        float normal = JumpArc(b,false);
        var s = Scene("focus");
        s.Frame(K.Z);
        Check(s.game.Running && s.B.EncounterId == "C1-01", "entry");
        s.Frame(K.C,ms:1,other:K.Q);
        Check(!s.B.IsJumping && s.keys.IsPressed(Jump), "subtick edge");
        s.Focus(false);
        s.Frame(K.E);
        Check(s.controls.Paused && !s.keys.IsPressed(Jump), "focus loss");
        s.Focus(true);
        s.controls.SetPaused(false);
        s.Frame(ms:7.5f);
        Check(s.B.ElapsedMs == 0, "stale clock");
        s.Frame();
        Check(s.B.Action == CombatAction.None && !s.B.IsJumping, "stale edge");
#if MOBILITY
        Check(s.B.WindTicks==0 && s.B.Crossing==0, "stale Q/E");
        b.Tick(new CombatCommand(updraft:true));
        Check(!b.IsJumping && b.WindTicks==960 && b.WindCooldown==1680,"Q activated but should not jump");
        Check(JumpArc(b,true)>normal*2, "insufficient height");
        while (b.WindTicks > 2) b.Tick(default);
        b.Tick(new CombatCommand(jump:true));
        b.Tick(new CombatCommand(updraft:true));
        Check(b.WindTicks==0 && b.Windborne && b.WindCooldown==720, "expired wind should not change current jump");
        for (int i=0; i<96; ++i) b.Tick(default);
        Check(!b.Windborne && !b.IsJumping,"expired wind after landing");
        JumpArc(b,false);
        for(int i=0; i<540; ++i) b.Tick(default);
        while (b.WindCooldown > 1) b.Tick(default);
        b.Tick(new CombatCommand(updraft:true));
        Check(b.WindTicks==960, "wind ready tick");
        s.Frame(K.Q,other:K.C);
        Check(s.B.Windborne && s.B.IsJumping,"Q+C");
#else
        s.Frame(K.Q,other:K.E);
        Check(s.B.Action==CombatAction.None && !s.B.IsJumping && s.B.Mp==s.B.MaxMp,"off explicit Q/E");
        s.Frame(K.C);
#endif
        s.Focus(false);
        s.Focus(true);
        s.controls.SetPaused(false);
        Check(!s.B.IsJumping, "jump not cleared");
#if MOBILITY
        Check(!s.B.Windborne && s.B.WindCooldown==1680,"pause refunded wind");
        s.Frame(K.E,1);
        for (int i=0;i<7;i++) s.Frame();
        s.Frame(K.E,-1);
        s.Focus(false);
        int stopped=s.B.CrossingTick;
        s.Frame(K.E,ms:100);
        Check(s.B.CrossingTick==stopped,"paused crossing advanced");
        s.Focus(true);
        s.controls.SetPaused(false);
        for(int i=0;i<35;i++) s.Frame();
        Check(!s.B.Traversing && s.B.Crossing==1 && s.B.LinkRemaining>0 && s.B.X==420,"stale second crossing");
#endif
        Console.WriteLine("PASS focus fence: sub-tick Q+C, clock, airborne and pending edges cleared; committed costs preserved");
    }
#if MOBILITY
    static void CrossingTests()
    {
        var s = Scene("cross");
        s.Frame(K.Z);
        var b = s.B;
        var pose = new BattleHeroPose();
        var seen = new HashSet<string>();
        for (int t=1;t<=90;t++)
        {
            // Hold right at launch only; two fresh edges capture different directions for later segments.
            if (t==1) s.Frame(K.E,1);
            else if (t==8) s.Frame(K.E,-1);
            else if (t==35) s.Frame(K.E,0,-1);
            else if (t==80) s.Frame(K.E);
            else s.Frame();
            if (b.Traversing)
            {
                pose.Sample(b);
                Check(pose.Clip=="A" && b.ActionProgress>0 && b.ActionProgress<=1,"crossing pose");
                seen.Add(b.Crossing+":"+b.SegmentId);
            }
            Check(b.Mp==b.MaxMp-12,"MP charge");
            if (t==27) Check(b.X==420 && b.Y==500 && b.LinkRemaining==54,"first");
            if (t==54) Check(b.X==280 && b.Facing==-1 && b.LinkRemaining==54,"second");
        }
        Check(b.X==280 && b.Y==BattleSimulation.Back && b.CrossingCooldown==480 && b.Crossing==0 &&
            b.LinkRemaining==0 && seen.Count==9,"third, clamp, cooldown");
        s.Frame(K.E);
        Check(!b.Traversing && b.CrossingCooldown==479,"fourth forbidden");
        var poor = new BattleSimulation(config,false,new CombatBuild{maxMp=11});
        poor.Tick(new CombatCommand(traverse:true));
        Check(!poor.Traversing && poor.Mp==11 && poor.CrossingCooldown==0,"rejected traversal spent resources");
        var idle = new BattleSimulation(config,false);
        idle.Tick(new CombatCommand(traverse:true));
        for(int t=1;t<81;t++) idle.Tick(new CombatCommand(traverse:t==4));
        Check(idle.X==420 && idle.LinkRemaining==0 && idle.CrossingCooldown==480,"early tap or missed link");
        for(int t=0;t<479;t++) idle.Tick(default);
        idle.Tick(new CombatCommand(traverse:true));
        Check(idle.Traversing && idle.Mp==76,"reuse after cooldown");
        idle.Tick(new CombatCommand(updraft:true));
        idle.RetryRoom();
        Fresh(idle);
        Console.WriteLine("PASS 3 crossings 27+27+36 ticks: (280,500)>(420,500)>(280,500)>(280,424), 12 MP, CD 480; early, fourth and low-MP taps rejected");
        s = ShortTap();
        Check(s.B.X==140,"subtick crossing lost direction");
        for(int i=0;i<54;i++) s.Frame();
        s.Frame(K.E,1,ms:4); s.Frame(ms:5);
        Check(s.B.X==140 && !s.B.Walking && !s.B.Traversing,"cooldown tap moved player");
        s = Scene("shortFocus");
        s.Frame(K.Z); s.Frame(K.E,-1,ms:4); s.Focus(false); s.Focus(true);
        s.controls.SetPaused(false); s.Frame(K.E,1);
        for(int i=0;i<26;i++) s.Frame();
        Check(s.B.X==420,"stale subtick axis after focus");
    }
    static M4Game ShortTap()
    {
        var s=Scene("short");
        s.Frame(K.Z); s.Frame(K.E,-1,ms:4); s.Frame(ms:5);
        for (int i=0;i<26;i++) s.Frame();
        Console.WriteLine($"Subtick 4 ms left + E then release: X={s.B.X}, expected 140");
        return s;
    }
    static void Fresh(BattleSimulation b)
    {
        Check(b.Hp==b.MaxHp && b.Mp==b.MaxMp && b.Action==CombatAction.None && !b.IsJumping && !b.Windborne &&
            b.WindTicks==0 && b.WindCooldown==0 && b.CrossingCooldown==0 && b.Crossing==0 && b.CrossingTick==0 &&
            b.LinkRemaining==0 && b.X==280 && b.Y==500 && b.BellStep==GateBellStep.None,"dirty retry");
    }
    static void Keys(string legacy)
    {
        var s = Scene("migrate",legacy);
        Check(!s.keys.RecoveredFromInvalid && File.ReadAllText(s.keys.FilePath)==File.ReadAllText(legacy),"legacy overwritten");
        using var doc = JsonDocument.Parse(File.ReadAllText(legacy));
        var rows = doc.RootElement.GetProperty("bindings");
        foreach (var row in rows.EnumerateArray())
            Check(InputActionCatalog.TryGet(row.GetProperty("action").GetString(),out var a) &&
                s.keys.Profile.GetKey(a.Id).ToString()==row.GetProperty("key").GetString(),"legacy changed");
        Check(s.keys.KeyLabel(Updraft)=="B" && s.keys.KeyLabel(Traverse)=="T", "fallback Q/E with W/V occupied");
        s.Frame(K.Z); Check(!s.game.Running,"old interact leaked");
        s.Frame(K.E); Fresh(s.B);
        s.Frame(K.Q); Check(s.B.IsJumping && !s.B.Windborne,"old Q jump");
        s.controls.Flush();
        s.Frame(K.B,other:K.Q); Check(s.B.Windborne,"remapped high jump");
        s.controls.Flush();
        s.Frame(K.T); Check(s.B.Traversing,"remapped E");
        for(int i=0;i<21600 && s.game.Running;i++) s.Frame();
        Check(s.game.Defeated,"no natural defeat");
        s.Frame(K.R); Check(s.game.Defeated,"old retry leaked");
        s.Frame(K.V,other:K.T); Fresh(s.B);
        s.Frame(); Fresh(s.B);
        Check(s.keys.Assign(Traverse,K.Q).NeedsConflictChoice && s.keys.Assign(Traverse,K.Q,BindingConflictResolution.Cancel).Status==BindingAttemptStatus.Cancelled,"conflict guard");
        Check(s.keys.Assign(Traverse,K.Q,BindingConflictResolution.Swap).Changed,"swap");
        var again = new InputRouter(new InputSettingsStore(s.keys.FilePath));
        Check(!again.RecoveredFromInvalid && again.Profile.GetKey(Jump)==K.T && again.Profile.GetKey(Traverse)==K.Q &&
            again.Profile.GetKey(Interact)==K.E && again.Profile.GetKey(Updraft)==K.B,"new settings failed reload");
        Console.WriteLine($"PASS v1 {rows.GetArrayLength()} original fields; Q jump/E interact/W guard/V retry preserved, B/T added, natural defeat + V, swap/reload");
    }
    static void SummonTests(string legacy)
    {
        var page = Scene("trial");
        var t = page.Trial;
        void To(int tick)
        {
            for (int i=t.Tick;i<tick;i++) page.Summon();
            Check(t.Tick==tick,"trial tick");
        }
        void Start()
        {
            page.Summon(K.R);
            Check(t.State==FamiliarTrial.Stage.Ready && t.Tick==0 && t.Active==0 && t.Hp==100 && t.Mana==60 &&
                t.Blink==0 && t.BlinkCD==0 && t.JumpTime==0 && t.Air==0 && t.WindCD==0 && t.WindTicks==0 &&
                t.WardCD==0 && t.Bond==0 && t.From==0 && t.To==0 && t.Position==168,"summon retry");
            page.Summon(K.A); Check(t.Active==1,"summon start");
        }
        Start();
        To(472); page.Summon(K.E,1); To(478);
        Check(t.Phased && t.Position==168,"blink arrived before tick 7");
        To(479);
        Check(t.Phased && t.Position==344,"blink did not arrive on tick 7");
        page.Summon(K.E,-1);
        Check(t.Hp==100 && t.Dodges==1 && t.BlinkCD==376 && t.To==344,"blink dodge or cd");
        Start(); page.Summon(K.E,-1); To(8);
        Check(t.Position==FamiliarTrial.Left,"left clamp");
        To(385); page.Summon(K.E,-1); Check(t.BlinkCD==0 && t.Blink==0,"blocked blink charged");
        page.Summon(K.E); Check(t.To==251,"wall-facing fallback");
        Start(); To(372); page.Summon(K.Z);
        Check(t.Shield && t.Air==0,"ward stole jump");
        To(480); Check(t.Blocks==1 && t.Hp==100 && !t.Shield,"108th tick ward");
        Start(); To(371); page.Summon(K.Z); To(480);
        Check(t.Hp==73 && t.Blocks==0,"109th tick still shielded");
        Start(); To(1239); page.Summon(K.C); To(1272);
        Check(t.Lift==40 && !t.High && !t.Shield && t.LastDamage==36 && t.WaveImpact,"ordinary jump waved through");
        Start(); To(1224); page.Summon(K.Q,other:K.C); To(1272);
        Check(t.High && t.Lift==86 && t.Dodges==1 && t.Hp==46 && t.WaveImpact,"wind wave");
        Start(); To(1224); page.Summon(K.Z); To(1272);
        Check(t.Blocks==1 && t.Hp==46 && t.WaveImpact && t.Air==0,"ward wave");
        Console.WriteLine("PASS summon: blink 168>344 at t+7, dodge, wall clamp+fallback, ward 108/109 boundary; wave normal 40/-36, high 86/dodge, ward/block");

        page=Scene("trialLegacy",legacy); t=page.Trial;
        page.Summon(K.A); page.Summon(K.C); page.Summon(K.Z);
        Check(!t.Shield && t.Air==0,"trial stale keys");
        page.Summon(K.B,other:K.Q); page.Summon(K.E); page.Summon(K.T,1);
        Check(t.High && t.Shield && t.Blink>0,"remapped trial");
        page.Focus(false);
        int stopped=t.Tick;
        page.Summon(K.V); page.Summon(K.A);
        Check(t.Tick==stopped && t.Active==1,"focus gate");
        page.Focus(true); page.Summon();
        Check(t.Tick==stopped+1 && t.Active==1,"focus edge replay");
        page.Summon(K.V,other:K.T);
        Check(t.State==FamiliarTrial.Stage.Ready && t.Tick==0 && t.WindCD==0 && t.WardCD==0 && t.BlinkCD==0 && t.Air==0 && t.Active==0, "trial V cleanup");
        Check(page.game.P.claimedRewards.Count==0 && !page.game.Running,"trial entered campaign");
        Console.WriteLine("PASS trial migration: B+Q wind jump, E ward, T blink; simulated parent focus gate, V retry and no campaign grants");
    }
#endif
    public static void Run(string dir, string json, string legacy)
    {
        folder = dir;
        System.Globalization.CultureInfo.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json),new JsonSerializerOptions{IncludeFields=true});
#if MOBILITY
        if (Path.GetFileName(dir)=="original")
        {
            Check(ShortTap().B.X==420,"unexpected unpatched result");
            Console.WriteLine("REPRO wrong direction before patch");
            return;
        }
#endif
        RescueProbe.Chapter(config,dir);
        JumpTests();
#if !MOBILITY
        var old = Scene("old");
        Check(old.keys.Assign(Jump,K.Q).Changed && old.keys.Assign(Interact,K.E).Changed &&
            old.keys.Assign(Guard,K.W).Changed && old.keys.Assign(Retry,K.V).Changed,"legacy rebind");
        File.Copy(old.keys.FilePath,legacy);
#else
        CrossingTests();
        Keys(legacy);
        SummonTests(legacy);
#endif
    }
}
