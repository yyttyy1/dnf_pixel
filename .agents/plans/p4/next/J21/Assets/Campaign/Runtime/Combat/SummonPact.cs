using System;
using System.Threading;

namespace DnfPixel.Combat
{
    [Flags]
    public enum SummonHold { None = 0, Attack = 1, Fox = 2, Owl = 4, Stone = 8 }

    // One event per accepted command / resolved attack, never per collider or visual frame.
    public readonly struct SummonEvent
    {
        public readonly long RunId, CommandSequence, PetInstanceId, AttackSequence;
        public readonly string Kind, Outcome;
        public readonly float Amount;

        internal SummonEvent(long run, long command, long pet, long attack, string kind, string outcome, float amount)
        {
            RunId = run; CommandSequence = command; PetInstanceId = pet; AttackSequence = attack;
            Kind = kind; Outcome = outcome; Amount = amount;
        }
    }

    public readonly struct SummonBonus
    {
        public readonly int Mp, RefundMs, InterceptPercent;
        public SummonBonus(int mp, int refundMs, int interceptPercent)
        { Mp = mp; RefundMs = refundMs; InterceptPercent = interceptPercent; }
    }

    // A room owns the contract, its input history and the equipment observer. Nothing is saved.
    public sealed class SummonPact
    {
        public const int Duration = 13 * 120, Renewal = 3 * 120, Confirm = 36;
        public const int WardTime = 108, PerfectTime = 18, WardRest = 600;
        public const int BlinkTime = 26, BlinkRest = 384, FoxRest = 480, OwlRest = 960;
        static long nextRun;
        public long RunId { get; } = Interlocked.Increment(ref nextRun);
        internal readonly Func<SummonEvent, bool, SummonBonus> Gear;
        internal long Sequence, NextPet, WardSequence;
        internal bool WardConsumed;
        internal readonly int[] Remaining = new int[3], Attack = new int[3];
        internal readonly long[] Instance = new long[3], Strike = new long[3];
        readonly int[] holdAge = new int[4];
        internal int Hand, Cast, Age, HintTime;
        internal float FromX, FromY, ToX, ToY;
        public int Bond { get; internal set; }
        public int Burst { get; internal set; }
        public int Ward { get; internal set; }
        public int WardCooldown { get; internal set; }
        public int FoxCooldown { get; internal set; }
        public int OwlCooldown { get; internal set; }
        public int StoneCooldown { get; internal set; }
        public int Blink { get; internal set; }
        public int BlinkCooldown { get; internal set; }
        public bool Phased => Blink > 14 && Blink <= 21;
        public string Hint { get; private set; }
        public int Life(int slot) => Remaining[slot];
        public bool IsActive(int slot) => Life(slot) > 0;
        public int Active => (IsActive(0) ? 1 : 0) + (IsActive(1) ? 1 : 0) + (IsActive(2) ? 1 : 0);

        internal SummonPact(Func<long, Func<SummonEvent, bool, SummonBonus>> factory)
        { Gear = factory?.Invoke(RunId); }

        internal void Notice(string message) { Hint = message; HintTime = 140; }

        // Only a new edge arms a long press. Merely restoring focus while held cannot issue one.
        internal bool Read(int slot, bool down, SummonHold held, bool canHold, out bool confirmed)
        {
            confirmed = false;
            if (down)
            {
                holdAge[slot] = 0;
                if (!canHold) return true;
                holdAge[slot] = 1;
            }
            if (holdAge[slot] == 0) return false;
            bool release = ((int)held & (1 << slot)) == 0;
            if (!release && !down) holdAge[slot]++;
            if (!release && holdAge[slot] < Confirm) return false;
            confirmed = !release;
            holdAge[slot] = 0;
            return true;
        }

        internal void CancelHolds() => Array.Clear(holdAge, 0, holdAge.Length);

        internal void Dismiss()
        {
            CancelHolds();
            Array.Clear(Remaining, 0, Remaining.Length);
            Array.Clear(Attack, 0, Attack.Length);
            Bond = Burst = Ward = Blink = Hand = Cast = HintTime = 0;
            Hint = null;
        }

        internal void AgeOneTick()
        {
            Age++;
            if (HintTime > 0 && --HintTime == 0) Hint = null;
            if (Hand > 0) Hand--;
            if (Cast > 0) Cast--;
            if (Ward > 0) Ward--;
            if (WardCooldown > 0) WardCooldown--;
            if (FoxCooldown > 0) FoxCooldown--;
            if (OwlCooldown > 0) OwlCooldown--;
            if (StoneCooldown > 0) StoneCooldown--;
            if (Blink > 0) Blink--;
            if (BlinkCooldown > 0) BlinkCooldown--;
            if (Burst > 0) Burst--;
            for (int i = 0; i < 3; ++i)
            {
                if (Attack[i] > 0) Attack[i]--;
                if (Remaining[i] > 0 && --Remaining[i] == 0)
                {
                    // Never turn the release of a lapsed renewal into a new purchase.
                    holdAge[i + 1] = 0;
                    Attack[i] = 0;
                }
            }
        }
    }
}
