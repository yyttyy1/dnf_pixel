using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using DnfPixel.Input;
using DnfPixel.Training;
using UnityEngine;
using UnityEngine.UI;

// Unity batch / Edit Mode. The probe is compiled in the same assembly as both HUDs.
// Only ordinary player commands advance the room. No writes to combat or timer fields.
public static class FlashProbe
{
    const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Instance;
    static TrainingGame game;
    static TrainingRoom room => game.Room;
    static InputRouter input;
    static BaselineHud original;
    static Text[] before, after;
    static int tick;
    static readonly List<string> trace = new List<string> {
        "event,tick,wave,phase,slot,hp,hits,hearts,flash_ms,paused,frozen,baseline_text,candidate_text"
    };

    static T Read<T>(object obj, string name) => (T)obj.GetType().GetField(name, Private).GetValue(obj);
    static void Set(string field, object value) => typeof(TrainingGame).GetField(field, Private).SetValue(game, value);
    static void Call(string method, params object[] args) => typeof(TrainingGame).GetMethod(method, Private).Invoke(game, args);
    static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException($"FLASH FAIL tick={tick}: {message}");
    }

    static Text[] DamageLabels(object hud) => Array.ConvertAll(Read<object[]>(hud, "targets"), info => Read<Text>(info, "damage"));
    static string Visible(Text label) => label.gameObject.activeInHierarchy ? label.text : "-";

    static void Log(string name, int slot = 0)
    {
        var t = room.Targets[slot];
        string entry = FormattableString.Invariant($"{name},{tick},{room.Wave},{room.Phase},{slot},{t.Health},{room.Hits},{room.Hearts},{t.FlashMs:F4},{game.Paused},{room.Skill.IsFrozen},{Visible(before[slot])},{Visible(after[slot])}");
        trace.Add(entry);
        Debug.Log(entry);
    }

    static void Draw()
    {
        Call("Draw");
        original.Draw(room, game.Paused, false, input.Profile, input);
        for (int i = 0; i < before.Length; i++)
        {
            if (room.Phase == RoomPhase.Fighting)
            {
                Require(Visible(before[i]) == Visible(after[i]), "fight visibility/damage differs");
                // Hidden labels keep their previous coordinates until the next impact.
                if (after[i].gameObject.activeInHierarchy)
                    Require(before[i].rectTransform.anchoredPosition == after[i].rectTransform.anchoredPosition, "drift differs");
            }
            else Require(!after[i].gameObject.activeInHierarchy, "damage leaked outside combat");
        }
    }

    static void Step(int x = 0, int y = 0, bool attack = false)
    {
        Require(!game.Paused && !room.Finished, "unexpected step");
        room.Tick(new PlayerCommand(x, y, attack));
        ++tick;
        Draw();
    }

    static void Until(Func<bool> done, bool mash = false)
    {
        for (int i = 0; i < 1000 && !done(); ++i) Step(attack: mash && i % 12 == 0);
        Require(done(), "timeout");
    }

    static void Walk(float x, float y)
    {
        for (int i = 0; i < 600; i++)
        {
            if (Math.Abs(room.Y - y) > 1.5f) Step(0, Math.Sign(y - room.Y));
            else if (Math.Abs(room.X - x) > 1.5f) Step(Math.Sign(x - room.X));
            else return;
        }
        throw new InvalidOperationException("Walk timed out");
    }

    static void Press(InputActionId action)
    {
        Read<ActionInputBuffer>(input, "pressed").Press(action);
        Call("Update");
        Draw();
    }

    static void Retry()
    {
        tick = 0;
        Press(InputActionId.Retry);
        Require(!game.Paused && room.Wave == 1 && room.Phase == RoomPhase.Fighting && room.Hits == 0
            && room.Hearts == 3 && room.ElapsedMs == 0 && room.Targets[0].Health == 36 && room.Targets[0].FlashMs == 0
            && Visible(after[0]) == "-" && Visible(after[1]) == "-", "retry leaked prior state");
        Log("retry");
    }

    static void PauseResume()
    {
        var t = room.Targets[0];
        var snapshot = (room.ElapsedMs, room.Hits, room.Hearts, room.Skill.ElapsedMs, t.FlashMs, Visible(after[0]), after[0].rectTransform.anchoredPosition);
        Press(InputActionId.Pause);
        Require(game.Paused, "pause");
        for (int i = 0; i < 120; i++) Press(InputActionId.BasicAttack);
        Log("pause-120-updates");
        // Resume without allowing a variable editor frame delta to advance the deterministic replay.
        Call("SetPaused", false);
        Draw();
        Require(!game.Paused && snapshot.Equals((room.ElapsedMs, room.Hits, room.Hearts, room.Skill.ElapsedMs, t.FlashMs, Visible(after[0]), after[0].rectTransform.anchoredPosition))
            && !input.IsPressed(InputActionId.BasicAttack), "pause drift or buffered attack");
        Log("resume");
    }

    static void WaveOne(bool probe)
    {
        for (int i = 0; i < 61; i++) Step(1);
        var t = room.Targets[0];
        for (int n = 1; n <= 3; n++)
        {
            for (int i = 1; i <= 90; i++)
            {
                Step(attack: i == 1);
                if (!probe) continue;
                if (tick >= 91 && tick <= 99) Require(room.Skill.IsFrozen && Math.Abs(t.FlashMs - 412.6667f) < .001f, "hitstop");
                if (tick == 91 || tick == 99 || tick == 100) Log("normal-hit");
                if (tick == 100) PauseResume();
                if (tick == 101) Require(Math.Abs(t.FlashMs - (406.6667f - TrainingRoom.TickMs)) < .001f, "resume clock");
                if (tick == 151)
                {
                    Require(t.Health == 24 && t.FlashMs == 0 && Visible(after[0]) == "-", "normal fade");
                    Log("expired");
                }
                if (tick >= 271 && tick <= 311)
                    Require(t.Health == 0 && Visible(after[0]) == "12", "lethal hit hidden during recovery");
                if (tick == 271 || tick == 311) Log("lethal");
                if (tick == 312) { Log("intermission-enter"); PauseResume(); }
            }
        }
        Require(room.Phase == RoomPhase.Intermission && room.Hits == 3, "missing intermission");
        while (tick < 419) Step(1, 1, true);
        Require(room.Phase == RoomPhase.Intermission && Math.Abs(t.FlashMs - 140) < .001f && Visible(before[0]) == "12"
            && Visible(after[0]) == "-" && room.Hits == 3 && !room.Skill.IsCasting, "S3 reproduction");
        Log("intermission-tail");
        Until(() => room.Wave == 2);
        Require(Visible(after[0]) == "-" && room.Targets[0].Health == 48, "next wave");
        Log("wave-two");
    }

    static void FrozenResult(RoomPhase expected, int slot)
    {
        var t = room.Targets[slot];
        Require(room.Phase == expected && t.FlashMs > 0 && Visible(before[slot]) == "12" && Visible(after[slot]) == "-", "terminal repro");
        Log("result", slot);
        var snapshot = (room.ElapsedMs, room.Hits, room.Hearts, room.X, room.Y, room.Skill.ElapsedMs, t.FlashMs, t.Warning, t.PulseMs, room.HurtMs);
        for (int i = 0; i < 240; i++)
        {
            room.Tick(new PlayerCommand(1, -1, true));
            Press(InputActionId.BasicAttack);
        }
        Require(room.Phase == expected && snapshot.Equals((room.ElapsedMs, room.Hits, room.Hearts, room.X, room.Y, room.Skill.ElapsedMs, t.FlashMs, t.Warning, t.PulseMs, room.HurtMs)), "post-result clock");
        Log("result-after-240", slot);
    }

    static void Victory()
    {
        for (int wave = 2; wave <= 3; wave++)
        {
            foreach (var t in room.Targets)
            {
                int slot = Array.IndexOf(room.Targets, t);
                int depth = t.Y < 500 ? 1 : -1;
                float x = t.X - Math.Sign(t.X - room.X) * 75;
                float y = t.Y + depth * 16;
                Walk(x, y);
                Step(attack: true);
                Until(() => !room.Skill.IsCasting);
                Walk(x, t.Y + depth * 56);
                Until(() => t.PulseMs > 0);
                Walk(x, y);
                Until(() => t.Health == 0, true);
                Require(Visible(after[slot]) == "12", "lost lethal hit");
                Log("lethal", slot);
                Until(() => !room.Skill.IsCasting);
                Log("recovery-end", slot);
                if (wave == 3 && slot == 0)
                    Require(Visible(after[0]) == "12" && room.Phase == RoomPhase.Fighting, "first of two targets prematurely hidden");
            }
            Until(() => room.Finished || room.Wave > wave);
        }
        Require(room.Hearts == 3 && room.Hits == 14, "clean clear");
        FrozenResult(RoomPhase.Cleared, 1);
    }

    static void Defeat()
    {
        var t = room.Targets[0];
        Walk(t.X, t.Y);
        Until(() => room.Hearts == 2);
        Require(room.HurtMs > 0 && t.PulseMs > 0, "pulse not applied");
        Log("pulse");
        Until(() => room.Hearts == 1);
        Walk(t.X + 65, t.Y);
        Until(() => t.Warning > .6f);
        Step(-1, 0, true);
        Until(() => t.Health < t.MaxHealth);
        Require(Visible(after[0]) == "12", "hit before defeat");
        Log("hit-before-defeat");
        Until(() => room.Finished);
        FrozenResult(RoomPhase.Defeated, 0);
    }

    public static void Run()
    {
        string project = Directory.GetParent(Application.dataPath).FullName;
        string settings = Path.Combine(project, "input.json");
        var args = Environment.GetCommandLineArgs();
        int key = Array.IndexOf(args, "-input-settings-path");
        Require(key >= 0 && Path.GetFullPath(args[key + 1]) == settings && Path.GetFileName(project) == ".probe", "isolated input required");
        var actor = new GameObject("probe");
        new GameObject("CompositePreview_NotSeparated", typeof(SpriteRenderer)).transform.SetParent(actor.transform);
        var stage = new GameObject("stage", typeof(Camera));
        var camera = stage.GetComponent<Camera>();
        game = stage.AddComponent<TrainingGame>();
        var sprite = Sprite.Create(Texture2D.whiteTexture, new Rect(0, 0, 1, 1), Vector2.zero);
        Set("heroPrefab", actor);
        Set("backdrop", sprite);
        Set("dummy", sprite);
        Set("actionFrames", Array.Empty<Sprite>());
        Set("combatConfig", new TextAsset(File.ReadAllText(Path.Combine(project, "CombatConfig.json"))));
        Call("Awake");
        input = Read<InputRouter>(game, "input");
        original = new BaselineHud(null, camera, input.Profile);
        before = DamageLabels(original);
        after = DamageLabels(Read<TrainingHud>(game, "hud"));
        Draw();
        Log("spawn");
        WaveOne(true);
        Victory();
        Retry();
        WaveOne(false);
        Defeat();
        Retry();
        for (int i = 0; i < 61; ++i) Step(1);
        Step(attack: true);
        Until(() => room.Hits == 1);
        Press(InputActionId.Pause);
        Require(game.Paused && Visible(after[0]) == "12", "paused retry precondition");
        Log("paused-hit");
        Retry();
        File.WriteAllLines(Path.Combine(project, "trace.csv"), trace);
        Debug.Log("PASS training-flash");
    }
}
