using DnfPixel.Combat;
using DnfPixel.SummonTactics;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void RangeHud(RangeDrill r)
        {
            var b = r.Arena;
            string name = r.Mode == RangeMode.Relay ? "横线转火" : r.Mode == RangeMode.Cross ? "交叉落点" : "箭雨护送";
            string second = r.FirstFar == 0 ? "尚未命中远桩" : $"远桩首击 {r.FirstFar / 120f:0.00} 秒";
            string detail = r.Mode == RangeMode.Relay ? second : r.Mode == RangeMode.Cross ?
                $"换线命中 {r.ShiftHits} 次" : $"灯火 {RangeDrill.EscortLife - r.EscortLoss}    格挡 {r.Blocked} 箭";
            string score = $"有效伤害 {r.Damage:0.#}    命中 {r.Hits}    耗蓝 {r.Spent:0}    回蓝 {r.Recovered:0}    承伤 {r.OwnerLoss:0.#}";
            if (r.Done)
            {
                Panel(186,142,908,420);
                Label(226,161,821,name + (r.Passed ? "   /   练习达成" : "   /   再试一次"),title);
                Label(226,222,822,score);
                Label(226,275,822,$"{detail}    指令 {r.Commands}    伙伴击倒 {r.PetKills}    空等 {r.IdleTicks / 120f:0.00} 秒",small);
                string reason = r.Passed ? $"{r.QualifiedAt / 120f:0.00} 秒达到输出目标。可回道场换招，再比较表现。" :
                    r.EscortLoss >= RangeDrill.EscortLife ? "引路灯熄灭。站在灯与来箭之间防守，跳过的箭会射中灯。" :
                    b.Hp <= 0 ? "生命耗尽。面向右侧来箭格挡，或用护阵保护自己。" :
                    r.Near.IsAlive || r.FarDamage < RangeDrill.FarMark ? "先击倒近桩，再对远桩打出至少 72 点伤害。" :
                    !r.FinishedWindow ? "最后 2.5 秒再击中一次，完成收尾。" : "离开中线，和换位的目标站在同一条线上再出招。";
                Label(226,335,820,reason,body,76);
                if (Button(226,452,376,Key(Retry)+"   再练一次",!r.Passed))
                { game.Retry(); controls.Flush(); DrawStage(); return; }
                if (Button(655,452,383,Key(Interact)+"   返回暮铃镇",r.Passed)) Confirm();
                return;
            }
            Panel(22,18,1236,159);
            Label(45,27,980,$"三桩阵   /   {name}    {r.Time / 120f:0.00} / 10 秒    生命 {b.Hp:0}    蓝量 {b.Mp:0}",body);
            Label(45,68,1180,$"近桩剩 {r.Near.Health:0}    远桩 {r.FarDamage:0} / 72    {detail}    {score}",small);
            string tip = r.Mode == RangeMode.Relay ? "先击倒近桩，向右接近前移的远桩。" :
                r.Mode == RangeMode.Cross ? "上下移动离开中线，击中换位的桩。" :
                r.Warning ? $"右侧来箭！{r.VolleyIn / 120f:0.00} 秒   站在灯前，面向右侧按 {Key(game.Summoner ? Interact : Guard)} 防守。" :
                "跟随引路灯换线。站在灯的右边接箭，漏三箭灯灭。";
            Label(45,112,1065,tip,body);
            Label(925,112,310,r.FinishedWindow ? "收尾命中" : "末段 2.5 秒需再命中",small);
            if (Button(1037,31,184,"结束练习")) { game.Leave(); controls.Flush(); DrawStage(); return; }
            // The battle camera and HUD share the centered 16:9 safe area.
            int X(float pos) => Mathf.RoundToInt(640 + (pos - 597) * 720 / 672);
            int Y(float pos) => Mathf.RoundToInt(pos * 720 / 672);
            void Name(CombatEnemy post, string tag, int dx)
            {
                if (!post.IsAlive) return;
                int x = X(post.X) + dx, y = Y(post.Y) - 129;
                Panel(x,y,58,33); Label(x+7,y,50,tag,small,33);
            }
            Name(r.Near,"近桩",-46); Name(r.Far,"远桩",-12);
            if (r.Mode == RangeMode.Escort)
            {
                int y = Y(r.Lane);
                Panel(X(220)-88,y-19,87,38); Label(X(220)-82,y-19,80,"灯 " + (60-r.EscortLoss),body,38);
                if (r.Warning)
                {
                    GUI.color = new Color(1f,.65f,.12f,.22f);
                    GUI.DrawTexture(new Rect(X(244),y-34,X(900)-X(244),68), Texture2D.whiteTexture);
                    GUI.color = Color.white;
                    Label(X(905),y-20,206,"← 来箭",title);
                }
            }
            if (game.Summoner) { SummonBar(b.Summon); return; }
            Panel(22,624,1236,89);
            for (int i=0; i<3; ++i)
            {
                string id = r.Slot(i);
                string text = id == null ? "空槽" : config.Skill(id).name + (r.Cooldown(i)>0 ? $"   {r.Cooldown(i)/120f:0.0} 秒" : "");
                Label(45+i*398,626,390,Key(Campaign.Slots[i])+"   "+text,small);
            }
            Label(45,666,1170,$"{Key(BasicAttack)} 普攻      {Key(Chase)} 追斩      {Key(Break)} 破势      {Key(Guard)} 回风守      {Key(Jump)} 跳跃      {Key(Pause)} 暂停");
        }
    }
}
