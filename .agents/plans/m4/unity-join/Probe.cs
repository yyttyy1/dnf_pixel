// Test-only adapter. run.py never copies this file or the pilots into the game.
using System;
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
        internal static InputKey Down;
        internal static int X, Y;
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Down;
        public static bool IsHeld(InputKey key) => key == InputKey.LeftArrow ? X < 0 : key == InputKey.RightArrow ? X > 0 :
            key == InputKey.UpArrow ? Y < 0 : key == InputKey.DownArrow && Y > 0;
    }
}

public static class CampaignProbe
{
    static void Check(bool value, string message) { if (!value) throw new Exception(message); }
    public static void Run(string folder, string json, string[] operations, int[] levels)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        string save = Path.Combine(folder,"save.json"), settings = Path.Combine(folder,"input.json");
        Campaign game = null;
        InputRouter router = null;
        CampaignControls controls = null;
        void Load()
        {
            var old = game == null ? null : ProfileCodec.Encode(game.P);
            game = new Campaign(config,save);
            game.Signal = _ => { };
            Check(old == null || ProfileCodec.Encode(game.P) == old,"Reload changed profile");
            router = new InputRouter(new InputSettingsStore(settings));
            controls = new CampaignControls(game,router);
            controls.ToggleSound = () => { };
        }
        void Press(InputKey key = InputKey.None,int x = 0,int y = 0,float ms = CombatFrameClock.TickMs)
        {
            UnityKeyboardAdapter.Down = key;
            UnityKeyboardAdapter.X = x;
            UnityKeyboardAdapter.Y = y;
            controls.Frame(ms);
        }
        void Play(CombatCommand c) => Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
            c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None,c.Horizontal,c.Depth);
        Load();
        Check(game.P.level == 1 && game.SkillChoices.Length == 4 && !game.SetSkill(SkillSlotF,null,"swordsman_whirlwind"),"Locked choice");
        Check(router.Assign(SkillSlotF,InputKey.Q).Changed,"Rebind");
        Press(InputKey.F5);
        Load();
        Check(router.KeyLabel(SkillSlotF) == "Q","Binding did not persist");
        Console.WriteLine("PASS Lv1: locked skill, quick save, F to Q on reload");
        void Prepare(string node)
        {
            var s = game.Service;
            foreach (var op in operations.Where(x=>x.StartsWith(node+":")))
            {
                var parts = op.Split(':');
                string id = parts[2];
                if (parts[1] == "craft") Check(s.Craft(id,op).Ok,op);
                else if (parts[1] == "equip") Check(s.Equip(parts[3],s.Catalog.Item(id).slot).Ok,op);
                else if (parts[1] == "ascend") Check(s.Ascend(CombatBuildFactory.ActivePreset(game.P).Get("shoulder"),id,op).Ok,op);
                else
                {
                    var slot = Enum.Parse<InputActionId>(parts[1]);
                    string old = game.P.skillLoadout.Resolve(slot,s.CreateBuild());
                    Check(game.SetSkill(slot,old,id),game.Message);
                    if (slot == SkillSlotF)
                    {
                        Check(!game.SetSkill(SkillSlotG,null,id),"Duplicate equip");
                        Check(game.SetSkill(slot,id,null) && game.SetSkill(slot,null,id),"Remove and re-equip");
                    }
                    Load();
                    Check(game.P.skillLoadout.Resolve(slot,game.Service.CreateBuild()) == id,"Slot not saved");
                }
            }
        }
        for (int step=0; step<levels.Length; ++step)
        {
            string objective = game.Objective;
            string room = objective.Split(' ')[0];
            if (objective.Contains("出发")) Prepare(room);
            Press(InputKey.Z);
            if (game.InRoom)
            {
                var b = game.Battle;
                Check(b != null && b.EncounterId == room && game.Running,objective);
                if (room == "C1-01" || room == "C2-03")
                {
                    string before = File.ReadAllText(save);
                    Press(InputKey.Escape);
                    Press(InputKey.X);
                    Check(controls.Paused && b.Action == CombatAction.None,"Paused input leaked");
                    Press(InputKey.Escape);
                    if (room == "C2-03")
                    {
                        Check(!game.SetSkill(SkillSlotF,"swordsman_whirlwind",null),"Combat equip");
                        Press(InputKey.F);
                        Check(b.EquippedSkillId == null,"Old F still casts");
                        Press(InputKey.Q,ms:0);
                        Press();
                        Check(b.EquippedSkillId == "swordsman_whirlwind","Buffered Q failed");
                    }
                    for (int t=0; t<21600 && game.Running; ++t) Press();
                    Check(game.Defeated,room+" no defeat");
                    Press(InputKey.R);
                    Check(game.Running && b.Hp == b.MaxHp && b.Mp == b.MaxMp && File.ReadAllText(save) == before,
                        room+" retry changed save or did not reset");
                    Console.WriteLine("PASS "+room+": pause, defeat and R retry, save unchanged");
                }
                if (room == "C4-02" || room == "C4-03")
                {
                    bool sky = room == "C4-02";
                    Press(sky ? InputKey.H : InputKey.G);
                    Check(b.EquippedSkillId == (sky ? "swordsman_skyfall" : "swordsman_edge_storm"),"Skill did not start");
                    game.Leave();
                    Press(InputKey.Z);
                    b = game.Battle;
                }
                for (int t=0; t<21600 && game.Running; ++t) Play(BattlePilot.Next(b,t));
                Check(game.Cleared,objective+": "+game.Message+" "+b.Phase);
                Press(InputKey.Z);
            }
            Check(!game.InRoom && !game.Pending && game.P.claimedRewards.Count == step+1 && game.P.level == levels[step],
                step+" "+objective+" "+game.Message+" "+game.Objective);
            Load();
            if (game.P.level == 10 || game.P.level == 35 || game.P.level == 65 || game.P.level == 90)
                Console.WriteLine($"PASS Lv{game.P.level}: {step+1} claims, {game.P.encounterCounter} rooms, reload -> {game.Objective}");
        }
        Prepare("ENDGAME_TRIAL");
        Press(InputKey.Z);
        Check(game.InTrial && game.Trial.ExtraSkills == TrialDecision.PendingReview,"Trial entry");
        var all = game.Command(0,0,_=>true);
        Check(all.EquippedSkillId == null && all.SecondSkillId == null && all.ThirdSkillId == null,"Trial slots leaked");
        for (int t=0; t<500 && game.Running; ++t) Press();
        Check(game.Defeated,"Trial did not expire");
        Press(InputKey.R);
        var inputs = new TrialInputs("chase");
        for (int t=0; t<21600 && game.Running; ++t) Play(inputs.Next(game.Trial));
        Check(game.Cleared && !game.Ended,"Trial or premature ending: "+game.LastSignal);
        Press(InputKey.Z);
        Check(!game.InRoom && game.Ended,"Ending write: "+game.Message);
        Load();
        Check(game.Ended,"Completion flag missing");
        Console.WriteLine("PASS Q/G/H casts, 36 checkpoints, trial slots suppressed, trial R retry, victory and Z ending persisted");
    }
}
