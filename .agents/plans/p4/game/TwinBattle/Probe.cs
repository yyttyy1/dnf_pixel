// Offline-only test harness. Replay extracts the exact presentation reader and its route predicate.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    internal sealed partial class HudProbe
    {
        Campaign game;
        readonly InputRouter keys = new InputRouter(new InputSettingsStore(Path.GetFullPath("hud-keys.json")));
        readonly BattleReport battleReport = new BattleReport();
        string RosterName => game.P.classId;

        static void Check(bool ok, string reason) { if (!ok) throw new InvalidOperationException(reason); }

        void Enter()
        {
            Check(!UsesSwordHud, "HUD in town");
            game.Selected = game.Options.FindIndex(o => o.name.StartsWith("C1-01"));
            Check(game.Selected >= 0, "missing first battle");
            game.Confirm();
            Check(game.Running && game.Battle != null, game.Message);
        }

        void Exercise(CombatConfig cfg)
        {
            game = new Campaign(cfg, Path.GetFullPath("summon.json"), "summoner");
            Enter();
            Check(game.Battle.Summon != null && !UsesSwordHud, "summon bar replaced");
            var caster = game.Battle;
            var fox = new CombatCommand(chase: true);
            float mana = caster.Mp;
            caster.Tick(fox);
            mana -= ManaRules.PetCost(0, true, false, 32);
            Check(caster.Summon.IsActive(0) && caster.Mp == mana && !UsesSwordHud, "fox pact");
            caster.Tick(fox);
            mana -= ManaRules.PetCost(0, false, false, 20);
            Check(caster.Summon.FoxCooldown > 0 && caster.Mp == mana && !UsesSwordHud, "fox pursuit");
            caster.Tick(fox);
            Check(caster.Mp == mana && caster.Summon.Active == 1, "double charge during pursuit cooldown");
            game.Leave();
            string file = Path.GetFullPath("sword.json");
            game = new Campaign(cfg, file, "swordsman");
            Enter();
            Check(UsesSwordHud && ReadFight().Slots.Length == 7, "starter bar");
            game.Leave();
            Check(!UsesSwordHud, "HUD after leaving");
            game.Service.AddExperience(game.P, cfg.progression.Take(49).Sum(r => r.expToNext));
            Check(game.SetSkill(InputActionId.SkillSlotG, null, SwordForms.Lift), game.Message);
            Check(game.SetSkill(InputActionId.SkillSlotH, null, SwordForms.Arc), game.Message);
            Check(keys.Assign(InputActionId.SkillSlotH, InputKey.J).Changed, "key rebind");
            game = new Campaign(cfg, file, "swordsman");
            Enter();
            Check(UsesSwordHud && !game.SetSkill(InputActionId.SkillSlotG, SwordForms.Lift, null), "battle loadout lock");
            var original = File.ReadAllBytes(file);
            var f = ReadFight();
            Check(f.Level == 50 && f.Target != null && f.Slots.Length == 9, "advanced bar");
            var lift = f.Slots[7];
            var arc = f.Slots[8];
            Check(lift.Icon == 8 && lift.Skill.id == SwordForms.Lift && lift.Action == InputActionId.SkillSlotG &&
                lift.Detail.Contains("挑起"), "empty F shifted G");
            Check(arc.Icon == 9 && arc.Skill.id == SwordForms.Arc && arc.Action == InputActionId.SkillSlotH &&
                arc.Detail.Contains("击退") && arc.Key == InputKeyCatalog.DisplayName(InputKey.J), "empty F shifted H");
            Check(arc.Seconds(1) == "0.1" && arc.Seconds(101) == "0.2", "rounded cooldown");
            Check(f.Slots[2].Detail.Contains($"消耗 {ManaRules.BreakCost} 蓝") &&
                f.Slots[6].Detail.Contains($"消耗 {ManaRules.CrossingCost} 蓝"), "mana costs");
            for (int i = 0; i < 10; i++) ReadFight();
            Check(original.SequenceEqual(File.ReadAllBytes(file)), "HUD modified the profile");
            Console.WriteLine("PASS HUD: summon gate, fox pact and pursuit costs, 7 starter slots, two learned forms, empty F, remapped H, cooldown, mana and save isolation");
        }

        static void Main()
        {
            Solo.CheckEntry();
            var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
                new JsonSerializerOptions { IncludeFields = true });
            new HudProbe().Exercise(cfg);
        }
    }
}
