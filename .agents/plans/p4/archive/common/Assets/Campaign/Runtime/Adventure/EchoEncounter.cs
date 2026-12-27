using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    // A visit owns a single simulated room. No chapter cursor, first-clear, rescue or bounty code.
    internal sealed class EchoEncounter
    {
        internal static readonly (string title, string style, string challenge)[] Choices = {
            ("山道 · 守门人", "追击", "把冲锋引向悬钟，趁失衡追斩"),
            ("铜矿 · 督工", "守势", "跳起或精挡热轨，引发反震"),
            ("裂谷 · 司闸", "回能", "借潮印或绕背令回流反噬"),
            ("深庭 · 守晷人", "回能", "离开旧圈，再踏青盘逆转归位")
        };
        internal readonly int Index;
        internal readonly BattleSimulation Room;
        internal readonly string[] Slots;
        internal bool Counter { get; private set; }
        internal EchoReceipt Victory { get; private set; }
        readonly string node, target;
        readonly long number, seed;

        internal EchoEncounter(ProgressionService service, int index, CombatBuild build)
        {
            var p = service.Profile;
            Index = index;
            node = EchoLedger.Rooms[index];
            target = p.echo.Target;
            number = checked(p.echo.Wins + 1);
            seed = EchoReceipt.SeedFor(p, number);
            string region = node.Substring(0, 2);
            string branch = index == 0 ? null : region + (p.world.worldFlags.Contains("choice:" + region + "-B") ? "-B" : "-A");
            Slots = p.skillLoadout.Snapshot(build);
            Room = new BattleSimulation(Tune(service.Catalog.Config), true, build, Slots);
            Room.StartEncounter(node, branch);
            // RetryRoom renews the pact and gear observer from this one admission snapshot.
            if (p.classId == CharacterClassCatalog.Summoner) SummonGear.Attach(Room);
        }

        // Both professions share the level-50 opponents. Copy only the definitions whose
        // numerical values differ. The choreography still uses the real room and branch IDs.
        static CombatConfig Tune(CombatConfig source) => new CombatConfig {
            animations = source.animations, skills = source.skills, chapterRooms = source.chapterRooms,
            riftRules = source.riftRules, enemies = Array.ConvertAll(source.enemies, Enemy),
            enemyAttacks = Array.ConvertAll(source.enemyAttacks, Attack)
        };

        static EnemyDefinition Enemy(EnemyDefinition e)
        {
            float hp = e.id switch {
                "gatekeeper" => 7400, "mine_overseer" => 6800, "mine_slinger" => 720,
                "rift_lockmaster" => 7200, "court_keeper" => 5600, "court_scribe" => 900, _ => 0
            };
            if (hp == 0) return e;
            return new EnemyDefinition { id = e.id, kind = e.kind, name = e.name, maxHp = hp,
                radius = e.radius, depthRadius = e.depthRadius, moveSpeed = e.moveSpeed,
                depthWeight = e.depthWeight, phaseThreshold = e.phaseThreshold, attacks = e.attacks };
        }

        static EnemyAttackDefinition Attack(EnemyAttackDefinition a)
        {
            float scale = a.enemyId switch {
                "gatekeeper" => 4.1f, "mine_overseer" => 1.65f, "mine_slinger" => 1.6f,
                "rift_lockmaster" => 1.25f, "court_keeper" => 1.12f, "court_scribe" => 1.1f, _ => 1
            };
            if (scale == 1) return a;
            return new EnemyAttackDefinition { id = a.id, enemyId = a.enemyId, name = a.name, shape = a.shape,
                warningMs = a.warningMs, activeMs = a.activeMs, recoveryMs = a.recoveryMs, damage = a.damage * scale,
                rangeX = a.rangeX, rangeDepth = a.rangeDepth, speed = a.speed, interruptible = a.interruptible,
                phase = a.phase, wallStun = a.wallStun };
        }

        bool IsCounter(CombatEvent e) => Index switch {
            0 => e.Type == CombatEventType.Interrupted && e.SourceId == "world.gate_chime",
            1 => e.Type == CombatEventType.WallStunned && e.Detail == "mine.recoil",
            2 => e.Type == CombatEventType.Interrupted && e.SourceId == "player" && e.Detail == "rift_rebound",
            3 => e.Type == CombatEventType.Interrupted && e.SourceId == "player" && e.Detail == "court_echo",
            _ => false
        };

        internal void Retry()
        {
            if (Room.Phase != BattlePhase.Defeated) return;
            Counter = false;
            Room.RetryRoom();
        }

        internal void Tick(CombatCommand command, Action<CombatEvent> signal)
        {
            if (Victory != null || Room.Finished) return;
            Room.Tick(command);
            while (Room.TryDrainEvent(out var e))
            {
                Counter |= IsCounter(e);
                signal(e);
                // The boss is the objective. Its surviving attendants withdraw without a kill event.
                if (e.Type == CombatEventType.EnemyDied && Room.Enemies.Any(x => x.Definition.kind == "boss" && !x.IsAlive))
                    foreach (var add in Room.Enemies.Where(x => x.IsAlive)) add.State = EnemyState.Dead;
            }
            if (Room.Phase == BattlePhase.RoomCleared && Room.EncounterId == node && Room.Hp > 0)
                Victory = new EchoReceipt(number, seed, node, target, Counter);
        }
    }
}
