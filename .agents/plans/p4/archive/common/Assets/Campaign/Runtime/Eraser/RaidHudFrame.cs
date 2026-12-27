using System.Collections.Generic;

namespace DnfPixel.Expedition
{
    // The adapter copies one host sample. Presentation never advances a timer or consumes input.
    public enum RaidHudLink { Offline, Online, Joining, Reconnecting, Release, Closed }
    public enum RaidHudOutcome { Fighting, Failed, Cleared }

    public sealed class RaidHudKeys
    {
        public string Attack = "X", Chase = "A", Break = "S", Guard = "D", Interact = "Z", Retry = "R", Jump = "C";
        public string Up = "↑", Down = "↓", Left = "←", Right = "→";
    }

    public sealed class RaidHudMember
    {
        public bool Summoner, Lit, Marked, Airborne;
        public float X, Y, Hp, MaxHp, Mp, MaxMp, Cost, CoreDamage;
        public int Facing, PadX, PadY, Rescue, Beats, Interrupts, Swaps, Saves, Bond, Cooldown;
        public int Blocks, Flanks, BasicReach, InterruptReach, FoxLife, OwlLife, StoneLife;
        public string Feedback;
        public string Job => Summoner ? "召唤师" : "剑士";
        public bool Down => Hp <= 0;
    }

    public sealed class RaidHudFrame
    {
        public RaidHudKeys Keys;
        public RaidHudMember[] Seats;
        public int Seat, Step, Elapsed, LocalTick, OpenTick, LastTick, Marks, TargetX, TargetY;
        public int PulseIn, LaneY, LockedSeat, Hold, HoldRequired, RescueRequired, ExtraTicks;
        public float BossHp, MaxBossHp;
        public bool Flank;
        public string Failure;
        public RaidHudOutcome State;
        public RaidHudLink Link;
        public int HostSeat;
        public bool IsHost => Seat == HostSeat;
        public int ReconnectMs, RttMs = -1;
        public RaidHudMember Player => Seats[Seat];
        public RaidHudMember Mate => Seats.Length == 2 ? Seats[1-Seat] : null;
    }

    // Top-left destination in screen pixels. Sprite source in top-left atlas pixels.
    // A colour is packed as 0xRRGGBBAA. One command stream feeds both IMGUI and the offline proof.
    public enum RaidHudKind { Block, Text, Sprite }
    public struct RaidHudCommand
    {
        public RaidHudKind Kind;
        public string Value;
        public int X, Y, Width, Height, Size, SourceX, SourceY, SourceW, SourceH;
        public bool Flip, Bold;
        public uint Color;
    }

    public sealed class RaidHudCanvas
    {
        public readonly List<RaidHudCommand> Commands = new List<RaidHudCommand>(192);
    }
}
