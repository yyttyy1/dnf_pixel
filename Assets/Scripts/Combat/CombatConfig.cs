using System;

namespace DnfPixel.Combat
{
    // JsonUtility 读取 Tools/export-config.mjs 从四张源表导出的数组。
    [Serializable]
    public sealed class CombatConfig
    {
        public AnimationData[] animations;
        public SkillDefinition[] skills;
        public EnemyDefinition[] enemies;
        public EnemyAttackDefinition[] enemyAttacks;

        public AnimationData Animation(string id)
        {
            foreach (var animation in animations)
                if (animation.id == id) return animation;
            throw new ArgumentException($"Unknown animation: {id}");
        }

        public SkillDefinition Skill(string id)
        {
            foreach (var skill in skills)
                if (skill.id == id) return skill;
            throw new ArgumentException($"Unknown skill: {id}");
        }

        public EnemyDefinition Enemy(string id)
        {
            foreach (var enemy in enemies ?? Array.Empty<EnemyDefinition>())
                if (enemy.id == id) return enemy;
            throw new ArgumentException($"Unknown enemy: {id}");
        }

        public EnemyAttackDefinition EnemyAttack(string id)
        {
            foreach (var attack in enemyAttacks ?? Array.Empty<EnemyAttackDefinition>())
                if (attack.id == id) return attack;
            throw new ArgumentException($"Unknown enemy attack: {id}");
        }
    }

    [Serializable]
    public sealed class AnimationData
    {
        public string id;
        public string[] frames;
        public float frameMs;
        public bool loop;

        public string FrameAt(float elapsedMs)
        {
            int index = (int)(Math.Max(0, elapsedMs) / frameMs);
            return frames[loop ? index % frames.Length : Math.Min(index, frames.Length - 1)];
        }
    }

    [Serializable]
    public sealed class SkillDefinition
    {
        public string id, name, @class, kind, target, facing;
        public float cooldown, mp;
        public int charges;
        public bool moveAllowed, interruptible, guard;
        public SkillSegment[] segments;
        public string[] overrideSlots;
    }

    [Serializable]
    public sealed class SkillSegment
    {
        public string id, anim, carrier, chain;
        public float durationScale, cancelWindow;
        public SkillEvent[] events;
    }

    [Serializable]
    public sealed class SkillEvent
    {
        public string type, shape, @ref;
        public bool active;
        public float at, damage, hitstopMs;
        public float[] size, offset;
    }

    [Serializable]
    public sealed class EnemyDefinition
    {
        public string id, name, kind;
        public float maxHp, moveSpeed, depthWeight, radius, depthRadius, phaseThreshold;
        public string[] attacks;
    }

    [Serializable]
    public sealed class EnemyAttackDefinition
    {
        public string enemyId, id, name, shape;
        public float warningMs, activeMs, recoveryMs, damage, rangeX, rangeDepth, speed;
        public bool interruptible;
        public int phase;
        public bool wallStun;
    }
}
