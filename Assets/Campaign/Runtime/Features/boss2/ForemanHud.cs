using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // FightHud coordinates (1280x720). The map at right stays readable when a fighter's
        // feet are under the skill strip. All animation phases come from the 120 Hz snapshot.
        void ShowBoss2(BattleSimulation battle)
        {
            var boss = battle?.MineForeman;
            if (boss == null || !boss.IsAlive || !battle.RoomActive) return;
            Color old = GUI.color;
            Color hot = new Color32(255, 113, 75, 255);
            bool vent = battle.MineVenting;
            float advance = boss.StateProgress;
            float px = Screen.height / (64f * stage.orthographicSize * GUI.matrix.m00);
            const float back = BattleSimulation.Back, front = BattleSimulation.Front;
            float Floor(float y) => 360 + (y - BattleSimulation.Height / 2) * px;
            float Mini(float y) => 157 + (y - back) * 52 / (front - back);

            void Mark(float x, float y, float w, float h, Color ink)
            {
                GUI.color = ink;
                GUI.DrawTexture(new Rect(x, y, w, h), Texture2D.whiteTexture);
            }
            void Rail(float from, float to, bool hazard)
            {
                if (to <= from) return;
                Color c = hazard ? hot : Jade;
                float y = Floor(from), end = Mathf.Min(Floor(to), 596);
                Mark(1074, Mini(from), 151, Mini(to)-Mini(from), c * new Color(1,1,1,.72f));
                if (end <= y) return;
                float left = 640 + (BattleSimulation.Left - BattleSimulation.Width/2) * px;
                float width = 1280 - 2*left;
                c.a = hazard ? (boss.IsWarning ? .10f + .16f*advance : .45f) : .08f;
                Mark(left, y, width, end-y, c);
                c.a = .90f;
                Mark(left, y, width, 2, c);
                Mark(left, end - 2, width, 2, c);
                // Crosses vs pairs of rails distinguish the active lanes without hue.
                if (!hazard || end-y < 10) return;
                for (float x = left + 22; x < left + width; x += 55)
                {
                    float mid = (y + end) * .5f;
                    Mark(x - 4, mid-4, 3, 3, c); Mark(x + 2, mid-4, 3, 3, c);
                    Mark(x - 1, mid-1, 3, 3, c);
                    Mark(x - 4, mid+2, 3, 3, c); Mark(x + 2, mid+2, 3, 3, c);
                }
            }

            Panel(22,149,1236,68);
            string hint;
            Color bar = Gold;
            float progress = 0;
            if (vent)
            {
                float lo = Mathf.Clamp(boss.TargetY - BattleSimulation.MineCoolRadius, back, front);
                float hi = Mathf.Clamp(boss.TargetY + BattleSimulation.MineCoolRadius, back, front);
                Rail(back, lo, !battle.MineInnerVent);
                Rail(lo, hi, battle.MineInnerVent);
                Rail(hi, front, !battle.MineInnerVent);
                string move = battle.MineInnerVent ? "离开锤痕" : "回到锤痕";
                hint = boss.IsWarning
                    ? $"泄压  {((boss.StateDurationMs-boss.StateMs)/1000):0.0} 秒 · {move}避开叉纹，或在热轨上 {Key(InputActionId.Jump)} 跳起 / {Key(InputActionId.Guard)} 精挡反震"
                    : "蒸汽喷发 · 当心灼伤";
                progress = boss.IsWarning ? advance : 1;
                bar = battle.MineVentHits(battle.Y) ? hot : Jade;
            }
            else if (battle.MineExposed)
            {
                string reward = battle.MineCounterExposure ? "反震成功 · 炉心熄火" : "铜栓崩断 · 护链已毁";
                hint = $"{reward}   趁机追击！余 {((boss.StateDurationMs-boss.StateMs)/1000):0.0} 秒";
                bar = Jade;
                progress = 1-advance;
            }
            else if (battle.MinePinPresent)
            {
                float x = 640 + (BattleSimulation.MinePinX - BattleSimulation.Width/2) * px;
                float y = Floor(battle.MinePinY);
                bar = battle.MinePinLocked ? Jade : Gold;
                Mark(x - 31, y-2, 12, 4, bar); Mark(x + 19, y-2, 12, 4, bar);
                Mark(1074, Mini(battle.MinePinY)-2, 150, 4, bar);
                Mark(1074, Mini(boss.Y)-1, 150, 2, hot);
                string pin = battle.MinePinY < 500 ? "上轨" : "下轨";
                hint = battle.MinePinLocked ? "铜栓已锁定 · 立即侧移让锤砸断铜链！"
                    : boss.IsWarning ? $"落锤偏离铜栓 · {Key(InputActionId.Break)} 破势或移出红圈"
                    : $"{pin}有铜栓 · 把督工引到金标旁，等他举锤再侧移";
                progress = boss.WarningProgress;
            }
            else if (boss.Phase == 2)
            {
                hint = $"炉心过载 · 落锤后交替封锁内外轨，{Key(InputActionId.Break)} 破势可提前中止落锤";
                progress = boss.WarningProgress;
            }
            else hint = "护链已毁 · 留意督工的落锤，贴身打断他的蓄力";
            Mark(1065, Mini(battle.Y)-4, 169, 8, Ink);
            Mark(1068, Mini(battle.Y)-2, 163, 4, Color.white);
            if (progress > 0) Mark(45, 207, 979 * Mathf.Clamp01(progress), 4, bar);
            GUI.color = Color.white;
            Label(45, 159, 1005, hint, body, 45);
            GUI.color = old;
        }
    }
}
