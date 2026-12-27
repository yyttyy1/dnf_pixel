// Compiled separately with each reader. All data are relative to a new private harness directory.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

internal static class Archive
{
    static void Need(bool ok,string label) { if(!ok) throw new Exception(label); }
    static readonly string[][] slots={
        new[]{"swordsman_whirlwind","swordsman_parry","swordsman_skyfall"},
        new[]{"summoner_drive","summoner_recall","summoner_feather"}
    };
    static void Main(string[] args)
    {
        var cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions{IncludeFields=true});
        string task=args[0], folder=Path.GetFullPath(args[1]);
        int version=CampaignDataFolder.ReaderVersion;
        Need(version==(task=="upgrade"?15:14),"wrong reader");
        string data=Directory.CreateDirectory("旧安装/Campaign_Data").FullName;
        if(task=="reject")
        {
            bool blocked=false;
            try { CampaignDataFolder.Open(data,folder,false); }
            catch(Exception e) when(e is InvalidDataException || e is InvalidOperationException) {blocked=true;}
            Need(blocked,"old reader accepted V15");
            Console.WriteLine("PASS V14 rejects live v15 marker in isolated clone");
            return;
        }
        string root=CampaignDataFolder.Open(data,folder,false);
        var list=new CharacterRoster(root);
        string marker=Path.Combine(root,"adventures.version");
        if(task=="upgrade")
        {
            bool refused=false;
            using(var held=new FileStream(list.SavePath(list.Selected)+".writer", FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose))
                try { CampaignDataFolder.UpgradeAdventures(root,cfg,version); } catch(IOException) { refused=true; }
            Need(refused && File.ReadAllText(marker)=="v14","upgrade under lock");
            string backup=CampaignDataFolder.UpgradeAdventures(root,cfg,version);
            Need(Directory.Exists(backup) && File.ReadAllText(marker)=="v15","migration");
        }
        Need(CampaignDataFolder.UpgradeAdventures(root,cfg,version)==null,"extra migration");
        var keys=new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
        if(task=="seed") Need(keys.Assign(InputActionId.SkillSlotH,InputKey.J).Changed,"bind key");
        Need(keys.Profile.Resolve(InputKey.J)==InputActionId.SkillSlotH,"key lost");
        for(int i=0;i<2;i++)
        {
            if(task=="seed" && i==1) list.CreateCampaign("小灯","summoner",cfg);
            string id=i==0?CharacterRoster.Original:list.Slots.Single(s=>s.ClassId=="summoner").Id;
            string file=list.SavePath(id);
            Campaign Open()
            {
                var game=new Campaign(cfg,file,list.Get(id).ClassId);
                CampaignDataFolder.MarkFirstCampaign(root,version);
                game.Sides=new SideStore(game.Service,id,version);
                return game;
            }
            var c=Open();
            if(task=="seed")
            {
                c.Service.AddExperience(c.P,cfg.progression.Take(49).Sum(l=>l.expToNext));
                c.P.world.worldFlags.Add("clear:C4-04");
                c.P.claimedRewards.AddRange(new[]{"c4_c04_boss","c4_q05_close"});
                for(int j=0;j<3;j++) Need(c.SetSkill(Campaign.Slots[j],null,slots[i][j]),"equip trio");
                SideResult Sail()=>c.Sides.FinishSolo(SideActivity.MistCrossing,Guid.NewGuid().ToString("N"),true,false);
                if(i==0) {
                    Need(Sail()==SideResult.Applied,"sail");
                    Need(c.Sides.FinishSolo(SideActivity.LanternWalk,Guid.NewGuid().ToString("N"),true,false)==SideResult.Applied,"festival");
                    Need(c.Sides.Choose(LanternScene.PaperKite,true)==SideResult.Applied,"decorate");
                }
                else using(var held=new FileStream(file+".writer",FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose))
                    Need(Sail()==SideResult.Retry && File.Exists(file+".side.pending"),"durable request");
                c=Open();
            }
            Need(c.P.level==50 && c.P.skillLoadout.Snapshot(c.Service.CreateBuild()).SequenceEqual(slots[i]),"trio changed");
            Need(c.Pending==(i==1) && c.Sides.State.FerryLamp==(i==0) && c.Sides.State.LanternUnlocked==(i==0) &&
                 c.Sides.State.QingTang06A==(i==0) && !c.Sides.State.MirrorBadge &&
                 c.Sides.State.Scene==(i==0?LanternScene.PaperKite:LanternScene.Off),"crossed seats");
            if(task=="upgrade" && i==0)
            {
                var run=Guid.NewGuid().ToString("N");
                SideResult Earn()=>c.Sides.FinishSolo(SideActivity.MirrorHall,run,true,false);
                Need(Earn()==SideResult.Applied,"mirror badge");
                c=Open();
                Need(c.Sides.State.MirrorBadge && c.Sides.State.Scene==LanternScene.PaperKite && c.Sides.State.QingTang06A &&
                     c.Sides.State.FerryLamp && Earn()==SideResult.AlreadyApplied,"replay lost old keepsakes");
            }
            if(task=="upgrade" && i==1)
            {
                c.Confirm(); c=Open();
                Need(!c.Pending && c.Sides.State.FerryLamp && !c.Sides.State.LanternUnlocked && !File.Exists(file+".side.pending"),"resume");
            }
        }
        Need(list.Slots.Count()==2 && list.Get(list.Selected).ClassId=="summoner","roster");
        Console.WriteLine($"PASS {task} v{version}: two level 50 trios, J, first voyage + paper kite + festival attire, second pending"+
            (task=="upgrade"?", lock, backup, mirror badge once, resume + reopen":""));
    }
}
