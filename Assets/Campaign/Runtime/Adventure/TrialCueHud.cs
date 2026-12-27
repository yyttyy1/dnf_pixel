using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static void TrialLine(int x, int y, int w, int h, Color color)
        {
            var previous = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(new Rect(x,y,w,h), Texture2D.whiteTexture);
            GUI.color = previous;
        }

        void TrialFightHud()
        {
            var t = game.Trial;
            var cue = new TrialCues(t, keys, config);
            // CampaignHud is a centered 1280 x 720 canvas, displayed at half size at 640 x 360.
            Panel(22,18,1236,158);
            Label(45,28,350,"抹平者   " + cue.Stage,title);
            Label(415,28,474,cue.Objective,cue.PulseSoon ? title : body);
            Label(960,28,273,cue.TimeLeft,title);
            Label(45,78,252,cue.Window,cue.Open ? small : body);
            Label(310,78,292,cue.Direction,body);
            Label(612,78,626,cue.Hint,body);
            Label(45,124,557,$"生命 {t.Hp:0.#}     蓝量 {t.Mp:0.#}     核心 {t.BossHp:0.#}",body);
            for (int i = 0; i < CampaignTables.Cues.Length; i++)
            {
                int x = 612 + i*104;
                bool current = i == t.Step;
                TrialLine(x,current ? 137 : 143,94,current ? 14 : 4,
                    current ? Gold : i < t.Step ? Jade : (Color)new Color32(104,101,126,255));
            }

            // The trial camera and the canvas both fit the full field. Pin the cue below the
            // same foot point used by DrawStage, with no trailing target or extra timer.
            const float scale = 720f / BattleSimulation.Height;
            int cx = Mathf.RoundToInt(640 + (cue.TargetX - BattleSimulation.Width / 2)*scale);
            int cy = Mathf.RoundToInt(360 + (cue.TargetY - BattleSimulation.Height / 2)*scale) + 8;
            var accent = cue.PulseSoon ? (Color)new Color32(255,118,84,255) : cue.Open ? Jade : Gold;
            TrialLine(cx-28,cy,56,10,Ink);
            TrialLine(cx-24,cy+3,48,4,accent);
            if (cue.PulseSoon) TrialLine(415,69,358,5,accent);

            Panel(22,630,1236,72);
            Label(45,646,188,Key(BasicAttack)+" 普攻");
            Label(243,646,188,Key(Chase)+" 追斩");
            Label(441,646,188,Key(Break)+" 破势");
            Label(639,646,202,Key(Guard)+" 回风守");
            Label(851,646,188,Key(Jump)+" 跳跃");
            Label(1049,646,188,Key(Pause)+" 暂停");
        }

        void TrialFailureMenu()
        {
            var cue = new TrialCues(game.Trial, keys, config);
            Panel(230,167,820,364);
            Label(269,193,742,cue.Stage + "   /   " + cue.Failure,title);
            Label(269,253,742,cue.Objective,body);
            Label(269,302,742,cue.Advice,body);
            Label(269,353,742,"重试从起拍开始，恢复生命、蓝量和冷却。",small);
            if (Button(269,426,354,Key(Retry)+"   重新试炼",true))
            { game.Retry(); controls.Flush(); DrawStage(); return; }
            if (Button(657,426,354,Key(Interact)+"   回镇")) Confirm();
        }
    }
}
