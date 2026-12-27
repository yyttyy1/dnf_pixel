using System;
using DnfPixel.Input;
using DnfPixel.LanternWalk;
using static DnfPixel.LanternWalk.LanternBeat;

class RouteProbe
{
    static void Check(bool ok, string name)
    {
        if (!ok) throw new InvalidOperationException(name);
    }
    static void Walk(LanternRoute r, int dx, int dy, int n, bool held=false)
    {
        for (int k=0; k<n; ++k) r.Step(dx,dy,false,held);
    }
    static void Tap(LanternRoute r) => r.Step(0,0,true,false);

    static void Both(LanternRoute r)
    {
        int d = r.FirstCopper ? -1 : 1;
        Walk(r,d,0,176);
        Check(r.CanLight && !r.InCombat, "first dock");
        Tap(r);
        Check(r.Aid == (r.FirstCopper ? LanternAid.SideLight : LanternAid.WindVane), "aid");
        Walk(r,-d,0,352);
        Check(r.CanLight && !r.InCombat && r.Flame==LanternState.Unlit, "second dock");
        Tap(r);
        Check(r.InCombat && r.Kite==LanternState.Burning && r.Copper==LanternState.Burning, "two lit");
    }

    static void Route(LanternOrder order)
    {
        var r = new LanternRoute(order);
        int d = r.FirstCopper ? -1 : 1;
        Walk(r,0,0,120*3600); // Idle for an hour of fixed ticks.
        Tap(r);
        Walk(r,-d,0,176);
        Tap(r);
        Check(!r.InCombat && r.CartX==320 && r.Aid==LanternAid.None, "wrong stand");
        Walk(r,0,-1,120);
        Walk(r,d,0,352);
        Tap(r);
        Check(r.Y==152 && r.CartX==320 && !r.CanLight, "out of range");
        Walk(r,-d,0,176);
        Walk(r,0,1,72);
        r.Step(0,0,true,true);
        Walk(r,d,0,176,true);
        r.Step(0,0,true,true);
        Check(r.CanLight && r.Aid==LanternAid.None, "held at first dock");
        Walk(r,0,1,12); Tap(r);
        Check(!r.CanLight && r.Aid==LanternAid.None, "exclusive radius");
        Walk(r,0,-1,12); r.Step(0,0,true,true);
        Walk(r,-d,0,352,true); r.Step(0,0,true,true);
        Check(r.CanLight && !r.InCombat, "no chain on held");
        Walk(r,0,0,1); Tap(r);
        Check(r.InCombat, "re-press");
        Check(!r.Resolve(1,2,Cleared) && !r.Resolve(1,1,(LanternBeat)64), "skip/unknown");
        Check(r.Resolve(1,1,Theft|Cleared) && r.InCombat && r.Flame==LanternState.Stolen, "missing fire");
        Check(!r.Resolve(1,1,Reclaim) && r.Resolve(1,2,Sealed) && r.Resolve(1,3,Reclaim|Cleared)
            && r.InCombat && r.Sealed && r.Flame==LanternState.Stolen, "sealed blocks chase");
        Check(r.Resolve(1,4,Fallen|Cleared|Uncovered) && r.Ending==LanternEnding.None, "death wins");
        Check(r.Retry() && !r.Retry() && r.Attempt==2 && !r.Sealed && r.Tick==0 && r.X==320 &&
            r.Copper==LanternState.Unlit && r.Kite==LanternState.Unlit && r.Aid==LanternAid.None, "retry");
        Both(r);
        Check(!r.Resolve(1,1,Cleared) && !r.Left, "late from previous attempt");
        r.Abort();
        Check(r.Left && r.Ending==LanternEnding.None && !r.Resolve(2,1,Cleared), "cancel");
    }

    static void Victory(LanternOrder order, LanternEnding ending, params LanternBeat[] beats)
    {
        var r = new LanternRoute(order);
        Both(r);
        for (int i=0;i<beats.Length;i++) Check(r.Resolve(1,i+1,beats[i]), "combat input");
        Check(r.Ending==ending && r.Stage==LanternStage.Raising && !r.Left, "victory");
        Check((r.FirstCopper?r.Copper:r.Kite)==LanternState.Burning, "first flame protected");
        int calls=0;
        bool Save(LanternEnding e) => e==ending && ++calls==2;
        Check(!r.Raise(false,false,Save) && !r.Raise(true,true,Save) && !r.Left, "write lock");
        Check(!r.Raise(true,true,Save) && !r.Raise(false,false,Save) && r.Raise(true,false,Save), "retry save");
        Check(!r.Raise(true,false,Save) && calls==2 && r.Left && r.Ending==ending, "one commit");
    }

    public static void Main()
    {
        Check(InputActionCatalog.Get(InputActionId.Interact).StringId=="world.interact", "interact id");
        foreach(var order in new[]{ LanternOrder.CopperFirst, LanternOrder.KiteFirst })
        {
            Route(order);
            Victory(order,LanternEnding.Guarded,None,None,Cleared);
            Victory(order,LanternEnding.Reclaimed,Theft,None,Reclaim|Theft|Sealed,Theft,Cleared);
            Victory(order,LanternEnding.Reclaimed,Theft|Reclaim,Cleared);
            Victory(order,LanternEnding.Uncovered,Theft,Sealed,None,Uncovered|Cleared);
            Console.WriteLine($"PASS {order}: walk, hold, retry, stale ticks, 3 endings, tied theft, save recovery");
        }
    }
}
