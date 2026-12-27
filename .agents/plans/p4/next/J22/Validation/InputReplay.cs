// Offline event driver. Compile with the candidate TownAtlas, LobbyPage, LobbySession
// (loopback default only), LanPeer, InputKey, InputActionCatalog and InputProfile.
// No Unity runtime, player profile, campaign service or battle simulation here.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Threading;
using DnfPixel.Input;
using UnityEngine;

namespace UnityEngine
{
    struct Rect
    {
        public float x, y, width, height;
        public Rect(float x, float y, float w, float h) { this.x = x; this.y = y; width = w; height = h; }
    }
    struct Color { public Color(float r, float g, float b) { } }
    enum TextAnchor { MiddleLeft }
    class RectOffset { public RectOffset(int l, int r, int t, int b) { } }
    class GUIStyle
    {
        public object font;
        public int fontSize;
        public bool wordWrap, richText;
        public TextAnchor alignment;
        public RectOffset padding;
        public GUIStyle(GUIStyle source = null) { }
    }
    static class Application { public static bool runInBackground; }
    static class Time { public const float unscaledDeltaTime = .002f; }
    static class Input { public static string compositionString = ""; }
    enum EventType { Repaint, KeyDown, MouseUp, Used }
    class Event
    {
        public static Event current;
        public EventType type;
        public InputKey keyCode;
        public bool shift;
        public void Use() => type = EventType.Used;
    }
    static class GUI
    {
        internal class Skin { public readonly GUIStyle button = new GUIStyle(), textField = new GUIStyle(); }
        public static readonly Skin skin = new Skin();
        public static bool enabled = true;
        public static Color backgroundColor;
        static string focus, next;
        static Rect group, mouse;
        public static readonly Dictionary<string, Rect> Buttons = new Dictionary<string, Rect>();
        public static readonly Dictionary<string, string> Fields = new Dictionary<string, string>();
        public static readonly List<string> Labels = new List<string>();
        public static string Edit;
        public static void Frame(EventType type, bool shift = false, Rect target = default)
        {
            Event.current = new Event { type = type, keyCode = InputKey.Tab, shift = shift };
            mouse = target;
            Buttons.Clear(); Fields.Clear(); Labels.Clear();
        }
        public static void BeginGroup(Rect r) => group = r;
        public static void EndGroup() => group = default;
        public static bool Button(Rect r, string text, GUIStyle style)
        {
            if (!enabled) return false;
            r.x += group.x; r.y += group.y;
            Buttons.Add(text.Split(' ')[0], r);
            float x = mouse.x + mouse.width / 2, y = mouse.y + mouse.height / 2;
            if (Event.current.type != EventType.MouseUp || x < r.x || x >= r.x + r.width || y < r.y || y >= r.y + r.height) return false;
            Event.current.Use();
            return true;
        }
        public static void SetNextControlName(string name) => next = name;
        public static void FocusControl(string name) => focus = name;
        public static string GetNameOfFocusedControl() => focus;
        public static string TextField(Rect r, string value, int max, GUIStyle style)
        {
            if (focus == next && Edit != null) { value = Edit.Substring(0, Math.Min(max, Edit.Length)); Edit = null; }
            Fields.Add(next, value);
            next = null;
            return value;
        }
    }
}

namespace UnityEngine.SceneManagement
{
    static class SceneManager { public static void LoadScene(string name) => throw new Exception("unexpected scene reload"); }
}

namespace DnfPixel.Input
{
    static class UnityKeyboardAdapter
    {
        public static InputKey Down, Held;
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Down;
        public static bool IsHeld(InputKey key) => key != InputKey.None && key == Held;
        public static InputKey FromKeyCode(InputKey key) => key;
    }
}

namespace DnfPixel.Adventure
{
    sealed class CoopDuel
    {
        public bool ExitRequested { get; set; }
        public bool LastAllowed { get; private set; }
        public CoopDuel(bool host, Action<string> send, object router, object font) { }
        public void Tick(float dt, bool allowInput) => LastAllowed = allowInput;
        public void Draw(Rect area) { }
        public void Receive(string text) { }
    }

    public sealed partial class M4Game
    {
        // External shell: actual roster editor and scene are intentionally out of scope.
        enum RosterForm { Browse, Create }
        RosterForm rosterForm;
        string rosterDraft, rosterNote;
        bool rosterFocusField, rosterConfirm;
        int rosterCursor;
        const string RosterName = "青雀", BountyTitle = "", StoryLine = "";
        readonly Color Gold = default, Ivory = default, Jade = default;
        readonly GUIStyle title = new GUIStyle(), small = new GUIStyle();
        readonly object font = new object();
        bool focused = true, release, settingsOpen = false, openKeys = false;
        bool atQuay;
        partial void BlockAtlasShortcut(ref bool blocked) { blocked = atQuay; }
        int tab = 0;
        class Shell
        {
            public bool Walking = true, Paused = false, IsOpen = false, SiteMenu = false;
            public object Practice => null;
            public Shell P => this;
            public int level => 1;
            public Shell scene => this;
            public string name => "";
            public InputProfile Profile = InputProfile.CreateDefault();
            public void Sound(string signal) { }
        }
        readonly Shell game = new Shell(), keys = new Shell(), controls = new Shell(), bindings = new Shell(), gameObject = new Shell();
        void Fence() => release = true;
        bool PreferencesFrame()
        {
            if (!focused) return true;
            if (!release) return false;
            release = UnityKeyboardAdapter.Down != InputKey.None;
            return true;
        }
        GUIStyle Style(int size, Color c) => new GUIStyle();
        void Label(int x, int y, int w, string s, GUIStyle style, int h = 42) => GUI.Labels.Add(s);
        bool Button(int x, int y, int w, string text, bool selected = false) => GUI.Button(new Rect(x, y, w, 50), text, small);
        void Panel(int x, int y, int w, int h) { }
        void DrawGuide(Rect r) { } void DrawRoster(Rect r) { } void DrawWardrobe(Rect r) { }
        void DrawResidents(Rect r) { } void DrawCodex(Rect r) { } void DrawBounty(Rect r) { }
        void DrawForge(Rect r) { } void DrawStory(Rect r) { } void DrawSaves(Rect r) { }
        void DrawSword(Rect r) { } void DrawSummon(Rect r) { } void DrawEchoHunt() { }
        void EchoBoardKeys() { } void TickSword(float dt) { } void TickSummon(float dt) { }

        const string Loop = "127.0.0.1";
        static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
        static string Port()
        {
            var s = new TcpListener(IPAddress.Loopback, 0);
            s.Start();
            try { return ((IPEndPoint)s.LocalEndpoint).Port.ToString(); }
            finally { s.Stop(); }
        }
        void Draw(EventType type = EventType.Repaint, bool shift = false, Rect target = default)
        {
            GUI.Frame(type, shift, target);
            if (atlas != AtlasPage.Closed) DrawAtlas();
            Check(GUI.enabled, "GUI left disabled");
        }
        void Release()
        {
            UnityKeyboardAdapter.Down = UnityKeyboardAdapter.Held = InputKey.None;
            if (atlas != AtlasPage.Closed) TickAtlas();
            else PreferencesFrame();
            Draw();
        }
        void Press(InputKey key, InputKey shift = InputKey.None)
        {
            UnityKeyboardAdapter.Down = key;
            UnityKeyboardAdapter.Held = shift;
            TickAtlas();
            Release();
        }
        void Click(string caption)
        {
            Check(GUI.Buttons.TryGetValue(caption, out var target), "no enabled button: " + caption);
            Draw(EventType.MouseUp, false, target);
            Check(Event.current.type == EventType.Used, "missed button: " + caption);
            Release();
        }
        void Field(string name, string value = null, bool reverse = false)
        {
            Draw(EventType.KeyDown, reverse);
            Check(Event.current.type == EventType.Used && GUI.GetNameOfFocusedControl() == name, "tab to " + name);
            if (value == null) return;
            GUI.Edit = value;
            Draw();
            Check(GUI.Edit == null && GUI.Fields[name] == value, "type in " + name);
        }
        void Until(LobbySession peer, Func<bool> done)
        {
            var sw = Stopwatch.StartNew();
            while (!done())
            {
                peer.Tick(.002f);
                TickAtlas();
                if (sw.ElapsedMilliseconds > 5000) throw new Exception("timeout: " + peer.Message + " / " + lobbySession?.Message);
                Thread.Sleep(2);
            }
            Release();
        }

        void Navigation()
        {
            game.SiteMenu = true;
            Press(InputKey.F3);
            Check(atlas == AtlasPage.Closed, "site menu lost input");
            game.SiteMenu = false;
            atQuay = true;
            Press(InputKey.F2); Press(InputKey.F3);
            Check(atlas == AtlasPage.Closed, "travel hook lost input");
            atQuay = false;
            Press(InputKey.F2);
            Check(atlas == AtlasPage.Roster, "F2 roster");
            rosterForm = RosterForm.Create;
            rosterDraft = "draft"; rosterNote = "error"; rosterCursor = 3; rosterFocusField = rosterConfirm = true;
            Press(InputKey.Escape);
            Check(atlas == AtlasPage.Roster && rosterForm == RosterForm.Browse && rosterDraft == "" &&
                  rosterNote == null && rosterCursor == 0 && !rosterConfirm && !rosterFocusField, "cancel editor");
            Press(InputKey.Escape);
            Check(atlas == AtlasPage.Closed, "close roster");
            keys.Profile.Assign(InputActionId.BasicAttack, InputKey.F2);
            keys.Profile.Assign(InputActionId.Jump, InputKey.F3);
            Press(InputKey.F2); Press(InputKey.F3);
            Check(atlas == AtlasPage.Closed && AtlasShortcutHint().Contains("F6") && AtlasShortcutHint().Contains("F7"), "rebound F2 / F3");
            Press(InputKey.F6);
            Check(atlas == AtlasPage.Roster, "alternate roster key");
            Click("返回街上");
            Press(InputKey.F7);
            Check(atlas == AtlasPage.Lobby && GUI.Fields["LobbyNick"] == RosterName, "alternate lobby key");
            Press(InputKey.Escape);
            keys.Profile.RestoreDefaults();
            Press(InputKey.F3);
            Check(atlas == AtlasPage.Lobby && GUI.Fields.Count == 4 && GUI.Buttons.ContainsKey("创建双人房") &&
                  GUI.Buttons.ContainsKey("加入房间"), "F3 setup");
            UnityEngine.Input.compositionString = "青";
            Press(InputKey.Enter); Press(InputKey.Escape); Draw(EventType.KeyDown);
            Check(Event.current.type == EventType.KeyDown && atlas == AtlasPage.Lobby && !lobbySession.Active, "IME leaked");
            UnityEngine.Input.compositionString = "";
            Field("LobbyAddress", Loop, true);
            Field("LobbyNick", "青雀");
            Field("LobbyPort", "99999");
            Field("LobbyRoom", "回响演练");
            Field("LobbyAddress");
            Press(InputKey.Enter);
            Check(!lobbySession.Active && GUI.Labels.Exists(t => t != null && t.Contains("1024")), "invalid port feedback");
            Console.WriteLine("PASS atlas shortcuts/rebind, editor cancellation, IME, Tab/Shift+Tab, invalid port");
        }

        void AsHost(LobbySession peer)
        {
            string port = Port();
            Field("LobbyNick"); Field("LobbyPort", port);
            Press(InputKey.Enter);
            Check(lobbySession.Host && lobbySession.Active && Application.runInBackground, "keyboard create");
            peer.Open(false, RosterName, null, Loop, port);
            Until(peer, () => lobbySession.Joined && peer.Joined);
            Check(peer.Room == "回响演练" && GUI.Labels.FindAll(t => t == RosterName).Count == 2 &&
                  GUI.Labels.Exists(t => t.StartsWith("01") && t.Contains("你")) && GUI.Labels.Exists(t => t.StartsWith("02") && !t.Contains("你")), "duplicate seats");
            Check(!GUI.Buttons.ContainsKey("开始合作战"), "early start enabled");
            Press(InputKey.Enter, InputKey.LeftShift);
            Check(!lobbySession.Ready && !lobbySession.Fighting, "shift toggled readiness");
            Click("准备");
            Until(peer, () => peer.HostReady);
            Click("取消准备");
            Until(peer, () => !peer.HostReady);
            peer.Toggle(); Press(InputKey.Enter);
            Until(peer, () => lobbySession.CanStart && peer.Ready && peer.HostReady);
            Click("开始合作战");
            Until(peer, () => peer.Fighting && lobbyDuel != null);
            focused = false;
            Press(InputKey.Escape);
            Check(lobbyDuel != null && !lobbyDuel.LastAllowed, "focus loss accepted input");
            focused = true;
            Press(InputKey.Escape);
            Until(peer, () => !peer.Fighting);
            Check(lobbyDuel == null && lobbySession.Joined && !lobbySession.Ready && !peer.Ready, "practice to hall");
            peer.Toggle(); Press(InputKey.Enter);
            Until(peer, () => lobbySession.CanStart && peer.Ready && peer.HostReady);
            Press(InputKey.Enter, InputKey.RightShift);
            Until(peer, () => peer.Fighting && lobbyDuel != null);
            lobbyDuel.ExitRequested = true;
            Until(peer, () => !peer.Fighting && lobbyDuel == null);
            Press(InputKey.Escape);
            Until(peer, () => !peer.Active);
            Check(!lobbySession.Active && !Application.runInBackground && GUI.Fields.Count == 4, "hall to form");
            Press(InputKey.Escape);
            Check(atlas == AtlasPage.Closed && lobbySession == null, "form to street");
            Console.WriteLine("PASS host keyboard/mouse, identical names, ready/cancel, focus, two starts and layered exit");
        }

        void AsGuest(LobbySession peer)
        {
            Application.runInBackground = true;
            SetAtlas(AtlasPage.Guide); Release(); Click("双人大厅");
            string port = Port();
            Field("LobbyNick"); Field("LobbyPort", port); Field("LobbyRoom"); Field("LobbyAddress", Loop);
            peer.Open(true, RosterName, "回响", null, port, Loop);
            Press(InputKey.Enter, InputKey.LeftShift);
            Until(peer, () => lobbySession.Joined && peer.Joined);
            Click("准备"); peer.Toggle();
            Until(peer, () => peer.CanStart && lobbySession.Ready);
            Check(!GUI.Buttons.ContainsKey("开始合作战"), "guest start button");
            Press(InputKey.Enter, InputKey.RightShift);
            Check(!lobbySession.Fighting && lobbySession.Ready, "guest shift started or toggled");
            peer.Start();
            Until(peer, () => lobbyDuel != null);
            Press(InputKey.Escape);
            Until(peer, () => !peer.Fighting && lobbyDuel == null);
            Click("离开房间");
            Until(peer, () => !peer.Active);
            Check(!lobbySession.Active && Application.runInBackground, "restore prior true background");
            port = Port();
            Field("LobbyNick"); Field("LobbyPort", port);
            peer.Open(true, RosterName, "回响", null, port, Loop);
            Click("加入房间");
            Until(peer, () => lobbySession.Joined && peer.Joined);
            peer.Disconnect("closed");
            Until(peer, () => !lobbySession.Active);
            Check(GUI.Fields["LobbyAddress"] == Loop && !string.IsNullOrEmpty(lobbySession.Message), "closed host recovery");
            Field("LobbyNick"); Field("LobbyPort", Port());
            Click("创建双人房"); Click("关闭房间");
            Check(!lobbySession.Active, "mouse close");
            Field("LobbyNick"); Field("LobbyPort", Port());
            Click("创建双人房"); Click("角色名册");
            Check(lobbySession == null && atlas == AtlasPage.Roster && Application.runInBackground, "tab cleanup");
            Console.WriteLine("PASS guest keyboard/mouse, authority, return, disconnect/rejoin, host close, tab cleanup");
        }

        static void Main()
        {
            var open = typeof(LobbySession).GetMethod("Open", BindingFlags.Instance | BindingFlags.NonPublic);
            Check(Equals(open.GetParameters()[5].DefaultValue, Loop), "test requires loopback-only bind default");
            var ui = new M4Game();
            using (var peer = new LobbySession(on => { }, packet => { }))
            {
                try { ui.Navigation(); ui.AsHost(peer); ui.AsGuest(peer); }
                finally { ui.CloseLobby(); }
            }
        }
    }
}
