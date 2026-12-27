using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.StoneReview;

static class Originals
{
    const string Sword = "swordsman", Mage = "summoner", Blade = "swordsman_edge_storm";
    static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields = true };
    static void Need(bool ok, string message) { if (!ok) throw new Exception(message); }

    static object Replay(CombatConfig source, SkillDefinition skill)
    {
        string id = skill.id, key = id.Substring("summoner_".Length);
        var build = new CombatBuild(new[] { "summoner_basic", id }.Distinct().ToArray()) { maxMp = 400 };
        var slots = SkillLoadout.IsChoice(id) ? new[] { id } : Array.Empty<string>();
        var battle = new BattleSimulation(source, false, build, slots);
        battle.StartRoom(1);
        battle.EnableSummoner();
        var receipts = new List<object>();
        int tick = 0, accepted = 0;
        long run = 0;
        battle.SummonSignal += e => {
            Need(e.RunId == run, "stale run " + id);
            if (e.Kind == "summon.command." + key) ++accepted;
            receipts.Add(new { tick, e.Kind, e.Outcome, e.CommandSequence, e.PetInstanceId, e.AttackSequence, e.Amount });
        };
        void Step(CombatCommand command = default) { ++tick; battle.Tick(command); }
        var fox = new CombatCommand(chase:true);
        var owl = new CombatCommand(@break:true);
        var stone = new CombatCommand(guard:true);
        var cast = new CombatCommand(equippedSkillId:id);

        object Play()
        {
            tick = accepted = 0;
            run = battle.Summon.RunId;
            receipts.Clear();
            foreach (var enemy in battle.Enemies) { enemy.X = battle.X + 60; enemy.Y = battle.Y; enemy.Health = 10000; }
            switch (key)
            {
                case "basic": Step(new CombatCommand(basicAttack:true)); break;
                case "ember": Step(fox); Step(fox); break;
                case "mist": Step(owl); break;
                case "stone": Step(stone); Step(stone); break;
                case "ward": Step(new CombatCommand(ward:true)); break;
                case "wind": Step(new CombatCommand(updraft:true)); break;
                case "blink": Step(new CombatCommand(traverse:true)); break;
                case "jump": Step(new CombatCommand(jump:true)); break;
                case "rally":
                    Step(fox);
                    for (int i=0; i<9; ++i)
                    {
                        Step(new CombatCommand(basicAttack:true));
                        for (int pause=0; pause<39; ++pause) Step();
                    }
                    Need(battle.Summon.Bond == 100, "rally charge");
                    for (int i=0; i<36; ++i) Step(new CombatCommand(basicAttack:i==0, held:SummonHold.Attack));
                    break;
                default:
                    int pet = SummonPact.ChoicePet(SummonPact.ChoiceSlot(id));
                    Step(pet == 2 ? stone : pet == 1 ? owl : fox);
                    Need(battle.GetSkillAvailability(id) == SkillAvailability.Ready, "partner " + id);
                    Step(cast);
                    while (tick < 40) Step(key == "return_arc" && tick == 24 ? cast : default);
                    break;
            }
            Need(accepted == (key == "ember" || key == "stone" ? 2 : 1), "command count " + id);
            return new { id, ticks = tick, battle.Mp, enemyHp = battle.Enemies.Sum(e => e.Health), events = receipts.ToArray() };
        }

        var first = Play();
        battle.RetryRoom();
        Need(run != battle.Summon.RunId && battle.Mp == 400 && battle.Summon.Active == 0, "retry " + id);
        var again = Play();
        Need(JsonSerializer.Serialize(first, Json) == JsonSerializer.Serialize(again, Json), "replay drift " + id);
        return first;
    }

    static void Main()
    {
        Check.Probe(); // original P29 probe, renamed in the private build only
        var source = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), Json);
        var snapshot = JsonSerializer.Serialize(source, Json);
        var rows = new List<object>();
        var commands = new List<object>();
        foreach (var job in new[] { Sword, Mage })
        {
            var cfg = SummonGrowth.Project(source, job);
            foreach (var skill in cfg.skills.Where(s => s.@class == job))
            {
                if (job == Mage) commands.Add(Replay(source, skill));
                foreach (string segment in skill.segments.Select(p => p.id).DefaultIfEmpty(""))
                {
                    var result = SegmentDiff.Inspect(cfg, job, skill.id, segment);
                    Need(!result.Authorized, "unexpected grant");
                    rows.Add(new { job, skill = skill.id, segment, result.Declared, result.Reason, result.Proposal, result.Authorized });
                }
            }
        }
        Need(JsonSerializer.Serialize(source, Json) == snapshot, "review mutated source");
        var refusals = new List<string>();
        void Deny(string expected, CombatConfig cfg, string job = Sword, string id = Blade,
                  string part = "wave", string field = SegmentDiff.Carrier)
        {
            var value = SegmentDiff.Inspect(cfg, job, id, part, field);
            Need(!value.Authorized && !value.Proposal && value.Reason == expected, expected);
            refusals.Add(expected);
        }
        var mage = SummonGrowth.Project(source, Mage);
        Deny("MISSING_SKILL", null);
        Deny("MISSING_SKILL", source, id:"dojo_2");
        Deny("CLASS", mage, Mage);
        Deny("MISSING_SEGMENT", source, part:"swing");
        Deny("OUT_OF_SCOPE", source, field:"segments[].events[].active");
        Deny("OUT_OF_SCOPE", source, field:"RestoreMp");
        foreach (var cmd in mage.skills.Where(s => s.@class == Mage))
            Deny("TRACE_LABEL_ONLY", mage, Mage, cmd.id, "out");
        var fake = JsonSerializer.Deserialize<CombatConfig>(snapshot, Json);
        var blade = fake.Skill(Blade);
        var wave = blade.segments.Single(p => p.id == "wave");
        var command = SummonGrowth.Project(fake, Mage);
        command.Skill("summoner_feather").segments = new[] { wave };
        Deny("COMMAND_DRIFT", command, Mage, "summoner_feather");
        wave.events[0].active = false;
        Deny("SHAPE_DRIFT", fake);
        blade.overrideSlots = Array.Empty<string>();
        Deny("NO_FIELD", fake);
        blade.overrideSlots = new[] { SegmentDiff.Carrier, SegmentDiff.Carrier };
        Deny("AMBIGUOUS_FIELD", fake);
        blade.segments = blade.segments.Append(wave).ToArray();
        Deny("AMBIGUOUS_SEGMENT", fake);
        fake.skills = fake.skills.Append(blade).ToArray();
        Deny("AMBIGUOUS_SKILL", fake);
        File.WriteAllText("review.json", JsonSerializer.Serialize(new { rows, commands, refusals }, Json));
        Console.WriteLine($"PASS {rows.Count} review rows, {commands.Count} commands + retries, {refusals.Count} refusals");
    }
}
