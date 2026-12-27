using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.MistCrossing;

public static class VoyageChecks
{
    static byte[] west, east;
    static int assertions;
    static void Check(bool ok, string reason)
    {
        assertions++;
        if (!ok) throw new Exception(reason);
    }
    static MistVoyage New() => new MistVoyage(west,east,true);
    static void Press(MistVoyage v, bool cancel = false)
    {
        v.Input(false,false);
        v.Input(!cancel,!cancel,cancel);
        if (!cancel) v.Input(true,true); // a stale down while held
        v.Input(false,false);
    }
    static int Reachable(MistVoyage v)
    {
        var q = new Queue<int>();
        var seen = new HashSet<int>();
        void Discover(int i)
        {
            if (!v.Open(i%640,i/640) || !seen.Add(i)) return;
            q.Enqueue(i);
        }
        Discover((int)v.X + (int)v.Y*640);
        while (q.Count != 0)
        {
            int i = q.Dequeue();
            Discover(i+1); Discover(i-1); Discover(i-640); Discover(i+640);
        }
        Check(seen.Contains(320 + 296*640),"cannot walk home");
        int open = 0;
        for (int i=0; i<640*360; i++) if (v.Open(i%640,i/640)) open++;
        Check(open == seen.Count,"disconnected segment");
        return open;
    }
    static void Landing(MistVoyage v, int dx)
    {
        v.Move(dx,0); v.Move(0,-56);
        Check(v.Nearby() == (dx < 0 ? MistSite.Cable : MistSite.Reed),"wrong shore");
        Press(v);
        Check(v.Phase == MistPhase.Confirm && v.Route == Route.None,"auto-confirmed");
        Check(!v.Move(-dx,56),"moved under prompt");
    }
    static void Run(int dx, int withdraw)
    {
        var route = dx < 0 ? Route.Cable : Route.Reed;
        var signal = dx < 0 ? Signal.ShortFlash : Signal.LongLight;
        var other = dx > 0 ? Signal.ShortFlash : Signal.LongLight;
        using var v = New();
        v.Input(true,true);
        Check(v.Phase == MistPhase.Walk && v.Nearby() == MistSite.None,"held on arrival");
        v.Move(0,-220); Check(v.Y == 228,"cut across water"); v.Move(0,20);
        Landing(v,-dx); Press(v,true);
        v.Move(0,56); v.Move(dx,0);
        if (withdraw == 0)
        {
            v.Move(0,16); Check(v.Nearby() == MistSite.None,"inclusive radius");
            v.Move(0,1); Press(v); Press(v);
            Check(v.Exit == Exit.Quay && v.Attempt == 0,"early return"); return;
        }
        Landing(v,dx); Press(v);
        Check(v.Phase == MistPhase.Crew && v.Route == route && v.Attempt == 1,"first encounter");
        Check(!v.ResolvePilot(1,true) && !v.ResolveCrew(1,route,true,other),"forged result");
        Check(v.ResolveCrew(1,route,false,Signal.None),"crew loss");
        Press(v); Check(v.Attempt == 2 && v.Route == route,"crew retry");
        Check(!v.ResolveCrew(1,route,true,signal),"stale win");
        Check(v.ResolveCrew(2,route,true,signal) && v.Signal == signal,"crew win");
        Check(!v.Open(320-dx,192) && !v.Open(320,80),"route leak");
        var unlit = Reachable(v);
        v.Move(0,-48); v.Move(-dx,0); v.Move(0,-100);
        Check(v.Y == 124 && v.Nearby() == MistSite.Lamp,"skipped lamp");
        Press(v); Check(v.LampTested && !v.Fighting,"auto-boarded");
        var lit = Reachable(v);
        v.Move(0,-44); Press(v);
        Check(v.Prompt == MistSite.Board && v.Phase == MistPhase.Confirm,"board without prompt");
        if (withdraw == 1)
        {
            Press(v,true); v.Move(0,64); v.Move(dx,0); v.Move(0,104); v.Move(-dx,0); v.Move(0,48);
            Check(v.Nearby() == MistSite.Quay,"return from lamp"); Press(v); Press(v);
        }
        else
        {
            Press(v); Check(v.Phase == MistPhase.Pilot && v.Attempt == 3,"boss");
            Check(v.ResolvePilot(3,false),"pilot loss");
            Press(v); Check(v.Phase == MistPhase.Pilot && v.Signal == signal && v.Attempt == 4,"pilot retry");
            Check(!v.ResolvePilot(3,true) && v.ResolvePilot(4,true),"pilot resolve");
            Press(v,true); Press(v); Check(v.Phase == MistPhase.Record && v.Exit == Exit.None,"unsafe exit");
            v.Recorded(); Press(v);
            Console.WriteLine(route+" connected pixels: after crew="+unlit+", tested="+lit);
        }
        Check(v.Exit == Exit.Quay && v.Route == Route.None && v.Signal == Signal.None && !v.LampTested,"trip leaked");
        v.Input(true,false); Check(!v.ResolvePilot(v.Attempt,true) && !v.Move(1,1),"re-entry");
    }
    public static void Verify(string dir)
    {
        west = File.ReadAllBytes(Path.Combine(dir,"mist-west.bytes"));
        east = File.ReadAllBytes(Path.Combine(dir,"mist-east.bytes"));
        Console.WriteLine("Before crew connected pixels: "+Reachable(New()));
        for (int w=0; w<3; w++) { Run(-176,w); Run(176,w); }
        Check(!MistVoyage.InReach(9,9,20,20,(x,y) => !(x==10 && y==9)),"corner");
        Check(!MistVoyage.InReach(20.5,9.9,14,10,(x,y) => x!=17),"one-pixel wall");
        Check(MistVoyage.InReach(20.5,9.9,14,10,(x,y) => true),"open line");
        var live = New();
        Check(new MistVoyage(east,west,true).Exit == Exit.Town,"swapped masks");
        Check(new MistVoyage(west,east,false).Exit == Exit.Town,"missing art");
        Check(new MistVoyage(null,east,true).Exit == Exit.Town,"missing mask");
        west[144+640*192] = 0;
        Check(New().Exit == Exit.Town && live.Open(144,192),"corruption or aliasing");
        Console.WriteLine("PASS voyage checks="+assertions);
    }
}
