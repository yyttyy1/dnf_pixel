using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P54;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using M4.SoloTrial;

static partial class Check
{
    static void Exclusions(Seat s)
    {
        var state = s.Book.State;
        string id = Id(s.Suite, 777).ToString("N");
        var r = new WinStamp(s.Owner, id, 9).Share;
        void Deny(string reason, Request test)
        {
            Need(s.Book.Budget.Apply(test, null, _ => throw new Exception()) == "ineligible" && s.Book.State == state, reason);
            s.Log(s.Wins, reason, "ineligible");
        }
        foreach (SideActivity side in Enum.GetValues(typeof(SideActivity)))
        {
            Need(SideRequest.Valid(side, id, (int)side), "invalid side fixture");
            var sideWin = r;
            sideWin.Source = side.ToString();
            Deny(side.ToString(), sideWin);
        }
        string mirror = $"mirror.v1.{ExpeditionOwner.Encode(id)}.{ExpeditionOwner.Encode(s.Owner.PlayerId)}.badge.{s.Owner.CharacterId}.{id}";
        Need(SideRequest.MirrorTicket(id, s.Owner.CharacterId, mirror) && ExpeditionReceipt.Read(mirror) == null, "mirror ticket");
        foreach (var key in new[]{"mirror", "elite1", "elite2", "elite3", "elite4", "login", "chapter"})
        {
            var other = r;
            other.Source = key;
            Deny(key, other);
        }
        var old = r; old.AfterCutover = false; Deny("legacy", old);
        var idle = r; idle.Manual = false; Deny("idle", idle);
        var pending = r; pending.Confirmed = false; Deny("pending", pending);
        var practice = r; practice.Formal = false;
        var drill = new TideDrill(config, false);
        for (int t = 1; t <= TideDrill.Duration; t++) drill.Tick(drill.Command(k => k == drill.Slot && t == 120), null);
        Need(drill.Passed, "whirlwind practice");
        Deny("drill-pass", practice);
        var abandoned = SoloRun.Enter(s.Game, s.Owner, null, true, Id(s.Suite, 888, s.Index));
        s.Game.Leave();
        Need(abandoned != null && !abandoned.Confirm().HasValue && state == s.Book.State && s.Game.Walking, "retreat");
        s.Log(s.Wins, "leave", "no_stamp");
    }

    static void Main(string[] args)
    {
        if (!args.SequenceEqual(new[]{"--synthetic"})) return;
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        foreach (var (suite, team, seed, first) in new[]{(1,"SS",104,4), (2,"SM",101,5), (3,"MM",103,6)})
        {
            var seats = new[]{0,1}.Select(i => new Seat(suite, team, i, seed, true)).ToArray();
            foreach (var s in seats)
            {
                Solo(s, 1, null);
                Solo(s, 2, 0);
                Solo(s, 3, null);
                Solo(s, 4, 1);
                Solo(s, 5, 2);
                Need(s.Book.Budget.Progress == (first == 6 ? 5 : 5 - first), "fourth/fifth boundary");
                Exclusions(s);
            }
            Pair(seats, 6);
            Pair(seats, 7);
            foreach (var s in seats)
            {
                Need(s.Book.Budget.Inventory.Length == 1 && s.Book.Budget.Progress == 7-first, "first drop");
                Solo(s, 8, 3);
                Need(s.Game.P.echo.Wins == 11 && s.Game.P.echo.Pieces == 7, "four bosses");
            }
            Console.WriteLine($"PASS {team}: solo first/rematch, four echoes at 7/7 and two pair wins, first mock at {first}");
            var duo = new[]{0,1}.Select(i => new Seat(suite+3, team+"-pair", i, seed, false)).ToArray();
            for (int n = 1; n <= 18; ++n)
            {
                Pair(duo, n);
                Need(duo.All(x => x.Book.Budget.Progress == n%6 && x.Book.Budget.Inventory.Length == n/6), "no early");
            }
            Console.WriteLine($"PASS {team}: pair first + 17 rematches; each 18 receipts, 3 mock items");
        }
        File.WriteAllText("vectors.tsv", string.Join("\n",log) + "\n");
        Console.WriteLine($"PASS {checks} assertions; {log.Count-1} vectors");
    }
}
