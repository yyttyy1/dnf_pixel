using System;
using DnfPixel.MistCrossing;

namespace DnfPixel.Combat
{
    // Dedicated optional room; no chapter, bounty or trial listener. The knot is a real
    // second hit target, so both professions keep their own hit box, clock and costs.
    public sealed partial class BattleSimulation
    {
        internal CrewBattle Crew { get; private set; }
        CombatEnemy[] crewSolo;

        static CombatEnemy CrewTarget(string id, string name, float hp, float radius, float x, float y)
        {
            var attack = new EnemyAttackDefinition { id = id + ".impact", enemyId = id, damage = 26 };
            var def = new EnemyDefinition { id = id, name = name, kind = "area_lock", maxHp = hp,
                radius = radius, depthRadius = 16, attacks = new[] { attack.id } };
            return new CombatEnemy(def, new[] { attack }, id, x, y);
        }

        internal CombatEnemy StartCrew(CrewBattle room)
        {
            if (enemyAi || ElapsedMs != 0 || Crew != null) throw new InvalidOperationException();
            Crew = room;
            X = CrewBattle.West;
            Y = CrewBattle.Lane;
            var foe = CrewTarget(room.Crab ? "mist.cable_crab" : "mist.lantern_moth", room.Name,
                room.Crab ? 192 : 168, 24, CrewBattle.Center, CrewBattle.Lane);
            enemies = crewSolo = new[] { foe };
            events.Clear();
            return foe;
        }

        internal CombatEnemy TieCrewKnot(float x, float y)
        {
            var knot = CrewTarget("mist.knot", "绷索结", 1, 10, x, y);
            enemies = new[] { crewSolo[0], knot };
            return knot;
        }

        internal void ReleaseCrewKnot() => enemies = crewSolo;

        internal void StepCrewInput(CombatCommand command, bool exposed)
        {
            float prior = build.attackScale;
            if (exposed) build.attackScale *= 1.5f;
            try { Tick(command); }
            finally { build.attackScale = prior; }
        }

        internal void CrewImpact(bool fromFront)
        {
            var foe = crewSolo[0];
            ReceiveEnemyHit(foe, foe.Attacks[0], fromFront);
            CheckRoom();
        }
    }
}
