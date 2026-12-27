using System;
using System.IO;
using System.Linq;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    static class GateDriver
    {
        static void Main() => RaidChecks.RunG10();
    }

    static partial class RaidChecks
    {
        internal static void RunG10()
        {
            Main(new[] { "j26" });
            int previous = passed, records = 0;
            using var log = new StreamWriter("locks.csv");
            log.WriteLine("route,preset,job,count,seat,peer,slots,hp,mp,attack,reduction,cd,taken,refundMs,perfect,flat,high,threshold,fingerprint");
            foreach (string file in Directory.GetFiles("G09", "*.json").OrderBy(x => x, StringComparer.Ordinal))
            {
                var parts = Path.GetFileNameWithoutExtension(file).Split('-');
                var service = new ProgressionService(shared.Config, new ProfileStorage(Path.GetFullPath(file)), parts[2]);
                var original = File.ReadAllText(file);
                var p = service.Profile;
                string peer = parts[2] == "swordsman" ? "summoner" : "swordsman";
                var other = SaveEnvelope.Decode(File.ReadAllText(file.Replace(parts[2], peer)), out _, out _);
                string wire = RaidBuildLock.Pack(p);
                for (int count = 1; count <= 2; ++count)
                for (int seat = 0; seat < count; ++seat)
                {
                    using var lobby = Room();
                    Check(lobby.TryEnter(seat, "local", Version, p, out var first, out string why), why);
                    if (count == 2)
                        Check(lobby.TryEnter(1-seat, "peer", Version, other, out _, out why), why);
                    Check(!lobby.TryFreeze("trial-7",count,seat,service,out _,out _,out _) &&
                        !lobby.TryFreeze("invalid",3-count,seat,service,out _,out _,out _) &&
                        !lobby.TryFreeze("invalid",count,count,service,out _,out _,out _) &&
                        service.ActiveAdventures == 0, "lobby id, count or seat reused");
                    Check(lobby.TryFreeze("battle",count,seat,service,out var frozen,out var roster,out why), why);
                    using (frozen)
                    {
                        var current = roster[seat];
                        Check(!ReferenceEquals(first,current) && current.Fingerprint == first.Fingerprint &&
                            current.ClassId == parts[2] && current.PresetId == parts[1] && current.PlayerId == "local" &&
                            current.Skills.SequenceEqual(first.Skills) && Panel(current.Build) == Panel(first.Build) &&
                            current.Equipped("weapon").instanceId == first.Preset.weapon, "second gate reconstruction");
                        Check(roster.Length == count && (count == 1 || roster[1-seat].ClassId == peer &&
                            roster[1-seat].PlayerId == "peer"), "fixed role");
                        Check(service.ActiveAdventures == 1 && !service.SwitchPreset("build_a").Ok &&
                            !lobby.TryFreeze("second",count,seat,service,out _,out _,out _) &&
                            service.ActiveAdventures == 1, "second local lock");
                        Check(frozen.TryResume(seat,"local","battle",first.Fingerprint,out var back) &&
                            ReferenceEquals(current,back) && !frozen.TryResume(seat,"local","other",first.Fingerprint,out _),
                            "resume original only");
                        log.WriteLine(string.Join(",", parts[0],parts[1],parts[2],count,seat,count==2?peer:"-",
                            string.Join("|",current.Skills), Panel(current.Build), current.Fingerprint));
                        ++records;
                    }
                    Check(service.ActiveAdventures == 0 && RaidBuildLock.Pack(service.Profile) == wire, "owner release");
                    Check(RaidBuildLock.Hold.TryReserve("map",42,seat,"local",service,wire,out var hold), "reserve");
                    using (hold)
                    {
                        Check(hold.Waiting("map",42) && !hold.Waiting("map",43) && !hold.Waiting("other",42) &&
                            !hold.Adopt(lobby,"other",seat,service) && !hold.Adopt(lobby,"map",1-seat,service) &&
                            !RaidBuildLock.Hold.TryReserve("map",42,seat,"local",service,wire,out _) &&
                            !lobby.TryFreeze("held",count,seat,service,out _,out _,out _) &&
                            service.ActiveAdventures == 1, "reserve identity, epoch and owner");
                    }
                    hold.Dispose();
                    Check(service.ActiveAdventures == 0 && !hold.Waiting("map",42), "cancel or timeout cleanup");
                }
                Check(original == File.ReadAllText(file), "fixture written");
            }
            Check(records == 54, "every J26 fixture, solo or either fixed role");
            Console.WriteLine($"PASS G10 {passed - previous} checks; {records} fresh locks");
        }
    }
}
