using DnfPixel.Combat;
using M4.SoloTrial;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void DrawFinaleHud()
        {
            var t = game.Trial;
            if (t.State == TrialState.Cleared)
            {
                Panel(299,42,682,86);
                Label(326,62,640,"断环散尽，暮铃镇传来了第一声晨钟。",title);
                Panel(321,574,638,68);
                Label(348,588,595,"六拍留痕    ·    " + (t.Elapsed * CombatFrameClock.TickMs / 1000f).ToString("0.00") +
                    " 秒    ·    生命 " + t.Hp.ToString("0.#") + "    ·    蓝量 " + t.Mp.ToString("0.#"),body);
                return;
            }
            if (t.State != TrialState.Fighting) return;
            var cue = CampaignTables.Cues[t.Step];
            // Identical projection to TrialFightHud, including its centered aspect fit.
            const float scale = 720f / BattleSimulation.Height;
            int X(int x) => Mathf.RoundToInt(640+(x-BattleSimulation.Width/2)*scale);
            int Y(int y) => Mathf.RoundToInt(360+(y-BattleSimulation.Height/2)*scale);
            int tx = X(t.TargetX), ty = Y(t.TargetY);
            var danger = new Color32(255,124,92,255);
            bool drain = cue.Kind == Mechanic.Drain;
            bool incoming = drain && t.NextPulseIn > 0 && t.NextPulseIn <= t.TicksLeft;
            if (incoming && t.NextPulseIn <= 60)
            {
                for (int side=-1; side<=1; side+=2)
                {
                    int y = Y(t.TargetY+32*side);
                    int span = 486 * t.NextPulseIn / 60;
                    TrialLine(8,y-1,1264,2,new Color(1,.44f,.25f,.55f));
                    TrialLine(tx-span-22,y-3,22,6,danger);
                    TrialLine(tx+span,y-3,22,6,danger);
                }
            }
            if (cue.Kind == Mechanic.Fold && t.Marks == 0)
            {
                int next = X(cue.FarX);
                int sign = tx < next ? 1 : -1;
                for (int offset = 48; offset < Mathf.Abs(next-tx)-28; offset += 16)
                    TrialLine(tx+sign*offset-3,ty,7,3,Gold);
                for (int j=0;j<5;++j) TrialLine(next-j*sign*4-2,ty-2*j,4,2+4*j,Gold);
                Label(next-42,ty+14,105,"下一镜",small);
            }
            // Completed marks drop down as well as changing hue.
            if (cue.Kind == Mechanic.Beat || cue.Kind == Mechanic.Fold)
            {
                for (int i=0; i<2; ++i)
                {
                    int x = tx-23+i*26;
                    int y = ty + (i<t.Marks ? 27 : 21);
                    TrialLine(x,y,20,12,Ink);
                    TrialLine(x+3,y+3,14,6,i<t.Marks ? Jade : Gold);
                }
            }
            int width = 358;
            float value = cue.Kind == Mechanic.Core ? t.BossHp/CampaignTables.Rules[0].BossHp :
                incoming ? 1f - (float)t.NextPulseIn / cue.PulseEvery :
                t.OpensIn > 0 ? (float)t.LocalTick/cue.OpenTick : (float)t.TicksLeft/cue.LastTick;
            TrialLine(461,181,width,6,Ink);
            TrialLine(461,181,Mathf.Max(1, Mathf.RoundToInt(width*value)),6,
                incoming ? (Color)danger : t.OpensIn>0 ? Gold : Jade);
        }
    }
}
