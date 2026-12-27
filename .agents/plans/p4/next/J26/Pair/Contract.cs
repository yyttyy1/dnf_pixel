using System;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputKey;

// Test the candidate's actual key routing and private practice link with synthetic key events.
// Probe observes published snapshots through a second decoder, never mutates the simulation.
sealed class Contract
{
    static readonly BellLink Probe = new BellLink(false, _ => throw new Exception("observer sent a packet"));
    static CoopDuel host, guest;
    static string snapshot, command;
    static BellRaid View => Probe.Raid;
    const float Dt = 1f / 20;

    static void Need(bool ok, string why)
    {
        if (!ok) throw new Exception(why);
    }

    static void Frame(InputKey local=None, InputKey remote=None, bool allow=true, bool focus=true)
    {
        UnityKeyboardAdapter.Down = remote;
        UnityKeyboardAdapter.Held = None;
        Application.isFocused = focus;
        guest.Tick(Dt, allow);
        UnityKeyboardAdapter.Down = None;
        UnityKeyboardAdapter.Held = local;
        Application.isFocused = true;
        host.Tick(Dt, true);
    }

    static void Mapping(InputKey key, int mask)
    {
        Frame(key, key);
        Need(View.Team[0].Input == mask && View.Team[1].Input == mask, "wrong move: " + key);
    }

    static void CheckResult(CoopDuel side)
    {
        GUI.Labels.Clear();
        side.Draw(default);
        Need(GUI.Labels.Exists(s => s.Contains("挑战失败")), "missing failure");
        Need(GUI.Labels.Contains("练习不消耗材料，不结算奖励"), "practice disclaimer");
    }

    static void Main(string[] actions)
    {
        var left = new InputRouter(new InputSettingsStore("host.json"));
        var right = new InputRouter(new InputSettingsStore("guest.json"));
        foreach (string action in actions)
        {
            Need(InputActionCatalog.TryGet(action, out var def) && def.Listed &&
                right.Profile.Resolve(def.DefaultKey) == def.Id, "unknown action " + action);
        }
        Console.WriteLine("PASS M5 stable action IDs: " + string.Join(", ", actions));
        host = new CoopDuel(true, message => {
            snapshot = message;
            guest.Receive(message);
            Probe.Receive(message);
        }, left);
        guest = new CoopDuel(false, message => { command = message; host.Receive(message); }, right);
        Mapping(LeftArrow, BellRaid.Left);
        Mapping(RightArrow, BellRaid.Right);
        Mapping(UpArrow, BellRaid.Up);
        Mapping(DownArrow, BellRaid.Down);
        Mapping(X, BellRaid.Slash);
        Mapping(S, BellRaid.Heavy);
        Mapping(C, BellRaid.Jump);
        Mapping(D, BellRaid.Guard);
        Mapping(Z, BellRaid.Help);
        foreach (var key in new[] { A, F, G, H, Q, E, R }) Mapping(key, 0);
        Console.WriteLine("PASS practice: host hold + guest tap, 9 mapped actions; A/F/G/H/Q/E and mid-fight retry inactive");

        int t = View.Time, x = View.Team[0].X;
        Frame(RightArrow, X, false);
        Need(View.Team[1].Input == 0 && View.Time > t && View.Team[0].X > x, "muted guest paused host");
        Frame(None, X, true, false);
        Need(View.Team[1].Input == 0, "unfocused input");
        Frame();
        Need(View.Team[1].Input == 0, "stale input");
        Need(right.Assign(InputActionId.BasicAttack, B).Changed, "remap");
        Need(new InputRouter(right.Store).Profile.GetKey(InputActionId.BasicAttack) == B, "reload");
        Frame(X, X);
        Need(View.Team[0].Input == BellRaid.Slash && View.Team[1].Input == 0, "binding leaked");
        Frame(X, B);
        Need(View.Team[1].Input == BellRaid.Slash, "guest remap");
        string oldInput = command;
        Console.WriteLine("PASS guest blocked/unfocused: host advances, release clean, local remap persists and does not affect host");

        var h = File.ReadAllText("host.json");
        var g = File.ReadAllText("guest.json");
        for (int i=0; i<1900 && !View.Over; i++) Frame();
        Need(View.Over && View.Hp == BellRaid.Core && View.Team[0].Hp == 0 && View.Team[1].Hp == 0, "no wipe");
        CheckResult(host);
        CheckResult(guest);
        string oldResult = snapshot;
        Frame(None, R, false);
        Need(View.Votes == 0, "blocked retry");
        Frame(None, R);
        Need(View.Votes == 2 && View.Over, "guest retry");
        UnityKeyboardAdapter.Down = R;
        host.Tick(Dt, true);
        Need(Probe.Round == 2 && !View.Over && View.Votes == 0 && View.Hp == BellRaid.Core, "round reset");
        guest.Receive(oldResult);
        GUI.Labels.Clear();
        guest.Draw(default);
        Need(!GUI.Labels.Exists(s => s.Contains("挑战失败")), "prior result restored");
        host.Receive(oldInput);
        UnityKeyboardAdapter.Down = None;
        host.Tick(Dt, true);
        Need(View.Team[1].Input == 0 && !View.Over, "old input");
        Frame(None, B);
        Need(View.Team[1].Input == BellRaid.Slash && Probe.Round == 2, "stale result blocked new input");
        Need(h == File.ReadAllText("host.json") && g == File.ReadAllText("guest.json"), "settings changed");
        Console.WriteLine("PASS defeat labels on both peers, blocked R, guest R + host R, stale packets ignored, fresh control, settings intact");
    }
}
