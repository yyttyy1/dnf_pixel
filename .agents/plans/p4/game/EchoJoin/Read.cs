using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;

// In-memory projection only: neither a two-seat run nor a saved campaign.
static class ReadSmoke
{
    const string BadRound = "市场轮次、货架或订单数量异常";
    static void Require(bool ok, string why) { if (!ok) throw new Exception(why); }
    static void Reject(Action test, string reason)
    {
        try { test(); }
        catch (ArgumentException e) when (e.Message == reason) { return; }
        throw new Exception("Expected rejection: " + reason);
    }

    static void Main(string[] args)
    {
        bool baseline = args[0] == "rollback";
        Require(baseline || args[0] == "fixed", "mode");
        var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        var rows = new List<string> { "class,wins,profileRound,projectedRound,wireSha256,read" };
        foreach (var job in new[] { "swordsman", "summoner" })
        {
            var seed = RaidProfiles.Create(new ProgressionCatalog(cfg), job, "C");
            foreach (int wins in new[] { 0, 1, 2, 3, 4, 5, 6 })
            {
                var p = seed.Clone();
                p.encounterCounter = 14;
                p.echo.Wins = p.echo.Rewarded = wins;
                p.market = MarketBook.Start(p);
                p.market.Stock.Add("shop:smoke", 1);
                string before = ProfileCodec.Encode(p);
                string wire = RaidBuildLock.Pack(p);
                string digest = Convert.ToHexString(SHA256.HashData(Encoding.ASCII.GetBytes(wire))).ToLowerInvariant();
                bool broken = baseline && wins >= 3;
                if (broken) Reject(() => RaidBuildWire.Read(wire), BadRound);
                else
                {
                    var view = RaidBuildWire.Read(wire);
                    Require(view.classId == job && view.echo.Wins == wins && view.encounterCounter == 0 &&
                            view.market.Round == wins / 3 && view.market.Stock.Count == 0 &&
                            view.market.Orders.Count == 0 && view.market.Mails.Count == 0 &&
                            RaidBuildLock.Pack(view) == wire, "bad projection");
                    var extra = Convert.FromBase64String(wire);
                    Array.Resize(ref extra, extra.Length + 1);
                    Reject(() => RaidBuildWire.Read(Convert.ToBase64String(extra)), "构筑内容不完整或含额外字段");
                }
                var invalid = p.Clone();
                invalid.market.Round++;
                Reject(() => RaidBuildLock.Pack(invalid), BadRound);
                Require(ProfileCodec.Encode(p) == before && p.market.Round == (14 + wins) / 3, "input changed");
                rows.Add($"{job},{wins},{p.market.Round},{wins/3},{digest},{(broken ? "BAD_ROUND" : "OK")}");
            }
        }
        File.WriteAllText("read.csv", string.Join("\n", rows) + "\n");
        Console.WriteLine($"PASS {args[0]} rows={rows.Count-1}");
    }
}
