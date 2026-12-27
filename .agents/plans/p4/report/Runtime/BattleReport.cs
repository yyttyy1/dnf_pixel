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
            public float WorldX, Age, Amount;
            public int Actor;
            public string Label;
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

        void Float(int actor, float x, float amount)
        {
            if (amount <= 0) return;
            int index = Count;
            for (int i = Count - 1; i >= 0; --i)
                if (Numbers[i].Actor == actor && Numbers[i].Age < .13f)
                {
                    index = i;
                    amount += Numbers[i].Amount;
                    break;
                }
            if (index == Numbers.Length)
            {
                Array.Copy(Numbers, 1, Numbers, 0, --Count);
                index = Count;
            }
            if (index == Count) Count++;
            Numbers[index] = new Pop { Actor = actor, WorldX = x, Amount = amount,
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
                Float(i, enemies[i].X, health[i] - enemies[i].Health);
                health[i] = enemies[i].Health;
            }
            Float(-1, battle.X, hp - battle.Hp);
            hp = battle.Hp;
            switch (e.Type)
            {
                case CombatEventType.Hit:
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
                    if (e.SourceId == "player") { Guards++; Cue("格挡", false); }
                    else Cue(e.Detail == "mine.link" ? "护链未断" : "敌盾挡下", false);
                    break;
                case CombatEventType.PerfectBlocked:
                    Perfect++; Cue("精准防御");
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

        internal string Advice(string guard, string smash, string jump)
        {
            switch (LastAttack)
            {
                case "watcher_charge": case "gate_charge": case "rift_hammer":
                    return $"冲锋蓄力时往上或下让出直线，等它冲过再追击。近身可用 {smash} 破势打断。";
                case "thrower_stone": case "mine_ore":
                    return "落点在预警时锁定。走出圈后沿斜线接近投手，别站在第二个落点里。";
                case "gate_slam":
                    return "砸击不能打断。短砸就撤出圆圈；撞空后的追震要左右移出裂缝，或按「" + jump + "」跳过。";
                case "gate_wall_charge":
                    return "金铃显形时，先把守门人引到与铃同一行。冲锋锁线后上下闪开，撞铃倒地再反攻。";
                case "mine_cart":
                    return $"正面车盾会挡下普攻。用 {smash} 破势掀盾，或上下让开冲锋，绕到背后反击。";
                case "mine_hammer":
                    return "铜栓还在时，先站到栓上引锤，锁定后撤出落点。锤子砸断护链就能追击督工。";
                case "mine_vent":
                    return $"落锤后先看哪条轨道发热。换轨避开，或在热浪到达时按 {jump} 跳过、面向督工按 {guard} 精挡。";
                case "rift_ebb": case "rift_flood":
                    return $"汲能从脚下涌出，格挡无效。往画面上沿或下沿的干岸撤，也能在蓄力时用 {smash} 打断。";
                case "rift_flash":
                    return "青闪不能打断。第一阶段远离司闸，第二阶段飞扑锁定你原来的位置，亮圈后继续移动。";
                case "rift_reflux":
                    return "全场回流时去上、下干岸，或绕背踩黄框。追踪潮印则引到司闸身旁，锁红后立即出圈。";
                case "court_glint":
                    return "月镜影正面持镜会挡剑。映月锁定后移出落点，绕背打本体，或等它收镜再上。";
                case "court_script": case "court_seal":
                    return "先看墙上的亮口，沿缺口穿过去。墙已合拢时，用攻击斩开拦路的上段或下段。";
                case "court_arc":
                    return "分昼弧只扫守晷人面前。看到举刃就错开上下身位，或穿到背后，别交破势。";
                case "court_drain":
                    return $"漏刻汲能同时扣血扣蓝。看到漏斗就用 {smash} 破势，离得远时直接走出锁定圈。";
                case "court_echo":
                    return "逆时回刻会击中旧脚印。离开金圈，从亮口穿到另一侧，站稳青色表盘能让守晷人破防。";
                default: return "先看地面预警，错开上下身位。等敌人收招时再接普攻，给下一次防御留出时间。";
            }
        }
    }
}
