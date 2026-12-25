// Test assembly only. Frame is the sole entry point for movement and combat.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        internal static InputKey Edge;
        internal static int X, Y;
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Edge;
        public static bool IsHeld(InputKey key) => key == InputKey.LeftArrow ? X < 0 : key == InputKey.RightArrow ? X > 0 :
            key == InputKey.UpArrow ? Y < 0 : key == InputKey.DownArrow && Y > 0;
    }
}

public sealed class ParryProbe
{
    const string Parry = "swordsman_parry", Room = "C3-02", Hammer = "c3-02-hammer";
    readonly List<object> cases = new List<object>();
    readonly List<(int tick, CombatEvent ev)> signals = new List<(int,CombatEvent)>();
    readonly CombatConfig config;
    readonly string save, settings;
    Campaign game;
    InputRouter router;
    CampaignControls controls;
    BattleSimulation B => game.Battle;
    int Tick => (int)Math.Round(B.ElapsedMs / CombatFrameClock.TickMs);
    CombatEnemy Target => B.Enemies.Single(e => e.InstanceId == Hammer);
    byte[] beforeRoom;
    int challengeLevel;

    static void Check(bool ok, string why) { if (!ok) throw new InvalidOperationException(why); }
    ParryProbe(string dir, string json)
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        save = Path.Combine(dir, "save.json");
        settings = Path.Combine(dir, "input.json");
        Load();
    }
    void Load()
    {
        game = new Campaign(config, save);
        game.Signal = e => { if (B?.EncounterId == Room) signals.Add((Tick, e)); };
        router = new InputRouter(new InputSettingsStore(settings));
        controls = new CampaignControls(game, router);
        controls.ToggleSound = () => {};
    }
    void Frame(InputKey key = InputKey.None, int x = 0, int y = 0, float ms = CombatFrameClock.TickMs)
    {
        UnityKeyboardAdapter.Edge = key;
        UnityKeyboardAdapter.X = x;
        UnityKeyboardAdapter.Y = y;
        controls.Frame(ms);
    }
    void Pilot(CombatCommand c) => Frame(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
        c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);
    string Slot(InputActionId id) => game.P.skillLoadout.Resolve(id, game.Service.CreateBuild());
    void Prepare(string node, string[] operations)
    {
        var s = game.Service;
        foreach (var op in operations.Where(x => x.StartsWith(node + ":")))
        {
            var p = op.Split(':');
            switch (p[1])
            {
                case "craft": Check(s.Craft(p[2], op).Ok, op); break;
                case "equip": Check(s.Equip(p[3], s.Catalog.Item(p[2]).slot).Ok, op); break;
                case "ascend": Check(s.Ascend(CombatBuildFactory.ActivePreset(game.P).Get("shoulder"), p[2], op).Ok, op); break;
                default:
                    var id = Enum.Parse<InputActionId>(p[1]);
                    // Keep parry in G for the trial instead of replacing it with Edge Storm at C4-03.
                    if (id == SkillSlotG && p[2] == "swordsman_edge_storm") break;
                    Check(game.SetSkill(id, Slot(id), p[2]), op + " " + game.Message);
                    break;
            }
        }
    }
    void Idle(int count)
    {
        for (int i = 0; i < count; ++i) Frame();
    }
    void StartRoom(InputKey bound)
    {
        Load();
        Check(Slot(SkillSlotG) == Parry && router.Profile.GetKey(SkillSlotG) == bound, "Loadout or key did not persist");
        Frame(InputKey.Z);
        Check(game.Running && B.EncounterId == Room && Tick == 0, "Expected live chapter " + Room);
        Check(!game.SetSkill(SkillSlotG, Parry, null) && Slot(SkillSlotG) == Parry, "Changed loadout inside room");
        Check(B.GetSkillAvailability(Parry) == SkillAvailability.NeedsPerfectBlock, "Unexpected initial state");
        signals.Clear();
    }
    void Unchanged() => Check(beforeRoom.SequenceEqual(File.ReadAllBytes(save)), "Probe changed chapter save");
    int[] Events(CombatEventType kind, string detail) => signals.Where(s => s.ev.Type == kind && s.ev.Detail == detail)
        .Select(s => s.tick).ToArray();

    // Tick 1 is the first simulation step after Z. Open = first command after guard recovery.
    void Case(string label, int delay, bool hit, bool ordinary = false, bool pause = false,
              bool oldKey = false, bool zeroFrame = false, bool useDefault = false, bool retry = false)
    {
        var key = useDefault ? InputKey.G : InputKey.Q;
        if (!retry) StartRoom(key);
        int guard = ordinary ? 91 : 107;
        Idle(guard - 1);
        Frame(InputKey.D, 1);
        Check(B.Action == CombatAction.Guard && Target.CurrentAttack?.id == "rift_hammer", label + ": guard");
        int open = guard + 50;
        int requested = open + delay;
        Idle(Math.Min(open, requested) - 1 - Tick);
        var blocked = Events(ordinary ? CombatEventType.Blocked : CombatEventType.PerfectBlocked, "rift_hammer");
        Check(blocked.Length == 1 && B.Hp == B.MaxHp && Target.X < B.X, label + ": hammer block");
        if (delay >= 0)
        {
            Check(B.Action == CombatAction.None && B.GetSkillAvailability(Parry) ==
                (ordinary ? SkillAvailability.NeedsPerfectBlock : SkillAvailability.Ready), label + ": guard release");
            if (oldKey)
            {
                Frame(InputKey.G);
                Check(B.GetSkillAvailability(Parry) == SkillAvailability.Ready, "Old G fired");
            }
            if (pause)
            {
                float time = B.ElapsedMs, cd = B.GuardCooldownMs;
                Frame(key, ms:0);
                Frame(InputKey.Escape);
                Frame(key, ms:100);
                Check(controls.Paused && B.ElapsedMs == time && B.GuardCooldownMs == cd, "Pause advanced combat");
                Frame(InputKey.Escape);
                Check(!controls.Paused && B.GetSkillAvailability(Parry) == SkillAvailability.NeedsPerfectBlock, "Pause retained permission");
            }
            Idle(requested - 1 - Tick);
            if (delay >= 36) Check(B.GetSkillAvailability(Parry) == SkillAvailability.NeedsPerfectBlock, label + ": window leaked");
        }
        Check(Tick == requested - 1, label + ": input tick");
        float hp = Target.Health, mp = B.Mp;
        // The hammer crosses the player's feet. Face left on the next simulation step.
        if (zeroFrame)
        {
            Frame(key, ms:0);
            Check(Tick == requested - 1 && B.Mp == mp, "Zero frame advanced combat");
            Frame(x:-1);
        }
        else Frame(key, -1);
        int start = Math.Max(open, requested);
        Idle(start + 14 - Tick);
        var starts = Events(CombatEventType.ActionStarted, Parry);
        var hits = Events(CombatEventType.Hit, Parry);
        float loss = hp - Target.Health;
        if (hit)
        {
            Check(starts.SequenceEqual(new[]{start}) && hits.SequenceEqual(new[]{start + 12}), label + ": cast/hit timing");
            var impact = signals.Single(s => s.ev.Type == CombatEventType.Hit && s.ev.Detail == Parry).ev;
            Check(impact.SourceId == "player" && loss > 0 && Math.Abs(impact.Damage - loss) < .001f, label + ": target damage");
            Check(mp - B.Mp == config.Skill(Parry).mp && B.GetSkillCooldownMs(Parry) > 0, label + ": cost/cooldown");
        }
        else Check(starts.Length == 0 && hits.Length == 0 && loss == 0 && B.Mp == mp && B.GetSkillCooldownMs(Parry) == 0,
                   label + ": illegal counter or resource change");
        Unchanged();
        cases.Add(new { label, guard, block = ordinary ? "normal" : "perfect", contact = blocked.Single(), openIfPerfect = open,
            key = key.ToString(), requested, starts, hits, targetHp = Target.Health, loss, spent = mp - B.Mp, cooldownMs = B.GetSkillCooldownMs(Parry) });
    }
    void Exercise()
    {
        beforeRoom = File.ReadAllBytes(save);
        challengeLevel = game.P.level;
        Case("default", 0, true, useDefault:true);
        Load();
        Check(router.Assign(SkillSlotG, InputKey.Q).Changed, "G to Q");
        Case("normal_block", 0, false, ordinary:true);
        Case("early_11", -11, false);
        Case("early_10", -10, true);
        Case("last_valid", 35, true);
        Case("expired", 36, false);
        Case("pause_resume", 0, false, pause:true);
        Case("old_G_then_zero_frame_Q", 1, true, oldKey:true, zeroFrame:true);
        for (int i = 0; i < 21600 && game.Running; ++i) Frame();
        Check(game.Defeated, "Expected real defeat");
        Frame(InputKey.R);
        Check(game.Running && B.EncounterId == Room && Tick == 0 && B.Hp == B.MaxHp && B.Mp == B.MaxMp &&
            Target.Health == Target.MaxHealth && B.Action == CombatAction.None && B.GuardCooldownMs == 0 &&
            B.GetSkillCooldownMs(Parry) == 0 && B.GetSkillAvailability(Parry) == SkillAvailability.NeedsPerfectBlock,
            "R did not reset encounter");
        Unchanged();
        signals.Clear();
        Case("after_R", 0, true, retry:true);
    }

    void TrialKeys()
    {
        var trial = game.Trial;
        Check(game.InTrial && game.Running && trial.ExtraSkills == TrialDecision.PendingReview &&
            trial.EquippedSkills.SequenceEqual(new[]{"swordsman_whirlwind", Parry, "swordsman_skyfall"}), "Trial loadout");
        var request = game.Command(0, 0, id => Campaign.Slots.Contains(id));
        Check(request.EquippedSkillId == null && request.SecondSkillId == null && request.ThirdSkillId == null, "Trial command leaked slots");
        float mp = trial.Mp;
        foreach (var key in new[]{ InputKey.F, InputKey.Q, InputKey.H })
        {
            Frame(key);
            Check(trial.Action == CombatAction.None && trial.Mp == mp, "Trial accepted " + key);
        }
        Frame(InputKey.D);
        Check(trial.Action == CombatAction.Guard, "Trial guard input absent");
    }

    public static string Run(string dir, string json, string[] operations, int[] levels) =>
        new ParryProbe(dir, json).Journey(operations, levels);
    string Journey(string[] operations, int[] levels)
    {
        Check(game.P.level == 1 && !game.SetSkill(SkillSlotG, null, Parry), "Expected locked new profile");
        for (int step = 0; step < levels.Length; ++step)
        {
            string objective = game.Objective, room = objective.Split(' ')[0];
            if (objective.Contains("出发")) Prepare(room, operations);
            if (room == Room && objective.Contains("出发")) Exercise();
            else Frame(InputKey.Z);
            if (game.InRoom)
            {
                Check(game.Running && B.EncounterId == room, objective);
                for (int i = 0; i < 21600 && game.Running; ++i) Pilot(BattlePilot.Next(B, i));
                Check(game.Cleared, objective + ": " + game.Message);
                Frame(InputKey.Z);
            }
            Check(!game.InRoom && !game.Pending && game.P.claimedRewards.Count == step+1 && game.P.level == levels[step], objective);
        }
        Check(cases.Count == 9 && game.P.level == 90, "Incomplete run");
        Prepare("ENDGAME_TRIAL", operations);
        Load();
        Frame(InputKey.Z);
        TrialKeys();
        for (int t = 0; t < 500 && game.Running; ++t) Frame();
        Check(game.Defeated, "Expected trial timeout");
        Frame(InputKey.R);
        TrialKeys();
        return JsonSerializer.Serialize(new { ok = true, seed = game.P.seed, claims = game.P.claimedRewards.Count,
            clears = game.P.encounterCounter, level = game.P.level, room = Room, challengeLevel, target = Hammer,
            trial = game.Trial.ExtraSkills.ToString(), trialKeysBeforeAndAfterRetry = "F/Q/H suppressed; D guard active", cases },
            new JsonSerializerOptions { WriteIndented = true });
    }
}
