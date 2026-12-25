using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

namespace M4.Journey
{
    static class MineProbe
    {
        const string Elite = "C2-03", Boss = "C2-04";
        static readonly List<object> roster = new(), rows = new(), traces = new();

        static void Require(bool ok, string problem)
        {
            if (!ok) throw new InvalidOperationException(problem);
        }

        static string Equipped(GameProfile p, string slot) => CombatBuildFactory.Find(p,
            CombatBuildFactory.ActivePreset(p).Get(slot))?.itemId;

        internal static void Sample(CombatConfig config, string path, string template, string room, string fork)
        {
            var service = new ProgressionService(config, new ProfileStorage(path));
            var p = service.Profile;
            Require(p.seed == 20261224 && p.level == (room == Elite ? 23 : 30) && p.world.worldFlags.Contains("choice:" + fork)
                && p.encounterCounter == (room == Elite ? 6 : 7) && !p.world.worldFlags.Contains("clear:" + room), "prefix");
            Require(Equipped(p, "shoulder") == (room == Elite ? "pit_shoulders" : "rail_shoulders"), "shoulder");
            Run(service, template, room, fork, room == Elite ? "entry" : "recommended");
            if (room == Elite && template != "chase") return;
            // A copy of the same eligible profile. Only legal equip/unequip operations.
            string copy = path + "." + room + ".json";
            File.Copy(path, copy);
            var other = new ProgressionService(config, new ProfileStorage(copy));
            Require(ProfileCodec.Encode(other.Profile) == ProfileCodec.Encode(p), "profile clone");
            if (room == Elite)
            {
                foreach (var slot in EquipmentPreset.Slots.Where(slot => Equipped(p, slot) != null))
                    Require(other.Unequip(slot).Ok, "unequip " + slot);
                Run(other, "bare", room, fork, "none");
                var sword = p.inventory.Single(i => i.itemId == "worn_sword");
                Require(other.Equip(sword.instanceId, "weapon").Ok, "starter sword");
                Run(other, "starter", room, fork, "sword");
            }
            else
            {
                var low = p.inventory.Single(i => i.itemId == "pit_shoulders");
                Require(other.Equip(low.instanceId, "shoulder").Ok && Equipped(other.Profile, "shoulder") == low.itemId,
                    "lower shoulder");
                Require(EquipmentPreset.Slots.Where(s => s != "shoulder").All(s => CombatBuildFactory.ActivePreset(p).Get(s)
                    == CombatBuildFactory.ActivePreset(other.Profile).Get(s)), "common slots");
                Run(other, template, room, fork, "lower");
            }
        }

        static void Run(ProgressionService service, string template, string room, string fork, string tier)
        {
            string key = string.Join("/", room, fork.Substring(3), template, tier);
            var p = service.Profile;
            var gear = EquipmentPreset.Slots.Select(s => Equipped(p, s)).Where(s => s != null).ToArray();
            Require(gear.Length == (template == "bare" ? 0 : template == "starter" ? 1 : room == Elite ? 7 : 8), "gear count");
            var b = ChapterBattle.Start(service, room, fork);
            roster.Add(new {key, p.level, gear, b.AttackScale, b.MaxHp, b.DamageReductionPercent, b.DamageTakenPercent,
                skills = p.skillLoadout.Snapshot(service.CreateBuild())});
            foreach (string policy in room == Elite ? new[] { "rear", "front", "swap", "defend", "lateD", "omit", "turn" } : new[] { "rear", "front", "linger" })
                for (int late = policy == "turn" ? 2 : 0; late <= 24; late += 2)
                    Play(ChapterBattle.Start(service, room, fork), key, policy, late);
        }

        // Save one D for the first threatening rail after the slinger dies. Omit uses
        // the same pause and facing command, but drops that single D. The pilot resumes after 420 ms.
        sealed class Defense
        {
            public int press = -1;
            public bool caught;
            public CombatCommand Next(BattleSimulation b, int t, CombatCommand original, string policy)
            {
                if (press >= 0)
                {
                    if (policy == "lateD" && t - press == 12) return new CombatCommand(guard:true);
                    return t - press <= 50 ? default : original;
                }
                if (b.Enemies[1].IsAlive) return original;
                var e = b.Enemies.FirstOrDefault(x => x.IsWarning || (x.IsAttacking && !x.AttackResolved));
                if (e == null || Math.Abs(b.Y - e.Y) > 32) return original;
                float dx = (b.X - e.X) * e.ChargeDirection;
                if (dx < -e.Radius || dx > Math.Abs(e.TargetX - e.X) + e.Radius) return original;
                float eta = (e.IsWarning ? e.StateDurationMs - e.StateMs : 0) + 1000 * Math.Max(0, dx - e.Radius) / e.CurrentAttack.speed;
                if (eta > 780) return original;
                if (eta > 170 || b.Action != CombatAction.None || b.HurtMs > 0 || b.GuardCooldownMs > 0) return default;
                press = t;
                return new CombatCommand(-e.ChargeDirection, guard: policy == "defend");
            }
        }

        // PlayerHurt carries the post-knockback position. Undo the signed 34 px before
        // checking the swept segment or locked ellipse. At the world edge the original
        // X is ambiguous, so count these contacts separately rather than certify them.
        static bool Inside(BattleSimulation b, CombatEnemy e, float oldX, bool block)
        {
            var a = e.Attacks[0];
            if (a.shape == "line") Require(Math.Abs(b.Y - e.ChargeAxisY) <= a.rangeDepth / 2f + 12, "outside rail");
            if (!block && (b.X == BattleSimulation.Left || b.X == BattleSimulation.Right)) return false;
            float x = block ? b.X : b.X - 34 * Math.Sign(b.X - e.X);
            if (a.shape == "line")
                Require(x >= Math.Min(oldX, e.X) - e.Radius - .001 && x <= Math.Max(oldX, e.X) + e.Radius + .001,
                    "outside segment");
            else
            {
                float dx = (x - e.TargetX) / (a.rangeX / 2f + 12), dy = (b.Y - e.TargetY) / (a.rangeDepth / 2f + 10);
                Require(dx*dx + dy*dy <= 1.0001, "outside ellipse");
            }
            return true;
        }

        static void Play(BattleSimulation b, string key, string policy, int late)
        {
            var pending = new HashSet<string>();
            var active = new HashSet<string>();
            var oldX = new float[b.Enemies.Length];
            var control = policy == "rear" && late == 0 ? new List<CombatCommand>() : null;
            var defense = new Defense();
            var deaths = new List<string>();
            var trace = new List<string>();
            int t = 0, rail1 = 0, rail2 = 0, ore = 0, hammer = 0, clipped = 0, enemyShields = 0, links = 0,
                firstLinkOff = 0, firstOreHit = 0,
                guards = 0, blocked = 0, perfect = 0, interruptions = 0, warnings = 0, clears = 0, defeats = 0;
            float firstX = 0;
            string focus = policy != "front" ? null : b.EncounterId == Boss ? "foreman-1" : b.EncounterBranch == "C2-A" ? "rail-1" : "rail-2";
            while (b.RoomActive && t < 120 * 90)
            {
                if (policy == "swap" && !b.Enemies[1].IsAlive) focus = "rail-2";
                int pilotTick = t - (policy == "turn" ? 0 : late);
                var cmd = pilotTick < 0 ? default : BattlePilot.Next(b, pilotTick, focus, policy == "turn" ? late : 0);
                // Reach the rear at the same speed, but wait through the first opening.
                if (policy == "linger" && pilotTick >= 166 && pilotTick < 378) cmd = default;
                if (policy == "defend" || policy == "omit" || policy == "lateD") cmd = defense.Next(b, t, cmd, policy);
                control?.Add(cmd);
                for (int i = 0; i < oldX.Length; i++) oldX[i] = b.Enemies[i].X;
                float before = b.Hp, oreHp = b.Enemies[1].Health;
                bool linked = b.MineLinkActive;
                b.Tick(cmd);
                t++;
                if (linked && !b.MineLinkActive && firstLinkOff == 0) firstLinkOff = t;
                if (b.Enemies[1].Health < oreHp && firstOreHit == 0) firstOreHit = t;
                Require(b.Enemies.Count(e => e.Definition.id == "mine_shield" && (e.IsWarning || e.IsAttacking)) <= 1, "overlap");
                bool hurt = false;
                while (b.TryDrainEvent(out var ev))
                {
                    var type = ev.Type;
                    if (type == CombatEventType.EnemyWarning) { active.Remove(ev.SourceId); pending.Add(ev.SourceId); warnings++; }
                    if (type == CombatEventType.EnemyAttack)
                        Require(pending.Remove(ev.SourceId) && active.Add(ev.SourceId), "attack without warning");
                    if (type == CombatEventType.EnemyDied) deaths.Add(ev.TargetId);
                    if (type == CombatEventType.Hit && ev.Detail == "BasicAttack" && firstX == 0) firstX = ev.Damage;
                    if (type == CombatEventType.ActionStarted && ev.Detail == "Guard") guards++;
                    if (type == CombatEventType.Interrupted && ev.SourceId == "player") interruptions++;
                    if (type == CombatEventType.Blocked && ev.Detail == "mine.guard") enemyShields++;
                    if (type == CombatEventType.Blocked && ev.Detail == "mine.link") links++;
                    if (type == CombatEventType.RoomCleared) { Require(ev.Detail == b.EncounterId, "clear id"); clears++; }
                    if (type == CombatEventType.Defeated) defeats++;
                    bool block = (type == CombatEventType.Blocked || type == CombatEventType.PerfectBlocked) && ev.SourceId == "player";
                    if (type == CombatEventType.PlayerHurt || block)
                    {
                        string source = block ? ev.TargetId : ev.SourceId;
                        var enemy = b.Enemies.Single(e => e.InstanceId == source);
                        var attack = enemy.Attacks[0];
                        Require(active.Remove(source) && attack.id == ev.Detail, "duplicate or inactive contact");
                        if (!Inside(b, enemy, oldX[Array.IndexOf(b.Enemies, enemy)], block)) clipped++;
                        if (block)
                        {
                            blocked++;
                            if (defense.press >= 0 && t - defense.press <= 51) defense.caught = true;
                            if (type == CombatEventType.PerfectBlocked) perfect++;
                            Require(b.GuardActive && (attack.shape == "line" ? -enemy.ChargeDirection * b.Facing > 0 :
                                (enemy.X - b.X) * b.Facing >= -8), "guard direction");
                        }
                        else
                        {
                            Require(!hurt && ev.Damage == attack.damage, "damage attribution");
                            hurt = true;
                            float taken = Math.Max(1, ev.Damage * (1 + b.DamageTakenPercent/100f) * (1 - b.DamageReductionPercent/100f));
                            Require(Math.Abs(Math.Max(0, before - taken) - b.Hp) < .001, "net damage");
                            switch (source)
                            {
                                case "rail-1": rail1++; break;
                                case "rail-2": rail2++; break;
                                case "ore-1": ore++; break;
                                case "foreman-1": hammer++; break;
                                default: throw new Exception(source);
                            }
                        }
                    }
                    if (late == 0 && (type == CombatEventType.EnemyDied || type == CombatEventType.EnemyWarning ||
                        type == CombatEventType.EnemyAttack || type == CombatEventType.Interrupted || type == CombatEventType.Blocked ||
                        type == CombatEventType.PerfectBlocked || type == CombatEventType.PlayerHurt || type == CombatEventType.EnteredPhase))
                        trace.Add(FormattableString.Invariant($"{t}:{type}:{ev.SourceId}:{ev.TargetId}:{ev.Detail}:{b.Hp:0.###}"));
                }
                Require(hurt == (before > b.Hp), "missing hurt");
            }
            Require((b.Phase == BattlePhase.RoomCleared && clears == 1 && defeats == 0 && deaths.Count == b.Enemies.Length && b.Hp > 0)
                || (b.Phase == BattlePhase.Defeated && defeats == 1 && clears == 0 && b.Hp == 0), "timeout or outcome");
            if (late == 0) traces.Add(new {key, policy, trace, inputSha256 = control == null ? null : Tape.Hash(Tape.Encode(control))});
            rows.Add(new {key, policy, late, ticks = t, hp = Math.Round(b.Hp, 3), firstX = Math.Round(firstX, 3),
                rail1, rail2, ore, hammer, clipped, guards, blocked, perfect, defense.press, defense.caught, enemyShields, links,
                firstLinkOff, firstOreHit, warnings,
                interruptions, deaths = string.Join(",", deaths)});
        }

        internal static void Finish(string root) =>
            File.WriteAllText(Path.Combine(root, "mine.json"), Tape.Encode(new {roster, rows, traces}));
    }
}
