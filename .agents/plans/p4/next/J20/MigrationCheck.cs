using System;
using System.Globalization;
using System.IO;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // Synthetic saves only. The oracle reads both original tables, not the migration's mapping.
    public static class MigrationCheck
    {
        static void Require(bool ok, string detail)
        {
            if (!ok) throw new InvalidDataException("J20 migration: " + detail);
        }

        static int[] Costs(string file, int count)
        {
            var lines = File.ReadAllLines(file);
            Require(lines.Length == count + 1 && lines[0].StartsWith("id,level,expToNext,", StringComparison.Ordinal), file);
            var costs = new int[count + 1];
            int total = 0;
            for (int level = 1; level <= count; level++)
            {
                var fields = lines[level].Split(',');
                Require(int.Parse(fields[1], CultureInfo.InvariantCulture) == level, "row " + level);
                int cost = int.Parse(fields[2], CultureInfo.InvariantCulture);
                Require(level == count ? cost == 0 : cost > 0, "cost " + level);
                costs[level] = cost;
                total = checked(total + cost);
            }
            Require(total == 76433, "unexpected total XP " + total);
            return costs;
        }

        static void Reject(Action run, string detail)
        {
            try { run(); }
            catch (ArgumentException) { return; }
            throw new InvalidDataException("J20 migration accepted " + detail);
        }

        const string Sword = "\"classId\":\"swordsman\",";

        // Writer v6 rejects high legacy levels. Splice only the two numeric fields of an
        // otherwise canonical payload, then checksum that v5 fixture via SaveEnvelope.
        static string Pair(int level, int xp) => "\"level\":" + level + ",\"experience\":" + xp + ",";

        static void RoundTrip(GameProfile seed, int oldLevel, int oldXp, int newLevel, int newXp)
        {
            var expected = seed.Clone();
            expected.level = newLevel;
            expected.experience = newXp;
            string canonical = ProfileCodec.Encode(expected);
            var pair = Pair(newLevel, newXp);
            int start = canonical.IndexOf(pair, StringComparison.Ordinal);
            Require(start >= 0, "unexpected payload shape");
            string legacy = canonical.Remove(start, pair.Length).Insert(start, Pair(oldLevel, oldXp));
            string where = $"Lv.{oldLevel}+{oldXp} -> Lv.{newLevel}+{newXp}";
            var migrated = SaveEnvelope.Decode(SaveEnvelope.Create(legacy, 5), out int version, out _);
            string current = ProfileCodec.Encode(migrated);
            Require(version == 5 && current == canonical, "v5 payload drift " + where);
            var again = SaveEnvelope.Decode(SaveEnvelope.Create(current, SaveEnvelope.CurrentVersion), out version, out _);
            Require(version == 6 && ProfileCodec.Encode(again) == canonical, "v6 drift " + where);
            Require(ProfileCodec.Encode(ProfileCodec.Decode(legacy.Replace(Sword, ""), 5)) == canonical,
                "missing legacy class " + where);
        }

        public static string Run(GameProfile old, string oldCsvPath, string newCsvPath)
        {
            var costs = Costs(oldCsvPath, 90);
            var target = Costs(newCsvPath, 50);
            var seed = old.Clone();
            seed.echo = new EchoLedger(); // The sweep covers Lv.1; endgame receipts are checked separately.
            seed.gold = 9876543210L;
            seed.claimedRewards.Add("j20_once");
            seed.processedRequestIds.Add("j20_request");
            seed.world.claimedWorldRewards.Add("j20_world");
            seed.materials.RemoveAll(m => m.itemId == "iron_ore");
            seed.materials.Add(new MaterialStack { itemId = "iron_ore", quantity = 73 });
            string text = ProfileCodec.Encode(seed);
            Require(text.Contains(Sword), "expected swordsman fixture");
            Reject(() => ProfileCodec.Decode(text.Replace(Sword, ""), 6), "missing v6 class");
            foreach (int v in new[] { 5, 6 })
                foreach (string id in new[] { "", "Swordsman", "mage" })
                    Reject(() => ProfileCodec.Decode(text.Replace(Sword, "\"classId\":\"" + id + "\","), v),
                        "invalid v" + v + " class " + id);

            var candidate = seed.Clone();
            int nextLevel = 1, remaining = 0, tested = 0, boundary = 0;
            for (int level = 1; level < costs.Length; level++)
            {
                int last = Math.Max(0, costs[level] - 1);
                for (int xp = 0; xp <= last; xp++)
                {
                    candidate.level = level;
                    candidate.experience = xp;
                    ProfileCodec.MigrateLevels(candidate);
                    if (candidate.level != nextLevel || candidate.experience != remaining)
                        throw new InvalidDataException($"XP {tested}: expected {nextLevel}+{remaining}, got {candidate.level}+{candidate.experience}");
                    if (xp == 0 || xp == last)
                    {
                        RoundTrip(seed, level, xp, nextLevel, remaining);
                        boundary++;
                    }
                    tested++;
                    if (target[nextLevel] > 0 && ++remaining == target[nextLevel]) { nextLevel++; remaining = 0; }
                }
                foreach (int invalid in new[] { -1, Math.Max(1, costs[level]), int.MaxValue })
                {
                    candidate.level = level;
                    candidate.experience = invalid;
                    Reject(() => ProfileCodec.MigrateLevels(candidate), $"Lv.{level}+{invalid}");
                }
            }
            foreach (int bad in new[] { 0, 91, int.MinValue, int.MaxValue })
            {
                candidate.level = bad;
                candidate.experience = 0;
                Reject(() => ProfileCodec.MigrateLevels(candidate), "level " + bad);
            }
            Require(tested == 76434 && boundary == 179 && nextLevel == 50 && remaining == 0, "coverage");

            // A pending receipt must survive both loads without granting the reward early.
            if (!seed.world.worldFlags.Contains("clear:C4-04")) seed.world.worldFlags.Add("clear:C4-04");
            foreach (string key in new[] { "c4_c04_boss", "c4_q05_close" })
                if (!seed.claimedRewards.Contains(key)) seed.claimedRewards.Add(key);
            seed.echo.Pending = new EchoReceipt(1, EchoReceipt.SeedFor(seed, 1), "C4-04", "", false);
            RoundTrip(seed, 90, 0, 50, 0);
            return $"J20 migration PASS: {tested} XP states, {boundary} v5/v6 boundaries, 274 invalid level/XP pairs, class rules, pending echo";
        }
    }
}
