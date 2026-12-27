using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        J02 trace;
        partial void TraceStart()
        {
            trace = new J02(game,id,"natural",way);
            RescueProbe.Capture(game,config,id,way,path,operations);
        }
        partial void TraceBefore(CombatCommand c) => trace.Before(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D :
            c.Break ? InputKey.S : c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);
        partial void TraceAfter() => trace.After();
        partial void TraceSignal(CombatEvent e) => trace?.Signal(e);
        partial void TraceEnd()
        {
            trace.Finish(game,"victory");
            trace = null;
        }
    }
}
