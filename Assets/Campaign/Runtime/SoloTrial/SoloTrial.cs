using System;
using System.Collections.Generic;
using DnfPixel.Combat;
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
        int laneSign;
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
        public float Hp => player?.Hp ?? 0;
        public float Mp => player?.Mp ?? 0;
        public float X => player?.X ?? 0;
        public float Y => player?.Y ?? 0;
        internal int Facing => player?.Facing ?? 1;
        internal float VisualJump => player?.VisualJump ?? 0;
        internal float VisualHurt => player?.VisualHurt ?? 0;
        internal string VisualSegment => player?.VisualSegment;
        internal float VisualProgress => player?.VisualProgress ?? 0;
        public CombatAction Action => player?.Action ?? CombatAction.None;
        public CombatBuild Build => build?.Clone();
        public bool HasSkill(string id) => skills.Contains(id);
        public bool HasSet(string id) => sets.Contains(id);
        public bool TryDrain(out string signal) => events.TryDequeue(out signal);
        Cue Current => cues[Step];
        public Mechanic Phase => Current.Kind;
        public string Name => Current.Name;
        public int OpensIn => Math.Max(0, Current.OpenTick - LocalTick);
        public int TicksLeft => Current.LastTick - LocalTick;
        public int NextPulseIn => Current.PulseEvery <= 0 ? 0 : Current.PulseEvery - LocalTick % Current.PulseEvery;
        public int TargetX => Marks == 0 ? Current.TargetX : Current.FarX;
        public int TargetY => rules.CenterY + laneSign * Current.DepthOffset;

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
            if (State != TrialState.Town || node != rules.Node || profile.classId != "swordsman" ||
                profile.level != rules.RequiredLevel || !actualClears.Contains(rules.Clear) ||
                !profile.claimedRewards.Contains(rules.ClearReward) || !profile.claimedRewards.Contains(rules.CloseReward))
                return false;
            build = equipped.Clone();
            build.maxHp = rules.MaxHp;
            build.maxMp = rules.MaxMp;
            build.attackScale = rules.AttackScale;
            build.damageReductionPercent = rules.Defense;
            skills.UnionWith(profile.unlockedSkills);
            sets.UnionWith(qualifiedSets);
            laneSign = DeterministicRng.Range(ref seed, 2) == 0 ? 1 : -1;
            Start();
            return true;
        }

        void Start()
        {
            player = new TrialPlayer(config, build, skills, rules.SpawnX, rules.CenterY);
            State = TrialState.Fighting;
            Failure = null;
            Step = LocalTick = Elapsed = Marks = 0;
            BossHp = rules.BossHp;
            events.Clear();
            Emit("Cue:" + Name);
        }

        public bool Retry()
        {
            if (State != TrialState.Failed) return false;
            Start();
            return true;
        }

        public void Leave()
        {
            State = TrialState.Town;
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

        void Fail(string reason)
        {
            State = TrialState.Failed;
            Failure = reason;
            Emit("Failed:" + reason);
        }

        public void Tick(CombatCommand input)
        {
            if (State != TrialState.Fighting) return;
            Elapsed++;
            LocalTick++;
            if (LocalTick == Current.OpenTick) Emit("Open:" + Name);
            int before = Step;
            player.Tick(input, Hit);
            // Resolve the last legal hit before pulses and expiry; never advance a new phase twice.
            if (State != TrialState.Fighting) return;
            if (Step != before)
            {
                if (Phase == Mechanic.Drain) player.Drain();
                Emit("Cue:" + Name);
                return;
            }
            if (Current.PulseEvery > 0 && LocalTick % Current.PulseEvery == 0)
            {
                Emit(player.Pulse(TargetX, TargetY, rules.PulseDamage));
                if (Hp <= 0) { Fail("Defeated"); return; }
            }
            if (TicksLeft == 0) Fail("Expired:" + Phase);
        }

        bool Hit(SkillEvent hit, float damage)
        {
            if (LocalTick < Current.OpenTick || Math.Abs(Y - TargetY) > 32 ||
                Math.Abs(X + player.Facing * hit.offset[0] - TargetX) > hit.size[0] * .5f + rules.TargetRadius)
                return false;
            if (Phase == Mechanic.Core)
            {
                BossHp = Math.Max(0, BossHp - damage);
                if (BossHp == 0) { State = TrialState.Cleared; Emit("Victory:" + rules.Node); }
                return true;
            }
            if (Phase == Mechanic.Drain)
            {
                if (Action != CombatAction.Break) return true; // conductor: real basic hit, no boss damage
                BossHp = Math.Max(1, BossHp - damage);
                Emit("Interrupt");
            }
            else
            {
                if (Action != CombatAction.BasicAttack && Action != CombatAction.Chase) return false;
                Marks++;
                Emit(Phase + ":" + Marks + ":" + Action);
                if (Marks < 2) return true;
            }
            Marks = LocalTick = 0;
            Step++;
            return true;
        }
    }
}
