using System;
using System.IO;
using System.Linq;
using System.Text;
using DnfPixel.Input;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    static partial class RaidChecks
    {
        static partial void LockAndReject(string job)
        {
            var p = RaidProfiles.Create(shared, job, "A");
            var wire = RaidBuildLock.Pack(p);
            using var room = Room();
            void Bad(string name, Action<GameProfile> mutate)
            {
                var bad = p.Clone();
                mutate(bad);
                Check(!room.TryEnter(0, "owner", Version, bad, out var entry, out var why) && entry == null &&
                    !string.IsNullOrWhiteSpace(why), "bad profile admitted: " + name);
                File.AppendAllText("reject.csv", $"{job},profile,{name},refused\n");
            }
            Bad("not-max", v => v.level = 49);
            Bad("over-max", v => v.level = 51);
            Bad("missing-clear", v => v.world.worldFlags.Remove("clear:C4-04"));
            Bad("missing-boss-receipt", v => v.claimedRewards.Remove("c4_c04_boss"));
            Bad("missing-close", v => v.claimedRewards.Remove("c4_q05_close"));
            Bad("missing-basic", v => v.unlockedSkills.RemoveAt(0));
            Bad("unknown-skill", v => v.unlockedSkills.Add("unreleased"));
            Bad("cross-job-skill", v => v.unlockedSkills.Add(job == "summoner" ? "swordsman_basic_attack" : "summoner_basic"));
            Bad("unknown-job", v => v.classId = "unreleased");
            Bad("cross-job-weapon", v => CombatBuildFactory.Find(v, v.presets[1].weapon).itemId =
                job == "summoner" ? "worn_sword" : "worn_staff");
            Bad("slot-locked", v => v.unlockedFeatures.Remove("equipment.bracelet"));
            Bad("duplicate-instance", v => v.presets[0].ring = v.presets[0].weapon);
            Bad("duplicate-inventory", v => v.inventory.Add(v.inventory[0].Clone()));
            Bad("missing-gear", v => v.presets[0].weapon = "not-held");
            Bad("wrong-slot", v => { v.presets[0].ring = v.presets[0].weapon; v.presets[0].weapon = ""; });
            Bad("unknown-gear", v => CombatBuildFactory.Find(v, v.presets[0].weapon).itemId = "nonexistent");
            Bad("rank-on-weapon", v => CombatBuildFactory.Find(v, v.presets[0].weapon).rank = 2);
            Bad("rank-without-blueprint", v => {
                var shoulder = v.inventory.Single(i => i.itemId == "rail_shoulders");
                v.presets[0].shoulder = shoulder.instanceId;
                shoulder.rank = 2;
                v.world.worldFlags.Remove("clear:C4-03");
            });
            Bad("forge-over-cap", v => v.weaponForge.level = 4);
            Bad("forge-on-boots", v => CombatBuildFactory.Find(v, v.presets[0].boots).enhancement = 1);
            Bad("fake-seal", v => v.presets[0].frontSeal = ForgeSeal.Gate);
            Bad("unearned-seal", v => { v.refining = ForgeSeal.Gate; v.claimedRewards.Remove("c1_c04_boss"); });
            Bad("wrong-seal-slot", v => { v.refining = ForgeSeal.Gate; v.presets[0].backSeal = ForgeSeal.Gate; });
            Bad("unearned-face", v => v.echo.Faces.Add(v.activePresetId, new() { "pulley_bracelet" }));
            Bad("unknown-pattern", v => v.echo.Found.Add("worn_staff"));
            Bad("duplicate-preset", v => v.presets[1].id = v.presets[0].id);
            Bad("foreign-preset", v => v.presets[2].id = "other");
            Bad("unknown-active", v => v.activePresetId = "fake");
            Bad("stale-legacy", v => v.weaponForge.origin = ForgeOrigin.Pending);

            void BadWire(string name, string value, string version = Version)
            {
                Check(!room.TryEnterWire(0, "owner", version, value, out var entry, out var why) && entry == null &&
                    !string.IsNullOrEmpty(why), "bad wire admitted: " + name);
                File.AppendAllText("reject.csv", $"{job},wire,{name},refused\n");
            }
            BadWire("wrong-version", wire, "older");
            BadWire("null", null);
            BadWire("malformed", "?!?");
            BadWire("truncated", wire.Substring(0, wire.Length - 8));
            BadWire("long", new string('a', 10001));
            var raw = Convert.FromBase64String(wire);
            BadWire("injected-stats", Convert.ToBase64String(raw.Concat(Encoding.ASCII.GetBytes("hp:777")).ToArray()));
            string Replace(string from, string to)
            {
                var bytes = (byte[])raw.Clone();
                int index = bytes.AsSpan().IndexOf(Encoding.UTF8.GetBytes(from).AsSpan());
                Check(from.Length == to.Length && index > 0, "fixture target: " + from);
                Encoding.UTF8.GetBytes(to).CopyTo(bytes, index);
                return Convert.ToBase64String(bytes);
            }
            BadWire("duplicate-slot", Replace(p.presets[0].boots, p.presets[0].weapon));
            BadWire("missing-instance", Replace(p.presets[0].weapon, "p16_0".PadRight(p.presets[0].weapon.Length, '0')));
            BadWire("wrong-job", Replace(job == "summoner" ? "tempered_staff" : "tempered_blade",
                job == "summoner" ? "tempered_blade" : "tempered_staff"));
            BadWire("bad-skill", Replace(job == "summoner" ? "summoner_basic" : "swordsman_chase",
                job == "summoner" ? "summoner_bogus" : "swordsman_bogus"));
            if (p.skillLoadout != SkillLoadout.Empty)
                BadWire("duplicate-skill-slot", Replace("reserved.skill.f", "reserved.skill.g"));
            raw[0]++;
            BadWire("schema", Convert.ToBase64String(raw));

            var file = Path.GetFullPath(job + ".json");
            var store = new ProfileStorage(file);
            store.Save(p);
            var service = new ProgressionService(shared.Config, store, job);
            string original = File.ReadAllText(file);
            Check(!room.Seal(1) && !room.Seal(2) && !room.Seal(3), "premature start");
            Check(room.TryEnterWire(0, "owner", Version, wire, out var seat, out var message), message);
            Check(room.BindLocal(0, service) && !room.BindLocal(0, service), "one bind");
            Check(!room.TryEnter(1, "owner", Version, p, out _, out _), "duplicate identity");
            Check(!room.TryEnter(0, "other", Version, p, out _, out _), "occupied seat");
            Check(room.Seal(1) && !room.Seal(2), "seat count freeze");
            Check(!room.TryEnter(1, "other", Version, p, out _, out _), "late join");
            Check(!service.SwitchPreset("build_b").Ok && !service.ApplyOutfit("build_b").Ok &&
                !service.Equip(p.presets[1].weapon, "weapon").Ok && !service.Refine(service.Profile, Refining.Plans[0]).Ok &&
                !service.TrySetSkill(InputActionId.SkillSlotF, seat.Skills[0], null, out _), "saved edits blocked");
            Check(File.ReadAllText(file) == original && !File.Exists(file + ".bak"), "locked storage unchanged");
            Check(room.TryEnter(0, "owner", Version, p, out var again, out _) && ReferenceEquals(again, seat), "idempotent");
            p.gold = 999;
            p.seed = 2026;
            p.processedRequestIds.Add("unrelated");
            p.presets[0].name = "unrelated";
            Check(wire == RaidBuildLock.Pack(p), "no economy or user labels in wire");
            p.activePresetId = "build_c";
            Check(!room.TryEnter(0, "owner", Version, p, out _, out _), "no mid-fight swap");
            seat.Build.attackScale = 90;
            seat.Skills[0] = "fake";
            seat.Preset.weapon = "fake";
            seat.Equipped("weapon").itemId = "fake";
            Check(room.TryResume(0, "owner", "trial-7", seat.Fingerprint, out var back) && ReferenceEquals(seat, back) &&
                back.Build.attackScale == 1 && back.Skills[0] != "fake" && back.PresetId == "build_a" &&
                back.Equipped("weapon").itemId != "fake", "locked copies");
            Check(!room.TryResume(0, "owner", "old", seat.Fingerprint, out _) &&
                !room.TryResume(0, "renamed", "trial-7", seat.Fingerprint, out _) &&
                !room.TryResume(1, "owner", "trial-7", seat.Fingerprint, out _) &&
                !room.TryResume(0, "owner", "trial-7", "stale", out _), "resume tuple");
            room.Dispose();
            room.Dispose();
            Check(!room.TryResume(0, "owner", "trial-7", seat.Fingerprint, out _) && !room.Seal(1) &&
                !room.TryEnter(0, "owner", Version, p, out _, out _) && service.ActiveAdventures == 0, "dispose");
            Check(service.SwitchPreset("build_b").Ok && new ProgressionService(shared.Config, new ProfileStorage(file), job)
                .Profile.activePresetId == "build_b", "unlock after return");
            using var next = Room();
            string other = job == "summoner" ? "swordsman" : "summoner";
            var guest = RaidProfiles.Create(shared, other, "C");
            Check(next.TryEnterWire(0, "owner", Version, RaidBuildLock.Pack(service.Profile), out var first, out message), message);
            Check(next.TryEnterWire(1, "guest", Version, RaidBuildLock.Pack(guest), out var second, out message), message);
            Check(next.Seal(2) && first.ClassId == job && first.Build.perfectBlockBreakBonusPercent == 100 &&
                first.Build.basicHitHighHpBonus == 0 && second.ClassId == other && second.Build.basicHitHighHpBonus == 8 &&
                second.Build.perfectBlockBreakBonusPercent == 0, "mixed seats have independent modifiers");
        }
    }
}
