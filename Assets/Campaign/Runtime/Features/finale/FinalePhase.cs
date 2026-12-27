using System;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    // Pure projection. No second combat timer, collision tests, or consumption of trial events.
    internal readonly struct FinalePhase
    {
        internal readonly int Row, Frame;
        internal readonly bool Incoming, Impact;
        internal readonly float Charge;
        internal FinalePhase(Cue cue, int tick, int marks, int nextPulse, int ticksLeft, int ending)
        {
            Row = 0; Frame = tick / 10 % 8;
            Incoming = Impact = false;
            Charge = Math.Min(1f, (float)tick / cue.OpenTick);
            if (ending >= 0) { Row = 7; Frame = Math.Min(7, ending); return; }
            switch (cue.Kind)
            {
                case Mechanic.Beat:
                    Row = marks == 0 ? 0 : 1;
                    Frame = tick < cue.OpenTick ? tick * 6 / cue.OpenTick : 6 + (tick / 12 % 2);
                    break;
                case Mechanic.Drain:
                    Incoming = nextPulse > 0 && nextPulse <= ticksLeft;
                    int after = cue.PulseEvery - nextPulse;
                    Impact = tick >= cue.PulseEvery && after < 24;
                    Charge = Incoming ? (float)after / cue.PulseEvery : 0;
                    Row = Impact ? 3 : 2;
                    Frame = Impact ? after / 3 : Incoming ? Math.Min(7, 8 * after / cue.PulseEvery) : 0;
                    break;
                case Mechanic.Fold: Row = marks == 0 ? 4 : 5; break;
                case Mechanic.Core: Row = 6; break;
            }
        }
    }
}
