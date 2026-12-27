using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace M4.SoloTrial
{
    // Isolated player adapter. Uses M1 timelines, not a table of idealized hit timestamps.
    internal sealed class TrialPlayer
    {
        const float Dt = CombatFrameClock.TickMs;
        readonly CombatBuild build;
        readonly Dictionary<CombatAction, SkillTimeline> times = new Dictionary<CombatAction, SkillTimeline>();
        readonly Dictionary<CombatAction, float> costs = new Dictionary<CombatAction, float>();
        readonly Dictionary<string, SkillTimeline> forms = new Dictionary<string, SkillTimeline>();
        readonly string[] slots;
        internal string FormId { get; private set; }
        SkillTimeline Current => FormId != null ? forms[FormId] : times[Action];
        internal float FormCooldown(string id) => forms.TryGetValue(id, out var timeline) ? timeline.CooldownMs : 0;
        float chaseWindow, jump, hurt, breakScale;
        bool empowered, dashed;
        public int Facing { get; private set; } = 1;
        // Presentation reads the same normalized skill clock as collision and guard checks.
        internal string VisualSegment => Action == CombatAction.None ? null : Current.SegmentId;
        internal float VisualProgress => Action == CombatAction.None ? 0 : Current.SegmentProgress;
        internal float VisualJump => jump;
        internal float VisualHurt => hurt;
        public CombatAction Action { get; private set; }
        public float X { get; private set; }
        public float Y { get; private set; }
        public float Hp { get; private set; }
        public float Mp { get; private set; }

        public TrialPlayer(CombatConfig config, CombatBuild build, ISet<string> skills, int x, int y, string[] lockedSlots = null)
        {
            this.build = build;
            slots = lockedSlots == null ? Array.Empty<string>() : (string[])lockedSlots.Clone();
            foreach (string id in slots)
                if (SwordForms.Includes(id) && skills.Contains(id) && build.HasUnlockedSkill(id))
                    forms.Add(id, new SkillTimeline(config, id));
            X = x;
            Y = y;
            Hp = build.maxHp;
            Mp = build.maxMp;
            void Add(CombatAction action, string id)
            {
                if (!skills.Contains(id)) return;
                times.Add(action, new SkillTimeline(config, id));
                costs.Add(action, config.Skill(id).mp);
            }
            Add(CombatAction.BasicAttack, "swordsman_basic_attack");
            Add(CombatAction.Chase, "swordsman_chase");
            Add(CombatAction.Break, "swordsman_break");
            Add(CombatAction.Guard, "swordsman_guard");
        }

        internal float TrialBreakCooldown => times[CombatAction.Break].CooldownMs;

        // A pickup keeps MP and paid cooldowns, but never resumes an interrupted strike.
        internal void RescueInTrial(float hp)
        {
            if (Hp > 0) return;
            foreach (var time in times.Values) time.CancelCurrent();
            foreach (var form in forms.Values) form.CancelCurrent();
            FormId = null;
            Action = CombatAction.None;
            hurt = jump = chaseWindow = 0;
            empowered = dashed = false;
            Hp = Math.Min(build.maxHp, hp);
        }

        public void Drain() { Mp = 0; chaseWindow = 0; }

        public string Pulse(int x, int y, float damage)
        {
            if (Math.Abs(Y - y) > 32) return "Evade";
            if (Action == CombatAction.Guard && (x - X) * Facing >= -8)
            {
                string segment = times[Action].SegmentId;
                if (segment == "perfect" || segment == "guard")
                {
                    if (segment == "perfect") empowered = true;
                    Mp = Math.Min(build.maxMp, Mp + (segment == "perfect" ? 25 : 10));
                    return segment == "perfect" ? "PerfectBlock" : "Block";
                }
            }
            float taken = damage * (1 + build.damageTakenPercent / 100f) * (1 - build.damageReductionPercent / 100f);
            Hp = Math.Max(0, Hp - Math.Max(1, taken));
            hurt = 360;
            if (FormId != null)
            {
                Current.CancelCurrent();
                FormId = null;
                Action = CombatAction.None;
            }
            return "Hurt";
        }

        void Cast(CombatAction next)
        {
            if (next == CombatAction.None || !times.TryGetValue(next, out var timeline) || Mp < costs[next]) return;
            if (next == CombatAction.Chase && chaseWindow <= 0) return;
            if (Action != CombatAction.None && !(Action == CombatAction.BasicAttack &&
                (next == CombatAction.Chase || next == CombatAction.BasicAttack))) return;
            if (!timeline.TryStart(build.cooldownScale)) return;
            if (next == CombatAction.Chase)
            {
                if (Action == CombatAction.BasicAttack) times[Action].CancelCurrent();
                chaseWindow = 0;
                dashed = false;
            }
            if (next == CombatAction.Break)
            {
                breakScale = empowered ? 1 + build.perfectBlockBreakBonusPercent / 100f : 1;
                empowered = false;
            }
            Mp -= costs[next];
            Action = next;
        }

        public void Tick(CombatCommand input, Func<SkillEvent, float, bool> hit, bool coreOpen = false)
        {
            if (FormId == null && input.Horizontal != 0) Facing = input.Horizontal;
            if (hurt <= 0 && jump <= 0)
            {
                if (input.Jump && Action == CombatAction.None) jump = BattleSimulation.JumpDurationMs;
                else Cast(input.Chase ? CombatAction.Chase : input.Break ? CombatAction.Break :
                    input.Guard ? CombatAction.Guard : input.BasicAttack ? CombatAction.BasicAttack : CombatAction.None);
            }
            if (coreOpen && hurt <= 0 && jump <= 0 && Action == CombatAction.None)
            {
                for (int i = 0; i < slots.Length; i++)
                {
                    string id = slots[i];
                    string requested = i == 0 ? input.EquippedSkillId : i == 1 ? input.SecondSkillId : input.ThirdSkillId;
                    if (id == null || id != requested || !forms.TryGetValue(id, out var form) ||
                        Mp < form.MpCost || !form.TryStart(build.cooldownScale)) continue;
                    Mp -= form.MpCost;
                    FormId = id;
                    Action = CombatAction.EquippedSkill;
                    break;
                }
            }
            foreach (var pair in forms) if (pair.Key != FormId) pair.Value.Advance(Dt, null);
            foreach (var pair in times) if (pair.Key != Action) pair.Value.Advance(Dt, null);
            float active = Dt;
            if (Action != CombatAction.None)
            {
                var time = Current;
                active = time.Advance(Dt, e => {
                    float scale = Action == CombatAction.Break ? breakScale : 1;
                    if (!hit(e, e.damage * build.attackScale * scale)) return false;
                    if (Action == CombatAction.BasicAttack)
                    {
                        float bonus = Hp * 100 >= build.highHpThresholdPercent * build.maxHp ? build.basicHitHighHpBonus : 0;
                        Mp = Math.Min(build.maxMp, Mp + 8 + build.basicHitMpBonus + bonus);
                        chaseWindow = 450;
                    }
                    if (Action == CombatAction.Chase) time.RefundCooldown(build.chaseHitCooldownRefundMs);
                    return true;
                });
                if (Action == CombatAction.Chase && time.SegmentId == "strike" && !dashed)
                {
                    X = Math.Clamp(X + Facing * 90, BattleSimulation.Left, BattleSimulation.Right);
                    dashed = true;
                }
                if (!time.IsCasting) { Action = CombatAction.None; FormId = null; }
            }
            chaseWindow = Math.Max(0, chaseWindow - active);
            jump = Math.Max(0, jump - active);
            hurt = Math.Max(0, hurt - active);
            if (Action != CombatAction.None || hurt > 0) return;
            float dt = active * (input.Horizontal * input.Depth == 0 ? 1 : .707107f);
            X = Math.Clamp(X + input.Horizontal * dt * .29f, BattleSimulation.Left, BattleSimulation.Right);
            Y = Math.Clamp(Y + input.Depth * dt * .17f, BattleSimulation.Back, BattleSimulation.Front);
        }
    }
}
