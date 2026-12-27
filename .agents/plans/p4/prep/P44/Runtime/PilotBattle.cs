using System;
using DnfPixel.Combat;
using DnfPixel.MistCrossing;

namespace DnfPixel.MistCrossing
{
    // No campaign observer, rewards or profile writes. Keep the locked admission
    // snapshot on a retry, but not the room, hit receipts, keys or pact ledger.
    public sealed class PilotBattle
    {
        public PilotEncounter Pilot { get; private set; }
        public PilotResult Result => Pilot.Result;
        public BattleSimulation Room { get; private set; }
        public CombatEnemy Boss => Room.Enemies[0];
        public float Damage { get; private set; }
        public bool BackHit { get; private set; }
        readonly Func<BattleSimulation> start;

        public PilotBattle(Route route, Signal signal, bool summoner, CombatConfig config,
            CombatBuild build = null, string[] slots = null, Action<BattleSimulation> attach = null)
        {
            Pilot = new PilotEncounter(route, signal);
            var synced = build?.Clone() ?? new CombatBuild();
            // Same projection as the four side hunts; preserve learned skills and gear hooks.
            synced.maxHp = BattleSimulation.PlayerMaxHp;
            synced.maxMp = BattleSimulation.PlayerMaxMp;
            synced.attackScale = 1;
            synced.damageReductionPercent = 0;
            var skills = (string[])slots?.Clone();
            start = () => {
                var room = new BattleSimulation(config, false, synced, skills);
                room.SpawnPilot();
                if (summoner)
                {
                    if (attach != null) attach(room);
                    else room.EnableSummoner();
                }
                return room;
            };
            Room = start();
        }

        public void Step(CombatCommand command, bool interactDown, Action<CombatEvent> observe = null)
        {
            if (Result != PilotResult.Fighting) return;
            float before = Boss.Health;
            bool behind = Pilot.Exposed(Room.X);
            Room.TickPilot(command, behind);
            Damage = before - Boss.Health;
            BackHit = behind && Damage > 0;
            // Resolve the owner's input first. A lethal hit or a phase change cancels
            // even the crest that would otherwise reach the owner on this exact tick.
            Pilot.Advance(Room.X, Room.Y, Boss.Health, interactDown);
            Boss.Facing = Pilot.Facing;
            if (Pilot.Contact(Room.X, Room.Y))
            {
                if (Room.PilotStrike(Pilot.Reflecting, Pilot.Direction)) Pilot.Hurt();
                if (Room.Hp <= 0) Pilot.Finish(PilotResult.Defeat);
            }
            if (Result != PilotResult.Fighting)
            {
                Room.ClearPendingInput();
                Room.DismissSummons();
            }
            while (Room.TryDrainEvent(out var e)) observe?.Invoke(e);
        }

        public bool Retry()
        {
            if (Result != PilotResult.Defeat) return false;
            Room = start();
            Pilot = new PilotEncounter(Pilot.Route, Pilot.Signal);
            Damage = 0;
            BackHit = false;
            return true;
        }
    }
}

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void SpawnPilot()
        {
            const string id = "mist_pilot";
            var outgoing = new EnemyAttackDefinition { id = "mist_out", enemyId = id, damage = 28 };
            var returning = new EnemyAttackDefinition { id = "mist_back", enemyId = id, damage = 32 };
            var entity = new EnemyDefinition {
                id = id, name = PilotEncounter.Name, kind = "boss", maxHp = PilotEncounter.BossHp,
                radius = 26, depthRadius = 16, phaseThreshold = .5f, attacks = new[] { outgoing.id, returning.id }
            };
            enemies = new[] { new CombatEnemy(entity, new[] { outgoing, returning }, id,
                PilotEncounter.BossX, PilotEncounter.BossY) };
        }

        internal void TickPilot(CombatCommand command, bool behind)
        {
            float saved = build.attackScale;
            if (behind) build.attackScale *= 1.5f;
            try { Tick(command); }
            finally { build.attackScale = saved; }
        }

        internal bool PilotStrike(bool returning, int direction)
        {
            float before = Hp;
            var boss = enemies[0];
            ReceiveEnemyHit(boss, boss.Attacks[returning ? 1 : 0], Facing == -direction);
            CheckRoom();
            return Hp < before;
        }
    }
}
