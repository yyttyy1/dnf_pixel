using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

static class Import
{
    static void Need(bool value, string message) { if(!value) throw new Exception(message); }
    static void Main()
    {
        var cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions{IncludeFields=true});
        string data=Path.GetFullPath("旧安装/Campaign_Data"),user=Path.GetFullPath("中文用户目录");
        string root=CampaignDataFolder.Open(data,user,false,out string note);
        Need(root==Path.Combine(user,"CampaignProfile") && note.Contains("迁入"),"J34 import");
        string marker=Path.Combine(root,"adventures.version");
        var list=new CharacterRoster(root);
        Need(list.Slots.Count()==2,"roster");
        using(var busy=new FileStream(list.SavePath(list.Selected)+".writer",FileMode.CreateNew,
                FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose))
        {
            bool blocked=false;
            try { CampaignDataFolder.UpgradeAdventures(root,cfg,13); }
            catch(IOException) { blocked=true; }
            Need(blocked && !File.Exists(marker),"upgrade under lock");
        }
        string backup=CampaignDataFolder.UpgradeAdventures(root,cfg,13);
        Need(Directory.Exists(backup) && File.ReadAllText(marker)=="v13","upgrade after unlock");
        var keys=new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
        Need(keys.Profile.Resolve(InputKey.J)==InputActionId.SkillSlotH,"map after upgrade");
        var old=new CharacterRoster(backup);
        foreach(string id in list.Slots.Select(s=>s.Id).ToArray())
        {
            list.Select(id);
            var c=new Campaign(cfg,list.SavePath(id),list.Get(id).ClassId);
            c.Sides=new SideStore(c.Service,id,13);
            Need(ProfileCodec.Encode(c.P)==ProfileCodec.Encode(old.Preview(id,cfg)) && c.P.level==50 &&
                 c.P.skillLoadout.Snapshot(c.Service.CreateBuild()).All(s=>s!=null),"bad profile or layout");
            Need(!c.Pending && !c.Sides.State.MistSail && !c.Sides.State.FerryLamp,"early grant");
            Need(CampaignDataFolder.Open(data,user,false,out string reopen)==root && reopen.Contains("未合并") &&
                 CampaignDataFolder.UpgradeAdventures(root,cfg,13)==null,"unexpected reimport");
        }
        File.WriteAllText(marker,"v14");
        bool rejected=false;
        try { CampaignDataFolder.Open(data,user,false); }
        catch(Exception e) when (e is InvalidOperationException || e is InvalidDataException) { rejected=true; }
        Need(rejected && File.ReadAllText(marker)=="v14","future version overwritten");

        string clean=CampaignDataFolder.Open(Directory.CreateDirectory("新安装/Campaign_Data").FullName,
            Path.GetFullPath("新号"),false);
        var first=new CharacterRoster(clean);
        Need(CampaignDataFolder.UpgradeAdventures(clean,cfg,13)==null,"backup of empty folder");
        var initial=new Campaign(cfg,first.SavePath(first.Selected),first.Get(first.Selected).ClassId);
        CampaignDataFolder.MarkFirstCampaign(clean,13);
        initial.Sides=new SideStore(initial.Service,first.Selected,13);
        Need(!EchoLedger.Open(initial.P) && !initial.Sides.State.FerryLamp && !initial.Pending &&
            File.ReadAllText(Path.Combine(clean,"adventures.version"))=="v13","new player");
        Console.WriteLine("PASS V12 → J34 user folder → V13: two level 50 characters, trios, J remap, writer lock, reopen, future version rejection and new character");
    }
}
