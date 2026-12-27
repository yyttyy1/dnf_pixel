// Keyboard edges and held states are injected only at the hardware boundary.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        internal static readonly HashSet<InputKey> Held = new HashSet<InputKey>();
        internal static readonly HashSet<InputKey> Down = new HashSet<InputKey>();
        public static bool IsDown(InputKey k) => Down.Contains(k);
        public static bool IsHeld(InputKey k) => Held.Contains(k);
    }
}

namespace DnfPixel.Adventure
{
    // The other half of this class comes straight from the patched HUD source.
    internal sealed partial class ProbeHud
    {
        internal Campaign game;
        internal CampaignControls controls;
        internal WorldDriver world;
        bool danger;
        int pauseRow;
        void DrawStage() => world.Sync();
        void SyncPanel() { }
        void Fence() => world.Freeze();
        void OpenPreferences() => throw new Exception("unexpected settings");
        void ToggleSfx() => throw new Exception("unexpected mute");
        static class Application { internal static void Quit() => throw new Exception("unexpected quit"); }
        internal void ClickGate() => TouchSite();
        internal void ClickRow() => Pick(0);
        internal void ClickPrompt() => Touch();
        internal int Count => PauseCount;
        internal void Review()
        {
            PausePick(3);
            if (!danger || pauseRow != 0 || PauseCount != 2) throw new Exception("default cancel");
        }
        internal void Decide(bool leave) => PausePick(leave ? 1 : pauseRow);
    }
}

public sealed class TrailProbe
{
    readonly string save, prefs;
    readonly byte[] broken, repaired;
    readonly CombatConfig config;
    readonly bool rebind;
    Campaign game;
    CampaignControls controls;
    InputRouter keys;
    WorldDriver world;
    ProbeHud hud;
    WhiteStoneTrail trail => game.Trail;
    string Receipt => ProfileCodec.Encode(game.P) + File.ReadAllText(save) +
        (File.Exists(save + ".bak") ? File.ReadAllText(save + ".bak") : "");

    TrailProbe(string folder, string assets, bool custom)
    {
        rebind = custom;
        save = Path.Combine(folder, custom ? "custom.json" : "default.json");
        prefs = save + ".input.json";
        if (File.Exists(save) || File.Exists(prefs)) throw new Exception("Test needs a fresh folder");
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(assets,"Data/Campaign.json")),
            new JsonSerializerOptions { IncludeFields = true });
        broken = File.ReadAllBytes(Path.Combine(assets,"Resources/TownV02/broken.bytes"));
        repaired = File.ReadAllBytes(Path.Combine(assets,"Resources/TownV02/repaired.bytes"));
        Load();
    }

    void Check(bool ok, string step)
    {
        if (!ok) throw new Exception($"{step}; {game.Message}, near={trail.Near}, foot={trail.X:F2},{trail.Y:F2}");
    }

    void Load()
    {
        game = new Campaign(config, save);
        keys = new InputRouter(new InputSettingsStore(prefs));
        controls = new CampaignControls(game, keys);
        world = controls.OpenWorld(broken, repaired);
        hud = new ProbeHud { game=game, controls=controls, world=world };
    }

    InputKey Key(InputActionId action) => keys.Profile.GetKey(action);

    void Frame(InputKey down = InputKey.None, int x = 0, int y = 0, float ms = 40, bool blocked = false,
        InputKey other = InputKey.None)
    {
        UnityKeyboardAdapter.Down.Clear();
        UnityKeyboardAdapter.Held.Clear();
        if (down != InputKey.None) UnityKeyboardAdapter.Down.Add(down);
        if (other != InputKey.None) UnityKeyboardAdapter.Down.Add(other);
        if (x != 0) UnityKeyboardAdapter.Held.Add(Key(x < 0 ? MoveLeft : MoveRight));
        if (y != 0) UnityKeyboardAdapter.Held.Add(Key(y < 0 ? MoveUp : MoveDown));
        world.Frame(ms, blocked);
    }

    void Use() => Frame(Key(Interact));

    void Walk(int x, int y, Func<bool> stop)
    {
        for (int i = 0; i < 900 && !stop(); i++) Frame(x:x, y:y);
        Check(stop(), $"unreachable direction {x},{y}");
    }

    void Gate(bool pointer)
    {
        Check(world.Near == "gate" && game.GateLead, "gate ready");
        if (pointer) hud.ClickGate();
        else Use();
        Check(game.SiteRoutes && !trail.Active && !game.InRoom, "gate sign only");
        if (pointer) hud.ClickRow();
        else Use();
        Check(trail.Active && !game.InRoom && world.Near == null && trail.Near == TrailStop.None,
            "sign confirm entered wrong scene");
        game.Confirm(); world.Shortcut(4);
        Check(!game.OpenSite("gate") && !game.InRoom && world.Panel == 0, "direct/menu bypass");
    }

    void Stone(bool pointer)
    {
        Walk(1,0,() => trail.Near == TrailStop.Stone);
        for (int i = 0; i < 120; i++) Frame(Key(BasicAttack), x:1);
        Check(!game.InRoom && trail.X <= 438 && trail.Prompt(keys).Contains("接战"), "walk-through");
        if (pointer) hud.ClickPrompt();
        else Frame(Key(Interact),other:Key(BasicAttack));
        Frame();
        Check(game.Running && game.Battle.EncounterId == "C1-01" && !trail.Active &&
            game.Battle.Action == CombatAction.None && !keys.IsPressed(Interact), "stale command or wrong room");
    }

    public static void Run(string folder, string assets)
    {
        foreach (bool custom in new[]{false,true}) new TrailProbe(folder,assets,custom).Exercise();
    }

    void Exercise()
    {
        Frame(Key(QuickSave));
        string before = Receipt;
        var lead = new GuidePath();
        foreach (var mask in new[]{broken,repaired})
        {
            Check(lead.Find(mask,720,728,720,764) && lead.Points.Count == 1, "spawn gate marker");
            Check(lead.Find(mask,720,420,720,764) && lead.Points.Count > 1, "way back from street");
        }
        Use(); Frame(Key(Pause));
        Check(!game.SiteMenu && !trail.Active && !game.InRoom, "cancel gate");
        Gate(false);
        for (int i=0;i<200;i++) Frame();
        Check(trail.X == 192 && trail.Y == 254 && trail.PatrolMs > 0, "idle drift");
        Walk(1,0,() => trail.X >= 280);
        Walk(0,-1,() => trail.Near == TrailStop.Lamp);
        if (rebind)
        {
            Check(keys.Assign(Interact, InputKey.Q).Changed && keys.Assign(MoveRight, InputKey.T).Changed,
                "rebind actions");
            Check(trail.Prompt(keys).StartsWith("Q"), "stale prompt");
            Frame(InputKey.Z);
            Check(!trail.Inspected, "retired interaction key");
        }
        Use();
        Check(trail.Inspected && !game.InRoom, "lamp clue");
        for (int i=0;i<120;i++) Frame(y:-1);
        Check(trail.Y >= 185 && trail.Near == TrailStop.Lamp && before == Receipt, "north bypass");
        double frozen = trail.PatrolMs;
        Frame(Key(Interact),x:1,blocked:true);
        Frame(Key(Pause));
        Frame(Key(Interact),y:1);
        Check(controls.Paused && trail.PatrolMs == frozen, "blocked/paused motion");
        controls.SetPaused(false);
        world.Running = true;
        Walk(0,1,() => trail.Y >= 250);
        Walk(1,0,() => trail.Near == TrailStop.Stone);
        Walk(-1,0,() => trail.X <= 362);
        Check(trail.Prompt(keys) == null, "sticky white stone prompt");
        world.TouchTrail(); Use();
        Check(!game.InRoom && trail.Active, "stale mouse/keyboard prompt");
        Walk(-1,0,() => trail.X <= 155);
        Walk(0,1,() => trail.Near == TrailStop.Sign);
        Use();
        Check(!trail.Active && !trail.Inspected && world.Near == "gate" && Receipt == before, "unfought return");

        Gate(true); Stone(true);
        var first = game.Battle;
        Frame(Key(Pause));
        Check(controls.Paused && game.Running, "battle pause");
        hud.Review(); hud.Decide(false);
        Check(controls.Paused && game.Battle == first && Receipt == before, "cancel withdrawal");
        hud.Review(); hud.Decide(true);
        Check(!controls.Paused && world.Near == null, "release fence after confirmation");
        world.Sync(); // M4Game.Update -> DrawStage follows the pause picker's final Fence.
        Check(!game.InRoom && game.First.Battle == null && world.Near == "gate" && Receipt == before,
            "early withdrawal");
        Gate(false); Stone(false);
        Check(first != game.Battle && game.P.encounterCounter == 0, "retained arena");
        using (File.Open(save + ".tmp", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
        {
            for (int tick = 0; tick < 21600 && game.Running; ++tick)
            {
                var c = BattlePilot.Next(game.Battle,tick);
                Frame(c.BasicAttack ? Key(BasicAttack) : c.Break ? Key(Break) : InputKey.None,
                    c.Horizontal,c.Depth,CombatFrameClock.TickMs);
            }
            Check(game.Pending && !game.Cleared && Receipt == before, "blocked settlement");
            Frame(Key(Pause)); game.Leave();
            Check(!controls.Paused && hud.Count == 3 && !game.First.LeaveDungeon(out _) && game.InRoom && game.Pending,
                "abandon while blocked");
            Use();
            Check(game.Pending && Receipt == before, "retry under lock");
        }
        Use();
        Check(game.Cleared && game.P.encounterCounter == 1 && game.P.world.worldFlags.Contains("clear:C1-01"),
            "retry settlement");
        Use();
        string paid = Receipt;
        Load();
        Check(paid == Receipt && !game.GateLead && game.Objective.Contains("交巡山记录") && world.Near == "gate" &&
            game.Service.MaterialCount("bell_cord") == 1, "reload changed receipt");
        Check(Key(Interact) == (rebind ? InputKey.Q : InputKey.Z), "rebind persisted");
        Console.WriteLine($"PASS {Key(Interact)}/{Key(MoveRight)} · sign/cancel, approach, clue, bounds, idle, prompt exit, freeze, return, pointer, retreat, blocked retry, reload · {game.P.encounterCounter} clear");
    }
}
