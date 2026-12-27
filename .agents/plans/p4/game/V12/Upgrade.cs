// Compile in J34, V11 and V12 separately. The old reader only ever receives the untouched originals.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

internal static class Upgrade
{
    static readonly string[][] initial = {
        new[] {"swordsman_whirlwind", "swordsman_parry", "swordsman_skyfall"},
        new[] {"summoner_drive", "summoner_recall", "summoner_feather"}
    };
    static void Need(bool ok, string name) { if(!ok) throw new Exception(name); }
    static string[] Slots(Campaign c) => c.P.skillLoadout.Snapshot(c.Service.CreateBuild());
    static void Main(string[] args)
    {
        var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions{IncludeFields=true});
        string install = Path.GetFullPath("旧安装");
        string data = Directory.CreateDirectory(Path.Combine(install,"Campaign_Data")).FullName;
        string root = Path.Combine(install,"CampaignProfile");
        bool seed = args[0]=="seed";
#if V12_UPGRADE
        string user = Path.GetFullPath("中文用户目录");
        root = CampaignDataFolder.Open(data,user,false,out string notice);
        Need(root==Path.Combine(user,"CampaignProfile") && !string.IsNullOrEmpty(notice),"directory migration");
#endif
        var roster = new CharacterRoster(root);
        string second = seed ? null : roster.Slots.Single(s=>s.ClassId=="summoner").Id;
        string input = Path.Combine(root,"input.json");
        var keys = new InputRouter(new InputSettingsStore(input));
        if (seed) Need(keys.Assign(SkillSlotH,InputKey.J).Changed,"seed remap");
        Need(keys.Profile.Resolve(InputKey.J)==SkillSlotH,"lost remap");
        for (int job=0;job<2;job++)
        {
            if(seed && job==1) { roster.CreateCampaign("檐铃","summoner",cfg); second=roster.Selected; }
            string seat=job==0 ? CharacterRoster.Original : second;
            string file=roster.SavePath(seat);
            var c=new Campaign(cfg,file,roster.Get(seat).ClassId);
            if(seed)
            {
                c.Service.AddExperience(c.P,cfg.progression.Take(49).Sum(x=>x.expToNext));
                for (int slot=0;slot<3;slot++) Need(c.SetSkill(Campaign.Slots[slot],null,initial[job][slot]),"seed skill");
            }
            Need(c.P.level==50 && Slots(c).SequenceEqual(initial[job]),"wrong old slots");
#if V12_UPGRADE
            var original = File.ReadAllBytes(file);
            var build=c.Service.CreateBuild();
            var ids=c.SkillChoices.Select(v=>v.skill.id).ToArray();
            Need(ids.Length==6,"six choices");
            bool legacySword = job==0 && args[0]=="from-v11";
            for(int i=0;i<2;i++) Need(build.HasUnlockedSkill(ids[1+2*i])==legacySword,"retroactive grant");
            var book = c.Book;
            book.Review(1);
            Need(book.Study!=legacySword && book.Reviewing,"study status");
            book.Read(id=>id==Pause || id==Interact);
            Need(!book.Reviewing && original.SequenceEqual(File.ReadAllBytes(file)),"cancel wrote");
            for(int slot=0;slot<2;slot++)
            {
                book.Select(slot); book.Review(1+2*slot);
                Need(book.Study!=legacySword && book.Confirm(),"confirm");
            }
            c=new Campaign(cfg,file,roster.Get(seat).ClassId);
            Need(Slots(c).SequenceEqual(new[]{ids[1],ids[3],ids[4]}),"new skills not saved");
            for(int slot=0;slot<2;slot++)
            {
                c.Book.Select(slot); c.Book.Review(2*slot);
                Need(c.Book.Confirm(),"restore");
            }
#endif
        }

#if V12_UPGRADE
        foreach(string seat in new[]{CharacterRoster.Original,second,CharacterRoster.Original})
        {
            roster.Select(seat);
            roster=new CharacterRoster(root);
            var c=new Campaign(cfg,roster.SavePath(roster.Selected),roster.Get(roster.Selected).ClassId);
            Need(roster.Selected==seat && Slots(c).SequenceEqual(initial[seat==second ? 1:0]) &&
                c.SkillChoices.All(v=>c.Service.CreateBuild().HasUnlockedSkill(v.skill.id)),"wrong seat or lost study");
        }
        Need(CampaignDataFolder.Open(data,user,false,out string reopen)==root && reopen.Contains("未合并"),"re-migration");
        Console.WriteLine(args[0]+": user migration, J remap, cancel, both choices, original trios, sword → summon → sword, no reimport");
#else
        Console.WriteLine(args[0]+": both Lv50 legacy trios and J remap OK");
#endif
    }
}
