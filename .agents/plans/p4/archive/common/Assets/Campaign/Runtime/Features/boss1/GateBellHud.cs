using DnfPixel.Combat;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly Color GateHeat = new Color32(255, 127, 88, 255);
        static int BellScreenX(float x) => Mathf.RoundToInt(640 + (x - BattleSimulation.Width / 2) * (720f / BattleSimulation.Height));
        static int BellScreenY(float y) => Mathf.RoundToInt(y * (720f / BattleSimulation.Height));

        partial void ShowBoss1(BattleSimulation battle)
        {
            if (battle == null || battle.EncounterId != "C1-04" || !battle.RoomActive) return;
            var e = battle.Enemies[0];
            if (!e.IsAlive) return;
            string titleText, instruction;
            Color accent;
            switch (battle.BellStep)
            {
                case GateBellStep.Lure:
                    accent = Mathf.Abs(battle.Y - battle.BellY) <= BattleSimulation.BellLaneHalf ? Jade : Gold;
                    titleText = "引钟";
                    instruction = accent == Jade ? "站稳！等红线锁定再上下闪开" :
                        (battle.Y > battle.BellY ? "往上" : "往下") + "走到金线，引守门人对准悬铃";
                    BellTarget(battle, accent, true);
                    break;
                case GateBellStep.Locked:
                    if (!e.IsWarning && !e.IsAttacking) return;
                    accent = GateHeat;
                    titleText = "锁线";
                    instruction = battle.BellAligned ? "已对准悬铃！上下闪开，等它撞铃倒地" :
                        "上下闪开冲锋，提防落锤追震";
                    BellTarget(battle, battle.BellAligned ? Jade : Gold, false);
                    break;
                case GateBellStep.Quake:
                    if (!e.IsWarning && !e.IsAttacking) return;
                    accent = GateHeat;
                    titleText = "断阶震";
                    instruction = e.IsAttacking ? "砸击落下" : battle.BellTimerMs < 380 ?
                        "现在按 " + Key(Jump) + " 跳过地震！" : "横移离开裂缝和锤圈，或等落锤起跳";
                    BellFault(battle, e);
                    break;
                case GateBellStep.Exposed:
                    if (e.State != EnemyState.Staggered) return;
                    accent = Jade;
                    titleText = "震倒";
                    instruction = battle.Summon != null ? "回蓝 25，靠近手击或发令！" : "回蓝 25，追斩就绪！靠近后普攻接 " + Key(Chase) + " 追斩";
                    break;
                default:
                    if (battle.BellPreview && !e.IsWarning && !e.IsAttacking)
                    {
                        accent = Gold;
                        titleText = "悬铃";
                        instruction = "半血时走到金线，引守门人撞铃";
                        BellTarget(battle, accent, true);
                        break;
                    }
                    if (!e.IsWarning) return;
                    accent = Gold;
                    titleText = "守门人";
                    instruction = e.CurrentAttack.wallStun ? "引向边墙再上下闪开，听听墙后的动静" :
                        battle.Summon != null ? (e.IsInterruptible ? "上下走出冲锋线，或按 " + Key(Break) + " 截令" : "离开锤圈，或用星隙移避开") :
                        e.IsInterruptible ? "上下走出冲锋线，或贴身按 " + Key(Break) + " 破势打断" :
                        "离开锤圈，或面朝守门人按 " + Key(Guard) + " 格挡";
                    break;
            }

            Panel(214, 154, 852, 54);
            TrialLine(214,154,7,54,accent);
            Label(239,159,140,titleText,body);
            Label(371,159,606,instruction,body);
            if (battle.BellStep == GateBellStep.Lure || e.IsWarning || battle.BellStep == GateBellStep.Exposed)
            {
                float ms = battle.BellStep == GateBellStep.None ? e.StateDurationMs - e.StateMs : battle.BellTimerMs;
                Label(984,159,78,$"{Mathf.CeilToInt(ms / 100f) / 10f:0.0}秒",small);
            }
        }

        static void BellTarget(BattleSimulation b, Color color, bool aiming)
        {
            int x = BellScreenX(b.BellX), y = BellScreenY(b.BellY);
            if (aiming)
            {
                int top = BellScreenY(b.BellY - BattleSimulation.BellLaneHalf);
                int bottom = BellScreenY(Mathf.Min(BattleSimulation.Front, b.BellY + BattleSimulation.BellLaneHalf));
                int left = BellScreenX(BattleSimulation.Left), right = BellScreenX(BattleSimulation.Right);
                TrialLine(left, top, right-left, bottom-top, new Color(color.r,color.g,color.b,.12f));
                for (int i=left; i<right-14; i+=28)
                {
                    TrialLine(i,y-2,16,6,Ink);
                    TrialLine(i,y,16,2,color);
                }
            }

            // A small, outlined brass bell, anchored on the actual collision plane.
            TrialLine(x-3,y-72,6,34,Ink);
            TrialLine(x-1,y-72,2,34,color);
            TrialLine(x-10,y-43,20,28,Ink);
            TrialLine(x-14,y-38,28,23,Ink);
            TrialLine(x-18,y-23,36,11,Ink);
            TrialLine(x-5,y-15,10,10,Ink);
            TrialLine(x-6,y-40,12,22,color);
            TrialLine(x-11,y-34,22,16,color);
            TrialLine(x-15,y-20,30,5,color);
            TrialLine(x-2,y-12,4,4,color);
            TrialLine(x-7,y-33,4,10,Ivory);
            TrialLine(x-19,y-2,38,6,Ink);
            TrialLine(x-16,y,32,2,color);
        }

        static void BellFault(BattleSimulation b, CombatEnemy e)
        {
            int left = BellScreenX(b.BellFissureX - BattleSimulation.BellFissureHalf);
            int right = BellScreenX(b.BellFissureX + BattleSimulation.BellFissureHalf);
            int top = BellScreenY(BattleSimulation.Back);
            int bottom = BellScreenY(BattleSimulation.Front);
            Color edge = e.IsAttacking ? Ivory : GateHeat;
            TrialLine(left,top,right-left,bottom-top,new Color(1,.26f,.12f,e.IsAttacking ? .5f : .17f));
            int charge = Mathf.RoundToInt((bottom-top) * (e.IsAttacking ? 1 : e.WarningProgress));
            for (int side=0; side<2; ++side)
            {
                int x = side == 0 ? left : right-7;
                TrialLine(x,top,7,bottom-top,Ink);
                TrialLine(x+2,top,3,charge,edge);
            }
            for (int y=top+4; y<=bottom-10; y+=18)
            {
                TrialLine(left+8,y,10,5,edge);
                TrialLine(right-18,y,10,5,edge);
            }
        }
    }
}
