using System;
using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // No audio dependency. Every living attacker gets a lane above the battlefield.
        // A warning keeps its lane during hit-stop; a cancelled cast drops it immediately.
        void ThreatStrip(BattleSimulation battle, int width)
        {
            int alive = 0;
            foreach (var enemy in battle.Enemies) if (enemy.IsAlive) alive++;
            if (alive == 0) return;
            int x = 45, lane = width/alive;
            foreach (var enemy in battle.Enemies)
            {
                if (!enemy.IsAlive) continue;
                Label(x,74,lane-12,$"{enemy.Definition.name}  {enemy.Health:0}",small,27);
                if (enemy.IsWarning && enemy.CurrentAttack != null)
                {
                    float left = Math.Max(0,enemy.StateDurationMs-enemy.StateMs);
                    string name = enemy.CurrentAttack.name;
                    if (battle.BellStep==GateBellStep.Quake && enemy.CurrentAttack.id=="gate_slam") name="断阶震";
                    string label = $"!  {name}   {Math.Ceiling(left/100)/10:0.0} 秒";
                    Label(x,99,lane-12,label,small,26);
                    int length = lane-18;
                    TrialLine(x,128,length,5,new Color32(92,80,91,255));
                    TrialLine(x,128,Math.Max(1,Mathf.RoundToInt(length*enemy.WarningProgress)),5,
                        left<=300 ? Ivory : Gold);
                }
                else if (battle.CourtEchoPending && enemy.Definition.id=="court_keeper")
                    Label(x,99,lane-12,$"!  逆时回刻   {Math.Ceiling(battle.CourtEchoMs/100)/10:0.0} 秒",small,26);
                else if (enemy.IsAttacking && enemy.CurrentAttack != null)
                    Label(x,99,lane-12,"出招  ·  "+enemy.CurrentAttack.name,small,26);
                else if (x==45 && infoUntil>Now && prefs!=null)
                    Label(x,99,lane-12,prefs.Message,small,26);
                else if (x==45 && prefs!=null && prefs.Mix.SfxGain==0)
                    Label(x,99,lane-12,"音效静音  ·  留意地面锁线",small,26);
                x+=lane;
            }
        }
    }
}
