using System;
using System.IO;
using System.Web.Script.Serialization;
using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal static (string id,string name,int x,int y)[] GuideSites => mapSites;
    }

    class GuideTests
    {
        static void Check(bool ok, string reason) { if (!ok) throw new Exception(reason); }
        static void Main(string[] args)
        {
            string town = Path.Combine(args[0],"Resources/TownV02");
            var broken = File.ReadAllBytes(Path.Combine(town,"broken.bytes"));
            var repaired = File.ReadAllBytes(Path.Combine(town,"repaired.bytes"));
            var path = new GuidePath();
            int count = 0, steps = 0;
            var clock = System.Diagnostics.Stopwatch.StartNew();
            foreach (bool bridge in new[] {false,true})
            foreach (bool tour in new[] {false,true})
            {
                var nav = new TownWalkV02(broken,repaired);
                foreach (var site in M4Game.GuideSites)
                {
                    if (!tour) nav.Reset();
                    else nav.Move(.37,.51,bridge,false);
                    Check(path.Find(bridge?repaired:broken,nav.X,nav.Y,site.x,site.y),"No route: " + site.id);
                    const int w = TownWalkV02.Width;
                    for (int i=1;i<path.Points.Count;i++)
                    {
                        int p=path.Points[i], q=path.Points[i-1];
                        var moved=nav.Move(p%w-q%w,p/w-q/w,bridge,false);
                        Check(moved && (int)nav.X == p%w && (int)nav.Y == p/w,"Collision: "+site.id);
                        ++steps;
                    }
                    Check(nav.Nearby(false)==site.id,"No prompt: "+site.id);
                    count++;
                }
            }
            Console.WriteLine("TownWalkV02: {0} paths, {1} exact moves, {2} ms",count,steps,clock.ElapsedMilliseconds);
            var config=new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(args[0],"Data/CombatConfig.json")));
            string save=Path.GetFullPath("guide/save.json");
            var g=new Campaign(config,save);
            var before=File.ReadAllText(save);
            void CheckGoal(string id,string site)
            {
                g.Refresh();
                Check(g.Options[0].name.StartsWith(id) && g.GuideDestination(0)==site,"Wrong destination: "+g.Options[0].name);
            }
            CheckGoal("C1-01","gate");
            g.P.claimedRewards.Add("c1_c01_clear"); g.P.world.worldFlags.Add("clear:C1-01");
            CheckGoal("公告栏","notice_board");
            g.P.claimedRewards.Add("c1_q01_patrol_report");
            CheckGoal("C1-02","gate");
            Check(g.GuideDestination(1)!=g.GuideDestination(2),"Repair offers overlap");
            g.P.world.landmarkChoice="clock";
            CheckGoal("公告栏","notice_board");
            g.P.world.landmarkChoice="unselected";
            g.P.level=90;
            foreach (var row in CampaignTables.Ledger)
            {
                if (row.Required != 1 || g.P.claimedRewards.Contains(row.RewardId)) continue;
                if (!row.RewardId.StartsWith("c1_") && row.Kind == "encounter") CheckGoal(row.Trigger.Substring(6),"gate");
                g.P.claimedRewards.Add(row.RewardId);
                if (row.Trigger.StartsWith("clear:"))
                {
                    g.P.world.worldFlags.Add(row.Trigger);
                    if (!row.RewardId.StartsWith("c1_")) CheckGoal(row.Trigger.Substring(6),"notice_board");
                }
                if (row.RewardId.Contains("_q03_") && !row.RewardId.StartsWith("c1_"))
                    g.P.world.worldFlags.Add("choice:"+row.RewardId.Substring(0,2).ToUpperInvariant()+"-A");
            }
            CheckGoal("终局试炼","gate");
            Check(before==File.ReadAllText(save),"Read-only projections modified save");
            Console.WriteLine("Fresh profile, 2 repairs, shortcut survey, 12 regional fight/delivery pairs and trial routes passed. No writes.");
        }
    }
}
