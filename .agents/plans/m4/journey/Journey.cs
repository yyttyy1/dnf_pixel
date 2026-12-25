using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;

namespace M4.Journey
{
    public static class Runner
    {
        sealed record Limits(int xp, int level);
        sealed record Comparison(string Slot, string Lower, string Recommended, string LowerRank, string RecommendedRank,
            string CommonSlots);
        sealed record Route(string template, string preset, string branches, Dictionary<string,string> gear,
            Dictionary<string,Comparison> comparisons);
        sealed record Plan(long seed, int roomTickLimit, Route[] runs, Dictionary<string,Limits> bounds,
            Dictionary<string,string> unlocks);
        sealed record Data(string root, CombatConfig config, Plan plan, RewardRow[] ledger, RouteRow[] routes,
            RegionLink[] regions, NodeLink[] nodes, TrialRules rules, Cue[] cues);
        sealed record Boss(float attackScale, float? firstX, int ticks, float hp, string item, int rank, string common);

        static void Check(bool ok, string detail)
        {
            if (!ok) throw new InvalidOperationException(detail);
        }
        static void Accept(ProgressionResult result)
        {
            Check(result.Ok, result.Code + ": " + result.Message);
        }

        sealed class Campaign
        {
            readonly Data data;
            readonly Route route;
            readonly string path;
            readonly bool lower;
            readonly Campaign reference;
            readonly List<Tape> tapes = new List<Tape>();
            readonly List<object> checkpoints = new List<object>();
            readonly List<object> rooms = new List<object>();
            readonly List<object> retryProbes = new List<object>();
            readonly List<string> operations = new List<string>();
            readonly Dictionary<string,Boss> bosses = new Dictionary<string,Boss>();
            ProgressionService service;
            AdventureSession chapter;
            ChapterRoute region;
            BattleSimulation battle;
            GameProfile P => service.Profile;
            int XP => data.config.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
            int Ticks => tapes.Sum(t => t.Tick);
            string node = "new";
            string failure;
            bool enteredTrial, cleared;

            internal Campaign(Data d, Route r, string suffix, bool low = false, Campaign baseline = null)
            {
                data = d;
                route = r;
                path = Path.Combine(data.root, route.template + suffix + ".json");
                lower = low;
                reference = baseline;
            }

            void Reload(bool fresh = false)
            {
                string previous = fresh ? null : ProfileCodec.Encode(P);
                Check(File.Exists(path) != fresh, "Wrong save state");
                service = new ProgressionService(data.config, new ProfileStorage(path));
                if (fresh)
                    Check(P.level == 1 && XP == 0 && P.seed == data.plan.seed && P.encounterCounter == 0 &&
                        P.inventory.Single().itemId == "worn_sword" && P.claimedRewards.Count == 0, "Expected a native empty profile");
                else Check(previous == ProfileCodec.Encode(P), "Reload changed the profile");
                chapter = new AdventureSession(data.config, service, true, new WorldService(service));
                Check(chapter.OpenChapter(data.ledger.Where(r => r.RewardId.StartsWith("c1_")).ToArray(), data.routes,
                    new ChapterRoomAdapter(), Array.Empty<string>(), out string message), message);
                if (!fresh) Check(previous == ProfileCodec.Encode(P), "Reopening a chapter changed the profile");
                region = RegionalClaims.Open(service, data.regions, data.nodes, data.ledger,
                    (id, branch) => battle = ChapterBattle.Start(service, id, branch));
            }

            void Checkpoint(string trigger)
            {
                var row = data.ledger.Single(r => r.Trigger == trigger);
                Check(row.Required == 1 && P.claimedRewards.Count == checkpoints.Count + 1 &&
                    P.claimedRewards.Contains(row.RewardId), "Missing or extra claim: " + row.RewardId);
                foreach (var pair in data.plan.unlocks)
                    Check(P.unlockedSkills.Contains(pair.Key) == P.claimedRewards.Contains(pair.Value), "Wrong unlock: " + pair.Key);
                var saved = new ProgressionService(data.config, new ProfileStorage(path));
                Check(ProfileCodec.Encode(saved.Profile) == ProfileCodec.Encode(P), "Committed profile differs from memory");
                var step = new { trigger, key = row.RewardId, P.level, xp = XP, profile = Tape.Profile(P) };
                if (reference != null) Check(Tape.Encode(step) == Tape.Encode(reference.checkpoints[checkpoints.Count]),
                    "Checkpoint changed: " + trigger);
                checkpoints.Add(step);
            }

            void Bounds(string id)
            {
                var expected = data.plan.bounds[id];
                Check(XP == expected.xp && P.level == expected.level,
                    $"{id}: XP={XP}, level={P.level}; matrix expected {expected.xp}/{expected.level}");
            }

            ItemInstance Equipped(string slot) => CombatBuildFactory.Find(P, CombatBuildFactory.ActivePreset(P).Get(slot));
            void Wear(string item)
            {
                var def = service.Catalog.Item(item);
                var owned = P.inventory.FirstOrDefault(i => i.itemId == item);
                if (owned == null)
                {
                    string recipe = data.config.recipes.Single(r => r.outputItem == item).id;
                    var order = service.Craft(recipe, "craft:" + recipe);
                    Accept(order);
                    owned = order.Item;
                    operations.Add(node + ":craft:" + recipe);
                }
                if (Equipped(def.slot)?.instanceId == owned.instanceId) return;
                Accept(service.Equip(owned.instanceId, def.slot));
                operations.Add(node + ":equip:" + item + ":" + owned.instanceId);
            }

            void Prepare()
            {
                Bounds(node);
                // Craft only when both the actual recipe source and the slot have opened. The lower
                // run delays the indicated upgrade by one room; it does not edit or roll back a save.
                if (node == "C1-01") Wear("worn_sword");
                if (node == "C1-02" && route.template == "chase") { Wear("tempered_blade"); Wear("reckless_boots"); }
                if (node == "C1-03") Wear("ashguard_mail");
                if (node == "C2-01") foreach (string slot in new[]{ "weapon", "boots", "necklace" }) Wear(route.gear[slot]);
                if (node == "C2-02") { Wear("pit_shoulders"); Wear("rail_trousers"); }
                if (node == "C2-03") Wear("signal_belt");
                if (node == "C2-04") Wear("pulley_bracelet");
                if (node == (lower ? "C3-01" : "C2-04")) Wear("rail_shoulders");
                if (node == "C3-03") Wear("tide_ring");
                if (node == (lower ? "C4-01" : "C3-04")) Ascend("rift_temper");
                if (node == "C4-02") Wear("dial_compass");
                if (node == "C4-03") Wear("reflection_stone");
                if (node == (lower ? ChapterGraph.Trial : "C4-04")) Ascend("moon_temper");
                if (node == ChapterGraph.Trial) Wear("moon_earring");
                if (lower && node == "C1-04" && route.template == "chase") Wear("worn_sword");

                if (node == "C2-03") Skill(InputActionId.SkillSlotF, null, "swordsman_whirlwind");
                if (node == "C3-02") Skill(InputActionId.SkillSlotG, null, "swordsman_parry");
                if (node == "C4-01") Skill(InputActionId.SkillSlotH, null, "swordsman_skyfall");
                if (node == "C4-03" && route.template != "guard")
                    Skill(InputActionId.SkillSlotG, "swordsman_parry", "swordsman_edge_storm");
            }

            void Skill(InputActionId slot, string old, string next)
            {
                Check(service.TrySetSkill(slot, old, next, out string message), message);
                operations.Add(node + ":" + slot + ":" + next);
            }

            void Ascend(string step)
            {
                string instance = Equipped("shoulder").instanceId;
                Accept(service.Ascend(instance, step, "ascend:" + step));
                Check(instance == Equipped("shoulder").instanceId, "Shoulder instance changed");
                operations.Add(node + ":ascend:" + step);
            }

            Tape StartTape()
            {
                var tape = new Tape(node, reference?.tapes[tapes.Count]);
                tapes.Add(tape);
                return tape;
            }

            void SaveRoom(object room)
            {
                if (reference != null) Check(Tape.Encode(room) == Tape.Encode(reference.rooms[rooms.Count]), "Room summary drift");
                rooms.Add(room);
            }

            // Insert defeat only on the replay profile. The recorded tape must still play identically
            // after retry. All writes and XP come from the real session, never from these checks.
            void LoseAndRetry()
            {
                var before = ProfileCodec.Encode(P);
                var file = File.ReadAllText(path);
                var probe = new Tape(node, null);
                while (region.Phase == ChapterPhase.Fighting && probe.Tick < data.plan.roomTickLimit)
                    region.Tick(probe.Next(() => default), probe.Observe);
                Check(probe.Defeats == 1 && probe.Clears == 0 && region.Phase == ChapterPhase.Defeated,
                    "Idle did not trigger exactly one defeat");
                Check(region.RetryRoom() && battle.RoomActive && battle.Hp == battle.MaxHp &&
                    battle.Mp == battle.MaxMp && battle.Enemies.All(e => e.Health == e.MaxHealth), "Incomplete retry");
                Check(ProfileCodec.Encode(P) == before && File.ReadAllText(path) == file, "Defeat changed the profile");
                retryProbes.Add(new { node, input = "idle", ticks = probe.Tick, defeat = probe.Summary(),
                    saveUnchanged = true, fullReset = true });
            }

            CombatCommand Pilot(Tape tape)
            {
                int tick = tape.Tick;
                if (node == "C3-01" && route.template == "chase" && battle.CanChase && !tape.Cast("Chase"))
                    return new CombatCommand(chase:true);
                if (node == "C3-02" && route.template == "guard")
                {
                    // Step inside riposte range of the post, face the approaching hammer, then D.
                    if (tick < 16) return new CombatCommand(1);
                    if (tick < 106) return default;
                    if (tick == 106) return new CombatCommand(1, guard:true);
                    if (battle.Action == CombatAction.Guard) return default;
                    if (battle.GetSkillAvailability("swordsman_parry") == SkillAvailability.Ready)
                        return new CombatCommand(1, secondSkillId:"swordsman_parry");
                }
                string id = node switch {
                    "C3-03" => "swordsman_whirlwind",
                    "C4-02" => "swordsman_skyfall",
                    "C4-03" when route.template != "guard" => "swordsman_edge_storm",
                    _ => null
                };
                if (id != null && !tape.Cast(id) && battle.GetSkillAvailability(id) == SkillAvailability.Ready)
                {
                    var target = battle.Enemies.FirstOrDefault(e => e.IsAlive && e.Definition.id == "court_scribe") ??
                        battle.Enemies.FirstOrDefault(e => e.IsAlive);
                    if (target != null && Math.Abs(target.Y - battle.Y) <= 22)
                    {
                        float dx = target.X - battle.X;
                        if (node == "C3-03") return new CombatCommand(Math.Sign(dx), equippedSkillId:Math.Abs(dx) <= 65 ? id : null);
                        if (node == "C4-02" && Math.Abs(dx) <= 115) return new CombatCommand(Math.Sign(dx), thirdSkillId:id);
                        if (node == "C4-03" && Math.Abs(dx) <= 110) return new CombatCommand(Math.Sign(dx), secondSkillId:id);
                    }
                }
                return BattlePilot.Next(battle, tick);
            }

            void Fight(string id, bool first)
            {
                node = id;
                Prepare();
                int level = P.level, startXp = XP;
                if (first)
                {
                    Check(chapter.EnterChapter("standard", id, out string reason), reason);
                    battle = chapter.Battle;
                }
                else Check(region.Enter(id) && region.Phase == ChapterPhase.Fighting, "Enter: " + region.Options.LockedReason);
                Check(battle.EncounterId == id && battle.RoomActive && battle.AttackScale == service.CreateBuild().attackScale,
                    "Encounter or build mismatch");
                if (reference != null && id == "C2-03") LoseAndRetry();
                var tape = StartTape();
                string[] enemies = battle.Enemies.Select(e => e.Definition.id).ToArray();
                while (battle.RoomActive && tape.Tick < data.plan.roomTickLimit)
                {
                    var input = tape.Next(() => Pilot(tape));
                    if (first)
                    {
                        chapter.Tick(input);
                        while (chapter.TryDrainEvent(out var e)) tape.Observe(e);
                        if (chapter.GateReached || chapter.RewardBlocked || chapter.Completed) break;
                    }
                    else
                    {
                        region.Tick(input, tape.Observe);
                        if (region.Phase != ChapterPhase.Fighting) break;
                    }
                }
                bool won = tape.Clears == 1 && P.world.worldFlags.Contains("clear:" + node);
                SaveRoom(new { node, branch = battle.EncounterBranch, level, startXp, enemies, battle.AttackScale,
                    ticks = tape.Tick, battle.Hp, battle.MaxHp, battle.Mp, battle.MaxMp, endXp = XP,
                    result = battle.Phase.ToString(), won, trace = tape.Summary() });
                Check(won && battle.Phase == BattlePhase.RoomCleared, $"{battle.Phase} tick={tape.Tick}: " +
                    (first ? chapter.LastMessage : region.Message) + " remaining=" +
                    string.Join(",", battle.Enemies.Where(e => e.IsAlive).Select(e => e.InstanceId + ":" + e.Health)));
                Checkpoint("clear:" + id);
                if (route.comparisons.TryGetValue(id, out var cmp))
                {
                    var change = Equipped(cmp.Slot);
                    Check(change.itemId == (lower ? cmp.Lower : cmp.Recommended) &&
                        change.rank == int.Parse(lower ? cmp.LowerRank : cmp.RecommendedRank), "Wrong comparison loadout");
                    string common = string.Join(",", cmp.CommonSlots.Split('|').Select(s => Equipped(s).itemId));
                    bosses.Add(id, new Boss(battle.AttackScale, tape.FirstBasicHit, tape.Tick, battle.Hp,
                        change.itemId, change.rank, common));
                }
                if (first) Check(chapter.LeaveDungeon(out string why), why);
                else Check(region.Phase == ChapterPhase.Interaction && region.Current.Action == ChapterAction.Deliver,
                    "Missing delivery: " + region.Message);
            }

            void Deliver()
            {
                var step = region.Current;
                Check(region.OnInteraction(step.NodeId, step.Trigger), "Interaction: " + region.Message);
                Checkpoint(step.Trigger);
            }

            void MainStory()
            {
                Reload(true);
                Accept(service.SwitchPreset(route.preset));
                foreach (var step in data.routes.Where(r => r.Route == "standard").OrderBy(r => r.Step))
                {
                    if (step.Trigger.StartsWith("clear:")) Fight(step.Trigger.Substring(6), true);
                    else
                    {
                        node = step.Trigger;
                        Accept(chapter.ClaimChapter("standard", node, "town:" + step.RewardId));
                        Checkpoint(node);
                    }
                }
                Bounds("C1-exit");
                Reload();
                for (int c = 2; c <= 4; c++)
                {
                    for (int room = 1; room <= 4; room++)
                    {
                        Fight($"C{c}-0{room}", false);
                        if (c == 4 && room == 4) Check(!region.Options.Main.Any(s => s.NodeId == ChapterGraph.Trial), "Premature trial");
                        Deliver();
                        if (room != 2) continue;
                        node = $"C{c}-{route.branches[c - 2]}";
                        Bounds(node);
                        Check(region.Enter(node) && region.Current.Action == ChapterAction.Choose, "Invalid branch");
                        Deliver();
                        Check(P.world.worldFlags.Contains("choice:" + node), "Branch was not saved");
                    }
                    Bounds($"C{c}-exit");
                    Reload();
                }
                Check(P.encounterCounter == 16 && checkpoints.Count == 36 && P.level == 90 &&
                    region.Options.Main.Single().NodeId == ChapterGraph.Trial, "Incomplete main story");
            }

            void Trial()
            {
                node = ChapterGraph.Trial;
                Prepare();
                Reload();
                var gate = new TrialGate(service, region, data.config, data.rules, data.cues);
                Check(gate.Enter((ulong)P.seed), "Trial entry refused");
                enteredTrial = true;
                Check(gate.PresetId == route.preset && gate.EquippedSkills.SequenceEqual(P.skillLoadout.Snapshot(service.CreateBuild())),
                    "Trial profile mismatch");
                foreach (string slot in EquipmentPreset.Slots)
                    Check(gate.EquippedItem(slot)?.instanceId == Equipped(slot)?.instanceId &&
                        Equipped(slot)?.itemId == route.gear[slot], "Template mismatch: " + slot);
                Check(Equipped("shoulder").rank == 2, "Incomplete ascension");
                var tape = StartTape();
                var pilot = new TrialInputs(route.template);
                void Drain()
                {
                    while (gate.TryDrain(out string signal))
                    {
                        var parts = signal.Split(':');
                        if (parts[1] == "Victory") Check(signal == tape.Tick + ":Victory:" + node, "Unexpected ending signal");
                        tape.Record(parts[1], signal);
                    }
                }
                Drain();
                while (gate.State == TrialState.Fighting && tape.Tick < data.plan.roomTickLimit)
                {
                    gate.Tick(tape.Next(() => pilot.Next(gate)));
                    Drain();
                }
                SaveRoom(new { node, gate.PresetId, gate.EquippedSkills, route.gear, ticks = tape.Tick,
                    gate.Hp, gate.Mp, gate.BossHp, result = gate.State.ToString(),
                    ending = gate.Ending.ToString(), trace = tape.Summary() });
                Check(gate.State == TrialState.Cleared && gate.BossHp == 0 && tape.Victories == 1,
                    $"Trial {gate.State}: step {gate.Step}, t={gate.LocalTick} {gate.Failure}");
                Check(gate.ReturnToTown() && region.Phase == ChapterPhase.Town, "Return to town failed");
                Reload();
                cleared = true;
            }

            internal bool Play()
            {
                try
                {
                    MainStory();
                    Trial();
                    if (reference != null) Check(tapes.Count == reference.tapes.Count &&
                        operations.SequenceEqual(reference.operations) && Tape.Profile(P) == Tape.Profile(reference.P),
                        "Replay length, crafting or final save drift");
                    return true;
                }
                catch (Exception e) { failure = e.Message; return false; }
            }

            internal object Report(Campaign replay, Campaign comparison)
            {
                var balance = new List<object>();
                if (comparison != null)
                {
                    foreach (var pair in bosses)
                    {
                        if (!comparison.bosses.TryGetValue(pair.Key, out var low)) continue;
                        var high = pair.Value;
                        Check(high.common == low.common, "Other gear differed: " + pair.Key);
                        Check(high.firstX > 0 && low.firstX > 0, "No basic hit for comparison: " + pair.Key);
                        double gain = Math.Round(100d * (high.firstX.Value / low.firstX.Value - 1), 2);
                        balance.Add(new { boss = pair.Key, recommended = high, lower = low,
                            firstXGainPercent = gain, inSuggestedRange = gain >= 15 && gain <= 25,
                            savedTicks = low.ticks - high.ticks });
                    }
                }
                return new { route.template, route.preset, route.branches, node, ticks = Ticks, enteredTrial, cleared,
                    status = failure != null ? "blocked" : replay?.failure != null ? "drift" : "verified",
                    failure = failure ?? replay?.failure, identicalRepeat = replay != null && replay.failure == null,
                    operations, checkpoints, rooms, balance, retryProbes = replay?.retryProbes,
                    lowerRun = comparison == null ? null : new { comparison.node, comparison.failure,
                        ticks = comparison.Ticks, comparison.cleared } };
            }
        }

        public static void Run(string root, RewardRow[] ledger, RouteRow[] routes, RegionLink[] regions,
            NodeLink[] nodes, TrialRules rules, Cue[] cues)
        {
            var plan = JsonSerializer.Deserialize<Plan>(File.ReadAllText(Path.Combine(root, "plan.json")));
            var config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(root, "Assets/Data/CombatConfig.json")),
                new JsonSerializerOptions { IncludeFields = true });
            var data = new Data(root, config, plan, ledger, routes, regions, nodes, rules, cues);
            var runs = new List<object>();
            int verified = 0, lowerVerified = 0;
            foreach (var route in plan.runs)
            {
                var first = new Campaign(data, route, "-record");
                Campaign replay = null, comparison = null;
                if (first.Play())
                {
                    replay = new Campaign(data, route, "-replay", baseline: first);
                    if (replay.Play()) verified++;
                    comparison = new Campaign(data, route, "-lower", low: true);
                    if (comparison.Play()) lowerVerified++;
                }
                runs.Add(first.Report(replay, comparison));
            }
            File.WriteAllText(Path.Combine(root, "result.json"), Tape.Encode(new {
                scope = "Isolated candidates; scripted inputs; no user saves or Unity; trial victory signal only",
                ok = verified == 3 && lowerVerified == 3, verified, lowerVerified, plan.seed, ticksPerSecond = 120, runs }));
        }
    }
}
