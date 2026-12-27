// Mono replay: actual M4Game wardrobe partial, atlas JSON, UI actions and file operations.
// Only the Unity draw calls and the surrounding campaign are simulated.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using UnityEngine;

namespace DnfPixel.Progression
{
    class Profile
    {
        public string classId="swordsman", itemId="worn_sword", weapon="instance";
    }
    static class CombatBuildFactory
    {
        public static Profile ActivePreset(Profile p) => p;
        public static Profile Find(Profile p,string id) => p;
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        public bool Fail;
        public int Equipped;
        public void Outfit(int look,Action save=null)
        {
            if(Fail) throw new IOException();
            save?.Invoke(); Equipped=look;
        }
        void ReleaseUnused(int look) { }
        Texture2D HeroPage(int look,int page) => new Texture2D { width=2048, height=page==0 ? 1152 : 1536 };
    }
    static class BattleHeroArt { public static int Outfit; }

    public sealed partial class M4Game
    {
        class Session
        {
            public Progression.Profile P = new Progression.Profile();
            public string Message;
            public int Look;
            public bool InRoom, Pending, Active;
            public Session Trail => this;
        }
        Session game=new Session(),world=new Session();
        TownCanvas canvas=new TownCanvas();
        enum AtlasPage { Wardrobe }
        void SetAtlas(AtlasPage page) { }
        string RosterName="同行者",RosterId="default",pressed;
        string RosterSavePath() => Path.GetFullPath(RosterId=="default" ? "save.json" : "Characters/"+RosterId+"/save.json");
        int body,title,small;
        HashSet<string> visible = new HashSet<string>();
        void Label(int x,int y,int w,string text,int style,int h=42) { }
        void Panel(int x,int y,int w,int h) { }
        bool Button(int x,int y,int w,string text,bool selected=false)
        {
            visible.Add(text.Trim());
            return GUI.enabled && text.Trim()==pressed;
        }
        void Click(string label=null)
        {
            pressed=label; visible.Clear(); Time.frameCount++; GUI.calls=0;
            DrawWardrobe(new Rect());
            Require(label==null || visible.Contains(label),"missing button: "+label);
            Require(GUI.calls>0,"empty mirror: "+wardrobeNotice);
        }
        static void Require(bool condition,string message) { if(!condition) throw new Exception(message); }
        static void Reject(Action save)
        {
            try { save(); }
            catch(IOException) { return; }
            catch(UnauthorizedAccessException) { return; }
            catch(InvalidOperationException) { return; }
            throw new Exception("Expected rejected write");
        }

        void TestMirror()
        {
            Click();
            Require(!visible.Contains("跑步") && !visible.Contains("后一帧"),"player controls");
            int before=mirror.FrameIndex;
            mirror.Advance(Time.frameCount,720);
            Require(before==mirror.FrameIndex,"same-frame double tick");
            for(int i=0;i<5;++i) { Click("向右转"); Require(mirror.View==(i+1)%5,"turn right"); }
            Click("向左转"); Require(mirror.View==4,"turn left");
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            Click("动作检查");
            Click("¼ 速"); Click("握点"); Click("暂停");
            Require(mirror.Slow && mirror.Grip && mirror.Paused,"lab toggles");
            int total=0;
            for (int n=0;n<(IsSwordLook ? 22 : 14);n++)
            {
                Click("▶");
                if (mirror.Layered) { Click("遮挡 · 全层"); Click("遮挡 · 藏武器"); Click("遮挡 · 仅武器"); }
                Click("转身"); Click("转身");
                do { Click("后一帧"); total++; Require(total<1000,"step wrap"); } while(mirror.FrameIndex!=0);
                Click("前一帧"); Click();
                if(n==0 && IsSwordLook) Require(mirror.FrameIndex==35,"520ms endpoint");
            }
            Require(total==(IsSwordLook ? 573 : 96),"frame count "+total);
            Click("返回试穿");
            Require(!mirror.Lab && !mirror.Grip && !mirror.Slow && mirror.FrameIndex==0,"exit lab");
            Console.WriteLine("PASS lab manual steps: "+total);
#else
            Require(!visible.Contains("动作检查"),"lab leaked");
#endif
        }

        void TestSaves()
        {
            string profile = RosterSavePath(), file=profile+".wardrobe";
            File.WriteAllText(profile,"untouched");
            InitWardrobe(); Require(WornSkinId=="original" && !File.Exists(file),"first boot");
            for(int i=0;i<4;++i)
            {
                File.WriteAllText(file,"W1:"+i);
                InitWardrobe();
                Require(wardrobeWorn.Bits==i && WornSkinId=="original" && world.Look==(i&1) &&
                        File.ReadAllText(file)=="W1:"+i,"W1 migration");
            }
            TestMirror();
            Click("蜜桃"); Click("行旅束袖");
            Require(WornSkinId=="original" && world.Look==1 && wardrobeDraft.SkinId=="peach","draft leaked");
            Click("重置试穿"); Require(wardrobeDraft.Bits==3 && wardrobeDraft.Tone==0,"reset");
            Click("深栗"); CloseWardrobe(); Click(); Require(wardrobeDraft.Tone==0,"cancel");
            Click("古铜"); Click("确认穿戴"); InitWardrobe();
            Require(WornSkinId=="bronze" && wardrobeWorn.Bits==3 && File.ReadAllText(file+".bak")=="W1:3","W2 reload");
            SwitchWardrobeSleeve(); InitWardrobe();
            Require(WornSkinId=="bronze" && world.Look==0 && wardrobeWorn.Bits==2,"shortcut");
            string saved=File.ReadAllText(file);
            Click("瓷白"); Click("霜蓝阔袖");
            using(new FileStream(file+".writer",FileMode.Create,FileAccess.Write,FileShare.None)) Click("确认穿戴");
            Require(wardrobeDraft.SkinId=="bronze" && WornSkinId=="bronze" && world.Look==0 &&
                canvas.Equipped==0 && BattleHeroArt.Outfit==0 && File.ReadAllText(file)==saved,"locked write");
            canvas.Fail=true; Click("浅麦"); Click("确认穿戴"); canvas.Fail=false;
            game.InRoom=true; Click("瓷白"); Click("确认穿戴"); game.InRoom=false;
            Require(File.ReadAllText(file)==saved && WornSkinId=="bronze","missing resource or in room");
            RosterId="11000000000000000000000000000000";
            WearWardrobe(wardrobeDraft); Require(WornSkinId=="original" && File.ReadAllText(file)==saved,"stale seat");
            game.P.classId="summoner"; game.P.itemId="watchman_staff";
            InitWardrobe(); TestMirror(); Click("蜜桃"); Click("确认穿戴"); InitWardrobe();
            Require(WornSkinId=="peach" && File.ReadAllText(file)==saved,"sibling leaked");
            game.P.weapon=null; Click();
            RosterId="default"; game.P.classId="swordsman"; InitWardrobe();
            Require(WornSkinId=="bronze" && File.ReadAllText(profile)=="untouched","A-B-A or main save");
            Console.WriteLine("PASS W1 all values, same-frame cancel, quick change, lock, asset failure, room, A-B-A and empty hand");
        }

        void TestRecovery()
        {
            string path=RosterSavePath()+".wardrobe";
            var stale=new WardrobeStore(RosterSavePath());
            stale.Load(out _);
            for (int i=0;i<6;i++)
            {
                wardrobeStore.Save(new WardrobeLook(i%4,i));
                InitWardrobe(); Require(wardrobeWorn.Tone==i,"tone reload");
            }
            Reject(()=>stale.Save(default));
            string backup=File.ReadAllText(path+".bak");
            File.WriteAllText(path,File.ReadAllText(path).Replace("chestnut","porcelain"));
            InitWardrobe(); Require(WornSkinId=="bronze","checksum mismatch");
            wardrobeStore.Save(new WardrobeLook(0,1));
            Require(File.ReadAllText(path+".bak")==backup && Directory.GetFiles(".","*.invalid.*").Length==1,"backup retained");
            File.Delete(path);
            InitWardrobe(); Require(WornSkinId=="bronze","backup only");
            File.WriteAllText(path+".bak","W1:4"); File.WriteAllText(path,"W2:2:bad:gm");
            InitWardrobe(); Require(WornSkinId=="original" && world.Look==0,"double damage");
            File.WriteAllText(path,"W3:3:unsupported"); InitWardrobe(); Reject(()=>wardrobeStore.Save(default));
            Require(File.ReadAllText(path)=="W3:3:unsupported" && !Directory.GetFiles(".","*.tmp.*").Any(),"future or stray temp");
            string blocked=Path.GetFullPath("occupied.json");
            File.WriteAllText(blocked+".wardrobe","W1:3");
            Directory.CreateDirectory(blocked+".wardrobe.bak");
            var store = new WardrobeStore(blocked); store.Load(out _);
            Reject(()=>store.Save(new WardrobeLook(2,3)));
            Require(File.ReadAllText(blocked+".wardrobe")=="W1:3" && !Directory.GetFiles(".","*.tmp.*").Any(),"failed replace");
            Console.WriteLine("PASS six tones, competing writer, damaged checksum, backup retention, missing/invalid/future format");
        }

        static void Main(string[] args)
        {
            Resources.local=args[0]; Resources.legacy=args[1];
            Directory.CreateDirectory("synthetic"); Directory.SetCurrentDirectory("synthetic");
            var m = new M4Game(); m.TestSaves(); m.TestRecovery();
        }
    }
}

namespace UnityEngine
{
    public struct Rect
    {
        public float x,y,width,height;
        public Rect(float a,float b,float w,float h) { x=a; y=b; width=w; height=h; }
    }
    public struct Color { public static Color magenta, cyan; }
    public struct Color32
    {
        public Color32(byte r,byte g,byte b,byte a) { }
        public static implicit operator Color(Color32 c) => new Color();
    }
    public class Texture2D
    {
        public static Texture2D whiteTexture = new Texture2D();
        public int width, height;
        public static implicit operator bool(Texture2D t) => t != null;
    }
    public class TextAsset
    {
        public string text;
        public static implicit operator bool(TextAsset a) => a != null;
    }
    static class GUI
    {
        public static Color color;
        public static bool enabled=true;
        public static int calls;
        public static void DrawTexture(Rect dst, Texture2D tex) { }
        public static void DrawTextureWithTexCoords(Rect dst,Texture2D tex,Rect uv,bool blend)
        {
            if (!tex || uv.y < 0 || uv.y+uv.height > 1.0001 || uv.x < 0 || uv.x > 1.0001 ||
                uv.x+uv.width < -.0001 || uv.x+uv.width > 1.0001 || dst.width < 1 || dst.height < 1)
                throw new Exception("Invalid sprite source");
            ++calls;
        }
    }
    public enum EventType { Repaint }
    public class Event { public static Event current = new Event(); public EventType type; }
    static class Time { public static int frameCount; public static float unscaledDeltaTime=.016f; }
    static class JsonUtility
    {
        public static T FromJson<T>(string text) => new JavaScriptSerializer { MaxJsonLength=8000000 }.Deserialize<T>(text);
    }
    static class Resources
    {
        public static string local, legacy;
        public static bool fail;
        public static T Load<T>(string name) where T:class
        {
            if (fail) return null;
            string src = Path.Combine(name.StartsWith("P4/j56/") ? local : legacy,name);
            if (typeof(T) == typeof(TextAsset)) return new TextAsset { text=File.ReadAllText(src+".json") } as T;
            byte[] buf = new byte[24];
            using (var file=File.OpenRead(src+".png")) file.Read(buf,0,24);
            return new Texture2D { width=buf[18]*256+buf[19], height=buf[22]*256+buf[23] } as T;
        }
    }
}
