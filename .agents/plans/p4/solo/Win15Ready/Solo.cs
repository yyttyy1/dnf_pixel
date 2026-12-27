// Executed by dotnet only in a fresh, synthetic working directory.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

internal static class Solo
{
    static void Check(bool ok, string reason) { if (!ok) throw new Exception(reason); }
    internal static void CheckEntry()
    {
        var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        string data = Directory.CreateDirectory("install/Campaign_Data").FullName;
        string user = Directory.CreateDirectory("mock/DuskBell/TwinJourney15").FullName;
        string[] sentinels = { "install/CampaignProfile", "mock/DuskBell/SwordJourney/CampaignProfile" };
        foreach (var f in sentinels) File.WriteAllText(Directory.CreateDirectory(f).FullName+"/save.json","old");
        string root = CampaignDataFolder.Open(data,user,false,out var notice);
        Check(root == Path.Combine(user,"CampaignProfile") && notice == null && Directory.GetFileSystemEntries(root).Length == 0,"old save import");
        var list = new CharacterRoster(root);
        string sword = CharacterRoster.Original;
        Check(list.Selected == sword && list.Get(sword).ClassId == "swordsman" && list.Count == 1,"default");
        Campaign Open(string id)
        {
            var game = new Campaign(cfg,list.SavePath(id),list.Get(id).ClassId);
            CampaignDataFolder.MarkFirstCampaign(root,15);
            game.Sides = new SideStore(game.Service,id,15);
            return game;
        }
        Check(!Open(sword).Summoner,"sword");
        list.CreateCampaign("青柚","summoner",cfg);
        string summon = list.Selected;
        Check(summon != sword && list.SavePath(sword)!=list.SavePath(summon) && Open(summon).Summoner,"new summoner");
        var keys = new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
        Check(keys.Assign(InputActionId.SkillSlotH,InputKey.J).Changed,"save binding");
        foreach (string id in new[]{summon,sword})
        {
            list.Select(id);
            list = new CharacterRoster(CampaignDataFolder.Open(data,user,false));
            Check(list.Selected==id && list.Count==2 && list.Preview(id,cfg).classId==list.Get(id).ClassId,"reopen");
            string other = list.SavePath(id==sword?summon:sword);
            var before = File.ReadAllBytes(other);
            var c = Open(id);
            Check(c.Summoner == (id==summon) && !c.Sides.State.MistSail && !c.Sides.State.LanternUnlocked,"crossed seats");
            c.Service.AddExperience(c.P,cfg.progression.Take(49).Sum(l=>l.expToNext));
            c.P.world.worldFlags.Add("clear:C4-04");
            c.P.claimedRewards.AddRange(new[]{"c4_c04_boss","c4_q05_close"});
            Check(c.Service.SaveNow(out string reason),reason);
            string Run() => Guid.NewGuid().ToString("N");
            SideResult Win(SideActivity a) => c.Sides.FinishSolo(a,Run(),true,false);
            Check(Win(SideActivity.MirrorHall)==SideResult.Rejected && c.Sides.FinishPair(Run(),"",null)==SideResult.Rejected,"mirror reward");
            foreach (var activity in new[]{SideActivity.MistCrossing,SideActivity.LanternWalk})
                Check(Win(activity)==SideResult.Applied && Win(activity)==SideResult.AlreadyApplied,"first clear "+activity);
            var state = Open(id).Sides.State;
            Check(state.MistSail && state.LanternUnlocked && !state.MirrorBadge && before.SequenceEqual(File.ReadAllBytes(other)),"reopen activities");
        }
        Check(new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json"))).Profile.Resolve(InputKey.J)==InputActionId.SkillSlotH,"keys");
        foreach (var f in sentinels) Check(File.ReadAllText(f+"/save.json")=="old" && Directory.GetFileSystemEntries(f).Length==1,"changed sibling");
        var routes = new FerryRoutes();
        Check(!routes.Register(FerryBoard.Mirror,t=>null) && routes.Register(FerryBoard.Mist,t=>null) &&
              routes.Register(FerryBoard.Lantern,t=>null) && routes.Count==2,"ferry routes");
        foreach (string dest in new[]{FerryBoard.Mist,FerryBoard.Lantern,FerryBoard.Mirror})
        {
            Check(FerryBoard.CanBoard(new FerryTrip(dest),false,false)==(dest!=FerryBoard.Mirror),dest);
            Check(!FerryBoard.CanBoard(new FerryTrip(dest,FerryMode.Full,true),true,true),"paired");
            Check(!FerryBoard.CanBoard(new FerryTrip(dest,FerryMode.Practice),false,false),"practice");
        }
        using var peer = new LanPeer();
        Check(!peer.Host(0) && !peer.Join("localhost",27961) && !peer.Listening && !peer.Connecting && !peer.Connected,"transport");
        Console.WriteLine("PASS isolated fresh sword, summoner creation, both reopens, bindings, two independent first clears each, ferry and transport gates");
    }
}
