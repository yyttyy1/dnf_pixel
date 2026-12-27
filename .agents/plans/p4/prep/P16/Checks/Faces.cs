using System;
using System.IO;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    static partial class RaidChecks
    {
        static partial void Flips(string job)
        {
            var p = RaidProfiles.Create(shared, job, "A");
            p.echo.Wins = p.echo.Rewarded = 14;
            foreach (var pattern in EchoPattern.All) Check(p.echo.Buy(pattern.Item) == null, "buy with earned pieces");
            foreach (var preset in p.presets)
                foreach (var pattern in EchoPattern.All)
                    preset.Set(pattern.Slot, p.inventory.Single(i => i.itemId == pattern.Item).instanceId);
            var original = Admit(p, "fronts");
            var before = RaidBuildLock.Pack(p);
            foreach (var pattern in EchoPattern.All)
            {
                Check(p.echo.Turn(p, p.activePresetId, pattern.Item, true) == null, "equip " + pattern.Item);
                var seat = Admit(p, "flip-" + pattern.Item);
                Check(seat.Reversed(pattern.Item) && !original.Reversed(pattern.Item) &&
                    seat.Equipped(pattern.Slot).instanceId == original.Equipped(pattern.Slot).instanceId, "original instance");
                var b = seat.Build;
                Check(pattern.Item switch {
                    "rail_trousers" => b.chaseHitCooldownRefundMs == 1200 && b.damageTakenPercent == 25,
                    "signal_belt" => b.basicHitMpBonus == 4 && b.damageTakenPercent == 25,
                    "pulley_bracelet" => b.chaseHitCooldownRefundMs == 800 && b.perfectBlockBreakBonusPercent == 25,
                    "tide_ring" => b.basicHitMpBonus == 0 && b.basicHitHighHpBonus == 6,
                    "dial_compass" => b.chaseHitCooldownRefundMs == 1200 && Near(b.cooldownScale, .75f),
                    "reflection_stone" => b.basicHitMpBonus == 3 && b.basicHitHighHpBonus == 0,
                    "moon_earring" => b.perfectBlockBreakBonusPercent == 0 && Near(b.cooldownScale, .67f),
                    _ => false
                }, "replacement, not additive: " + pattern.Item);
                Check(p.echo.Turn(p, p.activePresetId, pattern.Item, false) == null &&
                    RaidBuildLock.Pack(p) == before, "restore " + pattern.Item);
            }
            p.refining = ForgeSeal.Gate | ForgeSeal.Mine | ForgeSeal.Dial | ForgeSeal.Tide;
            foreach (var preset in p.presets)
            {
                p.activePresetId = preset.id;
                preset.frontSeal = preset.id == "build_b" ? ForgeSeal.Mine : ForgeSeal.Gate;
                preset.backSeal = preset.id == "build_c" ? ForgeSeal.Dial : ForgeSeal.Tide;
                foreach (var id in new[] { "rail_trousers", "signal_belt" })
                    Check(p.echo.Turn(p, preset.id, id, true) == null, "paired flip");
                Check(p.echo.Turn(p, preset.id, "dial_compass", true) != null, "third refused in workshop");
            }
            foreach (var preset in p.presets)
            {
                p.activePresetId = preset.id;
                var seat = Admit(p, "two-faces-two-seals");
                var b = seat.Build;
                Check(seat.Preset.frontSeal == preset.frontSeal && seat.Preset.backSeal == preset.backSeal,
                    "frozen seal pair");
                Check(preset.id switch {
                    "build_a" => b.damageTakenPercent == 30 && b.chaseHitCooldownRefundMs == 1200 && b.basicHitMpBonus == 6,
                    "build_b" => b.damageTakenPercent == 10 && b.perfectBlockBreakBonusPercent == 100 && b.basicHitMpBonus == 6,
                    "build_c" => b.damageTakenPercent == 10 && b.basicHitMpBonus == 8 && b.basicHitHighHpBonus == 12,
                    _ => false
                }, "seals, penalties and caps");
            }
            using var lockout = Room();
            var three = p.Clone();
            three.echo.Faces[p.activePresetId].Add("dial_compass");
            Check(!lockout.TryEnter(0, "a", Version, three, out _, out _), "forced third face");
            var debt = p.Clone();
            debt.echo.Wins = debt.echo.Rewarded = 13;
            Check(!lockout.TryEnter(0, "a", Version, debt, out _, out _), "unpaid pattern");
            var wrong = p.Clone();
            wrong.echo.Faces[p.activePresetId][0] = "other";
            Check(!lockout.TryEnter(0, "a", Version, wrong, out _, out _), "invalid pattern");
            var noOriginal = p.Clone();
            foreach (var x in noOriginal.presets) x.belt = "";
            noOriginal.inventory.RemoveAll(x => x.itemId == "signal_belt");
            Check(!lockout.TryEnter(0, "a", Version, noOriginal, out _, out _), "missing original");
            foreach (string test in new[] { "third-face", "unpaid-pattern", "invalid-pattern", "missing-original" })
                File.AppendAllText("reject.csv", $"{job},profile,{test},refused\n");
        }
    }
}
