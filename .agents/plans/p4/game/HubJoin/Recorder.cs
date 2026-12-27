// Device boundary for the managed tests. Only linked into the offline replay assembly.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.Combat;
using Capture;

namespace Capture
{
    struct Color { public Color(float r,float g,float b) {} }
    struct Color32
    {
        public Color32(int r,int g,int b,int a) {}
        public static implicit operator Color(Color32 c) => default;
    }
    struct Rect
    {
        public readonly float x,y,width,height;
        public Rect(float x,float y,float w,float h){ this.x=x; this.y=y; width=w; height=h; }
        public bool Contains(int pointer) => false;
        public bool Crosses(Rect r) => r.x<x+width && x<r.x+r.width && r.y<y+height && y<r.y+r.height;
    }
    enum TextAnchor { MiddleLeft, MiddleCenter }
    enum TextClipping { Clip }
    enum ScaleMode { ScaleToFit }
    enum EventType { Repaint }
    class Event
    {
        internal static readonly Event current=new Event();
        internal int mousePosition,button;
        internal bool isMouse;
        internal EventType type;
    }
    class GUIContent
    {
        internal static readonly GUIContent none=new GUIContent("");
        internal string text;
        internal GUIContent(string label) { text=label; }
    }
    class GUIStyle
    {
        internal GUIStyle(GUIStyle source=null) {}
        internal static readonly GUIStyle none=new GUIStyle();
        internal TextAnchor alignment;
        internal TextClipping clipping;
        internal GUIStyle normal => this;
        internal bool richText,wordWrap;
        internal int fontSize;
        internal Color textColor;
        internal (float x,float y) CalcSize(GUIContent c) => (fontSize*c.text.Length,fontSize);
    }
    static class GUI
    {
        internal static readonly List<string> Labels=new List<string>();
        internal static readonly List<Rect> Tabs=new List<Rect>();
        internal static Color backgroundColor;
        internal static string click;
        internal static void BeginGroup(Rect area) {}
        internal static void EndGroup() {}
        internal static void FocusControl(string name) {}
        internal static void DrawTexture(Rect area,bool content,ScaleMode mode) {}
        internal static void Label(Rect area,GUIContent text,GUIStyle style) => Labels.Add(text.text);
        internal static bool Button(Rect area,GUIContent content,GUIStyle style) => false;
        internal static bool Button(Rect area,string text,GUIStyle style)
        {
            if (area.x<0 || area.y<132 || area.x+area.width>314 || area.y+area.height>660 || Tabs.Any(r=>r.Crosses(area)))
                throw new Exception("sidebar layout: "+text);
            Tabs.Add(area);
            return Hit(text);
        }
        internal static bool Hit(string text)
        {
            Labels.Add(text);
            if (click==null || !text.StartsWith(click,StringComparison.Ordinal)) return false;
            click=null; return true;
        }
    }
    static class Time { internal const float unscaledDeltaTime=1f/60; }
    class Texture2D { internal static int Owned; public static implicit operator bool(Texture2D t) => t!=null; }
    static class ImageStore { internal static void Release(Texture2D t) => Texture2D.Owned--; }
    static class Debug { internal static void LogWarning(string message) {} }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class RecordedHub
    {
        internal static readonly HashSet<InputKey> Down=new HashSet<InputKey>(),Held=new HashSet<InputKey>();
        internal static string Composition="";
        internal static byte[] Mask(string name) => File.ReadAllBytes("Assets/Resources/TownV02/"+name+".bytes");
        static readonly Color Gold=default, Ivory=default, Jade=default, Ink=default, ForgeMuted=default, ForgeRose=default;
        readonly GUIStyle button=new GUIStyle(),title=new GUIStyle(),small=new GUIStyle(),body=new GUIStyle();
        GUIStyle Style(int size,Color color)=>new GUIStyle {fontSize=size};
        void Panel(float x,float y,float w,float h) {}
        void TrialLine(int x,int y,int w,int h,Color color) {}
        bool Button(int x,int y,int w,string text,bool selected=false) => GUI.Hit(text);
        void Label(int x,int y,int w,string text,GUIStyle style=null,int h=42) => GUI.Labels.Add(text);
        void ForgeFill(Rect area,Color color) {}
        void ForgeTile(string key,int x,int y,int size) {}
        bool Portrait()=>false;
        string Key(InputActionId action)=>keys.KeyLabel(action);
        JourneyTips Tactics=>new JourneyTips(game.P.classId,keys.Profile);
        string ReportCause(string attack)=>attack;
        readonly BattleReport battleReport=new BattleReport();
        readonly PreviewCanvas canvas=new PreviewCanvas();
        readonly Campaign game;
        readonly CombatConfig config;
        readonly CampaignControls controls;
        readonly WorldDriver world;
        readonly InputRouter keys;
        string RosterName=>game.P.classId;
        string BountyTitle=>"";
        string StoryLine=>"";
        int page,tab,bountyRegion;
        bool focused=true,release,settingsOpen,openKeys,openingExpedition;
        bool HasExpedition=true;
        (bool IsOpen,int dummy) bindings;
        enum RosterForm { Browse, Edit }
        RosterForm rosterForm;
        int rosterCursor;
        bool rosterFocusField,rosterConfirm;
        string rosterDraft,rosterNote;
        GuidePath guidePath;
        double guideX,guideY,Now=10;
        bool guideBridge;
        byte[] guideMask;
        string guideDestination;
        bool MapSiteVisible(string id)=>id=="south_ring" ? world.SouthRingOpen : game.LandmarkVisible(id);
        bool ResidentClick()=>false;
        void DrawGuide(Rect a) {} void DrawRoster(Rect a) {} void DrawWardrobe(Rect a) {}
        void DrawResidents(Rect a) {} void DrawCodex(Rect a) {} void DrawBounty(Rect a) {}
        void DrawForge(Rect a) {} void DrawStory(Rect a) {} void DrawSaves(Rect a) {}
        void DrawSword(Rect a) {} void DrawSummon(Rect a) {} void DrawLobby(Rect a) {}
        void DrawEchoHunt() {} void CloseWardrobe() {} void OpenLobbySettings() {} void OpenPreferences() {}
        void TickSword(float dt) {} void TickSummon(float dt) {} void TickLobby(bool input) {}
        void StopExpedition() {} void CloseLobby() {} void EchoBoardKeys() {} void QuayHud() {}
        void EnterPause() {} void HuntResult() {} void DrawStage() => world.Sync();
        void Confirm(){ game.Confirm(); controls.Flush(); DrawStage(); }
        void Fence(){ release=true; world.Freeze(); controls.Flush(); }
        void FocusPreferences(bool on)=>Fence();
        bool PreferencesFrame()=>!focused || release || bindings.IsOpen || settingsOpen || controls.Paused;

        RecordedHub(string job)
        {
            config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
            game=new Campaign(config,Path.GetFullPath(job+".json"),job);
            keys=new InputRouter(new InputSettingsStore(Path.GetFullPath(job+".input.json")));
            controls=new CampaignControls(game,keys);
            world=controls.OpenWorld(Mask("broken"),Mask("repaired"));
            canvas.LoadStyle(Environment.CurrentDirectory);
        }
        static void Main(){ foreach(string job in new[]{"swordsman","summoner"}) new RecordedHub(job).Play(); }
        int checks;
        void Check(bool ok,string detail)
        {
            if (!ok) throw new Exception($"{game.P.classId} {detail}, page={atlas}, tab={tab}, text={string.Join('|',GUI.Labels)}");
            checks++;
        }
        string Draw(string click=null)
        {
            GUI.Labels.Clear(); GUI.Tabs.Clear(); GUI.click=click;
            if (atlas!=AtlasPage.Closed) DrawAtlas();
            else if (game.Defeated||game.Cleared||game.Pending) ResultMenu();
            else if (tab==4) JournalPanel();
            else TownHud();
            Check(GUI.click==null,"missing click: "+click);
            release=false;
            return string.Join('|',GUI.Labels);
        }
        bool KeyPress(InputKey key)
        {
            release=false; Down.Add(key);
            bool handled=TickAtlas();
            if (!handled && tab!=0) { world.Frame(16,false); SyncPanel(); }
            Down.Clear();
            return handled;
        }
        void Street()=>Check(atlas==AtlasPage.Closed && tab==0 && world.Panel==0 && game.Walking,"back to town");
        void MenuTest()
        {
            Draw("冒险册");
            string summary=Draw();
            Check(atlas==AtlasPage.Guide && GUI.Tabs.Count==(game.Summoner?20:21),"tab count");
            Check(summary.Contains("双人大厅") && summary.Contains("召唤试炼") && summary.Contains("剑技道场")!=game.Summoner,"role gates");
            foreach(var item in HubTabs.Where(t=>t.Draw!=null))
            {
                Draw(item.Name);
                Check(atlas==item.Id,"sidebar "+item.Name);
                Draw();
                Check(GUI.Labels.Count>GUI.Tabs.Count+4,"empty "+item.Name);
                KeyPress(InputKey.Escape); Street();
                Check(KeyPress(item.Key) && atlas==item.Id,"shortcut "+item.Key);
                Draw(); Draw("返回街上"); Street(); Draw("冒险册");
            }
            Draw("双人大厅"); Check(atlas==AtlasPage.Lobby,"lobby");
            Draw("召唤试炼"); Check(atlas==AtlasPage.Summon,"summon");
            if (!game.Summoner) { Draw("剑技道场"); Check(atlas==AtlasPage.Sword,"sword"); }
            Draw("技能"); Check(tab==3 && world.Panel==3,"skill footer");
            Check(!KeyPress(InputKey.J) && tab==3,"skill field consumed J");
            KeyPress(InputKey.Escape); Street();
            Draw("冒险册"); Draw("任务");
            Check(tab==4 && Draw().Contains("追踪此项"),"journal footer");
            Check(!KeyPress(InputKey.K) && tab==4,"journal consumed K");
            KeyPress(InputKey.Z); Street();
            Check(game.HasJournalPin && Draw().Contains("追踪"),"pin to street");
            Draw("街区图"); Check(tab==5 && Draw().Contains("金线") && guidePath.Points.Count>0,"walking route");
            KeyPress(InputKey.Escape); Street();
            Draw("取消追踪"); Check(!game.HasJournalPin,"route cancellation");
            KeyPress(InputKey.J); Check(tab==4,"journal shortcut"); KeyPress(InputKey.Escape); Street();
            KeyPress(InputKey.K); Check(tab==3,"skills shortcut"); KeyPress(InputKey.Escape); Street();
            KeyPress(InputKey.F2); Check(atlas==AtlasPage.Roster,"F2"); Draw("返回街上");
            KeyPress(InputKey.F3); Check(atlas==AtlasPage.Lobby,"F3"); Draw("返回街上");
            if (game.Summoner)
            {
                HasExpedition=false;
                Check(!KeyPress(InputKey.F3),"no lobby without expedition");
                Draw("冒险册"); Check(!Draw().Contains("双人大厅"),"unavailable lobby");
                Draw("返回街上"); HasExpedition=true;
            }
        }
        void Play()
        {
            Check(game.Service.TryCommitAtomic(p=>{p.gold+=1000; return null;},out string why),why);
            MenuTest();
            CheckKeys(); ShopTest(); Scenery(); Fight();
            Console.WriteLine($"{game.P.classId}: {checks} checks; menu roles, all shortcuts + collisions, journal route, gear -> bag, purchase, 5 scenes, save/reload/failure, battle return");
        }
        void CheckKeys()
        {
            Composition="输入中";
            Check(!KeyPress(InputKey.B),"IME"); Composition="";
            bindings.IsOpen=true; Check(!KeyPress(InputKey.P),"rebinding"); bindings.IsOpen=false;
            controls.SetPaused(true); Check(!KeyPress(InputKey.L),"paused"); controls.SetPaused(false);
            Down.Add(InputKey.Escape); Check(!KeyPress(InputKey.O),"pause priority");
            foreach (var item in HubTabs.Where(t=>t.Key!=InputKey.None))
            {
                Check(keys.Assign(InputActionId.Tidehart,item.Key).Changed,"bind "+item.Key);
                Check(!KeyPress(item.Key),"stolen binding: "+item.Key);
                Draw("冒险册"); Check(!Draw().Contains(item.Name+"  "+item.Key),"stale key hint");
                Draw(item.Name); Check(atlas==item.Id || item.Id==AtlasPage.HubJournal && tab==4 || item.Id==AtlasPage.HubSkills && tab==3,"mouse fallback");
                KeyPress(InputKey.Escape); Street();
            }
            keys.Assign(InputActionId.Tidehart,InputKey.F3);
            Check(!KeyPress(InputKey.F3) && KeyPress(InputKey.F7) && atlas==AtlasPage.Lobby,"fallback lobby");
            Draw("返回街上"); keys.RestoreDefaults();
            KeyPress(InputKey.P); Draw(); KeyPress(InputKey.DownArrow);
            string id=characterItems[characterCursor-1]; KeyPress(InputKey.Z);
            Check(atlas==AtlasPage.HubItems && bag.Selected.Gear.instanceId==id,"bag instance");
            KeyPress(InputKey.Escape); Street();
        }
        void ShopTest()
        {
            KeyPress(InputKey.B); Draw(); long gold=game.P.gold;
            long price=shop.Selected.Unit;
            KeyPress(InputKey.Z); Check(shop.Reviewing && game.P.gold==gold,"shop quote");
            KeyPress(InputKey.Escape); Check(!shop.Reviewing && game.P.gold==gold,"review back");
            KeyPress(InputKey.Z); OnApplicationFocus(false); Street();
            Check(shop==null && game.P.gold==gold && !KeyPress(InputKey.T),"unfocused");
            OnApplicationFocus(true); KeyPress(InputKey.B); Draw(); KeyPress(InputKey.Z); KeyPress(InputKey.Z);
            Check(game.P.gold==gold-price && !shop.Reviewing,"one debit");
            Check(new Campaign(config,game.Service.StorageDescription,game.P.classId).P.gold==gold-price,"persist");
            Draw("交易"); Draw(); Check(tradeDesk!=null && tradeSeat==null,"solo trade");
            Draw("邮箱"); Check(tradeDesk==null && Draw().Contains("拍卖来信"),"quote cleanup");
            Draw("返回街上"); Street();
        }
        void Scenery()
        {
            string path="town-style-v1.txt", old=ProfileCodec.Encode(game.P);
            Draw("城镇风格"); KeyPress(InputKey.LeftArrow);
            Check(canvas.PreviewStyle==4 && canvas.CurrentStyle==0,"preview");
            Draw("取消"); Check(Texture2D.Owned==0 && canvas.PreviewStyle==0,"cancel preview");
            for(int i=1;i<=4;i++)
            {
                Draw("城镇风格"); KeyPress(InputKey.RightArrow); Draw(); KeyPress(InputKey.Z); Street();
                var reload=new PreviewCanvas(); reload.LoadStyle(Environment.CurrentDirectory);
                Check(canvas.CurrentStyle==i && reload.CurrentStyle==i && Texture2D.Owned==2,"style persisted "+i);
                reload.ReleasePreviews(true);
            }
            Draw("城镇风格"); Draw("上一款");
            using(File.Open(path,FileMode.Open,FileAccess.Read,FileShare.None)) Draw("使用并返回");
            Check(atlas==TownStylePage && styleNotice!=null && canvas.CurrentStyle==4 && new TownStyle(Environment.CurrentDirectory).Applied==4,"write rollback");
            Draw("还原原貌"); Street();
            Check(canvas.CurrentStyle==0 && File.ReadAllText(path)=="base" && Texture2D.Owned==0,"restore");
            canvas.missing=TownStyle.Resource(1);
            Draw("城镇风格"); Draw("下一款"); Draw("使用并返回");
            Check(!canvas.StyleReady && canvas.CurrentStyle==0 && File.ReadAllText(path)=="base","missing texture");
            KeyPress(InputKey.Escape); Street();
            Check(old==ProfileCodec.Encode(game.P) && !Directory.EnumerateFiles(".",path+".*.tmp").Any(),"style isolation");
        }
        void Fight()
        {
            game.Confirm(); world.Sync();
            Check(game.Running && !KeyPress(InputKey.B),"battle shortcut");
            for(int i=0;game.Running && i<50000;i++) game.Tick(default);
            Check(game.Defeated && Draw().Contains("挑战失败"),"battle failure");
            Draw(Key(InputActionId.Interact)); Street();
        }
    }

    internal sealed partial class PreviewCanvas
    {
        readonly Texture2D[] maps={new Texture2D()};
        internal string missing;
        Texture2D Load(string path,int w,int h)
        {
            if (path==missing) throw new IOException(path);
            byte[] data=RecordedHub.Mask(path);
            if (data[0]!=137 || data[16]*16777216+data[17]*65536+data[18]*256+data[19]!=w ||
                data[20]*16777216+data[21]*65536+data[22]*256+data[23]!=h) throw new Exception(path);
            Texture2D.Owned++;
            return new Texture2D();
        }
        internal void Overview(WorldDriver world,bool preview=false)
        {
            if (!StyleBase(preview)) throw new Exception("missing base");
        }
        internal void OverviewRing(int x,int y) {}
    }
}
