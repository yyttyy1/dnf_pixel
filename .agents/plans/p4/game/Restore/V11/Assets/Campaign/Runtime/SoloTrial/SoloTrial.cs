using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;

namespace M4.SoloTrial
{
    [Serializable]
    public sealed class TrialRules
    {
        public string Node, Clear, ClearReward, CloseReward;
        public int RequiredLevel, SpawnX, CenterY, TargetRadius;
        public float MaxHp, MaxMp, AttackScale, Defense, BossHp, PulseDamage;
    }

    public enum Mechanic { Beat, Drain, Fold, Core }
    public enum TrialState { Town, Fighting, Failed, Cleared }

    [Serializable]
    public sealed class Cue
    {
        public Mechanic Kind;
        public string Name;
        public int OpenTick, LastTick, PulseEvery, TargetX, FarX, DepthOffset;
    }

    // One room, one immutable entry loadout. Only Tick accepts combat input.
    public sealed class TrialRoom
    {
        readonly TrialRules rules;
        readonly Cue[] cues;
        readonly CombatConfig config;
        CombatBuild build;
        TrialPlayer player;
        internal string FormId => player?.FormId;
        internal float FormCooldown(string id) => player?.FormCooldown(id) ?? 0;
        EraserRaid raid;
        internal RaidFrame Sample { get; private set; }
        internal BattleSimulation Caster { get; private set; }
        readonly Queue<string> events = new Queue<string>();
        readonly HashSet<string> skills = new HashSet<string>();
        readonly HashSet<string> sets = new HashSet<string>();

        public TrialState State { get; private set; }
        public string Failure { get; private set; }
        public int Elapsed { get; private set; }
        public int Step { get; private set; }
        public int LocalTick { get; private set; }
        public int Marks { get; private set; }
        public float BossHp { get; private set; }
        public float Hp => player?.Hp ?? Caster?.Hp ?? 0;
        public float Mp => player?.Mp ?? Caster?.Mp ?? 0;
        public float X => player?.X ?? Caster?.X ?? 0;
        public float Y => player?.Y ?? Caster?.Y ?? 0;
        internal int Facing => player?.Facing ?? Caster?.Facing ?? 1;
        internal float VisualJump => player?.VisualJump ?? 0;
        internal float VisualHurt => player?.VisualHurt ?? 0;
        internal string VisualSegment => player?.VisualSegment;
        internal float VisualProgress => player?.VisualProgress ?? 0;
        public CombatAction Action => player?.Action ?? Caster?.TrialAction ?? CombatAction.None;
        public CombatBuild Build => build?.Clone();
        public bool HasSkill(string id) => skills.Contains(id);
        public bool HasSet(string id) => sets.Contains(id);
        public bool TryDrain(out string signal) => events.TryDequeue(out signal);
        Cue Current => cues[Step];
        public Mechanic Phase => Current.Kind;
        public string Name => Current.Name;
        public int OpensIn => Math.Max(0, Current.OpenTick - LocalTick);
        public int TicksLeft => (Sample?.LastTick ?? Current.LastTick) - LocalTick;
        public int NextPulseIn => Sample?.PulseIn ?? 0;
        public int TargetX => Sample?.TargetX ?? Current.TargetX;
        public int TargetY => Sample?.TargetY ?? rules.CenterY;

        public TrialRoom(CombatConfig config, TrialRules rules, Cue[] cues)
        {
            this.config = config;
            this.rules = rules;
            this.cues = cues;
            var order = new[] { Mechanic.Beat, Mechanic.Beat, Mechanic.Drain, Mechanic.Fold, Mechanic.Fold, Mechanic.Core };
            if (cues.Length != order.Length || rules.Node != "ENDGAME_TRIAL" || rules.MaxHp <= 0 ||
                rules.MaxMp < config.Skill("swordsman_break").mp || rules.BossHp <= 0 || rules.AttackScale <= 0 ||
                rules.Defense < 0 || rules.Defense > 75 || rules.PulseDamage <= 0 || rules.TargetRadius <= 0)
                throw new ArgumentException("Invalid trial standards");
            for (int i = 0; i < cues.Length; i++)
            {
                var c = cues[i];
                if (c.Kind != order[i] || c.OpenTick < 1 || c.OpenTick > c.LastTick ||
                    (c.Kind == Mechanic.Drain ? c.PulseEvery <= 0 : c.PulseEvery != 0) ||
                    (c.Kind == Mechanic.Fold && (c.TargetX == c.FarX || c.DepthOffset == 0)) ||
                    c.TargetX < BattleSimulation.Left || c.TargetX > BattleSimulation.Right ||
                    c.FarX < BattleSimulation.Left || c.FarX > BattleSimulation.Right ||
                    rules.CenterY - Math.Abs(c.DepthOffset) < BattleSimulation.Back ||
                    rules.CenterY + Math.Abs(c.DepthOffset) > BattleSimulation.Front)
                    throw new ArgumentException("Invalid cue " + i);
            }
        }

        public bool Enter(string node, GameProfile profile, ISet<string> actualClears,
            CombatBuild equipped, IEnumerable<string> qualifiedSets, ulong seed)
        {
            bool mage = profile.classId == CharacterClassCatalog.Summoner;
            if (State != TrialState.Town || node != rules.Node || (!mage && profile.classId != CharacterClassCatalog.Swordsman) ||
                profile.level != rules.RequiredLevel || !actualClears.Contains(rules.Clear) ||
                !profile.claimedRewards.Contains(rules.ClearReward) || !profile.claimedRewards.Contains(rules.CloseReward))
                return false;
            if (mage && (!equipped.HasUnlockedSkill("summoner_basic") || !equipped.HasUnlockedSkill("summoner_mist") ||
                rules.MaxMp < SummonGrowth.Project(config,profile.classId).Skill("summoner_mist").mp)) return false;
            build = equipped.Clone();
            build.maxHp = rules.MaxHp;
            build.maxMp = rules.MaxMp;
            build.attackScale = rules.AttackScale;
            build.damageReductionPercent = rules.Defense;
            skills.UnionWith(profile.unlockedSkills);
            sets.UnionWith(qualifiedSets);
            raid = new EraserRaid(config, seed, new[] { profile.classId }, new[] { build },
                new[] { profile.skillLoadout.Snapshot(build) });
            Start();
            return true;
        }

        void Sync()
        {
            Sample = raid.Snapshot();
            State = Sample.State; Failure = Sample.Failure;
            Step = Sample.Step; Elapsed = Sample.Elapsed; LocalTick = Sample.LocalTick;
            BossHp = Sample.BossHp; Marks = Sample.Marks;
        }

        void Start()
        {
            Caster = raid.Solo.Caster;
            player = raid.Solo.Sword;
            Sync();
            events.Clear();
            Emit("Cue:" + Name);
        }

        public bool Retry()
        {
            if (State != TrialState.Failed || !raid.Retry()) return false;
            Start();
            return true;
        }

        public void Leave()
        {
            State = TrialState.Town;
            Caster?.EndTrialCaster();
            Caster = null;
            raid = null; Sample = null;
            player = null;
            build = null;
            skills.Clear();
            sets.Clear();
            events.Clear();
            Failure = null;
            Step = LocalTick = Elapsed = Marks = 0;
            BossHp = 0;
        }

        void Emit(string detail) => events.Enqueue(Elapsed + ":" + detail);

        // This adapter preserves the campaign signal format and ending transaction.
        // The one-seat and two-seat encounters advance exactly the same rules.
        public void Tick(CombatCommand input)
        {
            if (State != TrialState.Fighting) return;
            var previous = Sample;
            raid.Step(new RaidPress(input));
            Sync();
            if (previous.LocalTick + 1 == previous.OpenTick) Emit("Open:" + previous.Name);
            foreach (var e in Sample.Events)
                if (e.Kind == RaidCreditKind.Interrupt) Emit("Interrupt");
            if (raid.Solo.PulseSignal != null) Emit(raid.Solo.PulseSignal);
            if (previous.Marks < Marks) Emit(Phase + ":" + Marks + ":" + Action);
            if (previous.Step != Step) Emit("Cue:" + Name);
            if (State == TrialState.Failed) Emit("Failed:" + Failure);
            if (State == TrialState.Cleared) Emit("Victory:" + rules.Node);
        }
    }
}
