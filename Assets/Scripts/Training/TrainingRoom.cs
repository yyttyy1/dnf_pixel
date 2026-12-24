using System;
using DnfPixel.Combat;

namespace DnfPixel.Training
{
    public enum RoomPhase { Fighting, Intermission, Cleared, Defeated }

    public readonly struct PlayerCommand
    {
        public readonly int Horizontal, Depth, Aim;
        public readonly bool Attack;

        // Aim 表示按下出剑时的朝向，未指定时沿用方向输入或当前朝向。
        public PlayerCommand(int horizontal, int depth, bool attack, int aim = 0)
        {
            Horizontal = Math.Sign(horizontal);
            Depth = Math.Sign(depth);
            Attack = attack;
            Aim = Math.Sign(aim);
        }
    }

    public sealed class TrainingTarget
    {
        public const float Radius = 124, DepthRadius = 44, WarningMs = 920;
        public readonly float X, Y, MaxHealth;
        public readonly bool Armed;
        public float Health { get; internal set; }
        public float FlashMs { get; internal set; }
        public float Damage { get; internal set; }
        public float PulseMs { get; private set; }
        public float Warning { get; private set; }
        private float reloadMs;

        internal TrainingTarget(float x, float y, float health, bool armed)
        {
            X = x;
            Y = y;
            MaxHealth = Health = health;
            Armed = armed;
        }

        // 预警一旦触发就打完，玩家可以利用前后走位躲开。
        internal bool Advance(float ms, float x, float y)
        {
            FlashMs = Math.Max(0, FlashMs - ms);
            PulseMs = Math.Max(0, PulseMs - ms);
            if (!Armed || Health <= 0) return false;
            reloadMs = Math.Max(0, reloadMs - ms);
            float dx = (x - X) / Radius, dy = (y - Y) / DepthRadius;
            bool inside = dx * dx + dy * dy <= 1;
            if (reloadMs > 0 || (Warning == 0 && !inside)) return false;
            Warning += ms / WarningMs;
            if (Warning < 1) return false;
            Warning = 0;
            PulseMs = 180;
            reloadMs = 1350;
            return inside;
        }
    }

    // 所有坐标为美术像素、左上原点、Y 向下；逻辑位置始终是脚底，和镜头无关。
    public sealed class TrainingRoom
    {
        public const float Width = 1194, Height = 672;
        public const float Left = 68, Right = Width - Left, Back = 424, Front = 582;
        public const float TickMs = 1000f / 120;
        public const int WaveCount = 3;
        public readonly SkillTimeline Skill;
        private readonly Func<SkillEvent, bool> resolveHit;
        private readonly AnimationData walk;
        private float betweenMs, bufferedMs, walkMs;
        private int bufferedAim, remaining;

        public RoomPhase Phase { get; private set; }
        public int Wave { get; private set; }
        public int Hearts { get; private set; }
        public int Hits { get; private set; }
        public float ElapsedMs { get; private set; }
        public float HurtMs { get; private set; }
        public TrainingTarget[] Targets { get; private set; }
        public float X { get; private set; }
        public float Y { get; private set; }
        public int Facing { get; private set; }
        public bool Walking { get; private set; }
        public int WalkIndex => (int)(walkMs / walk.frameMs) % walk.frames.Length;
        public string FrameName => Skill.FrameName ?? (Walking ? walk.FrameAt(walkMs) : null);
        public bool Finished => Phase == RoomPhase.Cleared || Phase == RoomPhase.Defeated;

        public TrainingRoom(CombatConfig config)
        {
            walk = config.Animation("walk");
            Skill = new SkillTimeline(config, "swordsman_basic_attack");
            resolveHit = ResolveHit;
            Reset();
        }

        public void Reset()
        {
            X = 470;
            Y = 502;
            Facing = 1;
            Hearts = 3;
            Hits = 0;
            HurtMs = ElapsedMs = 0;
            BeginWave(1);
        }

        private void BeginWave(int wave)
        {
            Wave = wave;
            Phase = RoomPhase.Fighting;
            Skill.Reset();
            Walking = false;
            walkMs = bufferedMs = betweenMs = 0;
            if (wave == 1)
                Targets = new[] { new TrainingTarget(682, 502, 36, false) };
            else if (wave == 2)
                Targets = new[] { new TrainingTarget(398, 446, 48, true) };
            else
                Targets = new[] { new TrainingTarget(795, 556, 48, true), new TrainingTarget(258, 498, 36, true) };
            remaining = Targets.Length;
        }

        public void Tick(PlayerCommand input)
        {
            if (Finished) return;
            ElapsedMs += TickMs;
            if (Phase == RoomPhase.Intermission)
            {
                betweenMs -= TickMs;
                if (betweenMs <= 0) BeginWave(Wave + 1);
                return;
            }

            if (input.Attack && remaining > 0)
            {
                bufferedMs = 110;
                bufferedAim = input.Aim != 0 ? input.Aim : input.Horizontal != 0 ? input.Horizontal : Facing;
            }
            if (remaining > 0 && bufferedMs > 0 && Skill.TryStart())
            {
                Facing = bufferedAim;
                bufferedMs = 0;
            }
            bool canMove = Skill.MoveAllowed;
            float ms = Skill.Advance(TickMs, resolveHit);
            if (ms <= 0) return;
            bufferedMs -= ms;
            HurtMs = Math.Max(0, HurtMs - ms);
            Walking = canMove && (input.Horizontal != 0 || input.Depth != 0);
            if (Walking)
            {
                if (input.Horizontal != 0) Facing = input.Horizontal;
                float dt = ms * (input.Horizontal != 0 && input.Depth != 0 ? 0.707107f : 1);
                X = Clamp(X + input.Horizontal * dt * 0.29f, Left, Right);
                Y = Clamp(Y + input.Depth * dt * 0.17f, Back, Front);
                walkMs += ms;
            }
            else walkMs = 0;

            foreach (var target in Targets)
            {
                if (target.Advance(ms, X, Y) && HurtMs <= 0)
                {
                    Hearts--;
                    HurtMs = 750;
                    X = Clamp(X + (X < target.X ? -45 : 45), Left, Right);
                    if (Hearts == 0) Phase = RoomPhase.Defeated;
                }
            }
            if (remaining == 0 && !Skill.IsCasting)
            {
                Phase = Wave == WaveCount ? RoomPhase.Cleared : RoomPhase.Intermission;
                Walking = false;
                betweenMs = 900;
            }
        }

        private bool ResolveHit(SkillEvent hit)
        {
            bool landed = false;
            float cx = X + Facing * hit.offset[0], cy = Y + hit.offset[1];
            foreach (var target in Targets)
            {
                // 先看脚底是否同一纵深，再与木桩的 36×82 躯干相交。
                if (target.Health <= 0 || Math.Abs(Y - target.Y) > 24) continue;
                float dx = Math.Max(0, Math.Abs(cx - target.X) - 18);
                float dy = Math.Max(0, Math.Abs(cy - (target.Y - 41)) - 41);
                float rx = hit.size[0] / 2, ry = hit.size[1] / 2;
                if (hit.shape == "circle" ? dx * dx / (rx * rx) + dy * dy / (ry * ry) > 1
                    : dx > rx || dy > ry) continue;
                target.Damage = Math.Min(hit.damage, target.Health);
                target.Health -= target.Damage;
                if (target.Health == 0) remaining--;
                target.FlashMs = 420;
                Hits++;
                landed = true;
            }
            return landed;
        }

        private static float Clamp(float n, float min, float max) => Math.Max(min, Math.Min(max, n));
    }
}
