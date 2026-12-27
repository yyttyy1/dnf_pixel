using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void ShowBoss4(BattleSimulation battle)
        {
            if (battle == null || !battle.RoomActive || !battle.EncounterId.StartsWith("C4-", System.StringComparison.Ordinal)) return;
            var boss = battle.CourtKeeper;
            if (boss == null || !boss.IsAlive) { ShowCourtPatrol(battle); return; }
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
                string dir = battle.CourtDialX < battle.X ? "左" : "右";
                if (System.Math.Abs(battle.CourtDialX - battle.X) <= 10) dir = "";
                if (System.Math.Abs(battle.CourtDialY - battle.Y) > 10) dir += battle.CourtDialY < battle.Y ? "上" : "下";
                hint = good ? "青盘已亮　·　站稳等回刻，别离开表盘" :
                    "逆时回刻　·　先离金圈，往" + dir + "走到青盘站稳";
            }
            else if (battle.CourtResult != CourtEchoResult.None)
            {
                string result = battle.CourtResult == CourtEchoResult.Struck ? "旧圈命中" :
                    battle.CourtResult == CourtEchoResult.Guarded ? "挡住回刻" : "已避回刻";
                hint = result + "，核心仍锁　·　汲能离圈或用 " + Tactics.Stop;
                if (!boss.IsWarning) { ShowCourtHint(hint); return; }
            }
            else if (boss.State == EnemyState.Staggered)
                hint = "晷轮倒转　·　下一招封墙，穿过缺口找青色表盘";
            else if (!boss.IsWarning) return;
            else if (boss.CurrentAttack.id == "court_arc")
                hint = "分昼弧　·　贴身绕背或迎面 " + Tactics.Counter + " 可破防";
            else if (boss.CurrentAttack.id == "court_drain")
                hint = "漏刻汲能　·　离开落点，或用 " + Tactics.Stop + " 开核";
            else hint = "封时镜　·　穿亮口，落墙后用 " + Tactics.Strike + " 破墙";

            ShowCourtHint(hint, good, remaining, fraction);
        }

        void ShowCourtPatrol(BattleSimulation battle)
        {
            CombatEnemy scribe = null, mirror = null;
            int count = 0;
            foreach (var enemy in battle.Enemies)
            {
                if (!enemy.IsAlive) continue;
                if (enemy.Definition.id == "court_scribe") scribe = enemy;
                if (enemy.Definition.id != "court_mirror") continue;
                count++;
                if (mirror == null || enemy.IsWarning && (!mirror.IsWarning || enemy.StateMs > mirror.StateMs)) mirror = enemy;
            }
            var gate = battle.CourtWall;
            if (battle.CourtShatterMs > 0 && count > 0)
                ShowCourtHint("穿口碎镜　·　正面可攻，仍要避开映月落点", true,
                    battle.CourtShatterMs, battle.CourtShatterMs / BattleSimulation.CourtShatterDuration);
            else if (gate != null && gate.Owner == scribe && !gate.Crossed)
            {
                string gap = gate.GapTop - BattleSimulation.Back < 32 ? "上" : "下";
                if (!gate.Active)
                    ShowCourtHint("复写吏封路　·　" + Tactics.Stop + " 或等落墙穿" + gap + "方亮口",
                        false, scribe.StateDurationMs - scribe.StateMs, 1 - scribe.StateProgress);
                else if (count > 0)
                    ShowCourtHint("穿过" + gap + "方亮口　·　" + (count > 1 ? "双镜" : "月镜影") + "正面会短暂失守");
                else ShowCourtHint("复写吏　·　穿" + gap + "方亮口，或用 " + Tactics.Strike + " 破墙");
            }
            else if (scribe != null && scribe.State == EnemyState.Staggered)
                ShowCourtHint("落笔中断　·　趁现在先清复写吏", true, scribe.StateDurationMs - scribe.StateMs, 1 - scribe.StateProgress);
            else if (mirror != null && mirror.IsWarning)
                ShowCourtHint("映月　·　离开脚下落点，绕到持镜真身背后", false,
                    mirror.StateDurationMs - mirror.StateMs, 1 - mirror.StateProgress);
            else if (mirror != null && count == 1 && !battle.CourtMirrorGuarded(mirror))
                ShowCourtHint("月镜影收招　·　正面可攻", true, mirror.StateDurationMs - mirror.StateMs, 1 - mirror.StateProgress);
            else if (count != 0) ShowCourtHint(scribe != null ? "先清复写吏，镜墙就会消失" : "月镜影　·　绕背或等收镜后再打正面");
        }

        void ShowCourtHint(string hint, bool good = false, float remaining = 0, float fraction = 0)
        {
            Panel(198, 150, 884, 48);
            Label(216, 151, 718, hint, good ? small : body);
            if (remaining <= 0) return;
            Label(966, 151, 110, $"{remaining / 1000:0.00} 秒", small);
            var before = GUI.color;
            GUI.color = good ? Jade : Gold;
            GUI.DrawTexture(new Rect(198,194,884 * Mathf.Clamp01(fraction),4), Texture2D.whiteTexture);
            GUI.color = before;
        }
    }
}
