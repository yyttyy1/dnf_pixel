using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

// Offline, compiled separately with each candidate. No serializers for profiles, no skill patches.
static class Check
{
    static readonly InputActionId[] Slots = { InputActionId.SkillSlotF, InputActionId.SkillSlotG, InputActionId.SkillSlotH };
    static void Need(bool valid, string context) { if (!valid) throw new Exception(context); }

    static object Job(CombatConfig source, string job)
    {
        var cfg = SummonGrowth.Project(source, job);
        var catalog = new ProgressionCatalog(cfg);
        var factory = new CombatBuildFactory(catalog);
        var own = cfg.skills.Where(s => s.@class == job).ToArray();
        var levels = cfg.progression.SelectMany(row => row.unlocks.Where(u => u.StartsWith("skill."))
            .Select(u => (id: u.Substring(6), row.level))).ToDictionary(x => x.id, x => x.level);
        Need(own.Length == levels.Count && ProgressionCatalog.MaxLevel == 50, job + " skill count/cap");
        var p = new GameProfile { classId = job };
        p.presets.Add(new EquipmentPreset { id = p.activePresetId });
        // Deliberately include premature, foreign and unknown skills in a synthetic input list.
        p.unlockedSkills.AddRange(cfg.skills.Select(s => s.id));
        p.unlockedSkills.AddRange(new[] { "unknown", "summoner_shelter", "swordsman_edge_storm" });
        int gates = 0;
        for (p.level = 1; p.level <= 50; ++p.level)
        {
            var build = factory.Create(p);
            foreach (var id in p.unlockedSkills.Distinct())
            {
                bool learned = levels.TryGetValue(id, out int unlock) && p.level >= unlock;
                Need(build.HasUnlockedSkill(id) == learned, "learn " + id);
                foreach (var slot in Slots)
                {
                    var result = SkillLoadout.Empty.Change(slot, null, id, build, out var equipped);
                    Need((result == null) == (learned && SkillLoadout.IsChoice(id)), "bind " + id);
                    if (result == null) Need(equipped.Resolve(slot, build) == id, "lookup " + id);
                    ++gates;
                }
            }
        }
        p.level = 50;
        var full = factory.Create(p);
        var choices = own.Where(s => SkillLoadout.IsChoice(s.id)).Select(s => s.id).ToArray();
        var states = new Dictionary<string, string>();
        int sets = 0;
        foreach (var a in choices.Append(null)) foreach (var b in choices.Append(null)) foreach (var c in choices.Append(null))
        {
            var ids = new[] { a,b,c };
            var used = ids.Where(id => id != null).ToArray();
            var load = SkillLoadout.Empty;
            bool ok = true;
            for (int i = 0; i < ids.Length; i++)
                if (ids[i] != null && load.Change(Slots[i], null, ids[i], full, out load) != null) { ok = false; break; }
            Need(ok == (used.Distinct().Count() == used.Length), "duplicate slot");
            if (!ok) continue;
            Need(load.Snapshot(full).SequenceEqual(ids), "slot order");
            var sim = new BattleSimulation(cfg, false, full, ids);
            if (job == "summoner") sim.EnableSummoner();
            foreach (var id in used) states[id] = sim.GetSkillAvailability(id).ToString();
            ++sets;
        }
        var missing = choices.LastOrDefault();
        if (missing != null)
        {
            p.unlockedSkills.RemoveAll(id => id == missing);
            Need(!factory.Create(p).HasUnlockedSkill(missing), "level alone must not grant " + missing);
        }
        var gear = cfg.items.Where(i => i.kind == "equipment").ToArray();
        catalog.BackfillLegacySlots(p);
        foreach (var item in gear)
            Need(catalog.CheckEquipment(p, item, item.slot, out var msg) == ProgressionCode.Ok, item.id + msg);
        return new { job, gates, sets, gear, skills = own.Select(s => new {
            s.id, s.name, s.kind, s.mp, s.cooldown, s.overrideSlots, segments = s.segments.Length,
            level = levels[s.id], choice = SkillLoadout.IsChoice(s.id),
            initial = states.GetValueOrDefault(s.id), preferred = SkillLoadout.Empty.PreferredEmptySlot(s.id,full).ToString()
        }) };
    }

    static object Effects()
    {
        var reverse = EchoPattern.All.Select(pattern => {
            var effects = new List<ModifierDefinition>();
            pattern.AddTo(effects);
            return new { item = pattern.Item, slot = pattern.Slot, effects };
        }).ToArray();
        var seals = Refining.Plans.Select(plan => {
            var p = new GameProfile { refining = plan.Seal | plan.Opener };
            var preset = new EquipmentPreset { id = p.activePresetId };
            p.presets.Add(preset);
            plan.Set(preset,true);
            var effects = new List<ModifierDefinition>();
            Refining.AddEffects(p, p.activePresetId, effects);
            return new { item = plan.Name + "炉印", slot = plan.Slot, effects };
        }).ToArray();
        return new { reverse, seals };
    }

    static object OriginalCast(CombatConfig source)
    {
        const string id = "swordsman_edge_storm";
        var p = new GameProfile { level = 50 };
        p.presets.Add(new EquipmentPreset { id = p.activePresetId });
        p.unlockedSkills.AddRange(source.skills.Select(s => s.id));
        var build = new CombatBuildFactory(new ProgressionCatalog(source)).Create(p);
        var sim = new BattleSimulation(source, false, build, new[] { id });
        var before = sim.Mp;
        sim.Tick(new CombatCommand(equippedSkillId: id));
        var after = sim.Mp;
        var cd = sim.GetSkillCooldownMs(id);
        Need(sim.EquippedSkillId == id && before - after == source.Skill(id).mp && cd > 0, "base cost");
        int ticks = 1;
        while (sim.EquippedSkillId == id && ++ticks < 300) sim.Tick(default);
        Need(ticks < 300 && sim.GetSkillCooldownMs(id) > 0, "base finish");
        return new { before, after, cdAfterFirstTickMs = cd, finishTick = ticks, cdAtFinishMs = sim.GetSkillCooldownMs(id) };
    }

    static void Main()
    {
        var options = new JsonSerializerOptions { IncludeFields = true };
        var source = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),options);
        var runs = source.skills.SelectMany(skill => new[] { false,true }.Select(hit => ShapeProbe.Run(source,skill,hit)));
        var result = new { jobs = new[] { Job(source,"swordsman"), Job(source,"summoner") }, effects = Effects(), runs,
            originalCast = OriginalCast(source) };
        File.WriteAllText("probe.json", JsonSerializer.Serialize(result,options));
        Console.WriteLine("PASS original timelines, levels 1-50, F/G/H loadouts, equipment and forge sources");
    }
}
