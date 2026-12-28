// Managed only. The caller supplies an empty working directory and copies the four demo packs.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;

internal static class TwinProbe
{
    const string Sword = "swordsman", Mage = "summoner";
    static void Need(bool ok, string reason) { if (!ok) throw new InvalidOperationException(reason); }

    static void Mods()
    {
        string user = Path.GetFullPath("mock/DuskBell/TwinJourney15");
        string root = Path.Combine(user,"local-appearance");
        string profile = Path.Combine(user,"CampaignProfile");
        var before = Directory.GetFiles(profile,"*",SearchOption.AllDirectories).ToDictionary(n => n, File.ReadAllBytes);
        Need(before.Count > 0,"expected synthetic roster");
        var skins = new SkinModStore(root);
        var resident = new ResidentModStore(root);
        var town = new TownModStore(File.ReadAllBytes("town_base.bytes"),root);
        var slot = ResidentModSlot.Find("granny","03B");
        const string maple = "ember-maple", lilac = "lilac-orbit", tea = "ginkgo-tea";
        Need(skins.Issues.Count == 0 && resident.Issues.Count == 0 && town.Issues.Count == 0,"demo pack refused");
        Need(skins.ForActor(Sword).Single().Patches.Length == 10 && skins.ForActor(Mage).Single().Colors.Any(),"skins");
        Need(!skins.TrySelect(Mage,maple,out _) && !skins.TrySelect(Sword,lilac,out _),"wrong profession");
        Need(skins.TrySelect(Sword,maple,out _) && skins.TrySelect(Mage,lilac,out _),"apply skins");
        Need(resident.Packs.Single().Id == tea && resident.TrySelect(slot,tea,out _),"resident choice");
        Need(town.Select(town.Packs.Single(),out _),"town choice");
        skins = new SkinModStore(root);
        void Readback()
        {
            resident.Reload(); town.Reload(); skins.Reload();
            Need(skins.Selected(Mage)?.Id == lilac && resident.Selected(slot)?.Id == tea &&
                town.Active?.Id == "jade-koi" && town.Active.Tiles.Count(t => t != null) == 4,"lost choices");
        }
        Readback();
        Need(skins.Selected(Sword)?.Id == maple && skins.TrySelect(Sword,null,out _),"reset sword");
        Readback();
        Need(skins.Selected(Sword) == null && Directory.GetFiles(profile,"*",SearchOption.AllDirectories).Length == before.Count &&
             before.All(p => p.Value.SequenceEqual(File.ReadAllBytes(p.Key))),"profile or skin changed");
        Console.WriteLine("PASS Mods: both professions, reject cross-class, granny, four town tiles, reload, independent reset, roster unchanged");
    }

    static void Summons(CombatConfig cfg)
    {
        Need(ManaRules.Policy == "original" && SummonPact.ChoiceCount == 6,"changed mana or skill policy");
        int[] petCosts = {32,25,22};
        InputActionId[] petKeys = {InputActionId.Chase,InputActionId.Break,InputActionId.Guard};
        for (int k = 0; k < SummonPact.ChoiceCount; k++)
        {
            string id = SummonPact.ChoiceId(k), path = Path.GetFullPath(id+".json");
            int slot = k % 3, pet = Math.Max(0,SummonPact.ChoicePet(k));
            var c = new Campaign(cfg,path,Mage);
            c.Service.AddExperience(c.P,cfg.progression.Take(49).Sum(r => r.expToNext));
            var key = Campaign.Slots[slot];
            Need(c.SetSkill(key,null,id),id+": "+c.Message);
            c = new Campaign(cfg,path,Mage);
            c.Selected = c.Options.FindIndex(o => o.name.StartsWith("C1-01"));
            Need(c.Selected >= 0,"missing C1-01");
            c.Confirm();
            var b = c.Battle;
            Need(c.Running && c.Summoner && b.Summon != null && b.SummonSlot(slot) == id &&
                !c.SetSkill(key,id,null),"battle admission or loadout lock: "+id);
            void Press(InputActionId action) => c.Tick(c.Command(0,0,a => a == action));
            float mp = b.Mp;
            Press(key);
            Need(b.GetSkillAvailability(id) == SkillAvailability.NeedsPartner && b.Mp == mp &&
                b.GetSkillCooldownMs(id) == 0,"paid before partner: "+id);
            // Face away for the owl's immediate intercept. A level-50 hit can clear this starter room.
            c.Tick(c.Command(pet == 1 ? -1 : 0,0,a => a == petKeys[pet]));
            Need(b.Summon.IsActive(pet) && b.Summon.Active == 1 && mp-b.Mp == petCosts[pet],
                $"partner: {id} active={b.Summon.IsActive(pet)} count={b.Summon.Active} paid={mp-b.Mp} expected={petCosts[pet]} message={b.Summon.Hint}");
            for (int i = 0; i < 80 && b.GetSkillAvailability(id) == SkillAvailability.NeedsTarget; i++)
                c.Tick(new CombatCommand(1));
            Need(b.GetSkillAvailability(id) == SkillAvailability.Ready,"availability: "+id);
            mp = b.Mp;
            Press(key);
            Need(mp-b.Mp == SummonPact.ChoiceCost(k) && b.GetSkillCooldownMs(id) > 0,"cost or cooldown: "+id);
            c.Leave();
            Need(c.Walking,"failed to leave C1-01");
            Console.WriteLine("PASS C1-01: {0} {1} partner={2} skill={3}",key,id,petCosts[pet],SummonPact.ChoiceCost(k));
        }
    }

    static void Main()
    {
        Solo.CheckEntry();
        Mods();
        Summons(JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true }));
    }
}
