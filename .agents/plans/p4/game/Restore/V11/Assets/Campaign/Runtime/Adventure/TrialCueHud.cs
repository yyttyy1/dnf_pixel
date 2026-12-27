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

            if (t.Caster != null) { TrialSummonBar(t.Caster); return; }
            for (int i = 0; i < Campaign.Slots.Length; i++)
            {
                string id = t.FormSlot(i);
                if (id == null) continue;
                var skill = config.Skill(id);
                float cd = t.FormCooldown(id);
                string status = cd > 0 ? $"{cd/1000:0.0} 秒" : t.Mp < skill.mp ? "蓝量不足" : $"{skill.mp:0} 蓝";
                Panel(22+i*412,592,410,36);
                Label(44+i*412,593,374,Key(Campaign.Slots[i])+"    "+skill.name+"    "+status,small,34);
            }
            Panel(22,630,1236,72);
            Label(45,646,188,Key(BasicAttack)+" 普攻");
            Label(243,646,188,Key(Chase)+" 追斩");
            Label(441,646,188,Key(Break)+" 破势");
            Label(639,646,202,Key(Guard)+" 回风守");
            Label(851,646,188,Key(Jump)+" 跳跃");
            Label(1049,646,188,Key(Pause)+" 暂停");
        }

        // The summit owns its simulation. Regional battle slots are deliberately unavailable here.
        void TrialSummonBar(BattleSimulation caster)
        {
            var s = caster.Summon;
            string Cool(int ticks) => ticks > 0 ? $" {ticks/120f:0.0}秒" : "";
            string Pet(int i, int cd, string summon, string command, int renew)
            {
                if (!s.IsActive(i)) return i == 1 && cd > 0 ? "截令冷却" + Cool(cd) : summon;
                string status = cd > 0 ? "冷却" + Cool(cd) : command;
                if (s.Life(i) <= SummonPact.Renewal) status += $" · 续{renew}蓝";
                return Cool(s.Life(i)) + " · " + status;
            }
            Panel(22,620,1236,94);
            Label(42,622,390,Key(Chase)+" 火狐  "+Pet(0,s.FoxCooldown,"召唤32蓝","追令20蓝",32),small,29);
            Label(439,622,395,Key(Break)+" 铃鸮  "+Pet(1,s.OwlCooldown,"召唤并截令25蓝","截令25蓝",28),small,29);
            Label(840,622,390,Key(Guard)+" 矿甲犰  "+Pet(2,s.StoneCooldown,"召唤22蓝","冲撞",22),small,29);
            bool rally = s.Bond == 100 && s.Active > 0;
            string attack = rally ? "点按手击 · 长按0.3秒合击" : "手击回蓝";
            Label(42,651,485,$"{Key(BasicAttack)} {attack}    共鸣 {s.Bond}",small,29);
            Label(535,651,303,Key(Interact)+(s.Ward > 0 ? " 护阵中" : " 护阵"+Cool(s.WardCooldown)),small,29);
            Label(840,651,390,s.Hint ?? "剩余3秒内长按契约键续约",small,29);
            Label(42,680,795,$"{Key(Jump)} 跳跃    {Key(Updraft)} 借风{Cool(caster.WindCooldown)}    {Key(Traverse)} 瞬移{Cool(s.BlinkCooldown)}",small,29);
            Label(840,680,390,Key(Pause)+" 暂停",small,29);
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
            if (Button(657,426,354,Key(Interact)+(world.AtQuay ? "   撤回门外" : "   回镇"))) Confirm();
        }
    }
}
