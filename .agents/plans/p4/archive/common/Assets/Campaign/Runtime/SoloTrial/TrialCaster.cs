using System;
using M4.SoloTrial;

namespace DnfPixel.Combat
{
    // This simulation belongs only to TrialRoom. The usual pact, equipment ledger, movement and
    // target selection run once per tick. No chapter settlement or AI is attached to this target.
    public sealed partial class BattleSimulation
    {
        internal CombatAction TrialAction { get; private set; }
        internal float TrialInterceptCost => config.Skill("summoner_mist").mp;

        internal void StartTrialCaster(TrialRules rules)
        {
            X = rules.SpawnX;
            Y = rules.CenterY;
            var target = new EnemyDefinition { id = rules.Node, kind = "trial", radius = rules.TargetRadius,
                maxHp = rules.BossHp };
            var pulse = new EnemyAttackDefinition { id = "trial_pulse", damage = rules.PulseDamage, interruptible = true };
            enemies = new[] { new CombatEnemy(target, new[] { pulse }, rules.Node, X, Y) };
        }

        // TrialPulse leaves a fallen caster in Fighting; its room stops ticking until pickup.
        internal void RescueTrialCaster(float hp)
        {
            if (Hp > 0 || Summon == null || !RoomActive) return;
            hurtMs = jumpRemainingMs = jumpBufferMs = 0;
            Windborne = false;
            Hp = Math.Min(MaxHp, hp);
        }

        internal void DrainTrialCaster() => Mp = 0;

        internal void EndTrialCaster()
        {
            DismissSummons();
            enemies = Array.Empty<CombatEnemy>();
            events.Clear();
            TrialAction = CombatAction.None;
        }

        internal float TickTrialCaster(CombatCommand input, Mechanic phase, int x, int y, bool open, float hp, bool exposedCast = false)
        {
            var target = enemies[0];
            // Keep movement, summons and misses live while the conductor is closed. The owner's
            // depth at command time gates every hit, even the owl's otherwise wider reach.
            bool aligned = open && Math.Abs(Y - y) <= 32;
            target.X = x;
            target.Y = aligned ? y : -Height;
            target.State = phase == Mechanic.Drain || exposedCast ? EnemyState.Warning : EnemyState.Approaching;
            target.CurrentAttack = target.IsWarning ? target.Attacks[0] : null;
            // Outside the core this is a nonlethal conductor; only an actual interrupt carries
            // damage forward. It must survive a same-tick rally plus the owner's intercept.
            target.Health = phase == Mechanic.Core ? hp : float.MaxValue;
            TrialAction = CombatAction.None;
            Tick(new CombatCommand(input.Horizontal, input.Depth, input.BasicAttack, input.Chase,
                input.Break, input.Guard, input.Jump, updraft: input.Updraft, traverse: input.Traverse,
                traverseX: input.TraverseX, traverseY: input.TraverseY, ward: input.Ward, held: input.Held));

            float hit = 0;
            while (TryDrainEvent(out var e))
            {
                if (e.Type == CombatEventType.Interrupted && e.SourceId == "player" &&
                    e.TargetId == target.InstanceId && e.Detail == target.Attacks[0].id)
                    TrialAction = CombatAction.Break;
                if (e.Type != CombatEventType.Hit) continue;
                if (e.SourceId == "player" && e.Detail == "summon.hit.basic")
                {
                    TrialAction = CombatAction.BasicAttack;
                    hit = e.Damage;
                }
                else if (TrialAction == CombatAction.Break && e.Detail == "summon.hit.mist") hit = e.Damage;
            }
            // Count health loss once. A combo receipt describes its pet hits, not another strike.
            return phase == Mechanic.Core ? hp - target.Health : hit;
        }

        internal string TrialPulse(int x, int y)
        {
            if (Math.Abs(Y - y) > 32 || Summon.Phased) return "Evade";
            var target = enemies[0];
            target.X = x;
            target.Y = y;
            float anchor = X;
            ReceiveEnemyHit(target, target.Attacks[0]);
            X = anchor; // Trial pulses have no knockback for either profession.
            string result = "Hurt";
            while (TryDrainEvent(out var e))
            {
                if (e.Type == CombatEventType.PerfectBlocked) result = "PerfectBlock";
                if (e.Type == CombatEventType.Blocked) result = "Block";
            }
            return result;
        }
    }
}
