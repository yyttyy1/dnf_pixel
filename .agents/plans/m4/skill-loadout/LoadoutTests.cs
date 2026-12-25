using System;
using System.IO;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using A = DnfPixel.Input.InputActionId;

public static class LoadoutTests
{
    private const A F = A.SkillSlotF, G = A.SkillSlotG, H = A.SkillSlotH;
    private static void Check(bool ok, string why)
    {
        if (!ok) throw new InvalidOperationException(why);
    }

    public static void Run(CombatConfig config, string tree, string[] ids, string[] preferred)
    {
        var store = new ProfileStorage(Path.Combine(tree, "loadout.json"));
        var service = new ProgressionService(config, store);
        var fresh = service.Profile;
        string f = ids[0], g = ids[1], h = ids[2], fourth = ids[3];
        string[] Read() => service.Profile.skillLoadout.Snapshot(service.CreateBuild());
        void Change(A action, string expected, string next)
        {
            Check(service.TrySetSkill(action, expected, next, out string error), error);
        }
        void Reject(A action, string expected, string next)
        {
            var old = service.Profile;
            string bytes = File.Exists(store.SavePath) ? File.ReadAllText(store.SavePath) : "";
            Check(!service.TrySetSkill(action, expected, next, out string message) && !string.IsNullOrEmpty(message),
                "Unexpected success: " + action + " " + next);
            Check(service.Profile == old && (File.Exists(store.SavePath) ? File.ReadAllText(store.SavePath) : "") == bytes,
                "Rejected operation changed state");
        }

        Check(ids.Length == 4 && Read().SequenceEqual(new string[3]), "Fresh profile");
        Reject(F, null, f);
        Reject(F, null, fresh.unlockedSkills[0]);
        Check(!File.Exists(store.SavePath), "Rejected edit created a save");
        var slots = new[] { F, G, H };
        for (int i = 0; i < ids.Length; i++)
        {
            int target = 20 * (i + 1);
            Check(service.TryCommitAtomic(p => {
                while (p.level < target) service.AddExperience(p, service.Catalog.Level(p.level).expToNext);
                return null;
            }, out string error), error);
            var slot = service.Profile.skillLoadout.PreferredEmptySlot(ids[i], service.CreateBuild());
            Check((slot == A.None ? "" : InputActionCatalog.Get(slot).StringId) == preferred[i], "Plan mismatch");
            if (i < 3)
            {
                Check(Read()[i] == null, "Unexpected automatic assignment");
                Change(slots[i], null, ids[i]);
                Reject(slots[i], ids[i], ids[i + 1]);
            }
        }
        var before = service.Profile;
        var snapshot = Read();
        Check(snapshot.SequenceEqual(ids.Take(3)), "Fourth skill replaced another on unlock");
        foreach (var other in new[] { A.None, A.BasicAttack, A.Chase, A.Guard, A.QuickSlot1, A.Interact, (A)999 })
        {
            Reject(other, null, fourth);
            Check(before.skillLoadout.Resolve(other, service.CreateBuild()) == null, "Foreign action");
        }
        foreach (var bad in new[] { f, g, h, "skill." + fourth, "", "foreign", fourth.ToUpperInvariant() })
            Reject(G, g, bad);
        Reject(G, null, fourth);
        Change(G, g, fourth);
        Reject(G, g, null);
        Check(snapshot.SequenceEqual(ids.Take(3)) && before.skillLoadout.Resolve(G, service.CreateBuild()) == g,
            "Snapshot or clone alias");
        snapshot[0] = null;
        Check(Read().SequenceEqual(new[] { f, fourth, h }) && Read()[0] == f, "Mutable array leaked");
        Check(Read().Length == 3 && before.skillLoadout.Resolve(G, new CombatBuild()) == null,
            "M1 build inherited a skill");
        Check(service.SwitchPreset("build_b").Ok, "Switch preset");
        service = new ProgressionService(config, store);
        Check(Read().SequenceEqual(new[] { f, fourth, h }), "Reload lost manual choice");
        Console.WriteLine("PASS Lv20/40/60 hints only; Lv80 manual replacement; clone + profile round trip");

        var a = new AdventureSession(config, service, false);
        var b = new AdventureSession(config, service, false);
        Check(a.Enter(1, out _) && b.Enter(1, out _) && a.RetryRoom(), "Dungeon fixture");
        Reject(G, fourth, g);
        Check(a.LeaveDungeon(out _), "First session leave");
        Reject(G, fourth, null);
        Directory.CreateDirectory(store.TempPath);
        Check(!b.LeaveDungeon(out _) && b.Active, "Failed save unlocked loadout");
        Directory.Delete(store.TempPath);
        Reject(G, fourth, null);
        Check(b.LeaveDungeon(out _), "Retry leave");
        Directory.CreateDirectory(store.TempPath);
        Reject(G, fourth, g);
        Directory.Delete(store.TempPath);
        Change(G, fourth, null);
        service = new ProgressionService(config, store);
        Check(Read()[1] == null, "Cleared slot came back");
        Change(G, null, fourth);
        Console.WriteLine("PASS fight, retry, parallel sessions, failed leave, failed edit, saved empty slot");
        CheckBindings(service, f);
        CheckSaves(service, store, fresh, f, fourth);
        CheckCombinations(service, ids);
    }

    private static void CheckCombinations(ProgressionService service, string[] ids)
    {
        int count = 0;
        var build = service.CreateBuild();
        foreach (string f in ids)
        foreach (string g in ids.Where(id => id != f))
        foreach (string h in ids.Where(id => id != f && id != g))
        {
            var profile = service.Profile.Clone();
            Check(SkillLoadout.Empty.Change(F, null, f, build, out var first) == null, "F");
            Check(first.Change(G, null, g, build, out var second) == null, "G");
            Check(second.Change(H, null, h, build, out var all) == null, "H");
            profile.skillLoadout = all;
            var reload = ProfileCodec.Decode(ProfileCodec.Encode(profile), SaveEnvelope.CurrentVersion);
            Check(reload.skillLoadout.Snapshot(build).SequenceEqual(new[] { f, g, h }), "Permutation lost");
            count++;
        }
        Check(count == 24, "Incomplete four-choose-three matrix");
        Console.WriteLine("PASS all four omissions x six slot permutations, profile encoding and runtime order");
    }

    private static void CheckBindings(ProgressionService service, string f)
    {
        string original = ProfileCodec.Encode(service.Profile);
        var profile = InputProfile.CreateDefault();
        Check(profile.Assign(A.Chase, InputKey.Q).Changed, "Control rebind failed");
        profile = InputSettingsCodec.Decode(InputSettingsCodec.Encode(profile));
        Check(profile.Resolve(InputKey.Q) == A.Chase && profile.Resolve(InputKey.A) == A.None, "Rebind lost");
        var build = service.CreateBuild();
        var loadout = service.Profile.skillLoadout;
        foreach (A slot in new[] { F, G, H })
        {
            var definition = InputActionCatalog.Get(slot);
            Check(!definition.Listed && profile.Resolve(definition.DefaultKey) == A.None &&
                profile.Assign(slot, InputKey.W).Status == BindingAttemptStatus.Invalid &&
                profile.Assign(A.Guard, definition.DefaultKey).Status == BindingAttemptStatus.ReservedKey,
                "Reserved key was activated");
        }
        Check(loadout.Resolve(profile.Resolve(InputKey.Q), build) == null && loadout.Resolve(F, build) == f &&
            ProfileCodec.Encode(service.Profile) == original, "Rebind changed profile");
        Console.WriteLine("PASS real input settings round trip; F/G/H remain reserved and unbindable");
#if LOADOUT_BATTLE
        var battle = new BattleSimulation(service.Catalog.Config, false, build, loadout.Snapshot(build));
        battle.StartRoom(0);
        Check(battle.GetSkillAvailability("swordsman_parry") == SkillAvailability.NotEquipped,
            "Replaced skill still available");
        battle.Tick(new CombatCommand(equippedSkillId: loadout.Resolve(G, build), secondSkillId: loadout.Resolve(F, build)));
        Check(battle.EquippedSkillId == f, "Runtime did not honor F/G/H order");
        Console.WriteLine("PASS simulated combat command: removed G unavailable, simultaneous G + F resolves F");
#endif
    }

    private static void CheckSaves(ProgressionService service, ProfileStorage store, GameProfile fresh,
        string f, string fourth)
    {
        foreach (var legacy in new[] { ProfileCodec.EncodeLegacyV0(fresh), ProfileCodec.EncodeLegacyV1(fresh),
            ProfileCodec.Encode(fresh) }.Select((payload, version) => SaveEnvelope.Create(payload, version)))
        {
            var old = SaveEnvelope.Decode(legacy, out _, out _);
            Check(old.skillLoadout.Snapshot(service.CreateBuild()).All(id => id == null), "Legacy auto-equip");
        }
        string p = ProfileCodec.Encode(service.Profile);
        string binding = "\"reserved.skill.f\":\"" + f + "\"";
        Check(p.Contains(binding) && p.Contains("\"reserved.skill.g\":\"" + fourth + "\""), "Payload keys");
        string backup = File.ReadAllText(store.BackupPath);
        string learned = string.Join(",", service.Profile.unlockedSkills.Select(SaveJson.Quote));
        string missing = string.Join(",", service.Profile.unlockedSkills.Where(id => id != f).Select(SaveJson.Quote));
        string[] malformed = {
            p.Replace(binding, binding + "," + binding), p.Replace(binding, "\"reserved.skill.f\":null"),
            p.Replace(binding, binding.Replace(f, fourth)), p.Replace(binding, binding.Replace(f, "unknown")),
            p.Replace(binding, binding.Replace(f, "skill." + f)), p.Replace("reserved.skill.f", "combat.chase"),
            p.Replace("reserved.skill.f", "F"), p.Replace("\"skillLoadout\":", "\"skillLoadout\":[],\"extra\":"),
            p.Replace("\"skills\":[" + learned + "]", "\"skills\":[" + missing + "]"),
            p.Replace("\"level\":80", "\"level\":1")
        };
        foreach (string payload in malformed)
        {
            Check(p != payload, "Invalid fixture");
            string broken = SaveEnvelope.Create(payload, SaveEnvelope.CurrentVersion);
            File.WriteAllText(store.SavePath, broken);
            var recovered = store.WithCatalog(service.Catalog).Load();
            Check(recovered.Status == ProfileLoadStatus.RecoveredBackup &&
                recovered.Profile.skillLoadout.Resolve(F, service.CreateBuild()) == f &&
                File.ReadAllText(store.BackupPath) == backup && File.ReadAllText(store.SavePath) == broken,
                "Bad loadout bypassed validation or changed existing saves");
        }
        Console.WriteLine("PASS v0/v1/v2 missing field + {0} malformed saves, checksum valid; backup retained", malformed.Length);
    }
}
