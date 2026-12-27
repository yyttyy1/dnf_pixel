using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

internal static class Checks
{
    static void Need(bool ok, string what)
    {
        if (!ok) throw new InvalidDataException("J23: " + what);
    }

    static string Create(string relative)
    {
        var dir = Directory.CreateDirectory(Path.Combine("synthetic",relative));
        Need(!dir.EnumerateFileSystemInfos().Any(), "expected empty fixture: " + dir.FullName);
        return dir.FullName;
    }

    static void Deny(Action attempt, string context)
    {
        try { attempt(); }
        catch (Exception e) when (e is IOException || e is InvalidOperationException || e is ArgumentException) { return; }
        throw new InvalidDataException("unexpectedly allowed " + context);
    }

    static byte[] Legacy(GameProfile seed, int version)
    {
        string payload = version switch {
            0 => ProfileCodec.EncodeLegacyV0(seed), 1 => ProfileCodec.EncodeLegacyV1(seed),
            2 => ProfileCodec.EncodeLegacyV2(seed), _ => ProfileCodec.Encode(seed)
        };
        var p = JsonNode.Parse(payload).AsObject();
        p.Remove("classId");
        if (version < 5) { p.Remove("refining"); p.Remove("echo"); }
        if (version < 4) p.Remove("weaponForge");
        p["level"] = 41;
        p["experience"] = 73;
        return Encoding.UTF8.GetBytes(SaveEnvelope.Create(p.ToJsonString(),version));
    }

    static void Disk(CombatConfig config, GameProfile basis)
    {
        var seed = basis.Clone();
        seed.materials.RemoveAll(m => m.itemId == "iron_ore");
        seed.materials.Add(new MaterialStack { itemId = "iron_ore", quantity = 73 });
        seed.gold = 9876543210L;
        seed.claimedRewards.Add("j23_paid");
        seed.processedRequestIds.Add("j23_claim");
        seed.world.claimedWorldRewards.Add("j23_settled");
        seed.unlockedFeatures.Add("recipe.tempered_blade");
        // Costs of the first 40 old levels = 21,613. 22 new levels start at 20,823 XP.
        for (int v=0;v<=5;v++) foreach (bool backup in new[] {false,true})
        {
            string tag = $"v{v}-" + (backup ? "backup" : "primary");
            var dir = Create(tag);
            var roster = new CharacterRoster(dir);
            var path = roster.SavePath(CharacterRoster.Original);
            string source = backup ? path+".bak" : path, archive = path+$".v{v}.original";
            var bytes = Legacy(seed,v);
            if (backup) File.WriteAllText(path,"bad");
            File.WriteAllBytes(source,bytes);
            bool Unchanged() => bytes.SequenceEqual(File.ReadAllBytes(source)) && (!backup || File.ReadAllText(path)=="bad");
            var preview = roster.Preview(CharacterRoster.Original,config);
            Need(preview?.level==22 && preview.experience==863 && Unchanged() && !File.Exists(archive), tag+" preview");
            using (new FileStream(path+".writer",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose))
                Deny(() => new Campaign(config,path),tag+" locked migration");
            Need(Unchanged() && !File.Exists(archive),tag+" writer lock");
            var game = new Campaign(config,path);
            var p = game.P;
            Need(p.classId=="swordsman" && p.level==22 && p.experience==863 && game.Service.MaterialCount("iron_ore")==73 &&
                p.inventory.Any(i=>i.itemId=="worn_sword") && seed.unlockedSkills.All(p.unlockedSkills.Contains),tag+" XP/equipment");
            if (v>=1) Need(p.gold==seed.gold && p.claimedRewards.Count(r=>r=="j23_paid")==1 &&
                p.processedRequestIds.Count(r=>r=="j23_claim")==1 && p.unlockedFeatures.Contains("recipe.tempered_blade"),tag+" claims");
            if (v>=2) Need(p.world.claimedWorldRewards.Count(r=>r=="j23_settled")==1,tag+" world receipt");
            var expected = ProfileCodec.Encode(p);
            for (int i=0;i<3;i++)
            {
                Need(game.Service.SaveNow(out _),tag+" save");
                var disk = SaveEnvelope.Decode(File.ReadAllText(path),out var version,out _);
                Need(version==6 && ProfileCodec.Encode(disk)==expected,tag+" payload");
                game = new Campaign(config,path);
                Need(ProfileCodec.Encode(game.P)==expected && bytes.SequenceEqual(File.ReadAllBytes(archive)) &&
                    File.GetAttributes(archive).HasFlag(FileAttributes.ReadOnly) && Directory.GetFiles(dir,"*.original").Length==1,tag+" reload");
            }
        }
        Console.WriteLine("J23 disk PASS: 6 versions x primary/backup, preview + locked migration, Lv41+73 -> Lv22+863 (21686 XP), retained receipts, 3 save/reloads, one exact read-only original each");
    }

    static void Roster(CombatConfig config)
    {
        var root=Create("index");
        var index=Path.Combine(root,"characters.json");
        var roster=new CharacterRoster(root);
        string first=CharacterRoster.Original, sword=roster.SavePath(first);
        _ = new Campaign(config,sword,"swordsman");
        roster.CreateCampaign("小星","summoner",config);
        string id=roster.Selected, staff=roster.SavePath(id);
        var original=File.ReadAllBytes(sword);
        var second=File.ReadAllBytes(staff);
        var stale=new CharacterRoster(root);
        roster.Select(first);
        Deny(()=>stale.Rename(id,"旧窗口"),"stale roster");
        File.WriteAllText(index,"main bad");
        var recovery=new CharacterRoster(root);
        Need(!recovery.Locked && recovery.Selected==id && recovery.Preview(id,config)?.classId=="summoner","backup roster");
        recovery.Select(first);
        Need(Directory.GetFiles(root,"characters.json.rejected-*").Any(path=>File.ReadAllText(path)=="main bad"),"index retention");
        File.WriteAllText(index,"main damaged");
        File.WriteAllText(index+".bak","backup damaged");
        var locked=new CharacterRoster(root);
        Need(locked.Locked,"dual roster damage");
        Deny(()=>locked.CreateCampaign("覆盖","swordsman",config),"damaged roster publication");
        Need(File.ReadAllText(index)=="main damaged" && File.ReadAllText(index+".bak")=="backup damaged" &&
             original.SequenceEqual(File.ReadAllBytes(sword)) && second.SequenceEqual(File.ReadAllBytes(staff)),"damaged roster writes");
        Console.WriteLine("J23 roster PASS: stale rename denied, backup roster + rejected original, damaged pair locks publishing, both profiles intact");
    }

    static void Main()
    {
        var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Project/Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        RosterCheck.Run(Create("j20"));
        Roster(config);
        foreach (var job in new[]{"swordsman","summoner"})
        {
            var game = new Campaign(config,Path.Combine(Create(job),"save.json"),job);
            if (job=="swordsman") Disk(config,game.P);
            var s = game.Service;
            IconProbe.Check(job,new ForgeBook(s),s.Catalog.Config,
                new[]{"worn_staff","watchman_staff","tempered_staff","gatebreaker_staff"});
        }
        MotionCheck.Run(config);
        GroundProbe.Run();
    }
}
