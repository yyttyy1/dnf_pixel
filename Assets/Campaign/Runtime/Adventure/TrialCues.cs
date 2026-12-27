using System;
using System.Globalization;
using DnfPixel.Combat;
using DnfPixel.Input;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    // A projection of the current tick. No cached counters or event consumption.
    internal readonly struct TrialCues
    {
        internal readonly string Stage, Objective, Window, Direction, Hint, TimeLeft, Failure, Advice;
        internal readonly bool Open, PulseSoon;
        internal readonly int TargetX, TargetY;

        // Always leave a positive countdown on the last playable tick.
        static string Seconds(int ticks) => (ticks * CombatFrameClock.TickMs / 1000f)
            .ToString("0.00", CultureInfo.InvariantCulture) + " 秒";

        internal TrialCues(TrialGate t, InputRouter keys, CombatConfig config)
        {
            var cue = CampaignTables.Cues[t.Step];
            Stage = $"{t.Step+1}/{CampaignTables.Cues.Length}   {cue.Name}";
            TimeLeft = "剩余 " + Seconds(t.TicksLeft);
            Open = t.OpensIn == 0;
            Window = Open ? "命中窗口开启" : Seconds(t.OpensIn) + "后开窗";
            TargetX = t.TargetX;
            TargetY = t.TargetY;
            string key(InputActionId action) => keys.KeyLabel(action);
            string side = TargetX > t.X ? "右侧" : TargetX < t.X ? "左侧" : "身边";
            // TrialRoom.Hit and TrialPlayer.Pulse use the same inclusive 32-unit depth band.
            float dy = TargetY - t.Y;
            Direction = Math.Abs(dy) <= 32 ? "已同线 · 目标在" + side :
                (dy < 0 ? key(MoveUp) + " 向上" : key(MoveDown) + " 向下") +
                (TargetY == t.CenterY ? "回中线" : "换线");

            PulseSoon = false;
            switch (cue.Kind)
            {
                case Mechanic.Drain:
                    // NextPulseIn wraps at the last pulse, but the room can expire first.
                    int pulse = t.NextPulseIn;
                    bool incoming = t.State == TrialState.Fighting && pulse > 0 && pulse <= t.TicksLeft;
                    PulseSoon = incoming && pulse * CombatFrameClock.TickMs <= 500f;
                    Objective = t.Failure != null ? "未能打断倒流" : incoming ? "脉冲倒计时  " + Seconds(pulse) : "脉冲已结束";
                    float mp = config.Skill("swordsman_break").mp;
                    Hint = t.Mp < mp ? $"{key(BasicAttack)} 普攻或 {key(Guard)} 正面格挡，攒到 {mp:0} 蓝" :
                        $"{key(Break)} 破势命中打断倒流";
                    if (PulseSoon && Math.Abs(dy) > 32)
                    {
                        Direction = "已在脉冲线外";
                        Hint = "等脉冲过后再回中线";
                    }
                    Advice = $"{key(BasicAttack)} 普攻或 {key(Guard)} 正面挡回蓝，再按 {key(Break)} 破势。";
                    break;
                case Mechanic.Core:
                    Objective = $"核心剩余  {t.BossHp:0.#}";
                    Hint = "贴近核心，持续攻击";
                    Advice = "回到中线，贴近核心，开窗后持续攻击。";
                    break;
                default:
                    bool fold = cue.Kind == Mechanic.Fold;
                    Objective = "印记  " + t.Marks + " / 2" + (fold ? t.Marks == 0 ? "  ·  第一镜" : "  ·  第二镜" : "");
                    if (t.Marks == 0)
                        Hint = fold ? $"{key(BasicAttack)} 普攻第一镜，命中后目标换位" :
                            $"{key(BasicAttack)} 普攻两次，或普攻命中接 {key(Chase)} 追斩";
                    else
                        Hint = (fold ? "已换位" : "还差一次") + $"：{key(BasicAttack)} 普攻或 {key(Chase)} 追斩";
                    Advice = fold ? "先对齐目标所在的线；第一镜命中后，转向第二镜。" :
                        "等命中窗口开启，再用两次普攻或普攻接追斩。";
                    break;
            }
            Failure = t.Failure == null ? "" : t.Failure == "Defeated" ? "被脉冲击倒" :
                t.Failure == "Expired:" + cue.Kind ? "阶段超时" : "挑战失败";
        }
    }
}
