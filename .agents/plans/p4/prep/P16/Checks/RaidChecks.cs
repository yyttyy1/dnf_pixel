using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    static partial class RaidChecks
    {
        const string Version = "0.9/P16";
        static ProgressionCatalog shared;
        static int passed;
        static void Check(bool result, string why)
        {
            if (!result) throw new InvalidDataException(why);
            passed++;
        }
        static bool Near(float a, float b) => Math.Abs(a - b) < .001f;
        static RaidBuildLock Room() => new RaidBuildLock(shared, Version, "trial-7");
        static string Panel(CombatBuild b) => string.Join(",", b.maxHp, b.maxMp, b.attackScale,
            b.damageReductionPercent, b.cooldownScale, b.damageTakenPercent, b.chaseHitCooldownRefundMs,
            b.perfectBlockBreakBonusPercent, b.basicHitMpBonus, b.basicHitHighHpBonus, b.highHpThresholdPercent);
        static RaidBuildSeat Admit(GameProfile p, string label)
        {
            var original = ProfileCodec.Encode(p);
            var wire = RaidBuildLock.Pack(p);
            using var solo = Room();
            using var team = Room();
            Check(solo.TryEnter(0, "one", Version, p, out var entry, out var why), label + ": " + why);
            Check(solo.Seal(1), "solo seal");
            Check(team.TryEnterWire(0, "two", Version, wire, out var host, out why), why);
            Check(team.TryEnterWire(1, "one", Version, wire, out var peer, out why), why);
            Check(team.Seal(2), "pair seal");
            foreach (var other in new[] { host, peer })
                Check(entry.Fingerprint == other.Fingerprint && entry.Skills.SequenceEqual(other.Skills) &&
                    Panel(entry.Build) == Panel(other.Build), "same build across seat and size");
            var b = entry.Build;
            Check(b.maxHp == 100 && b.maxMp == 100 && b.attackScale == 1 && b.damageReductionPercent == 0, "standard");
            var local = new ProgressionCatalog(SummonGrowth.Project(shared.Config, p.classId));
            var raw = new CombatBuildFactory(local).Create(p);
            Check(raw.attackScale > 1 && raw.maxHp > 100 && raw.maxMp > 100, "actual progression panel");
            Check(p.unlockedSkills.All(b.HasUnlockedSkill) && p.skillLoadout.Snapshot(raw).SequenceEqual(entry.Skills), "skills");
            string compared = "J23-gated";
#if !P16_FULL
            if (p.classId == "swordsman")
#endif
            {
                var trial = new TrialRoom(local.Config, CampaignTables.Rules[0], CampaignTables.Cues);
                var clears = p.world.worldFlags.Where(f => f.StartsWith("clear:", StringComparison.Ordinal)).Select(f => f.Substring(6));
                Check(trial.Enter(CampaignTables.Rules[0].Node, p, new HashSet<string>(clears), raw,
                    Array.Empty<string>(), 103UL), "reference trial lock");
                Check(Panel(trial.Build) == Panel(b), "matches TrialRoom");
                compared = "equal";
                trial.Leave();
            }
            Check(ProfileCodec.Encode(p) == original, "no writeback");
            Console.WriteLine($"{p.classId},{entry.PresetId},{label},{wire.Length},{raw.attackScale:0.00},{Panel(b)},{compared},{entry.Fingerprint}");
            return entry;
        }

        static void Main(string[] args)
        {
            CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
            shared = new ProgressionCatalog(JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
                new JsonSerializerOptions { IncludeFields = true }));
            File.WriteAllText("actions.csv", "job,plan,chaseLandedTicks,chaseMissedTicks,perfectDamage,highMp,lowMp,pulseHp,replayedEvents\n");
            File.WriteAllText("reject.csv", "job,input,case,outcome\n");
            Console.WriteLine("job,preset,variant,wireBytes,rawAttack,hp,mp,attack,reduction,cd,taken,refundMs,perfect,flat,high,threshold,trial,fingerprint");
            foreach (string job in new[] { "swordsman", "summoner" })
            {
                foreach (string plan in new[] { "A", "B", "C" })
                {
                    var p = RaidProfiles.Create(shared, job, plan);
                    var seat = Admit(p, "base");
                    var b = seat.Build;
                    Check(b.chaseHitCooldownRefundMs == (plan == "A" ? 1000 : 0) &&
                        b.perfectBlockBreakBonusPercent == (plan == "B" ? 100 : 0) &&
                        Near(b.cooldownScale, plan == "A" ? .7f : 1f) && b.damageTakenPercent == (plan == "A" ? 20 : 0) &&
                        b.basicHitMpBonus == (plan == "C" ? 6 : 0) && b.basicHitHighHpBonus == (plan == "C" ? 8 : 0), "G09 baseline");
                    var shoulder = p.inventory.Single(i => i.itemId == "rail_shoulders");
                    CombatBuildFactory.ActivePreset(p).shoulder = shoulder.instanceId;
                    shoulder.rank = 2;
                    p.weaponForge.level = 3;
                    var upgraded = Admit(p, "forge3-rank2");
                    Check(Panel(upgraded.Build) == Panel(b) && upgraded.Fingerprint != seat.Fingerprint, "normalize forge + rank");
                    Observe(job, plan, seat);
                }
                LockAndReject(job);
#if !P16_FULL
                if (job == "summoner") continue;
#endif
                Flips(job);
            }
            if (Directory.Exists("G09"))
            {
                var ledgers = Directory.GetFiles("G09", "*.json");
                Check(ledgers.Length == 18, "18 G09 synthetic receipts");
                foreach (var path in ledgers.OrderBy(name => name, StringComparer.Ordinal))
                {
                    var parts = Path.GetFileNameWithoutExtension(path).Split('-');
                    var p = SaveEnvelope.Decode(File.ReadAllText(path), out var rev, out var payload);
                    Check(rev == SaveEnvelope.CurrentVersion && p.classId == parts[2] && p.activePresetId == parts[1] &&
                        p.claimedRewards.Count == 36 && p.echo.Count == 7 && p.echo.Faces.Count == 3 && p.weaponForge.level == 3 &&
                        p.inventory.Count == 18 && p.recipes.Count == 14, "G09 accounting fixture");
                    var locked = Admit(p, "G09-" + parts[0]);
                    Check(locked.PresetId == parts[1] && ProfileCodec.Encode(p) == payload, "G09 exact source preserved");
                }
            }
            Console.WriteLine($"PASS {args.Single()} {passed} checks");
        }

        static partial void Observe(string job, string plan, RaidBuildSeat seat);
        static partial void LockAndReject(string job);
        static partial void Flips(string job);
    }
}
