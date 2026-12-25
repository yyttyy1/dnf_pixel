using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;

namespace M4.Journey
{
    public static partial class Runner
    {
        sealed record Entry(Data D, Route Route, string Node, string Branch, ProgressionService Service,
            string Profile, string Opponents)
        {
            public string Id => Route.branches + "/" + Node + "/" + Route.template;
            public BattleSimulation Room()
            {
                var room = ChapterBattle.Start(Service, Node, Branch);
                Check(Enemies(room) == Opponents && room.EncounterBranch == Branch, "Enemy or branch drift " + Id);
                return room;
            }
            public TrialGate Gate()
            {
                var region = RegionalClaims.Open(Service, D.regions, D.nodes, D.ledger,
                    (id, branch) => throw new InvalidOperationException(id));
                var gate = new TrialGate(Service, region, D.config, D.rules, D.cues);
                Check(gate.Enter((ulong)Service.Profile.seed) && gate.PresetId == Route.preset, "Trial rejected " + Id);
                foreach (string slot in EquipmentPreset.Slots)
                    Check(gate.EquippedItem(slot).itemId == Route.gear[slot], "Wrong trial gear " + Id);
                return gate;
            }
        }
        static string Enemies(BattleSimulation room) => Tape.Encode(room.Enemies.Select(e => new {
            e.InstanceId, e.Definition.id, e.X, e.Y, e.Health, e.MaxHealth }));
        static readonly List<Entry> Entries = new();
        static readonly List<object> Evidence = new(), Tests = new();
        static void Capture(Data d, Route r, string node, string path, GameProfile p, BattleSimulation room)
        {
            if (node.StartsWith("C2-")) return;
            // Reload while the legitimate journey is still at the entrance. Keep this read-only service
            // in memory; never set a stat, grant an item, alter the parent run or invoke settlement.
            var source = new ProgressionService(d.config, new ProfileStorage(path));
            Check(ProfileCodec.Encode(source.Profile) == ProfileCodec.Encode(p), "Mismatch at " + node);
            var entry = new Entry(d, r, node, room?.EncounterBranch ?? "", source, Tape.Profile(p),
                room == null ? Tape.Encode(new { d.rules.Node, d.rules.BossHp }) : Enemies(room));
            Entries.Add(entry);
            var build = source.CreateBuild();
            var gear = new Dictionary<string,string>();
            foreach (string slot in EquipmentPreset.Slots)
            {
                var item = CombatBuildFactory.Find(p, CombatBuildFactory.ActivePreset(p).Get(slot));
                if (item != null) gear[slot] = item.itemId + ":" + item.rank;
            }
            var gate = room == null ? entry.Gate() : null;
            if (gate != null) build = gate.Build;
            else Check(Tape.Encode(room.Build) == Tape.Encode(entry.Room().Build), "Build changed");
            Evidence.Add(new { entry.Id, entry.Branch, p.level, p.experience, p.encounterCounter, entry.Profile,
                enemies = System.Text.Json.JsonDocument.Parse(entry.Opponents).RootElement, gear,
                skills = p.skillLoadout.Snapshot(source.CreateBuild()), build });
            if (gate != null) Check(gate.ReturnToTown(), "Cannot exit trial");
        }

        static void Compare(Data d)
        {
            foreach (var path in new[]{"AAA", "BBB"})
            foreach (var original in d.plan.runs)
            {
                var route = original with { branches = path };
                var campaign = new Campaign(d, route, "-" + path);
                Check(campaign.Play(), "Journey blocked: " + Tape.Encode(campaign.Report(null, null)));
            }
            Check(Entries.Count == 78, "Missing profile");
            foreach (var group in Entries.GroupBy(x => (x.Route.branches, x.Node)))
            {
                var matches = group.ToArray();
                Check(matches.Length == 3 && matches.Select(x => (x.Branch, x.Opponents, x.Service.Profile.level,
                    x.Service.Profile.experience)).Distinct().Count() == 1, "Unmatched " + group.Key);
                if (group.Key.Node == ChapterGraph.Trial) TrialMatrix(matches);
                else BattleMatrix(matches);
                foreach (var e in matches) Check(Tape.Profile(e.Service.Profile) == e.Profile, "Probe mutated entry " + e.Id);
            }
            File.WriteAllText(Path.Combine(d.root, "matchups.json"), Tape.Encode(new { d.plan.seed, hz = 120,
                entries = Evidence, tests = Tests }));
        }
    }
}
