using System;
using DnfPixel.Combat;

namespace DnfPixel.SideHunts
{
    public enum HuntState { Fighting, Won, Lost, Retreated }

    public sealed partial class HuntBattle
    {
        public IElite Elite { get; }
        readonly Func<BattleSimulation> start;
        public BattleSimulation Battle { get; private set; }
        public HuntState State { get; private set; }
        public HuntFrame Frame { get; private set; }

        public HuntBattle(IElite elite, bool summoner, CombatConfig config, CombatBuild build = null,
            string[] slots = null, Action<BattleSimulation> attach = null)
        {
            Elite = elite ?? throw new ArgumentNullException(nameof(elite));
            var locked = build?.Clone();
            var skills = (string[])slots?.Clone();
            start = () => {
                var battle = new BattleSimulation(config, false, locked, skills);
                if (summoner)
                {
                    if (attach == null) battle.EnableSummoner();
                    else attach(battle);
                }
                return battle;
            };
            Begin();
        }

        void Begin()
        {
            Battle = start();
            Frame = new HuntFrame(Battle, Battle.HuntSpawn(Elite.Chapter, Elite.Name, Elite.MaxHp));
            Elite.Reset(Frame);
            State = HuntState.Fighting;
        }

        internal static HuntHit Classify(CombatEvent e)
        {
            if (e.Type != CombatEventType.Hit || !(e.Damage > 0)) return HuntHit.None;
            if (e.SourceId == "player") return e.Detail switch {
                "Break" => HuntHit.Break, "swordsman_star_lift" => HuntHit.StarLift,
                "swordsman_far_arc" => HuntHit.FarArc, _ => HuntHit.Other
            };
            return e.TargetId != null && e.Detail == "summon.hit.mist" && e.SourceId?.StartsWith("pet.mist.", StringComparison.Ordinal) == true
                ? HuntHit.Owl : HuntHit.Other;
        }

        public void Step(CombatCommand command, Action<CombatEvent> observe = null)
        {
            if (State != HuntState.Fighting) return;
            var f = Frame;
            f.Tick++;
            f.Marks.Clear();
            float before = f.EnemyHp;
            Battle.HuntTick(command, f.DamageScale);
            f.HitDamage = before - f.EnemyHp;
            f.Staggered = false;
            f.HitSource = HuntHit.None;
            while (Battle.TryDrainEvent(out var e))
            {
                f.HitSource |= Classify(e);
                if (e.Type == CombatEventType.Interrupted && e.SourceId == "player" &&
                    e.TargetId == Battle.Enemies[0].InstanceId) f.Staggered = true;
                observe?.Invoke(e);
            }
            if (f.EnemyHp <= 0) { Finish(HuntState.Won); return; }
            Elite.Step(f);
            while (Battle.TryDrainEvent(out var effect)) observe?.Invoke(effect);
            if (f.Hp <= 0) Finish(HuntState.Lost);
        }

        void Finish(HuntState state)
        {
            State = state;
            Battle.ClearPendingInput();
            Battle.DismissSummons();
            Frame.Marks.Clear();
            Frame.Cue = "";
        }

        public bool Retry()
        {
            if (State != HuntState.Lost) return false;
            Begin();
            return true;
        }

        public bool Retreat()
        {
            if (State != HuntState.Fighting && State != HuntState.Lost) return false;
            Finish(HuntState.Retreated);
            return true;
        }
    }
}

// In the same assembly, so the optional room can use both professions' real hit resolution,
// including armor, stagger, facing, guard and blink, without exposing campaign setters.
namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal CombatEnemy HuntSpawn(int chapter, string name, float health)
        {
            if (enemyAi || chapter < 1 || chapter > 4 || !(health > 0) || float.IsInfinity(health))
                throw new ArgumentException("Invalid side hunt");
            var id = "side_hunt_" + chapter;
            var attack = new EnemyAttackDefinition { id = id, enemyId = id, interruptible = true };
            var definition = new EnemyDefinition { id = id, name = name, maxHp = health, kind = "elite",
                radius = 24, depthRadius = 16, attacks = new[] { id } };
            enemies = new[] { new CombatEnemy(definition, new[] { attack }, id, 600, 500) };
            return enemies[0];
        }

        internal void HuntTick(CombatCommand command, float scale)
        {
            // Signal successful Break / owner-ordered owl intercept. The elite owns the
            // active window; an out-of-window command still costs its normal MP and cooldown.
            var foe = enemies[0];
            foe.State = EnemyState.Warning;
            foe.CurrentAttack = foe.Attacks[0];
            float prior = build.attackScale;
            build.attackScale *= Math.Clamp(scale, 0, 5);
            try { Tick(command); }
            finally { build.attackScale = prior; }
        }

        internal bool HuntStrike(CombatEnemy foe, float damage)
        {
            if (!(damage > 0) || float.IsInfinity(damage) || !foe.IsAlive || !RoomActive) return false;
            float before = Hp;
            foe.Attacks[0].damage = damage;
            ReceiveEnemyHit(foe, foe.Attacks[0]);
            CheckRoom();
            return Hp < before;
        }

        internal float HuntMana(CombatEnemy foe, float amount, bool refund)
        {
            if (!(amount > 0) || float.IsInfinity(amount) || !foe.IsAlive || !RoomActive) return 0;
            float before = Mp;
            Mp = refund ? Math.Min(MaxMp, Mp + amount) : Math.Max(0, Mp - amount);
            if (Mp < before) Emit(CombatEventType.MpDrained, foe.InstanceId, "player", before - Mp, X, Y);
            return Math.Abs(Mp - before);
        }
    }
}
