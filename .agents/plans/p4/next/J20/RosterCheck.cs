using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    public static class RosterCheck
    {
        const string Sword = "swordsman", Staff = "summoner", Default = CharacterRoster.Original;

        static void Check(bool ok, string msg)
        {
            if (!ok) throw new InvalidDataException("J20: " + msg);
        }

        static void Reject(Action action, string msg)
        {
            try { action(); }
            catch (Exception ex) when (ex is ArgumentException || ex is IOException || ex is InvalidOperationException) { return; }
            throw new InvalidDataException("J20 accepted " + msg);
        }

        static void Equipment(Campaign game, CombatConfig shared, string classId)
        {
            string weapon = classId == Sword ? "worn_sword" : "worn_staff";
            string foreign = classId == Sword ? "worn_staff" : "worn_sword";
            var p = game.P;
            var service = game.Service;
            var build = service.CreateBuild();
            Check(p.classId == classId && p.inventory.Count == 1 && p.inventory[0].itemId == weapon &&
                p.presets.Count == 3 && p.presets.All(x => x.id == "build_c" ? string.IsNullOrEmpty(x.weapon) :
                    x.weapon == p.inventory[0].instanceId), "starter and presets");
            Check(p.unlockedSkills.Count == (classId == Sword ? 4 : 9) && p.unlockedSkills.All(id =>
                build.HasUnlockedSkill(id) && service.Catalog.Config.Skill(id).@class == classId), "initial skills");
            Check(game.SkillChoices.All(x => x.skill.@class == classId) &&
                game.SkillChoices.Length == (classId == Sword ? 4 : 0), "class-only choices");
            var other = new ProgressionCatalog(SummonGrowth.Project(shared, classId == Sword ? Staff : Sword));
            foreach (var item in other.Config.items.Where(i => i.slot == "weapon"))
                Check(service.Catalog.CheckEquipment(p, item, "weapon", out _) == ProgressionCode.Locked, "foreign weapons");
            var corrupt = p.Clone();
            corrupt.inventory.Add(new ItemInstance { instanceId = "cross", itemId = foreign });
            corrupt.presets[1].weapon = "cross";
            Reject(() => service.Catalog.ValidateProgress(corrupt), "inactive invalid preset");
            Reject(() => ProfileCodec.Encode(corrupt), "foreign inventory");
            var invalidSkill = p.Clone();
            invalidSkill.unlockedSkills.Add(classId == Sword ? "summoner_basic" : "swordsman_chase");
            Reject(() => service.Catalog.ValidateProgress(invalidSkill), "foreign skill");
            Check(!service.TrySetSkill(InputActionId.SkillSlotF, null,
                classId == Sword ? "summoner_drive" : "swordsman_whirlwind", out _), "foreign skill binding");
            Check(service.SwitchPreset("build_b").Ok && service.Unequip("weapon").Ok &&
                string.IsNullOrEmpty(CombatBuildFactory.ActivePreset(game.P).weapon) &&
                service.Equip(p.inventory[0].instanceId, "weapon").Ok &&
                CombatBuildFactory.ActivePreset(game.P).weapon == p.inventory[0].instanceId, "preset and equipment change");
        }

        static void OldFormats(string folder, CombatConfig config, GameProfile seed)
        {
            string[] payloads = { ProfileCodec.EncodeLegacyV0(seed), ProfileCodec.EncodeLegacyV1(seed),
                ProfileCodec.EncodeLegacyV2(seed), ProfileCodec.Encode(seed), ProfileCodec.Encode(seed) };
            for (int version = 0; version < payloads.Length; version++)
            {
                var row = JsonNode.Parse(payloads[version]).AsObject();
                row.Remove("classId");
                row.Remove("refining");
                row.Remove("echo");
                if (version < 4) row.Remove("weaponForge");
                string path = Path.Combine(Directory.CreateDirectory(Path.Combine(folder,"old"+version)).FullName, "save.json");
                byte[] data = Encoding.UTF8.GetBytes(SaveEnvelope.Create(row.ToJsonString(), version));
                bool backup = version == 4;
                File.WriteAllBytes(backup ? path+".bak" : path, data);
                if (backup) File.WriteAllText(path, "bad");
                var migrated = new Campaign(config, path);
                Check(migrated.P.classId == Sword && migrated.P.inventory.Single().itemId == "worn_sword" &&
                    migrated.P.presets.Count == 3 && migrated.Service.SaveNow(out _) &&
                    File.ReadAllBytes(path+".v"+version+".original").SequenceEqual(data), "legacy version " + version);
                Check(ProfileCodec.Encode(new Campaign(config,path).P) == ProfileCodec.Encode(migrated.P), "legacy drift " + version);
            }
            Console.WriteLine("J20 old saves PASS: v0-v4 class fallback, v4 backup, archived source and v6 reload");
        }

        public static void Run(string folder)
        {
            if (Directory.EnumerateFileSystemEntries(folder).Any()) throw new ArgumentException("Requires empty folder");
            var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Project/Assets/Data/Campaign.json"),
                new JsonSerializerOptions { IncludeFields = true });
            var source = config.items.Select(i => i.id).ToArray();
            string rosterFile = Path.Combine(folder, "characters.json");
            const string v1 = "{\"selected\":\"default\",\"slots\":[[\"default\",\"原名\",false]]}";
            string checksum = Convert.ToBase64String(SHA256.HashData(Encoding.UTF8.GetBytes(v1)));
            File.WriteAllText(rosterFile, JsonSerializer.Serialize(new { version = 1, checksum, payload = v1 }));
            var roster = new CharacterRoster(folder);
            Check(roster.Get(Default).ClassId == Sword && !roster.Locked && roster.Get(Default).Name == "原名", "v1 preview");
            string swordPath = roster.SavePath(Default);
            var sword = new Campaign(config, swordPath);
            Equipment(sword, config, Sword);
            var savedSword = File.ReadAllBytes(swordPath);
            Reject(() => roster.CreateCampaign("新旅人", "unknown", config), "unknown class");
            Reject(() => roster.Create("新旅人", Staff, path => new Campaign(config, path, Sword)), "incorrect draft class");
            Check(new CharacterRoster(folder).Count == 1, "failed draft published");
            roster.CreateCampaign("召唤旅人", Staff, config);
            string id = roster.Selected;
            string staffPath = roster.SavePath(id);
            var summoner = new Campaign(config, staffPath);
            Equipment(summoner, config, Staff);
            roster.Rename(id, "小星");
            roster.Select(Default);
            roster.Archive(id, true);
            roster = new CharacterRoster(folder);
            Check(roster.Get(id).Archived && roster.Get(id).ClassId == Staff && roster.Get(id).Name == "小星", "v2 rename/archive");
            Reject(() => roster.Select(id), "archived slot");
            roster.Archive(id, false);
            roster.Select(id);
            roster = new CharacterRoster(folder);
            string savedStaff = ProfileCodec.Encode(summoner.P);
            Check(ProfileCodec.Encode(roster.Preview(id,config)) == savedStaff && roster.Selected == id &&
                ProfileCodec.Encode(new Campaign(config, staffPath, Staff).P) == savedStaff, "staff re-entry");
            Reject(() => new Campaign(config, staffPath, Sword), "mismatched roster class");
            Check(savedSword.SequenceEqual(File.ReadAllBytes(swordPath)) &&
                ProfileCodec.Encode(new Campaign(config,swordPath).P) == ProfileCodec.Encode(sword.P) &&
                source.SequenceEqual(config.items.Select(i => i.id)), "cross-seat bleed");
            Check(summoner.Service.DeleteSave().Ok && summoner.P.classId == Staff &&
                summoner.P.inventory.Single().itemId == "worn_staff", "reset lost class");
            Console.WriteLine("J20 roster PASS: v1 -> v2, creation failure, both classes, weapons, presets, skills, archive, switch, reload, reset");
            Console.WriteLine(MigrationCheck.Run(sword.P, "old.csv", "Project/Config/Campaign/Progression.csv"));
            OldFormats(folder, config, sword.P);
            string old = ProfileCodec.Encode(sword.P).Replace("\"classId\":\"swordsman\",", "")
                .Replace("\"level\":1,\"experience\":0,", "\"level\":90,\"experience\":0,");
            var bytes = Encoding.UTF8.GetBytes(SaveEnvelope.Create(old, 5));
            File.WriteAllBytes(swordPath, bytes);
            Check(roster.Preview(Default,config).level == 50 && !File.Exists(swordPath+".v5.original"), "migration preview wrote files");
            var migrated = new Campaign(config,swordPath);
            Check(migrated.P.level == 50 && migrated.P.classId == Sword && migrated.Service.SaveNow(out _) &&
                migrated.Service.SaveNow(out _) && bytes.SequenceEqual(File.ReadAllBytes(swordPath + ".v5.original")) &&
                new Campaign(config,swordPath).P.level == 50, "v5 archive/rewrites");
            Console.WriteLine("J20 disk PASS: preview read-only, v5 original survives rotating backups, v6 re-entry");
            Console.WriteLine(RecoveryCheck.Run(Directory.CreateDirectory(Path.Combine(folder,"recovery")).FullName, config));
        }
    }
}
