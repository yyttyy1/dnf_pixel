using System;
using DnfPixel.Combat;
using M4.SoloTrial;

namespace DnfPixel.Expedition
{
    public enum RaidCreditKind { Beat, Interrupt, Swap, Save, Block, Flank, CoreDamage }

    // Only the host emits these. Step is the source phase, including a hit on its last tick.
    // For sparse snapshots retain seat totals; never infer awards by replaying this array.
    [Serializable]
    public struct RaidCredit
    {
        public int Seat, Step;
        public RaidCreditKind Kind;
        public float Amount;
    }

    // Only player intent crosses into the host. Ward = Interact down; InteractHeld = rescue.
    public readonly struct RaidPress
    {
        public readonly CombatCommand Combat;
        public readonly bool InteractHeld;
        public RaidPress(CombatCommand combat, bool interactHeld = false)
        { Combat = combat; InteractHeld = interactHeld; }
    }

    // Detached host snapshot. All times are 120 Hz ticks; positions are battle foot coordinates
    // (1194 x 672, positive Y down), not UI pixels. Seat indices and Step are zero based.
    [Serializable]
    public sealed class RaidFrame
    {
        public TrialState State;                 // Fighting, Failed or Cleared
        public string Name, Failure;             // null unless Failed: Defeated or Expired:Beat/Drain/Fold/Core
        public int Step, Elapsed, LocalTick, OpenTick, LastTick, Marks; // inclusive window; Marks 0..2
        public int TargetX, TargetY;             // boss / solo current mirror; duo mirror = each Seat.PadX/Y
        public float BossHp, MaxBossHp;
        public int PulseIn, LaneY, LockedSeat;   // PulseIn 0 = none; LockedSeat -1 = not locked yet
        public int Hold, HoldRequired, RescueRequired; // continuous, resets on interruption
        public int ExtraTicks;                   // already included in LastTick (rescue grace or core)
        public bool Flank;                       // both alive, within range and on opposite sides
        public RaidSeat[] Seats;                 // never null, 1 or 2; roster order, independent of host
        public RaidCredit[] Events;              // detached credits on this exact Elapsed tick
    }

    [Serializable]
    public sealed class RaidSeat
    {
        public string Job, Feedback;             // swordsman / summoner; transient cue, null if none
        public float X, Y, Hp, Mp, MaxHp, MaxMp, InterruptCost;
        public string FormId, FormSegment;
        public float FormProgress, LiftCooldownMs, ArcCooldownMs;
        public int LiftContacts, ArcContacts;
        public int Facing, InterruptCooldown, Bond, FoxLife, OwlLife, StoneLife;
        public int BasicReach, InterruptReach;   // forward limits including target radius, |dy| <= 32
        public int PadX, PadY;                    // Fold only; duo assigned pad ±50 X, ±28 Y
        public bool Lit, Marked, Airborne;        // grounded occupancy / personal mark / airborne
        public int Rescue;                       // progress on fallen seat (Hp == 0), ally holds Interact ±66/40
        public int Beats, Interrupts, Swaps, Saves, Blocks, Flanks;
        public float CoreDamage;                 // actual HP removed in 留痕 only, capped at remaining HP
    }
}
