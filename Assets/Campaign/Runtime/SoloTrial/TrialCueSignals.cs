namespace M4.SoloTrial
{
    // A visit can be revoked directly by ChapterRoute. Never expose a stale room.
    public sealed partial class TrialGate
    {
        internal int Marks => Active ? room.Marks : 0;
        internal int NextPulseIn => Active ? room.NextPulseIn : 0;
        internal int OpensIn => Active ? room.OpensIn : 0;
        internal int TicksLeft => Active ? room.TicksLeft : 0;
    }
}
