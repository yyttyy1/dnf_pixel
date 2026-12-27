using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void ShowBoss4(BattleSimulation battle)
        {
            var boss = battle?.CourtKeeper;
            if (boss == null || !boss.IsAlive || !battle.RoomActive) return;
            bool good = battle.CourtCoreOpen;
            float remaining = boss.StateDurationMs - boss.StateMs;
            float fraction = 1f - boss.StateProgress;
            string hint;
            if (good)
                hint = (battle.CourtCounter ?? "晷轮停转") + "　·　核心外露，趁现在追击！";
            else if (battle.CourtEchoPending)
            {
                good = battle.CourtOnDial;
                remaining = battle.CourtEchoMs;
                fraction = remaining / (boss.Attacks[2].warningMs + 1200f);
                string dir = battle.CourtDialX < battle.CourtEchoX ? "左" : "右";
                hint = good ? "表盘点亮　·　站稳到回刻，把守晷人拉回原处！" :
                    "逆时回刻　·　离开金圈，穿亮口去" + dir + "侧青盘站定破防";
            }
            else if (boss.State == EnemyState.Staggered)
                hint = "晷轮倒转　·　下一招封墙，穿过缺口找青色表盘";
            else if (!boss.IsWarning) return;
            else if (boss.CurrentAttack.id == "court_arc")
                hint = "分昼弧　·　贴身绕背或 " + Key(InputActionId.Guard) + " 完美格挡可破防";
            else if (boss.CurrentAttack.id == "court_drain")
                hint = "漏刻汲能　·　离开落点，或用 " + Key(InputActionId.Break) + " 破势打断开核";
            else hint = "封时镜　·　亮口可穿，落墙后打碎屏障追击";

            Panel(198, 150, 884, 48);
            Label(216, 151, 718, hint, good ? small : body);
            Label(966, 151, 110, $"{remaining / 1000:0.00} 秒", small);
            var before = GUI.color;
            GUI.color = good ? Jade : Gold;
            GUI.DrawTexture(new Rect(198,194,884 * Mathf.Clamp01(fraction),4), Texture2D.whiteTexture);
            GUI.color = before;
        }
    }
}
