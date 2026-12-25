// Offline only: simulate the hardware boundary; all controller and progression code is the player's.
using System;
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
        internal static InputKey Down;
        internal static int X, Y;
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Down;
        public static bool IsHeld(InputKey key) => key == InputKey.LeftArrow ? X < 0 : key == InputKey.RightArrow ? X > 0 :
            key == InputKey.UpArrow ? Y < 0 : key == InputKey.DownArrow && Y > 0;
    }
}

public static class PracticeProbe
{
    static void Check(bool ok, string reason) { if (!ok) throw new Exception(reason); }
    public static void Run(string folder, string json, string[] operations)
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(json), new JsonSerializerOptions { IncludeFields = true });
        var save = Path.Combine(folder,"save.json");
        var settings = Path.Combine(folder,"input.json");
        Check(!File.Exists(save) && !File.Exists(settings), "Use a fresh probe folder");
        Campaign game = null;
        InputRouter router = null;
        CampaignControls controls = null;
        void Load()
        {
            game = new Campaign(config, save);
            router = new InputRouter(new InputSettingsStore(settings));
            controls = new CampaignControls(game, router);
            controls.ToggleSound = () => { };
            game.Signal = _ => { };
        }
        void Press(InputKey key = InputKey.None, int x = 0, int y = 0, float ms = CombatFrameClock.TickMs)
        {
            UnityKeyboardAdapter.Down = key;
            UnityKeyboardAdapter.X = x;
            UnityKeyboardAdapter.Y = y;
            controls.Frame(ms);
        }
        void Prepare(string node)
        {
            var s = game.Service;
            foreach (var op in operations.Where(x => x.StartsWith(node+":")))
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
                    Check(game.SetSkill(slot,old,id), game.Message);
                }
            }
        }
        void ClearRoom(string node)
        {
            Check(game.Running && game.Battle.EncounterId == node, node);
            for (int t = 0; t < 21600 && game.Running; ++t)
            {
                var c = BattlePilot.Next(game.Battle,t);
                Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D : c.Break ? InputKey.S :
                    c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);
            }
            Check(game.Cleared, node+": "+game.Message);
            Press(InputKey.Z);
        }
        int Offered() => game.Options.Count(o => o.name.StartsWith("舟册练习"));
        bool Ready() => !game.InRoom && !game.Pending && game.Practice == null && game.Selected == 0 &&
            game.Objective.StartsWith("C3-04") && game.Objective.Contains("出发") && Offered() == 2;

        Load();
        bool blocked = false;
        for (int i=0; i<48 && !Ready(); ++i)
        {
            string objective = game.Objective;
            Check(Offered() == 0, "Premature practice: "+objective);
            if (objective.Contains("出发")) Prepare(objective.Split(' ')[0]);
            if (game.P.claimedRewards.Contains("c3_c03_clear") && !game.P.claimedRewards.Contains("c3_q04_record"))
            {
                using (new FileStream(save+".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None,
                    1, FileOptions.DeleteOnClose))
                {
                    Press(InputKey.Z);
                    game.Refresh();
                    Check(game.Pending && Offered() == 0 && !game.P.claimedRewards.Contains("c3_q04_record"), "Pending gate");
                    blocked = true;
                }
            }
            Press(InputKey.Z);
            if (game.InRoom) ClearRoom(objective.Split(' ')[0]);
            Check(!game.Pending && !game.InRoom, objective);
        }
        Check(blocked && Ready() && game.P.level == 58 && game.Options.Count <= 5, "Practice not exposed after delivery: "+game.Objective);
        Load();
        Check(Ready(), "Gate lost on reload");
        Console.WriteLine($"PASS new profile -> {game.P.encounterCounter} fights, failed delivery locked, confirmed delivery Lv.{game.P.level} -> {string.Join(" | ",game.Options.Select(o=>o.name))}");
        Action stale = game.Options.First(o=>o.name.StartsWith("舟册练习")).go;
        Press(InputKey.Z);
        stale();
        Check(game.Running && game.Battle.EncounterId == "C3-04" && game.Practice == null, "Skip or stale entry failed");
        game.Leave();
        Check(Ready(), "Skip changed gate");

        // Unequip both live skills to ensure the practice snapshot is independent.
        Check(game.SetSkill(SkillSlotF,"swordsman_whirlwind",null) && game.SetSkill(SkillSlotG,"swordsman_parry",null),game.Message);
        Check(router.Assign(SkillSlotF,InputKey.Q).Changed && router.Assign(Guard,InputKey.E).Changed &&
            router.Assign(SkillSlotG,InputKey.W).Changed,"Remap");
        Load();
        Check(router.KeyLabel(SkillSlotF)=="Q" && router.KeyLabel(Guard)=="E" && router.KeyLabel(SkillSlotG)=="W", "Settings reload");
        var before = ProfileCodec.Encode(game.P);
        var snapshots = new[] {save, save+".bak", settings}.Select(f => (f, data:File.ReadAllBytes(f), time:File.GetLastWriteTimeUtc(f))).ToArray();
        void Unchanged()
        {
            Check(ProfileCodec.Encode(game.P)==before && !File.Exists(save+".tmp"), "Profile or pending file changed");
            foreach (var file in snapshots)
                Check(File.ReadAllBytes(file.f).SequenceEqual(file.data) && File.GetLastWriteTimeUtc(file.f)==file.time, file.f);
        }
        Unchanged();
        void Fresh(bool counter)
        {
            var d = game.Practice;
            Check(d != null && d.CounterMode == counter && game.InRoom && game.Running && game.Battle == d.Arena &&
                game.Service.ActiveAdventures == 1 && game.Battle.Hp == game.Battle.MaxHp && game.Battle.Mp == game.Battle.MaxMp &&
                game.Battle.GetSkillCooldownMs(d.Skill) == 0 && d.Time == 0 && d.Hurt + d.Hits + d.Casts + d.Perfect == 0,"Not fresh");
            Unchanged();
        }
        void Enter(bool counter)
        {
            Check(Ready(),"Route unavailable");
            string title = counter ? "精挡反击" : "旋风双扫";
            for (int i=0; i<5 && !game.Objective.EndsWith(title); ++i) Press(InputKey.DownArrow);
            Check(game.Objective.EndsWith(title),"Keyboard selection");
            Press(InputKey.Z);
            Fresh(counter);
        }
        void Until(int end)
        {
            int t = game.Practice.Time;
            for (;t<end;++t) Press();
            Check(game.Practice.Time==end, "Clock");
        }
        void Score(bool passed, int hits, int perfect, int hurt, int cost)
        {
            Until(300);
            var d = game.Practice;
            Check(!game.Running && game.Cleared == passed && game.Defeated != passed && d.Hits == hits &&
                d.Perfect == perfect && d.Hurt == hurt && d.Spent == cost && d.Passed == passed,d.Summary);
            Press(InputKey.F5);
            Unchanged();
        }
        void Again(bool counter)
        {
            Press(InputKey.R);
            Fresh(counter);
        }
        void Back()
        {
            Press(InputKey.Z);
            Check(Ready() && game.Service.ActiveAdventures == 0 && game.Battle == null,"Practice exit");
            Unchanged();
        }

        Enter(false);
        Press(InputKey.F5);
        Press(InputKey.Escape);
        Press(InputKey.Q);
        Check(controls.Paused && game.Practice.Time == 1,"Paused time");
        Press(InputKey.Escape);
        Press(InputKey.F);
        Press(InputKey.X,x:1,ms:50);
        Check(game.Practice.Casts==0 && game.Battle.Action==CombatAction.None && game.Battle.X == 280,"Other inputs leaked");
        Check(!game.SetSkill(SkillSlotF,null,"swordsman_whirlwind"),"Live loadout changed");
        Back();
        Enter(false);
        Press(InputKey.Q);
        Score(false,0,0,0,32);
        Again(false);
        Until(119);
        Press(InputKey.Q,ms:0);
        Check(game.Practice.Time==119 && game.Practice.Casts==0,"Zero tick");
        Press();
        Check(game.Practice.Casts==1 && game.Battle.Mp==68 && game.Battle.GetSkillCooldownMs(game.Practice.Skill)>0,"Spin cost/cooldown");
        Until(201);
        Press(InputKey.Q);
        Score(true,2,0,0,32);
        Again(false);
        Back();
        Console.WriteLine("PASS cancel, pause, F5 blocked, live slots empty, Q buffered, early spin miss, R retry, two hits / 32 MP / cooldown");
        Enter(true);
        Until(143);
        Press(InputKey.D); // old guard
        Until(204);
        Press(InputKey.W);
        Score(false,0,0,1,0);
        Again(true);
        Until(143);
        Press(InputKey.E);
        Until(204);
        Press(InputKey.G); // old counter
        Until(249);
        Press(InputKey.W);
        Score(false,0,1,0,0);
        Again(true);
        Until(143);
        Press(InputKey.E);
        Until(204);
        Press(InputKey.W);
        Check(game.Practice.Casts==1 && game.Battle.Mp==88 && game.Battle.GetSkillCooldownMs(game.Practice.Skill)>0,"Counter cost/cooldown");
        Score(true,1,1,0,12);
        Back();
        Load();
        Check(Ready(),"Practice gate lost after reload");
        Unchanged();
        Console.WriteLine("PASS unguarded failure, late counter failure, E+W perfect block + hit / 12 MP / cooldown; memory, save, backup and binding bytes/times unchanged after reload");

        stale = game.Options.First(o=>o.name.StartsWith("舟册练习")).go;
        int count = game.P.encounterCounter;
        Prepare("C3-04");
        Press(InputKey.Z);
        Check(game.Battle.EncounterId=="C3-04" && game.Battle.GetSkillAvailability("swordsman_parry")==SkillAvailability.NotEquipped &&
            game.Battle.GetSkillAvailability("swordsman_whirlwind")==SkillAvailability.NotEquipped,"Drill loadout leaked");
        ClearRoom("C3-04");
        stale();
        Check(!game.InRoom && Offered()==0 && game.P.encounterCounter==count+1 && game.P.claimedRewards.Contains("c3_c04_boss"),"Boss progress or stale callback");
        Load();
        Check(Offered()==0 && game.P.claimedRewards.Contains("c3_c04_boss"),"Post-boss gate");
        Console.WriteLine("PASS skip, return to normal C3-04, chapter loadout preserved, exactly one clear, stale entry rejected, reload -> "+game.Objective);
    }
}
