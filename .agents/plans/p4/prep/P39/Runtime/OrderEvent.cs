namespace DnfPixel.SummonTactics
{
    // Read-only observation. A hit carries the target's footpoint; a miss reports the endpoint.
    public readonly struct OrderEvent
    {
        public readonly long RunId, CommandSequence, PetInstanceId, AttackSequence;
        public readonly int Tick, Facing;
        public readonly string SkillId, Phase, TargetId;
        public readonly float Amount, X, Y, FromX, FromY, ToX, ToY;
        public readonly bool Killed;

        internal OrderEvent(long run, int tick, OrderLeg leg, string phase, float amount = 0, long attack = 0,
            string target = null, float x = 0, float y = 0, bool killed = false)
        {
            RunId = run; Tick = tick; CommandSequence = leg.CommandSequence;
            PetInstanceId = leg.PetInstanceId; AttackSequence = attack;
            SkillId = leg.SkillId; Phase = phase; Amount = amount; TargetId = target; Killed = killed;
            FromX = leg.FromX; FromY = leg.FromY; ToX = leg.ToX; ToY = leg.ToY; Facing = leg.Facing;
            X = target == null ? ToX : x; Y = target == null ? ToY : y;
        }
    }
}
