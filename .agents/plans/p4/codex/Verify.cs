using System;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    class Verify
    {
        static void Check(bool ok, string hint)
        {
            if (!ok) throw new Exception(hint);
        }

        static void Main(string[] args)
        {
            var c = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            var guide = new CodexBook(c);
            var sample = new GameProfile();
            var rooms = guide.Chapters.SelectMany(group => group).ToArray();
            Check(rooms.Length == 16 && guide.Chapters.All(group => group.Length == 4), "Missing rooms");
            Check(guide.Entries.Select(e => e.Enemy.id).Distinct().Count() == c.enemies.Length, "Enemies");
            var moves = guide.Entries.SelectMany(e => e.Phases).SelectMany(m => m).ToArray();
            foreach (var entry in guide.Entries)
            {
                Check(entry.Places.Length > 0 && entry.Places.Length <= 4, entry.Enemy.id);
                foreach (var move in entry.Phases.SelectMany(m => m))
                {
                    Check(move.Tell.Length <= 40 && move.Answer.Length <= 40, move.Name + " text");
                    Check(move.WarningMs > 0, move.Name + " duration");
                }
            }
            Check(rooms.All(r => guide.Entries.Any(e => e.Places.Contains(r))), "Unreachable room");
            foreach (var room in rooms)
            {
                Check(room.Grants.Length > 0 && room.Grants.Length < 40 && room.Extras.Length <= 53, room.Name + " loot");
                Check(!room.Cleared(sample), room.Name + " fresh");
                if (room.ClearFlag == "clear:C1-02" || room.ClearFlag == "clear:C1-03")
                {
                    sample.claimedRewards.Add(room.RewardId);
                    Check(!room.Cleared(sample) && room.Status(sample).Contains("补打"), room.Name + " shortcut");
                }
                sample.world.worldFlags.Add(room.ClearFlag);
                Check(room.Cleared(sample) && room.Status(sample).Contains("首胜已结算"), room.Name + " earned");
            }
            File.WriteAllLines(args[1], moves.Select(m => m.Path).Concat(moves.Where(m => m.DownPath != null).Select(m => m.DownPath)).Concat(rooms.Select(r => r.Background)));
            Console.WriteLine("Validated {0} enemies, {1} moves/variants, {2} rooms, shortcut, loot and profiles.", guide.Entries.Length, moves.Length, rooms.Length);
        }
    }
}
