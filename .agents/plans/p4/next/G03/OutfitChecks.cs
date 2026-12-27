using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;
using M4.SoloTrial;
using static DnfPixel.Adventure.CampaignTables;

internal static class OutfitChecks
{
    static CombatConfig config;
    static ProgressionService s;
    static GameProfile P => s.Profile;
    static string path;
    static void Assert(bool ok, string detail) { if (!ok) throw new InvalidOperationException(detail); }
    static void Ok(ProgressionResult result) => Assert(result.Ok, result.Message);
    static void Reload() => s = new ProgressionService(config, new ProfileStorage(path));
    static CombatEvent Victory(string id) => new CombatEvent(CombatEventType.RoomCleared, detail:id);

    static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        foreach (var row in config.firstClears) row.optionalPool = 0;
        foreach (string route in new[]{"standard","bridge","clock"})
        {
            path = Path.GetFullPath(route+".json");
            Reload();
            var old = P.presets.Select(x => (x.id,x.weapon)).ToArray();
            Assert(LegacyBridge.Prepare(s,Ledger,out string error),error);
            Assert(P.presets.Count == 3 && old.SequenceEqual(P.presets.Take(2).Select(x => (x.id,x.weapon))),"old A/B");
            var start = ProfileCodec.Encode(P);
            Assert(!s.ApplyOutfit("build_b").Ok && ProfileCodec.Encode(P) == start,"premature batch");
            var first = new ChapterClaims(s,Ledger.Take(10).ToArray(),Routes,null);
            Ok(first.OnCombat("standard","C1-01",Victory("C1-01"),"start"));
            Ok(first.Claim("standard","claim:patrol_report","report"));
            if (route != "standard") Assert(new WorldService(s).Repair(route,"repair").Ok,"repair");
            foreach (var key in Routes.Where(r => r.Route == route && r.Step > 2).Select(r => r.Trigger).Distinct())
                Ok(key.StartsWith("clear:") ? first.OnCombat(route,key.Substring(6),Victory(key.Substring(6)),key) : first.Claim(route,key,key));
            var region = new RegionalClaims(s,Regions,Nodes,Ledger);
            var graph = new ChapterGraph(Regions,Nodes,Ledger.Select(r=>new RewardLink { RewardId = r.RewardId, Trigger = r.Trigger }).ToArray());
            for (int i=0;i<27;++i)
            {
                var step = graph.Read(P).Main.First();
                Ok(region.Submit(new ChapterIntent(step, step.Action == ChapterAction.Fight ? Victory(step.NodeId) : (CombatEvent?)null)));
            }
            Assert(P.level == 90 && !s.ApplyOutfit("build_c").Ok,"uncrafted C");
            foreach (var recipe in config.recipes) Ok(s.Craft(recipe.id,s.NextForgeRequest));
            Assert(P.inventory.Count == 18 && P.recipes.Count == 14,"guaranteed gear");
            foreach (string id in new[]{"build_a","build_b","build_c"}) Ok(s.ApplyOutfit(id));
            Reload();
            Assert(P.activePresetId == "build_c" && s.CreateBuild().basicHitMpBonus == 6,"reload");
            Console.WriteLine(route+": zero optional drops, Lv90, 14 recipes, 3 saved outfits PASS");
        }
        Transactions();
        Battle();
        Ceiling();
    }

    static ItemInstance Item(string id) => P.inventory.First(x=>x.itemId == id);
    static BuildPreview Select(string plan)
    {
        Ok(s.SwitchPreset(plan));
        Reload();
        Assert(P.activePresetId == plan, "preset reload");
        return new CombatBuildFactory(s.Catalog).Preview(P);
    }

    static void Transactions()
    {
        string before = ProfileCodec.Encode(P);
        using (new FileStream(path+".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            Assert(s.ApplyOutfit("build_a").Code == ProgressionCode.SaveFailed, "write lock");
        Assert(ProfileCodec.Encode(P) == before,"write failure changed memory");
        Reload();
        Assert(ProfileCodec.Encode(P) == before,"write failure changed disk");
        s.SetBattleActive(true);
        Assert(s.ApplyOutfit("build_a").Code == ProgressionCode.Locked &&
            s.SwitchPreset("build_b").Code == ProgressionCode.Locked && s.Unequip("weapon").Code == ProgressionCode.Locked,
            "equipment changed in battle");
        s.SetBattleActive(false);
        string[] ids = {"swordsman_whirlwind","swordsman_parry","swordsman_skyfall"};
        var slots = new[]{InputActionId.SkillSlotF,InputActionId.SkillSlotG,InputActionId.SkillSlotH};
        for (int i=0;i<3;++i) Assert(s.TrySetSkill(slots[i],null,ids[i],out string error),error);
        Ok(s.Equip(Item("pit_shoulders").instanceId,"shoulder"));
        Ok(s.ApplyOutfit("build_c"));
        var saved = CombatBuildFactory.ActivePreset(P).Clone();
        Assert(saved.shoulder == Item("pit_shoulders").instanceId,"extra slot lost");
        foreach (var id in new[]{"build_a","build_b","build_c"})
        {
            var build = Select(id).Build;
            Assert(P.skillLoadout.Snapshot(build).SequenceEqual(ids),"switched skill bar");
            Assert(id == "build_c" || string.IsNullOrEmpty(CombatBuildFactory.ActivePreset(P).shoulder),"slot leaked");
        }
        Assert(EquipmentPreset.Slots.All(slot=>saved.Get(slot) == CombatBuildFactory.ActivePreset(P).Get(slot)),"lost snapshot");
        Ok(s.Unequip("shoulder"));
        Console.WriteLine("atomic rollback, combat lock, 4+3 skill bar independent, preserved 12-slot snapshot PASS");
    }

    static void Near(float got, float expected, string label) => Assert(Math.Abs(got-expected) < .01f,$"{label}: {got} != {expected}");
    static void Tick(BattleSimulation b,int n) { for(int i=0;i<n;++i)b.Tick(default); }

    static void Battle()
    {
        var a = Select("build_a").Build;
        Near(a.cooldownScale,.70f,"wind + compass");
        Near(a.chaseHitCooldownRefundMs,1000,"sword + bracelet");
        Near(a.damageTakenPercent,20,"wind taken");
        Ok(s.Unequip("boots"));
        Near(s.CreateBuild().maxHp-a.maxHp,15,"wind HP");
        Near(s.CreateBuild().cooldownScale,.95f,"no set multiplier");
        Ok(s.ApplyOutfit("build_a"));
        float Chase(bool miss, bool refund)
        {
            var copy = a.Clone();
            if (!refund) copy.chaseHitCooldownRefundMs = 0;
            var room = new BattleSimulation(config,false,copy);
            room.StartRoom(1);
            foreach (var e in room.Enemies) { e.X = 360; e.Y = room.Y; e.Health = 9999; }
            room.Tick(new CombatCommand(basicAttack:true)); Tick(room,35);
            foreach (var e in room.Enemies) e.X = miss ? 900 : 410;
            room.Tick(new CombatCommand(chase:true)); Tick(room,70);
            Assert(room.ChaseCooldownMs > 0,"failed to start chase");
            return room.ChaseCooldownMs;
        }
        // A successful chase adds 55ms of hit stop. Compare like-for-like actions.
        float miss = Chase(true,true), hit = Chase(false,true), control = Chase(false,false);
        Near(miss,Chase(true,false),"empty strike should not refund");
        Near(control-hit,1000,"chase landed on two targets");
        var trial = new TrialRoom(config,Rules.Single(),Cues);
        var clears = P.world.worldFlags.Where(x=>x.StartsWith("clear:")).Select(x=>x.Substring(6)).ToHashSet();
        Assert(trial.Enter(ChapterGraph.Trial,P,clears,a,Array.Empty<string>(),1),"trial entry");
        var final = trial.Build;
        Assert(final.maxHp == 100 && final.maxMp == 100 && final.attackScale == 1 && final.damageReductionPercent == 0 &&
               final.damageTakenPercent == 20 && final.chaseHitCooldownRefundMs == 1000,"trial projection");
        var wind = new TrialPlayer(config,final,P.unlockedSkills.ToHashSet(),280,500);
        wind.Pulse(360,500,20);
        Near(wind.Hp,76,"wind actual damage");
        Console.WriteLine($"A: chase hit={hit:0.0}ms control={control:0.0}ms miss={miss:0.0}ms, two targets one refund; -15 HP, trial 20 -> 24 taken PASS");

        var b = Select("build_b");
        Assert(b.Build.perfectBlockBreakBonusPercent == 100 && b.Overflow.Contains("25%"),"guard overflow");
        Ok(s.Equip(Item("moon_earring").instanceId,"earring"));
        Assert(Select("build_b").Overflow.Contains("35%"),"earring overflow");
        Ok(s.Equip(Item("echo_charm").instanceId,"necklace"));
        Near(s.CreateBuild().perfectBlockBreakBonusPercent,85,"guard with echo");
        float Break(bool perfect)
        {
            var actor = new TrialPlayer(config,b.Build,P.unlockedSkills.ToHashSet(),280,500);
            float damage = 0;
            bool Hit(SkillEvent e,float d) {damage += d;return true;}
            if (perfect)
            {
                actor.Tick(new CombatCommand(guard:true),Hit);
                Assert(actor.Pulse(360,500,10) == "PerfectBlock","guard timing");
                for(int i=0;i<80;i++) actor.Tick(default,Hit);
            }
            actor.Tick(new CombatCommand(@break:true),Hit);
            for(int i=0;i<90;i++) actor.Tick(default,Hit);
            Assert(damage>0,"no break");
            return damage;
        }
        Near(Break(true),2*Break(false),"guard damage");
        Console.WriteLine("B: real perfect block doubles next break, overflow 25 -> 35; swap necklace -> 85% PASS");
        var c = Select("build_c").Build;
        foreach(int lost in new[]{30,31})
        {
            var actor = new TrialPlayer(config,c,P.unlockedSkills.ToHashSet(),280,500);
            actor.Drain();
            actor.Pulse(360,500,lost*c.maxHp/100f);
            for (int i=0;i<50;i++) actor.Tick(default,(e,d)=>true);
            actor.Tick(new CombatCommand(basicAttack:true),(e,d)=>true);
            for (int i=0;i<50;i++) actor.Tick(default,(e,d)=>true);
            Near(actor.Mp,lost==30 ? 22 : 14,"HP threshold");
            for (int i=0;i<3000;i++) actor.Tick(new CombatCommand(basicAttack:true),(e,d)=>true);
            Near(actor.Mp,c.maxMp,"MP limit");
        }
        Console.WriteLine("C: basic strike at 70% HP restores 22 MP; 69% HP restores 14 MP PASS");
    }

    static void Ceiling()
    {
        var mods = new List<ModifierDefinition>();
        foreach (var m in config.modifiers) for(int i=0;i<3;++i) mods.Add(m);
        for (int i=0;i<2;++i)
        {
            var report = new BuildPreview(new CombatBuild(),mods,10);
            var b = report.Build;
            Near(b.cooldownScale,.6f,"cooldown ceiling");
            Assert(b.damageTakenPercent == 35 && b.basicHitMpBonus == 8 && b.basicHitHighHpBonus == 12 &&
                b.chaseHitCooldownRefundMs == 1200 && b.perfectBlockBreakBonusPercent == 100 &&
                report.Overflow.Split('、').Length == 6,"six capped groups");
            mods.Reverse();
        }
        Console.WriteLine("Six overloaded modifier groups in forward and reverse order PASS");
    }
}
