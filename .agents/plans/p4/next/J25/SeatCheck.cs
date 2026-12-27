// Runs in a new sandbox only. No engine lifecycle, user files or network access.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

static class SeatCheck
{
    static int checks;
    static void Require(bool condition, string note)
    {
        if (!condition) throw new InvalidOperationException(note);
        ++checks;
    }

    public static void Main()
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        string root = Path.GetFullPath("profiles");
        Require(!Directory.Exists(root), "fresh test profile required");
        var roster = new CharacterRoster(root);
        string sword = CharacterRoster.Original;
        Campaign Open(string id)
        {
            var boot = new CharacterRoster(root);
            Require(!boot.Locked && boot.Selected == id, "roster selection");
            return new Campaign(config, boot.SavePath(id), boot.Get(id).ClassId);
        }
        void Seed(Campaign campaign)
        {
            Require(!campaign.StartSoloTrial() && !campaign.CanEcho, "premature entry");
            Require(campaign.Service.TryCommitAtomic(p => {
                foreach (var r in CampaignTables.Ledger.Where(x => x.Required == 1 && x.RewardId.StartsWith("c1_")))
                {
                    p.claimedRewards.Add(r.RewardId);
                    if (r.Kind == "encounter") p.world.worldFlags.Add(r.Trigger);
                }
                p.encounterCounter = 4;
                campaign.Service.AddExperience(p, config.progression.Sum(x => x.expToNext));
                return null;
            }, out string reason), reason);
            Require(campaign.SetSkill(SkillSlotF, null, campaign.SkillChoices[0].skill.id), campaign.Message);
            Require(campaign.Service.SwitchPreset(campaign.Summoner ? "build_b" : "build_a").Ok, "preset switch");
        }
        Seed(Open(sword));
        roster.CreateCampaign("雪岚", "summoner", config);
        string mage = roster.Selected;
        Seed(Open(mage));
        var snapshots = new[] {sword, mage}.ToDictionary(id => id, id => File.ReadAllText(roster.SavePath(id)));
        long run = 0;
        foreach (var id in new[] {mage, sword, mage, sword, mage})
        {
            roster.Select(id);
            var game = Open(id);
            bool caster = id == mage;
            var build = game.Service.CreateBuild();
            Require(game.Summoner == caster && game.P.level == 50 && game.RoomCount == 16, "class switch");
            Require(game.P.activePresetId == (caster ? "build_b" : "build_a"), "stale preset");
            Require(game.P.skillLoadout.Resolve(SkillSlotF, build) == (caster ? "summoner_drive" : "swordsman_whirlwind"), "stale skill");
            Require(roster.Preview(id, config).classId == game.P.classId, "wrong preview");
            Require(game.P.inventory.Any(item => item.itemId == (caster ? "worn_staff" : "worn_sword")), "weapon projection");
            Require(!game.StartSoloTrial() && !game.CanEcho && !game.ReadSummit().Ready, "level bypassed qualification");
            Require(game.OpenSite("gate") && game.SiteRow(0).title.StartsWith("C2-01"), "wrong south gate offer");
            game.PickSiteRow(0);
            Require(game.Running && game.Battle.EncounterId == "C2-01" && (game.Battle.Summon != null) == caster, "admission");
            Require(!game.Service.SwitchPreset("build_c").Ok && !game.SetSkill(SkillSlotF, null, null), "edited during fight");
            var contract = game.Battle.Summon;
            if (caster)
            {
                Require(contract.RunId > run && contract.Active == 0 && contract.Gear.Target is SummonGear, "stale observer");
                run = contract.RunId;
                game.Tick(game.Command(0, 0, a => a == Chase || a == Interact));
                Require(contract.Active == 1 && contract.Ward > 0 && ((SummonGear)contract.Gear.Target).CommandCount == 2, "command route");
            }
            game.Leave();
            Require(game.Walking && game.Service.ActiveAdventures == 0 && (!caster || contract.Active + contract.Ward == 0), "abandon retained pact");
            Require(snapshots.All(p => p.Value == File.ReadAllText(roster.SavePath(p.Key))), "seat file changed");
        }
        Console.WriteLine("5 boots, two Lv50 profiles, F slot/preset/weapon isolation, gate/pending exclusions, voluntary leave PASS");
        Mechanics(Open(mage));
        Console.WriteLine(checks + " assertions PASS");
    }

    static void Mechanics(Campaign campaign)
    {
        BattleSimulation Room(string id)
        {
            var room = new BattleSimulation(campaign.Service.Catalog.Config, true, campaign.Service.CreateBuild());
            room.StartEncounter(id, id.EndsWith("04") ? id.Substring(0,3) + "A" : null);
            SummonGear.Attach(room);
            return room;
        }
        // Deflect a live first arc. The passive companion by itself must never open the core.
        foreach (bool ward in new[]{false, true})
        {
            var room = Room("C4-04");
            room.Tick(new CombatCommand(guard: true));
            var boss = room.CourtKeeper;
            for (int tick = 0; tick < 1500 && !boss.IsAttacking; ++tick)
                room.Tick(new CombatCommand(ward: ward && boss.IsWarning && boss.StateDurationMs - boss.StateMs < 65));
            Require(boss.IsAttacking && boss.CurrentAttack.id == "court_arc", "arc never resolved");
            while (boss.IsAttacking) room.Tick(default);
            Require(room.CourtCoreOpen == ward && (room.Hp == room.MaxHp) == ward, "arc core and actual parry disagree");
        }
        // A seal is the scribe's live wall. Only a hand strike may clip a panel.
        var gate = Room("C4-02");
        for(int i=0; i<600 && gate.CourtWall?.Active != true; ++i) gate.Tick(default);
        var wall = gate.CourtWall;
        Require(wall != null && wall.Active && wall.Lower && wall.Upper, "no seal");
        gate.Tick(new CombatCommand(chase:true));
        gate.Tick(new CombatCommand(chase:true));
        Require(wall.Lower && wall.Upper, "pet operated seal");
        for(int i=0; i<150 && wall.Active && wall.Lower && wall.Upper; ++i)
            gate.Tick(new CombatCommand(horizontal:1, basicAttack:true));
        Require(!wall.Lower || !wall.Upper, "hand failed to break seal");
        Console.WriteLine("C4 arc with/without player ward, live wall pet vs hand PASS");
    }
}
