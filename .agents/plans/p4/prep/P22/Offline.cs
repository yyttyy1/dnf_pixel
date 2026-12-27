// Only the engine-facing adapters and the unrelated campaign shell are test doubles.
// No production scene or player files are opened. Click matches a rendered button caption.
using System;
using System.Collections.Generic;
using DnfPixel.Input;
using UnityEngine;

namespace UnityEngine
{
    public class Object
    {
        public static implicit operator bool(Object value)=>value!=null;
        public static void Destroy(Object value) { }
    }
    public class MonoBehaviour : Object { }
    class DefaultExecutionOrder : Attribute { public DefaultExecutionOrder(int i) { } }
    class Font : Object { public static Font CreateDynamicFontFromOSFont(string[] names,int size)=>new Font(); }
    enum FontStyle { Normal,Bold }
    struct Color
    {
        public float r,g,b;
        public Color(float x,float y,float z,float d=1) { r=x; g=y; b=z; }
        public static Color white=>default;
    }
    struct Color32
    {
        public Color32(int a,int b,int c,int d) { }
        public static implicit operator Color(Color32 x)=>default;
    }
    struct Rect
    {
        public float width,height;
        public Rect(float x,float y,float w,float h) { width=w; height=h; }
    }
    struct Vector3 { public Vector3(float x,float y,float z) { } }
    struct Quaternion { public static Quaternion identity=>default; }
    struct Matrix4x4 { public static Matrix4x4 TRS(Vector3 p,Quaternion q,Vector3 s)=>default; }
    enum TextAnchor { MiddleLeft,MiddleCenter }
    enum TextClipping { Clip }
    enum TextureFormat { RGBA32 }
    enum FilterMode { Point }
    class RectOffset { public RectOffset(int x,int y,int w,int h) { } }
    class Texture2D : Object
    {
        public static Texture2D whiteTexture;
        public FilterMode filterMode;
        public Texture2D(int w,int h,TextureFormat f,bool m) { }
        public void SetPixel(int x,int y,Color c) { }
        public void Apply(bool m,bool r) { }
    }
    class GUIStyle
    {
        public class State { public Color textColor; public Texture2D background; }
        public State normal=new State(),hover=new State(),active=new State();
        public Font font;
        public int fontSize;
        public FontStyle fontStyle;
        public bool wordWrap,richText;
        public TextAnchor alignment;
        public TextClipping clipping;
        public RectOffset padding;
        public GUIStyle(GUIStyle other=null) { }
    }
    enum EventType { Repaint, KeyDown, MouseUp, Used }
    class Event
    {
        public static Event current=new Event();
        public EventType type;
        public bool shift;
        public InputKey keyCode;
        public void Use()=>type=EventType.Used;
    }
    static class GUI
    {
        internal class Skin { public GUIStyle button=new GUIStyle(),label=new GUIStyle(),textField=new GUIStyle(); }
        public static Skin skin=new Skin();
        public static bool enabled=true;
        public static Color color,backgroundColor;
        public static Matrix4x4 matrix;
        public static string click,focus;
        public static float? drag;
        public static List<string> labels=new List<string>();
        public static void DrawTexture(Rect r,Texture2D t) { }
        public static void DrawTextureWithTexCoords(Rect r,Texture2D t,Rect xy) { }
        public static void BeginGroup(Rect r) { }
        public static void EndGroup() { }
        public static void Label(Rect r,string text,GUIStyle style)=>labels.Add(text);
        public static void FocusControl(string name)=>focus=name;
        public static string GetNameOfFocusedControl()=>focus;
        public static void SetNextControlName(string name) { }
        public static string TextField(Rect r,string value,int max,GUIStyle style)=>value;
        public static float HorizontalSlider(Rect r,float v,float lo,float hi)
        { float result=drag??v; drag=null; return result; }
        public static bool Button(Rect r,string text,GUIStyle style)
        {
            if (!enabled || click==null || Event.current.type!=EventType.MouseUp || !text.Contains(click)) return false;
            Event.current.Use(); click=null; return true;
        }
    }
    static class Mathf
    {
        public const float PI=3.14159265f;
        public static float Min(float x,float y)=>Math.Min(x,y);
        public static float Sin(float x)=>(float)Math.Sin(x);
        public static int RoundToInt(float x)=>(int)Math.Round(x);
    }
    static class Time { public static double realtimeSinceStartupAsDouble; public const float unscaledDeltaTime=.02f; }
    static class Input { public static string compositionString=""; public static bool GetMouseButton(int i)=>false; }
    static class Application
    {
        public static bool isFocused=true, runInBackground;
        public static void Quit()=>throw new Exception("unexpected quit");
    }
    enum FullScreenMode { Windowed,FullScreenWindow }
    static class Screen
    {
        public static (int width,int height) currentResolution=(1920,1080);
        public static int width=1280,height=720;
        public static bool fullScreen,delayed;
        public static Action pending;
        public static void SetResolution(int w,int h,FullScreenMode m)
        {
            pending=()=>{width=w; height=h; fullScreen=m==FullScreenMode.FullScreenWindow;};
            if (!delayed) pending();
        }
    }
    class GameObject { public GameObject scene=>this; public string name=>"dummy"; public T AddComponent<T>() where T:new()=>new T(); }
    class AudioClip : Object { public int samples=1000,frequency=100; }
    class AudioSource : Object
    {
        public bool playOnAwake,loop;
        public float spatialBlend,volume;
        public int timeSamples;
        public AudioClip clip;
        public static int events;
        public void Play() { if (!loop) events++; }
        public void Stop() { }
    }
    static class Resources { public static T Load<T>(string id) where T:class=>typeof(T)==typeof(AudioClip)?new AudioClip() as T:null; }
    static class Debug { public static void LogWarning(string s) { } }
    static class AudioSettings
    {
        public static int outputSampleRate=48000;
        public static Action<bool> OnAudioConfigurationChanged;
    }
}

namespace UnityEngine.SceneManagement
{
    static class SceneManager { public static void LoadScene(string name)=>throw new Exception("unexpected scene reload"); }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum RosterForm { Browse,Create }
        RosterForm rosterForm;
        string rosterDraft,rosterNote;
        bool rosterFocusField,rosterConfirm;
        int rosterCursor,tab;
        const string RosterName="青雀", BountyTitle="", StoryLine="";
        GameObject gameObject=new GameObject();
        readonly Color Gold=default,Ivory=default,Jade=default;
        readonly GUIStyle title=new GUIStyle(),small=new GUIStyle(),body=new GUIStyle();
        GUIStyle Style(int size, Color c)=>body;
        readonly Font font=new Font();
        bool focused=true;
        InputRouter keys;
        KeyBindingOverlay bindings=new KeyBindingOverlay();
        CampaignSounds sounds;
        string DataFolder;
        class Shell
        {
            public bool Walking=true, Paused, InRoom, Pending, Cleared, FirstChapterOnly, Summoner, SiteMenu, AtQuay, TravelOpen, CanRescue;
            public object Practice=>null;
            public string Message;
            public Score SceneScore=>Score.Town;
            public Shell P=>this;
            public Shell Service=>this;
            public int level=>1;
            public CampaignSounds output;
            public InputRouter router;
            public void SetPaused(bool b)=>Paused=b;
            public void Sound(string id)=>output.Queue(id,0);
            public void Flush()=>router.ClearUnconsumed();
            public void Freeze() { }
            public void Rescue()=>throw new Exception("unexpected rescue");
            public void Leave()=>throw new Exception("unexpected leave");
            public bool SaveNow(out string message)=>throw new Exception("unexpected role write");
        }
        readonly Shell game=new Shell();
        Shell controls=>game;
        Shell world=>game;
        string Key(InputActionId a)=>keys.KeyLabel(a);
        bool Button(int x,int y,int w,string text,bool selected=false)=>GUI.Button(new Rect(x,y,w,50),text,body);
        void Label(int x,int y,int w,string text,GUIStyle style=null,int h=42)=>GUI.Label(new Rect(x,y,w,h),text,style);
        void Panel(int x,int y,int w,int h) { }
        void DrawStage() { }
        void DrawGuide(Rect r) { }
        void DrawRoster(Rect r) { }
        void DrawWardrobe(Rect r) { }
        void DrawResidents(Rect r) { }
        void DrawCodex(Rect r) { }
        void DrawBounty(Rect r) { }
        void DrawForge(Rect r) { }
        void DrawStory(Rect r) { }
        void DrawSaves(Rect r) { }
        void DrawSword(Rect r) { }
        void DrawSummon(Rect r) { }
        void DrawEchoHunt() { }
        void EchoBoardKeys() { }
        void TickSword(float dt) { }
        void TickSummon(float dt) { }
    }
}

namespace DnfPixel.Input
{
    static class UnityKeyboardAdapter
    {
        internal static InputKey Down,Held;
        internal static InputKey FromKeyCode(InputKey k)=>k;
        internal static bool IsDown(InputKey k)=>k!=InputKey.None && k==Down;
        internal static bool IsHeld(InputKey k)=>k!=InputKey.None && (k==Down || k==Held);
    }
    public sealed partial class KeyBindingOverlay
    {
        internal void DrawEvent()=>DrawSettings();
        internal bool Capturing=>captureAction!=InputActionId.None;
        internal bool Conflict=>conflictAction!=InputActionId.None;
    }
}
