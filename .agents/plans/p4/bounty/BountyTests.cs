using System;
using System.IO;
using System.Web.Script.Serialization;
using DnfPixel.Combat;

// Only test fixture: finish a wave through the combat engine's own damage and event paths.
namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void FinishWave(int percent)
        {
            foreach (var enemy in Enemies) DamageEnemy(enemy, enemy.MaxHealth, "Test");
            Hp = MaxHp * percent / 100;
            CheckRoom();
        }
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game { void ReloadRoster() { } }

    class BountyTests
    {
        static int cases;
        static void Check(bool ok, string label)
        {
            if (!ok) throw new Exception(label);
            cases++;
        }
        static void Main(string[] args)
        {
            var config = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            string save = Path.Combine(args[1], "save.json"), file = save + ".bounties";
            var game = new Campaign(config, save);
            var original = File.ReadAllText(save);
            var profile = game.P;
            BountyBook Open() => new BountyBook(config, save, profile);
            var book = Open();
            Check(!book.Save(0) && !File.Exists(file), "no early claim");
            var battle = new BattleSimulation(config);
            int deaths = 0;
            foreach (var room in config.chapterRooms)
            {
                string id = room.nodeId;
                string branch = id[1] > '1' && id[4] >= '3' ? id.Substring(0, 2) + "-A" : null;
                battle.StartEncounter(id, branch);
                battle.FinishWave(0);
                while (battle.TryDrainEvent(out var defeated)) book.Observe(defeated, battle, profile);
                Check(!book.NeedsSave, "defeat no award");
                battle.RetryRoom();
                battle.FinishWave(id == "C4-04" ? 74 : 75);
                while (battle.TryDrainEvent(out var ev))
                {
                    if (ev.Type == CombatEventType.EnemyDied) deaths++;
                    if (ev.Type == CombatEventType.RoomCleared && id != "C3-04") profile.world.worldFlags.Add("clear:" + id);
                    book.Observe(ev, battle, profile);
                    book.Observe(ev, battle, profile);
                }
                if (id == "C3-04")
                {
                    Check(!book.Ready(8) && book.NeedsSave && !book.Save(8), "pending settlement");
                    profile.world.worldFlags.Add("clear:" + id);
                    book.Reconcile(profile);
                    Check(book.Save(-1), "retried settlement");
                }
            }
            int actual = 0;
            var stale = Open();
            for (int i = 0; i < 12; ++i)
            {
                actual += book.Kills(i);
                Check(book.Ready(i) && !book.Claimed(i) && book.Save(i), "collect " + i);
                book = Open();
                Check(book.Worn == i && book.Claimed(i), "wear " + i);
                Check(book.Save(i) && book.Worn < 0 && book.Claimed(i), "unequip " + i);
            }
            Check(deaths == actual && actual == 29, "unique kill count " + actual);
            Check(!stale.Save(0) && stale.Claimed(11), "stale window");
            Check(book.Gilt(0) && book.Gilt(1) && book.Gilt(2) && !book.Gilt(3), "75% threshold");
            Check(!new BountyBook(config, save + "-2", profile).Claimed(0), "per character");
            using (File.Open(file, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
                Check(!book.Save(7) && book.Worn < 0, "write failure");
            File.WriteAllText(file, "broken");
            book = Open();
            Check(book.Claimed(11) && book.Worn == 11 && book.Save(0), "backup recovery");
            Check(Directory.GetFiles(args[1], "*.damaged").Length == 1, "damaged preserved");
            Check(original == File.ReadAllText(save), "main save untouched");
            Console.WriteLine($"PASS: {cases} checks; {actual} unique deaths, 16 rooms, 12 medals and 4 bosses.");
        }
    }
}
