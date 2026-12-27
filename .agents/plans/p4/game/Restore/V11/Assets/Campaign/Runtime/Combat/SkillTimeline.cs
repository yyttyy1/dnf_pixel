using System;
using System.Linq;

namespace DnfPixel.Combat
{
    // 每个角色各持有一份施放状态。时间均为毫秒，碰撞和伤害由房间处理。
    public sealed class SkillTimeline
    {
        private sealed class Phase
        {
            public readonly SkillSegment Data;
            public readonly AnimationData Animation;
            public readonly float DurationMs;
            public readonly SkillEvent[] Hits;

            public Phase(CombatConfig config, SkillSegment data)
            {
                Data = data;
                Animation = config.Animation(data.anim);
                DurationMs = Animation.frameMs * Animation.frames.Length * data.durationScale;
                if (!(DurationMs > 0) || float.IsInfinity(DurationMs))
                    throw new ArgumentException($"Invalid duration: {data.id}");

                // 表中按 Index 排列；稳定排序保证同一时刻按原顺序结算。
                Hits = (data.events ?? Array.Empty<SkillEvent>())
                    .Where(e => e.active && e.type == "hitbox").OrderBy(e => e.at).ToArray();
            }
        }

        private readonly SkillDefinition skill;
        private readonly Phase[] phases;
        private int phaseIndex = -1;
        private int nextHit;
        private double elapsedMs, freezeMs, cooldownMs;
        private Phase Current => phases[phaseIndex];

        public bool IsCasting => phaseIndex >= 0;
        public bool IsFrozen => freezeMs > 0;
        public bool MoveAllowed => !IsCasting || skill.moveAllowed;
        public string SegmentId => IsCasting ? Current.Data.id : null;
        public float SegmentProgress => IsCasting ? (float)(elapsedMs / Current.DurationMs) : 0;
        public string FrameName => IsCasting
            ? Current.Animation.FrameAt((float)(elapsedMs / Current.Data.durationScale)) : null;
        public float CooldownMs => (float)cooldownMs;
        internal float MpCost => skill.mp;
        internal float CastAgeMs
        {
            get
            {
                double age = elapsedMs;
                for (int i = 0; i < phaseIndex; i++) age += phases[i].DurationMs;
                return (float)age;
            }
        }
        public float ElapsedMs => IsCasting ? (float)elapsedMs : 0;
        public float DurationMs => IsCasting ? Current.DurationMs : 0;

        public SkillTimeline(CombatConfig config, string skillId)
        {
            skill = config.Skill(skillId);
            phases = skill.segments.Select(segment => new Phase(config, segment)).ToArray();
        }

        public bool TryStart(float cooldownScale = 1f)
        {
            if (IsFrozen || cooldownMs > 0) return false;
            // 仅最后一段末尾的取消窗口内可以提前衔接下一次施放。
            if (IsCasting && (Current.Data.chain != "end" ||
                Current.DurationMs - elapsedMs > Current.Data.cancelWindow * 1000f)) return false;

            EnterPhase(0);
            cooldownMs = skill.cooldown * 1000f * Math.Max(0, cooldownScale);
            return true;
        }

        public void Reset()
        {
            EnterPhase(-1);
            freezeMs = cooldownMs = 0;
        }

        // 取消当前动作但保留已经流逝的公共冷却；供取消窗口内的衔接动作使用。
        public void CancelCurrent()
        {
            EnterPhase(-1);
            freezeMs = 0;
        }

        public void ClearCooldown() => cooldownMs = 0;
        public void RefundCooldown(float milliseconds) =>
            cooldownMs = Math.Max(0, cooldownMs - Math.Max(0, milliseconds));

        private void EnterPhase(int index)
        {
            phaseIndex = index;
            nextHit = 0;
            elapsedMs = 0;
        }

        // 返回扣除顿帧后的时间，供房间同步推进。即使剩余时间恰为 0，
        // 也要处理刚到达的事件、段末和下一段的 at=0 事件。
        public float Advance(float deltaMs, Func<SkillEvent, bool> onHit)
        {
            if (!(deltaMs >= 0) || float.IsInfinity(deltaMs))
                throw new ArgumentOutOfRangeException(nameof(deltaMs));

            double remaining = deltaMs;
            double active = deltaMs;
            while (IsCasting)
            {
                if (IsFrozen)
                {
                    double paused = Math.Min(remaining, freezeMs);
                    freezeMs -= paused;
                    remaining -= paused;
                    active -= paused;
                    if (IsFrozen) break;
                }

                var phase = Current;
                bool hasHit = nextHit < phase.Hits.Length;
                float boundary = hasHit ? phase.Hits[nextHit].at * phase.DurationMs : phase.DurationMs;
                double step = Math.Min(remaining, boundary - elapsedMs);
                elapsedMs += step;
                remaining -= step;
                // 12 * (1000f/120) is just short of 100 ms. Snap only the new forms,
                // leaving every pre-1.1 replay (including exact-boundary events) untouched.
                if (elapsedMs < boundary && (!SwordForms.Includes(skill.id) || boundary - elapsedMs > .0001)) break;

                if (!hasHit)
                {
                    EnterPhase(phase.Data.chain == "end" ? -1 : phaseIndex + 1);
                    continue;
                }

                // 同一时间点的多个判定一起结算，命中时只取最长的绝对顿帧。
                float at = phase.Hits[nextHit].at;
                do
                {
                    var hit = phase.Hits[nextHit++];
                    if (onHit != null && onHit(hit)) freezeMs = Math.Max(freezeMs, hit.hitstopMs);
                } while (nextHit < phase.Hits.Length && phase.Hits[nextHit].at == at);
            }

            cooldownMs = Math.Max(0, cooldownMs - active);
            if (cooldownMs < .001 && SwordForms.Includes(skill.id)) cooldownMs = 0;
            return (float)active;
        }
    }
}
