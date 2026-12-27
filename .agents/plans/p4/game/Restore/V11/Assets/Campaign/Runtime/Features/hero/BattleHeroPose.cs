using DnfPixel.Combat;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        // 只读同一逻辑跳跃时钟，不能从高度区分上升和下落。
        internal float HeroFlightMs => JumpDurationMs * (1 - jumpRemainingMs / (Windborne ? WindJumpMs : JumpDurationMs));
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroPose
    {
        private CombatEnemy[] previousRoom;
        private float groundSince;
        private bool airborne;
        private float landed = -1000;
        internal string Clip { get; private set; }
        internal float Ms { get; private set; }

        private void Set(string clip, float ms)
        {
            Clip = clip;
            Ms = ms;
        }

        // 按段内归一化时间采样，顿帧不叠加演出时钟。命中映射在同一张原稿上。
        private void Slash(string clip, string segment, float t, float hit, float start, float contact, float end, float finish)
        {
            if (segment == "recovery") Set(clip, end + (finish - end) * t);
            else if (segment == "windup" || segment == "dash" || segment == "draw") Set(clip, start * t);
            else if (t < hit) Set(clip, start + (contact - start) * t / hit);
            else Set(clip, contact + (end - contact) * (t - hit) / (1 - hit));
        }

        private void Action(BattleSimulation battle)
        {
            string segment = battle.SegmentId;
            float t = battle.ActionProgress;
            switch (battle.Action)
            {
                case CombatAction.Traverse:
                    // 三渡另有独立的逐帧图集；这套动作只作为图集丢失时的兼容表现。
                    Slash("A", segment, t, .35f, 90, 128.5f, 200, 380);
                    return;
                case CombatAction.Guard:
                    Set("D", segment == "perfect" ? 150 * t : segment == "guard" ? 150 + 160 * t : 310 + 100 * t);
                    return;
                case CombatAction.Break:
                    Slash("S", segment, t, .45f, 280, 343, 420, 600);
                    return;
                case CombatAction.Chase:
                    Slash("A", segment, t, .35f, 90, 128.5f, 200, 380);
                    return;
                case CombatAction.EquippedSkill:
                    switch (battle.EquippedSkillId)
                    {
                        case SwordForms.Lift:
                            Slash("A", segment, t, 0, 128.5f, 128.5f, 200, 380);
                            return;
                        case SwordForms.Arc:
                            Slash("X", segment, t, 0, 249, 249, 340, 520);
                            return;
                        case "swordsman_parry":
                            Slash("A", segment, t, .3f, 90, 128.5f, 200, 380);
                            return;
                        case "swordsman_skyfall":
                            Slash("S", segment, t, .5f, 280, 343, 420, 600);
                            return;
                        case "swordsman_whirlwind":
                            // 两次命中分别位于 sweep 20%、80%。
                            if (segment == "sweep") t = t < .5f ? t * 2 : (t - .5f) * 2;
                            Slash("X", segment, t, battle.ActionProgress < .5f ? .4f : .6f, 200, 249, 340, 520);
                            return;
                        case "swordsman_edge_storm":
                            // 三次命中分别位于 wave 10%、50%、90%。
                            float contact = .5f;
                            if (segment == "wave")
                            {
                                if (t < .3f) { contact = 1f / 3; t /= .3f; }
                                else if (t < .7f) t = (t - .3f) / .4f;
                                else { contact = 2f / 3; t = (t - .7f) / .3f; }
                            }
                            Slash("X", segment, t, contact, 200, 249, 340, 520);
                            return;
                    }
                    break;
            }
            Slash("X", segment, t, .35f, 200, 249, 340, 520);
        }

        public void Sample(BattleSimulation battle)
        {
            float now = battle.ElapsedMs;
            // BeginRoom 重建敌人数组；重试同一房间不一定会重置 ElapsedMs。
            if (previousRoom != battle.Enemies)
            {
                previousRoom = battle.Enemies;
                Clip = null;
                airborne = false;
                landed = -1000;
            }
            if (airborne && !battle.IsJumping) landed = now;
            airborne = battle.IsJumping;
            if (battle.Hp <= 0) Set("hurt", 110);
            else if (battle.Action != CombatAction.None) Action(battle);
            else if (battle.HurtMs > 0) Set("hurt", 360 - battle.HurtMs);
            else if (airborne) Set("jump", battle.HeroFlightMs);
            else if (!battle.Walking && now - landed < 140) Set("jump", 560 + now - landed);
            else
            {
                // 战斗由单一方向键驱动；迈步后衔接跑步，绝不按动画位移修正逻辑位置。
                if (!battle.Walking)
                {
                    if (Clip != "idle") groundSince = now;
                    Set("idle", (now - groundSince) % 1680);
                }
                else
                {
                    if (Clip != "walk" && Clip != "run") groundSince = now;
                    float age = now - groundSince;
                    if (age < 150) Set("walk", age * 4);
                    else Set("run", ((age - 150) * .87f) % 420);
                }
            }
            if (Clip != "jump") landed = -1000;
        }
    }
}
