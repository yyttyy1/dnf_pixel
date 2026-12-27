using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.World;

namespace M4.SoloTrial
{
    // Review markers carry no callback, grant, save or switch to enable an undefined rule.
    public enum TrialDecision { Unavailable, PendingReview }

    public sealed partial class TrialGate
    {
        private readonly ProgressionService service;
        private readonly ChapterRoute route;
        private readonly TrialRules rules;
        private readonly TrialRoom room;
        private readonly CombatConfig common;
        internal RaidFrame Sample => Active ? room.Sample : null;
        private ChapterStep visit;
        private GameProfile entry;
        private string[] skills;

        // A route can be abandoned by the host directly. An old visit must never own a later one.
        private bool Active => visit != null && route.Phase == ChapterPhase.Trial && route.Current == visit;
        public TrialState State => Active ? room.State : TrialState.Town;
        public string Failure => Active ? room.Failure : null;
        public int Elapsed => Active ? room.Elapsed : 0;
        public int Step => Active ? room.Step : 0;
        public int LocalTick => Active ? room.LocalTick : 0;
        public int CenterY => rules.CenterY;
        public int TargetY => Active ? room.TargetY : 0;
        public int TargetX => Active ? room.TargetX : 0;
        public float X => Active ? room.X : 0;
        public float Y => Active ? room.Y : 0;
        public float Hp => Active ? room.Hp : 0;
        public float Mp => Active ? room.Mp : 0;
        public float BossHp => Active ? room.BossHp : 0;
        public CombatAction Action => Active ? room.Action : CombatAction.None;
        internal BattleSimulation Caster => Active ? room.Caster : null;
        internal void ClearPendingInput() => Caster?.Summon.CancelHolds();
        internal void SuspendSummons()
        {
            if (State == TrialState.Fighting) Caster?.SuspendSummons();
        }
        public CombatBuild Build => Active ? room.Build : null;
        public string PresetId => Active ? entry.activePresetId : null;
        public string[] EquippedSkills => Active ? (string[])skills.Clone() : Array.Empty<string>();
        internal string FormId => Active ? room.FormId : null;
        internal float FormCooldown(string id) => Active ? room.FormCooldown(id) : 0;
        internal string FormSlot(int index) => Active && Caster == null && room.State == TrialState.Fighting &&
            room.Phase == Mechanic.Core && room.OpensIn == 0 && index >= 0 && index < skills.Length &&
            SwordForms.Includes(skills[index]) ? skills[index] : null;
        public TrialDecision ExtraSkills => Active ? TrialDecision.PendingReview : TrialDecision.Unavailable;
        public TrialDecision Ending => State == TrialState.Cleared ? TrialDecision.PendingReview : TrialDecision.Unavailable;

        public TrialGate(ProgressionService service, ChapterRoute route, CombatConfig config,
            TrialRules rules, Cue[] cues, CombatConfig common = null)
        {
            this.service = service ?? throw new ArgumentNullException(nameof(service));
            this.route = route ?? throw new ArgumentNullException(nameof(route));
            this.rules = rules ?? throw new ArgumentNullException(nameof(rules));
            if (config != service.Catalog.Config || route.TrialProgression != service)
                throw new ArgumentException("Trial route and build must belong to the same profile and catalog");
            this.common = common;
            room = new TrialRoom(common ?? config, rules, cues);
        }

        public ItemInstance EquippedItem(string slot)
        {
            if (!Active) return null;
            string id = CombatBuildFactory.ActivePreset(entry).Get(slot);
            return string.IsNullOrEmpty(id) ? null : CombatBuildFactory.Find(entry, id).Clone();
        }

        public bool Enter(ulong seed)
        {
            if (Active || service.ActiveAdventures != 0 ||
                (route.Phase != ChapterPhase.Map && route.Phase != ChapterPhase.Town)) return false;
            if (visit != null) Reset();

            var source = service.Profile;
            GameProfile snapshot;
            CombatBuild build;
            try
            {
                ProfileCodec.Validate(source);
                service.Catalog.ValidateProgress(source);
                snapshot = source.Clone();
                build = new CombatBuildFactory(service.Catalog).Create(snapshot);
                if (common != null)
                {
                    // Check the same two snapshots as the party. The route owns the lasting
                    // adventure guard; release the provisional one before entering the route.
                    using var admission = new RaidBuildLock(new ProgressionCatalog(common), ExpeditionHall.Version, "solo");
                    if (!admission.TryEnter(0,"solo",ExpeditionHall.Version,source,out _,out _) ||
                        !admission.TryFreeze(Guid.NewGuid().ToString("N"),1,0,service,out var temporary,out var roster,out _)) return false;
                    using (temporary) build = roster[0].Build;
                }
            }
            catch (ArgumentException) { return false; }

            // Only saved clear flags qualify. Reward keys, discovery, and pending intents are not wins.
            var clears = new HashSet<string>(StringComparer.Ordinal);
            foreach (string flag in snapshot.world.worldFlags)
                if (flag.StartsWith("clear:", StringComparison.Ordinal)) clears.Add(flag.Substring("clear:".Length));
            string payload = ProfileCodec.Encode(snapshot);
            snapshot.unlockedSkills.RemoveAll(id => !build.HasUnlockedSkill(id));
            var loadout = snapshot.skillLoadout.Snapshot(build);
            // No approved set resolver exists. A preset name does not prove a set bonus.
            if (!room.Enter(ChapterGraph.Trial, snapshot, clears, build, Array.Empty<string>(), seed)) return false;
            // ChapterRoute checks the entire prefix and pending transactions on the live profile.
            if (source != service.Profile || !route.Enter(ChapterGraph.Trial))
            {
                room.Leave();
                return false;
            }
            visit = route.Current;
            sourceProfile = source;
            sourcePayload = payload;
            entry = snapshot;
            skills = loadout;
            return true;
        }

        public void Tick(CombatCommand input)
        {
            if (!Active) return;
            // A sword slot can only address its own entry snapshot, and only during open Core.
            string Accept(int i, string id) => FormSlot(i) == id ? id : null;
            room.Tick(Caster != null ? input : new CombatCommand(input.Horizontal, input.Depth,
                input.BasicAttack, input.Chase, input.Break, input.Guard, input.Jump,
                Accept(0,input.EquippedSkillId), Accept(1,input.SecondSkillId), Accept(2,input.ThirdSkillId)));
        }

        public bool Retry() => Active && room.Retry();

        public bool TryDrain(out string signal)
        {
            signal = null;
            if (!Active || !room.TryDrain(out signal)) return false;
            ObserveEnding(signal);
            return true;
        }

        private void Reset()
        {
            room.Leave();
            visit = null;
            sourceProfile = null;
            sourcePayload = pendingEnding = null;
            entry = null;
            skills = null;
        }

        public bool ReturnToTown()
        {
            bool owned = Active;
            if (owned) route.ReturnToTown();
            Reset();
            return owned;
        }
    }
}
