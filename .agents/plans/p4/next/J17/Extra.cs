using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

public sealed partial class RescueProbe
{
    // No fabricated wall signal: steer behind the boss, leave the locked axis.
    internal static void Wall(Campaign game)
    {
        var b = game.Battle;
        for (int i=0; i<3600 && game.Running && !game.First.HiddenEventResolved; ++i)
        {
            var e = b.Enemies.Single(a => a.Definition.kind == "boss");
            if (e.Phase < 2) game.Tick(BattlePilot.Next(b,i));
            else game.Tick(new CombatCommand(e.X > BattleSimulation.Width/2 ? 1 : -1,
                e.IsWarning || e.IsAttacking ? (e.Y > 480 ? -1 : 1) : Math.Sign(e.Y - b.Y)));
        }
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void Capture(int count)
        {
            if (id != "control") return;
            int chapter = count switch {7=>1,16=>2,27=>3,34=>4,_=>0};
            if (count is 25 or 26) Check(!game.Rumors.Chapter(3).Available, "Early ferry");
            if (chapter != 0) Clone("immediate-"+chapter).Hidden(chapter);
        }

        M4Game Clone(string label)
        {
            var copy = new M4Game { path=Path.Combine(dir,label+".json"), id=label, dir=dir, config=config };
            File.Copy(path,copy.path);
            copy.Load();
            Check(copy.Snapshot == Snapshot, "Copy mismatch");
            return copy;
        }

        void Hidden(int chapter)
        {
            var item = game.Rumors.Chapter(chapter);
            int claims = P.claimedRewards.Count, xp = XP, count = game.Rumors.Count;
            var row = CampaignTables.Ledger.Single(r=>r.Trigger == "resolve:C" + chapter + "-H1");
            string before = Receipt;
            int expected = P.level == 90 ? 0 : row.XP;
            bool ended = game.Ended;
            Check(item.Available && game.TrackRumor(chapter) && game.OpenSite(item.Site), "Unavailable clue " + chapter);
            game.PickSiteRow(1);
            if (chapter == 1)
            {
                Check(game.Running && game.Battle.EncounterId == "C1-04", "Old tower");
                RescueProbe.Wall(game);
                Check(game.First.HiddenEventResolved && game.TownVisualState.AllLit, "Wall crash");
                game.Leave();
                Check(!game.OpenSite(item.Site), "Rescue reopened");
            }
            else
            {
                game.PickSiteRow(chapter == 2 ? 1 : 2);
                Check(game.RumorPuzzle && Receipt == before, "False clue paid out");
                game.CloseSite();
                Check(game.OpenSite(item.Site) && Receipt == before, "Cancel paid out");
                game.PickSiteRow(1);
                using (Block())
                {
                    game.PickSiteRow(chapter == 2 ? 2 : chapter == 3 ? 1 : 3);
                    Check(game.Pending && Receipt == before && !game.OpenSite(item.Site), "Lock ignored");
                }
                game.Confirm();
                var paid = Receipt;
                Check(game.OpenSite(item.Site) && game.SiteCount == 1,"No revisit");
                game.PickSiteRow(0);
                Check(Receipt == paid,"Duplicate payout");
            }
            Load();
            Check(game.Ended == ended && game.Rumors.Count == count+1 && game.Rumors.Chapter(chapter).Done &&
                P.claimedRewards.Count == claims+1 && P.claimedRewards.Count(v => v == row.RewardId) == 1 &&
                XP == xp+expected, "Clue receipt " + row.RewardId);
            Console.WriteLine($"PASS {id} {row.RewardId} +{expected} XP grants={claims+1} reload ending={game.Rumors.EndingTitle}");
        }

        void Failures()
        {
            var recovery = Clone("backup");
            File.Copy(path, recovery.path+".bak");
            File.WriteAllText(recovery.path,"{truncated");
            var restored = new Campaign(config,recovery.path);
            Check(new ProfileStorage(recovery.path).Load().Status == ProfileLoadStatus.RecoveredBackup &&
                restored.Ended && ProfileCodec.Encode(restored.P) == Snapshot && restored.Service.SaveNow(out _) &&
                Bytes(recovery.path+".bak") == Bytes(path) && new Campaign(config,recovery.path).Ended, "Damaged main");
            Console.WriteLine("PASS damaged main: backup, ending, resave and reload");

            string slot = Path.Combine(dir,"corrupt.json");
            File.WriteAllText(slot,"{bad-main");
            File.WriteAllText(slot+".bak","{bad-backup");
            var bad = new ProgressionService(config,new ProfileStorage(slot));
            Check(!bad.SaveNow(out _), "Corrupt pair overwrite");
            string reason = "";
            try { new Campaign(config,slot); }
            catch (InvalidOperationException e) { reason = e.Message; }
            Check(reason.Contains("原档与备份均无效") && File.ReadAllText(slot)=="{bad-main" &&
                File.ReadAllText(slot+".bak")=="{bad-backup", "Both damaged");
            Console.WriteLine("LIMIT corrupt pair: both retained, campaign blocked: " + reason);

            var race = Clone("concurrent");
            var stale = new Campaign(config,race.path);
            race.Hidden(2);
            string latest = race.Receipt;
            Check(!stale.Service.SaveNow(out _) && race.Receipt == latest, "Stale save");
            Console.WriteLine("PASS stale session: cannot overwrite newer rumor");
        }

        public static void Samples(string folder, string template, string preset, string[] operations,
            string[] grants, int[] levels, int[] xp)
        {
            var rules = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Assets+"Data/Campaign.json"),
                new JsonSerializerOptions { IncludeFields = true });
            if (template == "chase")
            {
                var test = new M4Game { path=Path.Combine(folder,"control.json"), dir=folder, id="control", way="standard",
                    config=rules, forks="AAA", preset=preset, template=template, operations=operations };
                test.Journey(grants,levels,xp);
                var post = test.Clone("postgame");
                foreach (int chapter in new[]{3,1,2,4}) post.Hidden(chapter);
                post.Check(post.P.claimedRewards.Count == 40 && post.game.Rumors.EndingTitle == "满座" &&
                    post.ReadStory().Pages.Last().title == "尾声 · 满座", "Four lamps");
                test.Failures();
            }
            // Explicit adverse input. Four optional pool references only, in memory.
            var pools = rules.firstClears.Where(r=>r.optionalPool!=0).ToArray();
            if (!pools.Select(r=>r.nodeId).SequenceEqual(new[]{"C1-01","C1-02","C1-03","C1-04"}))
                throw new Exception("Unknown pool");
            foreach (var entry in pools) entry.optionalPool=0;
            Console.WriteLine("ZERO " + template + " four C1 optionalPool=0, guaranteed grants retained");
            foreach (var way in new[]{"standard","bridge","clock"})
            {
                string forks = way == "standard" ? "AAA" : way == "bridge" ? "BBB" : "ABA";
                string id=template+"-"+way+"-"+forks;
                var test = new M4Game { path=Path.Combine(folder,id+".json"), dir=folder, id=id, way=way,
                    config=rules, forks=forks, preset=preset, template=template, operations=operations };
                test.Journey(grants,levels,xp);
            }
        }
    }
}
