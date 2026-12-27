using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using M4.SoloTrial;

public static class FinaleProbe
{
    public static void Run(CombatConfig config, TrialRules rules, Cue[] cues)
    {
        var room = new TrialRoom(config,rules,cues);
        int samples = 0, signs = 0, rows = 0;
        for (ulong s=0; s<16; ++s)
        {
            bool entered = room.Enter("ENDGAME_TRIAL",TrialChecks.Fixture(),new HashSet<string>{"C4-04"},new CombatBuild(),Array.Empty<string>(),s);
            if (!entered) throw new Exception("entry gate");
            int sign = 1;
            for(int attempt=0;attempt<2;attempt++)
            {
                while (room.State == TrialState.Fighting)
                {
                    if (room.Step == 3) { sign = room.TargetY < 500 ? 1 : -1; signs |= sign == 1 ? 1 : 2; }
                    var phase = new FinalePhase(cues[room.Step],room.LocalTick,room.Marks,room.NextPulseIn,room.TicksLeft,-1);
                    if (phase.Frame < 0 || phase.Frame > 7 || phase.Row < 0 || phase.Row > 6) throw new Exception("atlas clipping");
                    if (room.Step==2 && phase.Impact != (room.LocalTick >= 180 && room.LocalTick%180 < 24)) throw new Exception("pulse frame");
                    if (room.Step<=1 && (room.OpensIn==0) != (phase.Frame>=6)) throw new Exception("early open");
                    if (room.VisualProgress < 0 || room.VisualProgress > 1 || room.Facing==0 || room.VisualJump<0) throw new Exception("hero data");
                    if ((room.Step==3 || room.Step==4) && phase.Row != 4+room.Marks) throw new Exception("wrong mirror");
                    rows |= 1 << phase.Row;
                    samples++;
                    room.Tick(attempt==0 && room.Step==2 ? default : TrialChecks.Script(room.Step,room.LocalTick+1,sign,"plain"));
                }
                if (attempt==0 && (room.Failure!="Defeated" || !room.Retry() || room.Elapsed!=0 || room.VisualHurt!=0)) throw new Exception("retry");
                if (attempt==1 && room.State!=TrialState.Cleared) throw new Exception("clear");
            }
            room.Leave();
        }
        if (rows!=127 || signs!=3) throw new Exception("coverage");
        Console.WriteLine("PASS: "+samples+" trial projections; 16 defeats, 16 retries and clear, all 7 live rows, both lanes");
    }
}
