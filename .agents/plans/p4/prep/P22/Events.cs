using System;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Threading;
using UnityEngine;
using DnfPixel.Input;
using K=DnfPixel.Input.InputKey;
using A=DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game : IDisposable
    {
        static int checks;
        static void Must(bool ok,string why)
        {
            if (!ok) throw new Exception(why);
            checks++;
        }
        M4Game(string folder)
        {
            DataFolder=Path.GetFullPath(folder);
            Directory.CreateDirectory(DataFolder);
            game.router=keys=new InputRouter(new InputSettingsStore(Path.Combine(DataFolder,"input.json")));
            bindings.Initialize(keys);
            game.output=sounds=new CampaignSounds(gameObject);
            InitPreferences(); SyncSound();
        }
        public void Dispose() { CloseLobby(); sounds.Dispose(); }
        void Frame(K key=K.None,K held=K.None)
        {
            Time.realtimeSinceStartupAsDouble+=Time.unscaledDeltaTime;
            UnityKeyboardAdapter.Down=key; UnityKeyboardAdapter.Held=held;
            Application.isFocused=focused;
            if (atlas!=AtlasPage.Closed) TickAtlas(); else PreferencesFrame();
            SyncSound();
            UnityKeyboardAdapter.Down=UnityKeyboardAdapter.Held=K.None;
        }
        void Release() { Frame(); Frame(); Frame(); }
        void Focus(bool yes) { focused=Application.isFocused=yes; FocusPreferences(yes); }
        void Draw(string click=null,K raw=K.None)
        {
            Event.current=new Event {type=raw!=K.None ? EventType.KeyDown : click==null ? EventType.Repaint : EventType.MouseUp,keyCode=raw};
            GUI.click=click;
            if (bindings.IsOpen) bindings.DrawEvent();
            else if (settingsOpen) SettingsHud();
            else if (controls.Paused) PauseHud();
            else DrawAtlas();
            if (click!=null) Must(GUI.click==null,"button unavailable: "+click);
        }
        static void Main()
        {
            Directory.SetCurrentDirectory(Directory.CreateDirectory("fixture-"+Guid.NewGuid().ToString("N")).FullName);
            using (var m=new M4Game("试用")) m.Display();
            using (var m=new M4Game("键位")) m.Binding();
            Room();
            Console.WriteLine("PASS P22 "+checks+" checks");
        }
        void Display()
        {
            string profile=Path.Combine(DataFolder,"save.json"), path=Path.Combine(DataFolder,"preferences.json");
            File.WriteAllText(profile,"synthetic");
            var stamp=File.GetLastWriteTimeUtc(profile);
            var input=File.ReadAllText(keys.FilePath);
            var entry=localScreen.Current;
            OpenPreferences(); Release();
            GUI.drag=42; Draw();
            Must(prefs.Mix.Master==42 && prefs.Saved.Sound.Master==80,"slider not previewed");
            Frame(K.M); Must(prefs.Mix.SfxMuted && !prefs.Mix.MusicMuted,"mute group");
            Frame(K.M);
            AudioSettings.outputSampleRate=0; Frame();
            int count=AudioSource.events;
            Draw("试听音效"); Must(prefs.Message.Contains("暂无") && count==AudioSource.events,"device unavailable");
            AudioSettings.outputSampleRate=48000; AudioSettings.OnAudioConfigurationChanged(true); Frame();
            Draw("试听音效"); Must(count+1==AudioSource.events,"device restored");
            Draw("显示"); Draw("游戏分辨率");
            Screen.delayed=true; Draw("试用显示");
            Must(prefs.Testing && !prefs.Ready,"async");
            Focus(false); Screen.pending(); Screen.delayed=false; Focus(true); Release();
            Must(!prefs.Testing && entry.Same(localScreen.Current) && selected==3,"delayed switch survived blur");
            Draw("游戏分辨率"); Draw("试用显示"); Release();
            Time.realtimeSinceStartupAsDouble=prefs.Deadline; Frame(K.Z); Release();
            Must(!prefs.Testing && entry.Same(localScreen.Current) && !File.Exists(path),"deadline race");
            Draw("游戏分辨率"); Draw("保存并返回"); Release();
            Screen.width-=10; Frame(); Release();
            Must(!prefs.Testing && entry.Same(localScreen.Current) && prefs.Mix.Master==42,"external resize");
            Draw("游戏分辨率"); Draw("试用显示"); Release(); Frame(K.RightArrow); Frame(K.Z); Release();
            var kept=localScreen.Current;
            Must(!kept.Same(entry) && selected==5 && !File.Exists(path),"keep without commit");
            Draw("显示模式"); Draw("试用显示"); Release(); Frame(K.Escape); Release();
            Must(kept.Same(localScreen.Current) && prefs.Mix.Master==42,"second test revert");
            Draw("取消"); Release();
            Must(entry.Same(localScreen.Current) && prefs.Mix.Master==80 && !File.Exists(path),"full cancel");
            MoreDisplay(path,entry);
            Must(File.ReadAllText(profile)=="synthetic" && File.GetLastWriteTimeUtc(profile)==stamp &&
                input==File.ReadAllText(keys.FilePath),"cross-file mutation");
            Console.WriteLine("PASS display, delayed requests, timeout, monitor change, settings IO, device events");
        }
        void MoreDisplay(string path,ScreenMode entry)
        {
            OpenPreferences(); Release(); GUI.drag=53; Draw(); Draw("保存并返回"); Release();
            string original=File.ReadAllText(path);
            Must(new PreferenceStore(DataFolder).Load(entry,out _).Sound.Master==53,"re-open");
            OpenPreferences(); Release(); GUI.drag=91; Draw(); Draw("显示"); Draw("显示模式"); Draw("保存并返回");
            Release(); Draw("保留"); Release();
            using (File.Open(path,FileMode.Open,FileAccess.Read,FileShare.None)) Draw("保存并返回");
            Release();
            Must(prefs.Open && prefs.Mix.Master==53 && entry.Same(localScreen.Current) && File.ReadAllText(path)==original &&
                prefs.Message.Contains("未保存"),"locked preferences rollback");
            Draw("游戏分辨率"); Draw("试用显示"); Release();
            Screen.currentResolution=(1024,700); Frame(); Release();
            Must(!prefs.Testing && localScreen.Current.Same(localScreen.Safe) && prefs.Draft.Screen.Same(localScreen.Safe),"lost monitor");
            Draw("取消"); Release();
            Must(localScreen.Current.Same(localScreen.Safe) && File.ReadAllText(path)==original,"cancel after monitor loss");
            Screen.currentResolution=(1920,1080); Focus(true); Release();
            File.WriteAllText(path,original.Replace("1280","16").Replace("720","9"));
            var reboot=new SettingsSession(new PreferenceStore(DataFolder),localScreen);
            Must(reboot.Saved.Screen.Same(entry) && reboot.Mix.Master==53,"tiny window load");
            File.WriteAllText(path,"{\"version\":999}");
            reboot=new SettingsSession(new PreferenceStore(DataFolder),localScreen);
            Must(!reboot.Toggle() && !reboot.Mix.SfxMuted && File.ReadAllText(path)=="{\"version\":999}","future file preserved");
            Must(!Directory.GetFiles(DataFolder,"*.tmp.*").Any(),"temp residue");
            File.WriteAllText(path,"broken");
            reboot=new SettingsSession(new PreferenceStore(DataFolder),localScreen);
            Must(reboot.Saved.Screen.Same(entry) && File.ReadAllText(path)=="broken","damaged config startup");
            reboot.Begin(); reboot.Draft.Screen=new ScreenMode(1600,900,true);
            Must(!reboot.Save(Now) && reboot.Testing,"save must test");
            reboot.Check(Now+.1,true); reboot.Keep();
            Must(reboot.Save(Now+.2) && File.ReadAllText(Directory.GetFiles(DataFolder,"preferences.json.invalid.*").Single())=="broken","bad backup");
            Screen.SetResolution(1280,720,FullScreenMode.Windowed);
            reboot=new SettingsSession(new PreferenceStore(DataFolder),localScreen);
            Must(localScreen.Current.Same(new ScreenMode(1600,900,true)),"saved display reload");
            Screen.SetResolution(1280,720,FullScreenMode.Windowed);
        }
        void Binding()
        {
            string original=File.ReadAllText(keys.FilePath);
            controls.SetPaused(true); EnterPause(); Release(); Frame(K.DownArrow); Frame(K.Z); Release();
            GUI.drag=12; Draw(); Draw("按键"); Draw("调整按键"); Release();
            void Capture(K k)
            {
                Draw("普通攻击"); Release(); Must(bindings.Capturing,"capture not ready");
                Draw(raw:k); Release();
            }
            Draw("普通攻击"); Release(); Draw("取消录入"); Release();
            Capture(K.Escape);
            Must(!bindings.Capturing && bindings.IsOpen && prefs.Open,"esc closed too far");
            Capture(K.C); Must(bindings.Conflict,"missing choice");
            Frame(K.Z); Release();
            Must(!bindings.Conflict && File.ReadAllText(keys.FilePath)==original,"default choice cancels");
            Capture(K.C); Focus(false); Focus(true); Release();
            Must(!bindings.Conflict && keys.Profile.GetKey(A.BasicAttack)==K.X,"blur conflict");
            Capture(K.C); Draw("交换"); Release();
            Must(keys.Profile.GetKey(A.BasicAttack)==K.C && keys.Profile.GetKey(A.Jump)==K.X,"swap");
            Capture(K.Z); Frame(K.LeftArrow); Frame(K.Z); Release();
            Must(MenuKeys.Rescue(keys) && keys.Profile.GetKey(A.Interact)==K.None && keys.Profile.GetKey(A.BasicAttack)==K.Z,"overwrite");
            Frame(K.Escape); Release();
            Must(!bindings.IsOpen && prefs.Open && section==2 && selected==1,"return focus");
            Frame(K.Enter); Release(); Must(bindings.IsOpen,"rescue enter");
            Draw("恢复默认"); Release();
            Must(!MenuKeys.Rescue(keys) && File.ReadAllText(keys.FilePath)==original,"defaults");
            using (File.Open(keys.FilePath,FileMode.Open,FileAccess.Read,FileShare.None))
            {
                Capture(K.C); Draw("交换"); Release();
                Must(keys.Unsaved && keys.Profile.GetKey(A.BasicAttack)==K.C,"locked binding remains local");
                Draw("返回设置"); Release(); Draw("重试保存按键"); Release();
                Must(keys.Unsaved && prefs.Open && !Directory.GetFiles(DataFolder,"*.tmp.*").Any(),"failed retry");
                Frame(K.Escape); Release();
                Must(controls.Paused && prefs.Message.Contains("按键仅本局"),"lost unsaved warning");
                Frame(K.Z); Release(); Draw("按键"); Frame(K.DownArrow); Frame(K.DownArrow);
            }
            Must(File.ReadAllText(keys.FilePath)==original,"locked binding changed disk");
            Frame(K.Z); Release();
            Must(!keys.Unsaved && selected==1 && !bindings.IsOpen,"retry did not save");
            Frame(K.Escape); Release();
            Must(!prefs.Open && controls.Paused && pauseRow==1 && prefs.Mix.Master==80 &&
                 !File.Exists(Path.Combine(DataFolder,"preferences.json")),"audio cancel from pause");
            Must(new InputRouter(keys.Store).Profile.GetKey(A.BasicAttack)==K.C,"binding reload after cancel");
            File.WriteAllText(keys.FilePath,"bad");
            Must(new InputRouter(keys.Store).RecoveredFromInvalid && File.ReadAllText(keys.FilePath+".invalid")=="bad","invalid preserved");
            File.WriteAllText(keys.FilePath,"bad again");
            Must(new InputRouter(keys.Store).RecoveredFromInvalid && File.ReadAllText(keys.FilePath+".invalid")=="bad" &&
                 File.ReadAllText(Directory.GetFiles(DataFolder).Single(f=>Path.GetFileName(f).StartsWith("input.json.invalid.")))=="bad again","repeated bad binding recovery");
            Console.WriteLine("PASS keyboard, buttons, conflicts, rescue, pause, write lock, retry, reload");
        }
        BellRaid Raid=>((BellLink)typeof(CoopDuel).GetField("link",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(lobbyDuel)).Raid;
        void Join(bool host,string port)
        {
            SetAtlas(AtlasPage.Lobby); Draw(); Release();
            lobbySession.Open(host,host?"青雀":"暮钟","同行","127.0.0.1",port,"127.0.0.1");
            Must(lobbySession.Active,lobbySession.Message);
        }
        static void Room()
        {
            var free=new TcpListener(IPAddress.Loopback,0);
            free.Start(); string port=((IPEndPoint)free.LocalEndpoint).Port.ToString(); free.Stop();
            using var host=new M4Game("房主");
            using var guest=new M4Game("队友");
            host.Join(true,port); guest.Join(false,port);
            var h=host.lobbySession; var g=guest.lobbySession;
            void Until(Func<bool> done,string why)
            {
                for (int i=0; i<350 && !done(); i++) { guest.Frame(); host.Frame(); Thread.Sleep(1); }
                Must(done(),why+": "+h.Message+" / "+g.Message);
            }
            Until(()=>h.Joined && g.Joined,"join");
            guest.Draw("本机设置"); guest.Release(); guest.Frame(K.Enter);
            Must(!g.Ready && !guest.controls.Paused && guest.settingsOpen,"menu enter readied room");
            guest.Frame(K.Escape); guest.Release();
            Must(g.Joined && !guest.settingsOpen,"menu esc disconnected room");
            guest.Frame(K.Enter); host.Frame(K.Enter); Until(()=>h.CanStart && g.Ready,"ready");
            host.Frame(K.Enter,K.LeftShift); Until(()=>h.Fighting && g.Fighting,"start");
            guest.Release(); host.Release();
            guest.keys.Assign(A.BasicAttack,K.F1); guest.Release();
            // A shielded boss cannot be swung at. Observe the host's actual input mask.
            void FreshAttack()
            {
                guest.Frame(K.F1);
                for (int i=0;i<120 && (host.Raid.Team[1].Input & BellRaid.Slash)==0;i++)
                { guest.Frame(K.None,K.F1); host.Frame(); Thread.Sleep(1); }
                Must((host.Raid.Team[1].Input & BellRaid.Slash)!=0,"attack not received");
            }
            FreshAttack();
            Must(!guest.settingsOpen,"shortcut stole F1");
            var fallback=guest.AtlasShortcut(K.F1);
            guest.Frame(fallback,K.LeftArrow); guest.Release();
            Must(guest.settingsOpen && g.Fighting,"fallback settings");
            int t=host.Raid.Time;
            for (int i=0;i<45;i++) { guest.Frame(K.None,K.F1); host.Frame(); Thread.Sleep(1); }
            Must(host.Raid.Time>t+90 && guest.Raid.Time>t && host.Raid.Team[1].Input==0 && host.Raid.Team[1].Swing==0,
                 "guest overlay leaked attacks or stopped snapshots");
            guest.Focus(false); t=host.Raid.Time;
            for (int i=0;i<15;i++) { guest.Frame(K.Escape,K.F1); host.Frame(); Thread.Sleep(1); }
            Must(g.Fighting && host.Raid.Time>t && guest.settingsOpen,"blur interrupted team");
            guest.Focus(true); guest.Release(); guest.Frame(K.Escape,K.F1);
            for (int i=0;i<10;i++) { guest.Frame(K.None,K.F1); host.Frame(); }
            Must(!guest.settingsOpen && g.Fighting && host.Raid.Team[1].Input==0,"held attack after close");
            guest.Release(); FreshAttack();
            host.Draw("本机设置"); host.Release(); t=host.Raid.Time;
            for (int i=0;i<20;i++) { guest.Frame(); host.Frame(K.None,K.X); Thread.Sleep(1); }
            Must(host.settingsOpen && h.Fighting && host.Raid.Time>t && host.Raid.Team[0].Input==0,"host overlay paused team");
            host.Frame(K.Escape); host.Release();
            Must(!host.settingsOpen && h.Fighting,"host esc left fight");
            Console.WriteLine("PASS loopback lobby and 120 Hz duel: host+guest settings, focus, fallback shortcut, neutral input");
        }
    }
}
