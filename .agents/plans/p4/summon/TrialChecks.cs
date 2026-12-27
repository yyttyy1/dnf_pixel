using System;
using DnfPixel.Adventure;
using Order = DnfPixel.Adventure.FamiliarTrial.Order;

class TrialChecks
{
    static void Require(bool ok, string why) { if (!ok) throw new Exception(why); }

    static FamiliarTrial Run(int fps, bool useShield, bool useMove, bool usePets)
    {
        var t = new FamiliarTrial();
        t.Issue(Order.Ember);
        for (int i=0; i<=61*fps && !t.Finished; i++)
        {
            if (usePets)
            {
                for (int p=0;p<3;p++) if (t.Team[p].Life <= 90) t.Issue((Order)p);
                if (t.Active >= 2) t.Issue(Order.Rally);
            }
            if (useShield && t.Wave && t.Warning > 0 && t.Warning <= 40) t.Issue(Order.Ward);
            int dir = useMove && !t.Wave && t.Warning > 0 && Math.Abs(t.LockX-t.Position)<130 ? (t.LockX>270 ? -1 : 1) : 0;
            t.Advance(1f/fps,dir);
            Require(t.Mana>=0 && t.Mana<=100 && t.Bond>=0 && t.Bond<=100,"resource bounds");
            Require(t.Position >= FamiliarTrial.Left && t.Position <= FamiliarTrial.Right,"position");
        }
        return t;
    }

    static void Main()
    {
        var t = new FamiliarTrial();
        string lastCue = "";
        t.Sound = cue => lastCue = cue;
        t.Advance(999,1);
        Require(t.Tick==0 && t.Hp==100,"no start before first pact");
        t.Issue(Order.Ember); t.Issue(Order.Mist); t.Issue(Order.Stone);
        Require(t.Active == 2 && t.Mana == 0,"no overspend");
        for (int i=0;i<120;i++) t.Advance(1f/60,0);
        Require(t.Boss < FamiliarTrial.KeeperLife && t.Team[0].Dealt>0 && t.Team[1].Dealt>0,"autonomous attacks");
        t.Issue(Order.Ember);
        Require(t.Mana == 14,"renew lock");
        t.Issue(Order.Ward);
        for (int i=0;i<120;i++) t.Advance(1f/60,0);
        Require(t.Hp==73 && !t.Shield && t.WardCD > 0, "early ward can miss");
        Require(lastCue == "Hurt" && !t.WaveImpact, "single target hit feedback");
        for (int i=0;i<396;i++) t.Advance(1f/60,0);
        Require(t.WaveImpact && t.LastDamage == 36,"third strike wave feedback");
        var defeat = Run(60,false,false,true);
        Require(defeat.Hp==0 && defeat.Finished && defeat.Boss>0,"standing still loses");
        var timeout = Run(60,true,true,false);
        Require(timeout.Tick==FamiliarTrial.Limit && timeout.Finished && timeout.Active==0 && timeout.Hp==100,"timeout and pact expiry");
        foreach (int fps in new[]{20,30,60,120,144})
        {
            var win = Run(fps,true,true,true);
            Require(win.State==FamiliarTrial.Stage.Won && win.Hp==100 && win.Rallies>0 && win.Blocks>0 && win.Dodges>0,"winnable at "+fps);
            Console.WriteLine("{0}fps: {1} ticks, {2} rallies, {3} blocks, {4} dodges",fps,win.Tick,win.Rallies,win.Blocks,win.Dodges);
            int tick=win.Tick;
            win.Advance(.2f,1); win.Issue(Order.Stone);
            Require(win.Tick==tick && win.Boss==0,"final freeze");
            win.Issue(Order.Retry);
            Require(win.Tick==0 && win.Hp==100 && win.Active==0 && win.WardCD==0 && win.Bond==0 && win.Rallies==0 && win.Mana==60 && win.Boss==FamiliarTrial.KeeperLife,"clean retry");
        }
        Console.WriteLine("trial checks passed");
    }
}
