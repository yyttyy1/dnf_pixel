using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

public static class J46Probe
{
    sealed class Memory : IProfileStore
    {
        internal GameProfile Data;
        internal bool Reject;
        public ProfileLoad Load() => new ProfileLoad { Profile = Data.Clone(), Status = ProfileLoadStatus.Current };
        public void Save(GameProfile p)
        {
            if (Reject) throw new IOException("synthetic disk failure");
            Data = ProfileCodec.Decode(ProfileCodec.Encode(p), SaveEnvelope.CurrentVersion);
        }
        public void MoveToTrash() => throw new InvalidOperationException();
        public string Description => "J46 memory only";
    }

    static void Require(bool ok, string message) { if (!ok) throw new Exception(message); }
    public static void Run(string config, string visuals)
    {
        var c = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(config), new JsonSerializerOptions { IncludeFields = true });
        var rows = File.ReadAllLines(visuals).Skip(1).Select(s => s.Split(',')).ToArray();
        var view = new HandProjection();
        foreach (var row in rows) view.Register(row[0],row[1],row[2],row[3]);
        var p = new GameProfile {level = c.progression.Last().level, gold = 100000};
        p.world.worldFlags.Add(ProgressionService.ChapterFlag);
        p.weaponForge.salt = 19; // G06 deterministic paid failures
        foreach (var level in c.progression)
            foreach (var token in level.unlocks ?? Array.Empty<string>())
                if (!token.StartsWith("skill.")) p.unlockedFeatures.Add(token);
        foreach (var def in c.items)
            if (def.kind == "material") p.materials.Add(new MaterialStack {itemId=def.id, quantity=500});
            else if (def.kind == "equipment") p.inventory.Add(new ItemInstance {instanceId="i_" + def.id, itemId=def.id});
        p.inventory.Add(new ItemInstance {instanceId="copy",itemId="tempered_blade",enhancement=3});
        p.itemSequence = p.inventory.Count;
        foreach (var plan in FixedOutfit.Plans) p.presets.Add(new EquipmentPreset {id=plan.Id,name=plan.Name,weapon="i_worn_sword"});
        var store = new Memory { Data = p };
        var s = new ProgressionService(c, store);
        const string seat = "A:1";
        bool Sync(int w = 0, HandProjection.Skin skin = default) => view.Refresh(seat,s,w,skin);
        void Expect(string expected) => Require(view.Current.Visual == expected, view.Current.Visual + " != " + expected);
        Require(Sync() && !Sync(), "initial bind and repeat draw"); Expect("worn_sword");
        Require(s.Equip("i_watchman_blade","weapon","ticket").Ok && Sync(), "equip"); Expect("watchman_blade");
        Require(s.Equip("i_worn_sword","weapon","ticket").Code == ProgressionCode.DuplicateRequest && !Sync(), "duplicate");
        store.Reject = true;
        Require(s.Equip("i_gatebreaker_edge","weapon").Code == ProgressionCode.SaveFailed && !Sync(), "failed save");
        store.Reject = false;
        foreach (var plan in FixedOutfit.Plans) Require(s.ApplyOutfit(plan.Id).Ok, plan.Id);
        foreach (var key in new[]{"build_a","build_c","build_b","build_a"})
        {
            Require(s.SwitchPreset(key).Ok && Sync(), key);
            Expect(key=="build_a" ? "tempered_blade" : key=="build_b" ? "gatebreaker_edge" : "watchman_blade");
        }
        var frozen = view.Current;
        s.SetBattleActive(true);
        Require(!s.Equip("i_worn_sword","weapon").Ok && !s.SwitchPreset("build_b").Ok &&
            !s.Unequip("weapon").Ok && !s.ApplyOutfit("build_c").Ok && !Sync(), "room lock");
        s.SetBattleActive(false);
        var encoded = ProfileCodec.Encode(s.Profile);
        var skin = new HandProjection.Skin(seat, frozen.Instance,"h11_wide");
        Sync(3); Expect("tempered_blade"); Require(view.Current.Sleeve == "sleeve", "W1:3 low bit");
        Sync(3,skin); Expect("h11_wide");
        Require(ProfileCodec.Encode(s.Profile) == encoded, "cosmetic mutated profile");
        Require(s.Equip("copy","weapon").Ok && Sync(3,skin), "same item, different instance");
        Expect("tempered_blade"); Require(view.Current.Instance == "copy" && view.Current.Forge == 0,"old enhancement leaked");
        Require(s.Unequip("weapon").Ok && Sync(3,skin), "unequip"); Expect("none");
        Require(view.Current.State == "empty" && frozen.Visual == "tempered_blade", "snapshot mutated");
        Require(s.Equip("i_worn_sword","weapon").Ok && Sync(), "restore");
        int fails=0;
        for (int n=0; n<5 && view.Current.Forge<3; ++n)
        {
            int before = view.Current.Forge;
            var result = s.Enhance("i_gatebreaker_edge",0,s.NextForgeRequest);
            Require(result.Ok && Sync()==result.EnhancementSucceeded, "shared forge: " + result.Message);
            Require(view.Current.Forge == before + (result.EnhancementSucceeded ? 1 : 0), "forge display");
            if (!result.EnhancementSucceeded) ++fails;
        }
        Require(fails > 0 && view.Current.Forge == 3, "failed enhancement and recovery");
        s = new ProgressionService(c,store); Sync(); Expect("worn_sword");
        Require(view.Current.Forge == 3, "reload");
        var q = s.Profile.Clone();
        var preset = CombatBuildFactory.ActivePreset(q);
        preset.weapon = "missing";
        Require(view.Resolve(seat,q,s.Catalog,0).State == "missingInstance", "dangling");
        preset.weapon = "i_ashguard_mail";
        Require(view.Resolve(seat,q,s.Catalog,0).State == "invalidWeapon", "slot");
        preset.weapon = "i_gatebreaker_edge"; q.level=1;
        Require(view.Resolve(seat,q,s.Catalog,0).State == "invalidWeapon", "level gate");
        q.level = p.level; q.classId="summoner";
        Require(view.Resolve(seat,q,s.Catalog,3).Visual == "none", "cross class");
        // J16 does not include G08. Only test the projection with synthetic staff definitions.
        foreach (var row in rows.Where(r=>r[0]=="summoner"))
        {
            var def = new ItemDefinition {id=row[1],kind="equipment",slot="weapon",requiredLevel=1};
            c.items = c.items.Append(def).ToArray();
            var item = new ItemInstance {itemId=def.id,instanceId="test_" + def.id};
            q.inventory.Add(item); preset.weapon = item.instanceId;
            var key = view.Resolve("B:1",q,s.Catalog,3,new HandProjection.Skin("B:1",item.instanceId,"h11_wide"));
            Require(key.Visual==def.id && key.Sleeve=="base", "C3 visual or forbidden skin");
        }
        Console.WriteLine("J46 J16 memory: equip, rollback, presets, room lock, skin, empty, shared forge +3 (failures={0}), reload, invalid references passed; 4 staff projection fixtures only.",fails);
    }
}
