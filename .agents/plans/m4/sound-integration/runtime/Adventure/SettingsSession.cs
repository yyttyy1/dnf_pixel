using System;

namespace DnfPixel.Adventure
{
    internal interface ISettingsScreen
    {
        ScreenMode Current { get; }
        ScreenMode Safe { get; }
        bool Fits(ScreenMode mode);
        void Apply(ScreenMode mode);
    }

    internal sealed class SettingsSession
    {
        readonly PreferenceStore store;
        readonly ISettingsScreen display;
        internal Preferences Saved { get; private set; }
        internal Preferences Draft;
        internal string Message;
        internal bool Open, Testing, Ready;
        internal double Deadline;
        internal AudioPrefs Mix => Open ? Draft.Sound : Saved.Sound;
        ScreenMode entry,last,confirmed;
        bool tried;

        internal SettingsSession(PreferenceStore store,ISettingsScreen display)
        {
            this.store=store; this.display=display;
            var loaded=store.Load(display.Safe,out Message);
            if (!display.Fits(loaded.Screen))
            { loaded.Screen=display.Safe; Message="原显示模式不可用，已退回安全窗口。"; }
            Saved=Draft=loaded;
            Apply(loaded.Screen);
        }
        void Apply(ScreenMode mode)
        {
            if (!display.Fits(mode)) { mode=display.Safe; Message="显示模式不可用，已退回安全窗口。"; }
            if (!mode.Same(display.Current)) display.Apply(mode);
        }
        internal void Begin()
        {
            Open=true; Draft=Saved; entry=display.Current; confirmed=Saved.Screen;
            tried=Testing=Ready=false;
        }
        internal void Test(double now)
        {
            if (!display.Fits(Draft.Screen)) { Message="请选择能在当前屏幕显示的尺寸。"; return; }
            last=display.Current; Testing=true; Ready=false; Deadline=now+15;
            Apply(Draft.Screen);
        }
        internal void Check(double now,bool focused)
        {
            if (!Testing) return;
            bool match=Draft.Screen.Same(display.Current) && display.Fits(Draft.Screen);
            if (!focused || now>=Deadline || (!match && (Ready || now>=Deadline-13))) Revert();
            else if (match) Ready=true;
        }
        internal void Keep()
        {
            if (!Testing || !Ready || !Draft.Screen.Same(display.Current)) return;
            Testing=Ready=false; confirmed=Draft.Screen; tried=true; Message="已保留试用，请保存后再退出。";
        }
        internal void Revert()
        {
            if (!Testing) return;
            Testing=Ready=false; Draft.Screen=confirmed; Message="本次显示试用已还原。";
            Apply(last);
        }
        internal void Cancel()
        {
            Draft=Saved; Open=Testing=Ready=false; Message="已取消音画修改。";
            if (tried || !display.Current.Same(entry)) Apply(entry);
        }
        internal bool Save(double now)
        {
            if (Testing) return false;
            if (!Draft.Screen.Same(confirmed) || (tried && (!confirmed.Same(display.Current) || !display.Fits(confirmed))))
            { Test(now); return false; }
            if (!store.Save(Draft,out Message))
            { Draft=Saved; confirmed=Saved.Screen; tried=false; Apply(entry); return false; }
            Saved=Draft; Open=false; return true;
        }
        internal bool Toggle()
        {
            if (Open) { Draft.Sound.SfxMuted=!Draft.Sound.SfxMuted; return true; }
            var next=Saved; next.Sound.SfxMuted=!next.Sound.SfxMuted;
            if (!store.Save(next,out Message)) return false;
            Saved=Draft=next; Message=next.Sound.SfxMuted?"音效已关":next.Sound.Muted?"音效已开，当前总静音":"音效已开";
            return true;
        }
    }
}
