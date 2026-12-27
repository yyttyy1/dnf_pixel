using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.MirrorHall;
using DnfPixel.SideAdventures;

// Run only against copied P89 synthetic fixture directories, using the cumulative reader.
static class ArchiveProbe
{
    static void Need(bool ok, string test) { if (!ok) throw new Exception(test); }
    static string[] Tree(string root) => Directory.GetFiles(root,"*",SearchOption.AllDirectories)
        .OrderBy(x=>x).Select(x=>Path.GetRelativePath(root,x)+":"+Convert.ToBase64String(File.ReadAllBytes(x))).ToArray();

    static void Main()
    {
        var here=new DirectoryInfo(".");
        Need(here.Name=="Project" && here.Parent.Name=="Archives" && here.Parent.Parent.Name.StartsWith("linked-")
             && here.Parent.Parent.Parent.Name=="p4-prep-p88", "expected isolated archive replay");
        Need(!MirrorPair.Available(),"pair menu must remain closed");
        var config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions {IncludeFields=true});
        string data=Directory.CreateDirectory("App/Data").FullName;
        foreach (var fixture in new[]{"V11","V12","V13","V14","V15","Jump15"})
        {
            string root=CampaignDataFolder.Open(data,Path.GetFullPath(fixture),false);
            var before=Tree(root);
            string backup=CampaignDataFolder.UpgradeAdventures(root,config,15);
            bool old=!fixture.EndsWith("15");
            Need((backup!=null)==old && (!old || Tree(backup).SequenceEqual(before)),"incomplete migration backup");
            Need(CampaignDataFolder.UpgradeAdventures(root,config,15)==null,"duplicate migration");
            var roster=new CharacterRoster(root);
            Need(roster.Slots.Count==2,"missing seat");
            foreach (var slot in roster.Slots)
            {
                var path=roster.SavePath(slot.Id);
                var game=new Campaign(config,path,slot.ClassId);
                game.Sides=new SideStore(game.Service,slot.Id,15);
                var state=game.Sides.State;
                bool mage=slot.Id!="default", festival=mage && (fixture=="V14" || fixture=="V15");
                Need(game.Summoner==mage && game.P.level==50 && game.P.claimedRewards.Count==36,"role or campaign");
                Need(state.FerryLamp==festival && state.QingTang06A==festival && state.LanternUnlocked==festival &&
                     state.MirrorBadge==(mage && !old),"wrong keepsake for "+fixture);
                Need(game.HasSeal(1) && !game.HasJournalPin && game.ReadJournal().Tasks.Any(t=>t.Done),"lost journal");
                if (fixture=="V13" && mage)
                {
                    Need(game.Pending && game.Sides.Retry()==SideResult.Applied && !game.Pending,"pending recovery");
                    Need(game.Sides.State.FerryLamp && !game.Sides.State.LanternUnlocked,"awarded another adventure");
                }
                if (!old)
                {
                    string marker=Path.Combine(root,"adventures.version");
                    var prior=Tree(root);
                    File.WriteAllText(marker,"v16");
                    Need(!game.Service.TryCommitAtomic(p=>{p.gold++; return null;},out _),"stale write");
                    File.WriteAllText(marker,"v15");
                    Need(Tree(root).SequenceEqual(prior),"stale session changed archive");
                }
            }
            Need(!old || Tree(backup).SequenceEqual(before),"changed rollback profile");
            Console.WriteLine("PASS "+fixture+" -> V15: two seats, journal, keepsakes, reopen and rollback fence");
        }
    }
}
