using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static bool ReadyToInterrupt(BattleSimulation b) => b.Mp >= 25 &&
            (b.Summon == null ? b.BreakCooldownMs <= 0 : b.Summon.OwlCooldown == 0);

        void ShowMineCart(BattleSimulation battle)
        {
            CombatEnemy rush = null;
            int guards = 0;
            foreach (var foe in battle.Enemies)
            {
                if (!foe.IsAlive || foe.Definition.id != "mine_shield") continue;
                guards++;
                if (foe.IsWarning || foe.IsAttacking) rush = foe;
            }
            var focus = battle.MinePriority;
            string route = battle.EncounterId == "C2-03" ? (battle.EncounterBranch == "C2-A" ? "上道岔" : "下道岔") : "矿车道";
            string move;
            if (rush != null && !rush.AttackResolved && Mathf.Abs(battle.Y - rush.TargetY) <= rush.CurrentAttack.rangeDepth/2 + 12 &&
                (battle.X - rush.X) * rush.Facing >= -rush.Radius && (battle.X - rush.TargetX) * rush.Facing <= rush.Radius)
                move = (rush.TargetY < (BattleSimulation.Back + BattleSimulation.Front)/2 ? "往下" : "往上") + "让开冲锋线";
            else if (battle.MineSlinger != null)
                move = guards == 0 ? "只剩运石手 · 贴近截断抛石" : "绕到盾后 · 先打 1 号运石手";
            else if (focus != null) move = battle.MineShieldRaised(focus) ? "转火 1 号 · 趁它背对你出手" : "转火 1 号 · 收盾时可正面追击";
            else if (ReadyToInterrupt(battle))
                move = $"正面举盾 · 面向它用 {Tactics.Stop}，或绕背";
            else move = "正面举盾 · 引它冲过头再回身追击";
            // Leave both ends clear for the combo and guard notices in ReportHud.
            Panel(198,149,884,64);
            Label(218,158,850,$"{route}   {guards} 面盾    {move}", body,42);
        }

        // FightHud coordinates (1280x720). The map at right stays readable when a fighter's
        // feet are under the skill strip. All animation phases come from the 120 Hz snapshot.
        void ShowBoss2(BattleSimulation battle)
        {
            if (battle == null || !battle.RoomActive) return;
            var boss = battle.MineForeman;
            if (boss == null || !boss.IsAlive)
            {
                if (battle.EncounterId == "C2-01" || battle.EncounterId == "C2-02" || battle.EncounterId == "C2-03")
                    ShowMineCart(battle);
                return;
            }
            Color old = GUI.color;
            Color hot = new Color32(255, 113, 75, 255);
            float advance = boss.StateProgress;
            float seconds = (boss.StateDurationMs-boss.StateMs)/1000;
            float px = Screen.height / (64f * stage.orthographicSize * GUI.matrix.m00);
            const float back = BattleSimulation.Back, front = BattleSimulation.Front;
            float Floor(float y) => 360 + (y - BattleSimulation.Height / 2) * px;
            float Mini(float y) => 157 + (y - back) * 52 / (front - back);
            float Across(float x) => 640 + (x - BattleSimulation.Width / 2) * px;

            void Mark(float x, float y, float w, float h, Color ink)
            {
                GUI.color = ink;
                GUI.DrawTexture(new Rect(x, y, w, h), Texture2D.whiteTexture);
            }
            void Rail(float from, float to, bool hazard)
            {
                if (to <= from) return;
                Color c = hazard ? hot : Jade;
                float y = Floor(from), end = Floor(to);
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
            string track = battle.MineInnerVent ? "内轨" : "外轨";
            bool warning = battle.MineVenting && battle.MineVentResponse == MineResponse.None;
            if (warning)
            {
                float lo = Mathf.Clamp(boss.TargetY - BattleSimulation.MineCoolRadius, back, front);
                float hi = Mathf.Clamp(boss.TargetY + BattleSimulation.MineCoolRadius, back, front);
                Rail(back, lo, !battle.MineInnerVent);
                Rail(lo, hi, battle.MineInnerVent);
                Rail(hi, front, !battle.MineInnerVent);
                int exit = battle.MineExitDirection;
                bar = exit == 0 ? Jade : hot;
                if (exit != 0)
                {
                    // The two chevrons point at a reachable safe rail, even at either depth limit.
                    float x = Across(battle.X) + (battle.X < boss.X ? -45 : 45);
                    float y = Floor(battle.Y) - 17;
                    void Arrows(Color color, float edge)
                    {
                        for (int j = 0; j < 2; j++)
                        for (int i = -4; i <= 4; i++)
                        {
                            float row = y + exit * (j * 13 - Mathf.Abs(i) * 2);
                            Mark(x + i*2 - 3 - edge,row - 1 - edge,6 + 2*edge,4 + 2*edge,color);
                        }
                    }
                    Arrows(Ink,2);
                    Arrows(Jade,0);
                }
                string move = exit == 0 ? "已在安全轨" : exit < 0 ? "上移避险" : "下移避险";
                bool ready = battle.Summon == null ? battle.GuardCooldownMs <= 0 : battle.Summon.WardCooldown == 0;
                string counter = ready ? $" / 迎面 {Tactics.Counter}" : "";
                hint = $"{track}泄压 {(boss.IsWarning ? seconds : 0):0.0} 秒 · {move}   叉纹上 {Key(InputActionId.Jump)} 跳起{counter}可反震";
                progress = boss.IsWarning ? advance : 1;
            }
            else if (battle.MineExposed)
            {
                string reward = battle.MineCounterExposure
                    ? (battle.MineVentResponse == MineResponse.Jumped ? "起跳反震" : game.Summoner ? "精拦反震" : "精挡反震") + " · 炉心熄火"
                    : "铜栓崩断 · 护链已毁";
                hint = $"{reward}   趁机追击！余 {seconds:0.0} 秒";
                bar = Jade;
                progress = 1-advance;
            }
            else if (battle.MineHammerStopped)
            {
                hint = "截锤成功 · " + (boss.Phase == 2 ? "本轮不再泄压，趁机追击" :
                    battle.MinePinPresent ? "铜栓还在，下次引锤后侧移" : "趁机追击");
                bar = Jade;
                progress = 1-advance;
            }
            else if (battle.MineVentResponse != MineResponse.None && (battle.MineVenting || boss.State == EnemyState.Recovering))
            {
                hint = track + "泄压 · " + (battle.MineVentResponse switch {
                    MineResponse.Escaped => "避开泄压 · 炉心仍在运转",
                    MineResponse.Blocked => $"已挡住 · 临近喷发迎面 {Tactics.Counter} 可反震",
                    MineResponse.BackTurned => "背对督工受击 · 转身迎锤再挡",
                    MineResponse.Scalded => "被蒸汽灼伤 · 下次沿绿箭头换轨",
                    MineResponse.Jumped => "跳过冲击 · 蒸汽倒灌",
                    _ => game.Summoner ? "迎面精拦 · 蒸汽倒灌" : "迎面精挡 · 蒸汽倒灌"
                });
                bar = battle.MineVentResponse == MineResponse.BackTurned || battle.MineVentResponse == MineResponse.Scalded ? hot : Jade;
            }
            else if (battle.MinePinPresent)
            {
                float x = Across(BattleSimulation.MinePinX);
                float y = Floor(battle.MinePinY);
                bar = battle.MinePinLocked ? Jade : Gold;
                Mark(x - 31, y-2, 12, 4, bar); Mark(x + 19, y-2, 12, 4, bar);
                Mark(1074, Mini(battle.MinePinY)-2, 150, 4, bar);
                Mark(1074, Mini(boss.Y)-1, 150, 2, hot);
                string pin = battle.MinePinY < 500 ? "上道岔" : "下道岔";
                hint = pin + " · " + (battle.MinePinLocked ? (boss.IsWarning ? "铜栓已锁定 · 立即移出锤圈断链！" : "落锤砸栓")
                    : boss.IsWarning ? "落锤偏离铜栓 · 移出红圈后再引锤"
                    : "站到金色铜栓旁，引督工举锤再侧移");
                progress = boss.WarningProgress;
            }
            else if (boss.Phase == 2)
            {
                hint = boss.IsWarning && ReadyToInterrupt(battle) && seconds > .35f
                    ? $"炉心过载 · 用 {Tactics.Stop} 截锤可阻止泄压"
                    : "炉心过载 · 让开锤圈，落锤后内外轨交替泄压";
                progress = boss.WarningProgress;
            }
            else hint = "护链已毁 · 留意督工的落锤，贴身打断他的蓄力";
            if (warning || (battle.MinePinPresent && !battle.MineHammerStopped))
            {
                Mark(1065, Mini(battle.Y)-4, 169, 8, Ink);
                Mark(1068, Mini(battle.Y)-2, 163, 4, Color.white);
            }
            if (progress > 0) Mark(45, 207, 979 * Mathf.Clamp01(progress), 4, bar);
            GUI.color = Color.white;
            Label(45, 159, 1005, hint, body, 45);
            GUI.color = old;
        }
    }
}
