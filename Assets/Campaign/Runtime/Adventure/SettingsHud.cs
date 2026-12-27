using System;
using System.Collections.Generic;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed class LocalScreen : ISettingsScreen
    {
        internal readonly List<ScreenMode> Sizes=new List<ScreenMode>();
        int width,height;
        internal void Scan()
        {
            var primary=Screen.currentResolution;
            width=Math.Max(1,primary.width); height=Math.Max(1,primary.height);
            Sizes.Clear();
            foreach (int w in new[]{960,1280,1600,1920})
            {
                var mode=new ScreenMode(w,w*9/16);
                if (Fits(mode)) Sizes.Add(mode);
            }
            if (Sizes.Count==0) Sizes.Add(Safe);
        }
        public ScreenMode Current => new ScreenMode(Screen.width,Screen.height,Screen.fullScreen);
        public ScreenMode Safe
        {
            get
            {
                int n=Math.Max(1,Math.Min(80,Math.Min((width-32)/16,(height-90)/9)));
                return new ScreenMode(n*16,n*9);
            }
        }
        public bool Fits(ScreenMode m) => m.W>=16 && m.H>=9 && m.W<=width-(m.Full?0:32) && m.H<=height-(m.Full?0:90);
        public void Apply(ScreenMode m) => Screen.SetResolution(m.W,m.H,m.Full?FullScreenMode.FullScreenWindow:FullScreenMode.Windowed);
    }

    public sealed partial class M4Game
    {
        SettingsSession prefs;
        LocalScreen localScreen;
        bool settingsOpen => prefs!=null && prefs.Open;
        bool release,danger,keep,openKeys;
        int section,selected,pauseRow;
        double infoUntil;
        static double Now => Time.realtimeSinceStartupAsDouble;
        void SyncSound() => sounds.Sync(game.SceneScore,prefs.Mix,controls.Paused,focused);
        void InitPreferences()
        {
            localScreen=new LocalScreen(); localScreen.Scan();
            prefs=new SettingsSession(new PreferenceStore(DataFolder),localScreen);
            keys.Changed+=Fence;
            if (prefs.Message.Length>0) { game.Message=prefs.Message; infoUntil=Now+5; }
        }
        void Fence()
        {
            release=true; clearPointer=true; world?.Freeze(); controls.Flush();
        }
        // The GUI control is released on the next IMGUI pass, never inside Update.
        bool clearPointer;
        void FocusPreferences(bool on)
        {
            Fence();
            if (!on) { prefs.Check(Now,false); bindings.LostFocus(); }
            SyncSound();
        }
        void EnterPause() { pauseRow=0; danger=false; Fence(); }
        void ToggleSfx()
        {
            bool good=prefs.Toggle();
            if (!settingsOpen) { infoUntil=Now+3; if (!good) game.Message=prefs.Message; }
            if (!good) game.Sound("UiError");
            SyncSound();
        }
        void OpenPreferences()
        {
            if (game.Pending || settingsOpen) return;
            localScreen.Scan(); prefs.Begin(); selected=section=0; Fence(); game.Sound("UiConfirm");
        }
        void FinishSettings(bool save)
        {
            keep=false;
            if (!save) prefs.Cancel();
            else if (!prefs.Save(Now)) { if (!prefs.Testing) game.Sound("UiError"); Fence(); SyncSound(); return; }
            game.Sound("StopPreview"); game.Sound(save?"Saved":"UiCancel");
            Fence(); SyncSound();
        }
        void PausePick(int i)
        {
            pauseRow=i;
            if (danger)
            {
                danger=false; pauseRow=3;
                if (i==1)
                {
                    if (game.InRoom && !game.Pending && !game.Cleared) { game.Leave(); controls.SetPaused(false); DrawStage(); }
                    else if (game.InRoom || game.Pending) { game.Sound("UiError"); }
                    else if (game.Service.SaveNow(out game.Message)) Application.Quit();
                    else { game.Sound("UiError"); controls.SetPaused(false); }
                }
            }
            else if (i==0) { controls.SetPaused(false); game.Sound("UiCancel"); }
            else if (i==1) OpenPreferences();
            else if (i==2) ToggleSfx();
            else { danger=true; pauseRow=0; }
            Fence();
        }
        int PauseCount => danger?2:game.Cleared || game.Pending ? 3:4;
        string NavHelp => MenuKeys.Rescue(keys)?"导航未绑定 · 方向键 / Enter / Esc":$"{Key(MoveUp)} {Key(MoveDown)} 选择    {Key(Interact)} 确认    {Key(Pause)} 返回";
        void PauseHud()
        {
            Panel(363,107,554,506);
            Label(406,128,470,danger ? (game.InRoom?"撤回南门？":"保存并退出？"):"旅程暂停",title);
            string[] items=danger ? new[]{"取消","确认"} : new[]{"继续","游戏设置",prefs.Mix.SfxMuted?"打开音效":"关闭音效",game.InRoom?"撤回南门":"保存并退出"};
            for (int i=0;i<PauseCount;i++) if (Button(406,196+i*63,468,items[i],i==pauseRow)) { PausePick(i); return; }
            Label(406,458,472,danger && game.InRoom ? "本房未结算的收获会放弃，已保存的进度保留。" : prefs.Message,small,62);
            Label(406,535,480,NavHelp,small);
        }
        bool PreferencesFrame()
        {
            if (!focused) return true;
            if (prefs.Testing)
            {
                prefs.Check(Now,true);
                if (!prefs.Testing) { Fence(); return true; }
            }
            if (release) { release=MenuKeys.Held(); return true; }
            if (bindings.IsOpen) { bindings.Navigate(); return true; }
            if (openKeys) { openKeys=false; Fence(); return true; }
            if (!settingsOpen && !controls.Paused) return false;
            var key=MenuKeys.Read(keys);
            int d=key==MoveUp || key==MoveLeft ? -1:key==MoveDown || key==MoveRight ? 1:0;
            if (!settingsOpen)
            {
                if (key==Pause) PausePick(0);
                else if (key==Interact) PausePick(pauseRow);
                else if (!danger && key==Mute) ToggleSfx();
                else pauseRow=(pauseRow+PauseCount+d)%PauseCount;
            }
            else if (prefs.Testing)
            {
                if (key==Pause || key==Interact) ConfirmScreen(key==Interact && keep);
                else if (d!=0) keep=!keep;
            }
            else if (key==Pause) FinishSettings(false);
            else if (key==Interact) Pick(selected);
            else if (key==MoveDown || key==MoveUp) selected=(selected+Rows+d)%Rows;
            else if (d!=0) Adjust(selected,d);
            else if (key==Mute && section==0) ToggleSfx();
            return true;
        }
        void ConfirmScreen(bool accept)
        {
            prefs.Check(Now,focused);
            if (accept) prefs.Keep(); else prefs.Revert();
            keep=false; Fence();
        }
        int Rows => section==0?11:section==1?7:4;
        void SettingsHud()
        {
            Panel(140,24,1000,672);
            Label(180,43,236,"游戏设置",title);
            if (prefs.Testing)
            {
                Label(270,190,760,"保留此显示模式？  "+prefs.Draft.Screen,title);
                Label(270,271,760,$"{Math.Max(0,Math.Ceiling(prefs.Deadline-Now))} 秒后自动还原。保留后还需保存设置。");
                if (Button(278,362,334,"还原",!keep)) { ConfirmScreen(false); return; }
                if (prefs.Ready && Button(651,362,334,"保留",keep)) ConfirmScreen(true);
                return;
            }
            var tabs=new[]{"声音","显示","按键"};
            for (int i=0;i<3;i++) if (Button(447+i*219,41,210,(selected==0 && section==i?"›  ":"")+tabs[i],section==i))
            { section=i; selected=0; return; }
            if (section==0)
            {
                ref var a=ref prefs.Draft.Sound;
                void Slider(int i,string name,ref int value)
                {
                    int y=109+(i-1)*62;
                    Label(188,y,210,name+"   "+value,selected==i?small:body);
                    if (Button(425,y,72,"−",i==selected)) { selected=i; Adjust(i,-1); SyncSound(); }
                    int n=(int)Math.Round(GUI.HorizontalSlider(new Rect(525,y+17,454,28),value,0,100));
                    if (n!=value) { selected=i; value=n; SyncSound(); }
                    if (Button(1005,y,72,"+",i==selected)) { selected=i; Adjust(i,1); SyncSound(); }
                }
                Slider(1,"总音量",ref a.Master); Slider(2,"音乐",ref a.Music); Slider(3,"音效",ref a.Sfx);
                string State(bool on) => on?"静音":"开启";
                if (Button(185,309,285,"总声音  ·  "+State(a.Muted),selected==4)) Pick(4);
                if (Button(492,309,285,"音乐  ·  "+State(a.MusicMuted),selected==5)) Pick(5);
                if (Button(800,309,285,"音效  ·  "+State(a.SfxMuted),selected==6)) Pick(6);
                if (Button(185,379,285,"试听音效",selected==7)) Pick(7);
                Label(496,381,589,a.Muted ? "当前总静音，保留两轨音量。":Key(Mute)+"  仅切换音效，音乐可单独关闭。",small);
            }
            else if (section==1)
            {
                var m=prefs.Draft.Screen;
                if (Button(187,136,892,$"游戏分辨率     ‹   {m.W} × {m.H}   ›",selected==1)) Pick(1);
                if (Button(187,206,892,m.Full?"显示模式     ‹   无边框全屏   ›":"显示模式     ‹   窗口   ›",selected==2)) Pick(2);
                if (Button(187,276,892,"试用显示  ·  15 秒后自动还原",selected==3)) { Pick(3); return; }
                Label(189,355,885,"当前显示   "+localScreen.Current,small);
            }
            else
            {
                Label(188,154,862,"按键修改单独即时保存。取消声音和显示不影响改键。");
                if (Button(188,254,890,"调整按键与恢复默认",selected==1)) { Pick(1); return; }
            }
            Label(185,443,907,prefs.Message,small,65);
            if (section!=2 && Button(185,530,285,"恢复本页默认",selected==Rows-3)) Pick(Rows-3);
            if (Button(492,530,285,"保存并返回",selected==Rows-2)) { Pick(Rows-2); return; }
            if (Button(800,530,285,"取消",selected==Rows-1)) { Pick(Rows-1); return; }
            Label(185,607,914,NavHelp+"      左右切页签 / 调整选项",small);
        }
        void Pick(int row)
        {
            selected=row;
            if (row==Rows-1) FinishSettings(false);
            else if (row==Rows-2) FinishSettings(true);
            else if (row==0) { section=(section+1)%3; selected=0; }
            else if (section==2) { bindings.OpenSettings(); openKeys=true; Fence(); }
            else if (row==Rows-3)
            {
                if (section==0) prefs.Draft.Sound=AudioPrefs.Default;
                else prefs.Draft.Screen=localScreen.Safe;
            }
            else if (section==0 && row==7) game.Sound("UiPreview");
            else if (section==1 && row==3) { keep=false; prefs.Test(Now); Fence(); }
            else Adjust(row,1);
            SyncSound();
        }
        void Adjust(int row,int d)
        {
            if (row==0) { section=(section+3+d)%3; return; }
            if (section==1)
            {
                var screen=prefs.Draft.Screen;
                if (row==1)
                {
                    var modes=localScreen.Sizes;
                    int i=modes.FindIndex(x=>x.W==screen.W && x.H==screen.H);
                    var size=modes[(i+d+modes.Count)%modes.Count];
                    prefs.Draft.Screen=new ScreenMode(size.W,size.H,screen.Full);
                }
                else if (row==2) prefs.Draft.Screen=new ScreenMode(screen.W,screen.H,!screen.Full);
                return;
            }
            if (section!=0) return;
            int Slide(int v) => Math.Max(0,Math.Min(100,v+d*5));
            ref var a=ref prefs.Draft.Sound;
            switch(row)
            {
                case 1: a.Master=Slide(a.Master); break;
                case 2: a.Music=Slide(a.Music); break;
                case 3: a.Sfx=Slide(a.Sfx); break;
                case 4: a.Muted=!a.Muted; break;
                case 5: a.MusicMuted=!a.MusicMuted; break;
                case 6: a.SfxMuted=!a.SfxMuted; break;
            }
        }
    }
}
