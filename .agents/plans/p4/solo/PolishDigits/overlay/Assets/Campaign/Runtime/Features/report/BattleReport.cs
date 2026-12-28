using System;
using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    // Presentation only. A single Hit describes a skill pulse, not its individual victims.
    // Compare actual health instead of trusting raw Hit/PlayerHurt damage (shields, overkill).
    internal sealed class BattleReport
    {
        internal const float WindowMs = 1650, FloatLife = .79f;
        internal struct Pop
        {
            // Capture the feet at settlement: even a killing blow must retain its anchor.
            public float WorldX, WorldY, Age, Amount;
            public int Actor;
            public bool Heavy;
            public string Label;
            public int LabelX, LabelY, HalfWidth;
        }

        internal readonly Pop[] Numbers = new Pop[7];
        internal int Count, Combo, Best, HitsTaken, Guards, Perfect, Breaks;
        internal float LastHitMs, NoticeAge;
        internal string LastAttack, Notice;
        internal bool NoticeGood;
        BattleSimulation battle;
        CombatEnemy[] enemies;
        float[] health = Array.Empty<float>();
        float hp;

        internal void Bind(BattleSimulation next)
        {
            // A retry keeps its BattleSimulation but spawns a new enemies array.
            if (battle == next && enemies == next?.Enemies) return;
            battle = next;
            enemies = next?.Enemies;
            Count = Combo = Best = HitsTaken = Guards = Perfect = Breaks = 0;
            LastAttack = Notice = null;
            NoticeAge = LastHitMs = 0;
            if (enemies == null) return;
            if (health.Length != enemies.Length) health = new float[enemies.Length];
            hp = next.MaxHp;
            for (int i = 0; i < enemies.Length; i++) health[i] = enemies[i].MaxHealth;
        }

        internal void Step(float dt)
        {
            if (battle == null) return;
            if (battle.ElapsedMs - LastHitMs > WindowMs) Combo = 0;
            if (Notice != null && (NoticeAge += dt) >= 1.1f) Notice = null;
            int kept = 0;
            for (int i = 0; i < Count; i++)
            {
                var pop = Numbers[i];
                pop.Age += dt;
                if (pop.Age < FloatLife) Numbers[kept++] = pop;
            }
            Count = kept;
        }

        void Float(int actor, float x, float y, float amount)
        {
            if (amount <= 0) return;
            int index = Count;
            bool heavy = false;
            for (int i = Count - 1; i >= 0; --i)
                if (Numbers[i].Actor == actor && Numbers[i].Age < .13f)
                {
                    index = i;
                    amount += Numbers[i].Amount;
                    heavy = Numbers[i].Heavy;
                    break;
                }
            if (index == Numbers.Length)
            {
                Array.Copy(Numbers, 1, Numbers, 0, --Count);
                index = Count;
            }
            if (index == Count) Count++;
            Numbers[index] = new Pop { Actor = actor, Heavy = heavy, WorldX = x, WorldY = y, Amount = amount,
                Label = (actor == -1 ? "−" : "") + (amount >= 1 ? amount.ToString("0") : "<1") };
        }

        void Cue(string message, bool good = true)
        {
            // Give precision counters priority over rapid shield or normal guard events.
            if (NoticeGood && Notice != null && NoticeAge < .45f && !good) return;
            Notice = message;
            NoticeGood = good;
            NoticeAge = 0;
        }

        internal void Read(CombatEvent e)
        {
            if (battle == null) return;
            for (int i = 0; i < enemies.Length; i++)
            {
                Float(i, enemies[i].X, enemies[i].Y, health[i] - enemies[i].Health);
                health[i] = enemies[i].Health;
            }
            Float(-1, battle.X, battle.Y - battle.JumpHeight, hp - battle.Hp);
            hp = battle.Hp;
            switch (e.Type)
            {
                case CombatEventType.Hit:
                    // EnemyDied / Interrupted may report the health change before the Hit
                    // event. Accent this pulse, not every label left from the previous skill.
                    if (e.Detail == "Break" && e.Damage > 0)
                        for (int i = 0; i < Count; i++)
                            if (Numbers[i].Actor >= 0 && Numbers[i].Age == 0) Numbers[i].Heavy = true;
                    if (battle.ElapsedMs - LastHitMs > WindowMs) Combo = 0;
                    LastHitMs = battle.ElapsedMs;
                    Best = Math.Max(Best, ++Combo);
                    if (e.Detail == "Break" && e.Damage > 0 && Notice == null) Cue("破势命中");
                    break;
                case CombatEventType.PlayerHurt:
                    LastAttack = e.Detail;
                    HitsTaken++;
                    Combo = 0;
                    break;
                case CombatEventType.Blocked:
                    if (e.SourceId == "player") { Guards++; Cue(battle.Summon == null ? "格挡" : "护阵", false); }
                    else Cue(e.Detail == "mine.link" ? "护链未断" : "敌盾挡下", false);
                    break;
                case CombatEventType.PerfectBlocked:
                    Perfect++; Cue(battle.Summon == null ? "精准防御" : "护阵精拦");
                    break;
                case CombatEventType.BreakFailed:
                    if (e.Detail == "armored") Cue("未破甲", false);
                    break;
                case CombatEventType.Interrupted:
                    if (e.TargetId == "player") { Cue("施法中断", false); break; }
                    if (e.SourceId == "player" && e.Detail != "rift_rebound") { Breaks++; Cue("破招"); }
                    else Cue(e.Detail == "rift_rebound" ? "逆潮反噬" : "钟鸣破防");
                    break;
                case CombatEventType.WallStunned:
                    Cue(e.Detail == "mine.pin" ? "断链" : e.Detail == "mine.recoil" ? "炉心反震" : "撞墙破防");
                    break;
            }
        }

        internal string Advice(JourneyTips t)
        {
            switch (LastAttack)
            {
                case "watcher_charge": case "gate_charge": case "rift_hammer":
                    return $"上下错开冲锋线。面向正在蓄力的敌人用 {t.Stop}，或等它冲过再追击。";
                case "thrower_stone": case "mine_ore":
                    return "落点在预警时锁定。走出圈后沿斜线接近投手，别站在第二个落点里。";
                case "gate_slam":
                    return $"砸击不能打断。短砸就撤出圆圈；撞空后的追震要左右移出裂缝，或用 {t.Leap} 越过。";
                case "gate_wall_charge":
                    return "金铃显形时，先把守门人引到与铃同一行。冲锋锁线后上下闪开，撞铃倒地再反攻。";
                case "mine_cart":
                    return $"车盾横冲蓄力时用 {t.Stop} 截停，或上下让开冲锋，绕到背后用 {t.Strike}。";
                case "mine_hammer":
                    return battle.MinePinPresent ? "站到铜栓上引锤，锁定后撤出落点。让锤子砸断护链再追击督工。" :
                        $"落锤前向上或下换轨，或用 {t.Stop} 打断蓄力。半血后还要看热轨预警。";
                case "mine_vent":
                    return $"落锤后先看哪条轨道发热。换轨避开，或在热浪到达时用 {t.Leap}、面向督工用 {t.Counter} 反震。";
                case "rift_ebb": case "rift_flood":
                    return battle.RiftBranch == null ? $"贴近汲能桩，读条刚亮时用 {t.Stop} 打断。冷却中就先出圈。" :
                        $"双桩汲能时，退到{(battle.RiftBranch == "C3-A" ? "上" : "下")}方绿岸等水退。";
                case "rift_flash":
                    return battle.Enemies[0].Phase == 2 ? "飞扑能打中干岸。看见落点圈就朝场内纵移出圈。" : "青闪亮圈时上下错开司闸。";
                case "rift_reflux":
                    return battle.RiftStampHit ? "潮印变红就离开虚线圈，等水花落下再回来。" :
                        $"回流一开始就往{(battle.RiftBranch == "C3-A" ? "上" : "下")}方绿岸撤，站稳等水退。";
                case "court_glint":
                    return $"月镜影持镜时正面挡伤。映月锁定后移出落点，绕背或等收镜后用 {t.Strike}。";
                case "court_script": case "court_seal":
                    return $"沿墙上亮口穿过去。墙已合拢时，贴近用 {t.Strike} 打碎挡路的一段。";
                case "court_arc":
                    return $"分昼弧只扫守晷人面前。看到举刃就穿到背后，或在弧刃命中前迎面用 {t.Counter}。";
                case "court_drain":
                    return $"漏刻汲能同时扣血扣蓝。看到漏斗就用 {t.Stop} 打断开核，离得远时直接走出锁定圈。";
                case "court_echo":
                    return "逆时回刻会击中旧脚印。离开金圈，从亮口穿到另一侧，站稳青色表盘能让守晷人破防。";
                default: return $"先看地面预警，错开上下身位。等敌人收招时再接 {t.Strike}，给下一次防御留出时间。";
            }
        }
    }
}
