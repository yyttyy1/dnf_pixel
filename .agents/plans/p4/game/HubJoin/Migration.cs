using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

static class Migration
{
    static void Check(bool value,string message) { if (!value) throw new Exception(message); }
    static void Main()
    {
        var config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        string root=Path.GetFullPath("旧安装/CampaignProfile");
        string marker=Path.Combine(root,"adventures.version");
        Check(File.ReadAllText(marker)=="v13" && CampaignDataFolder.UpgradeAdventures(root,config,13)==null,"generation");
        var roster=new CharacterRoster(root);
        Check(!roster.Locked && roster.Slots.Count()==2,"slots");
        string keyPath=Path.Combine(root,"input.json");
        Check(new InputRouter(new InputSettingsStore(keyPath)).Profile.Resolve(InputKey.J)==InputActionId.SkillSlotH,"J remap");
        foreach (string seat in roster.Slots.Select(t=>t.Id).ToArray())
        {
            roster.Select(seat);
            var path=roster.SavePath(seat);
            string old=File.ReadAllText(path);
            var before=SaveEnvelope.Decode(old,out int v6,out _);
            var campaign=new Campaign(config,path,roster.Get(seat).ClassId);
            campaign.Sides=new SideStore(campaign.Service,seat,13);
            Check(v6==6 && before.level==50 && campaign.P.skillLoadout.Snapshot(campaign.Service.CreateBuild()).All(id=>id!=null),"old slots");
            Check(ProfileCodec.Encode(before)==ProfileCodec.Encode(campaign.P) && !campaign.Pending && !campaign.Sides.State.MistSail,"side effects");
            Check(File.ReadAllText(path+".v6.original")==old && File.ReadAllText(path)==old,"v6 preserved");
            Check(campaign.Service.SaveNow(out string note),note);
            var after=SaveEnvelope.Decode(File.ReadAllText(path),out int v7,out _);
            Check(v7==7 && ProfileCodec.Encode(before)==ProfileCodec.Encode(after),"v7 fields");
            Check(CampaignDataFolder.UpgradeAdventures(root,config,13)==null,"mixed parents");
        }
        Check(new TownStyle(root).Save(3),"style save");
        var reread=new CharacterRoster(root);
        foreach(var seat in reread.Slots)
            Check(reread.Preview(seat.Id,config)?.level==50 && new TownStyle(root).Applied==3,"reopen");
        Console.WriteLine("PASS: V13 two seats v6 -> v7; mixed envelope restart, trios, J binding, v6 originals, shared style, no early sailing reward");
    }
}
