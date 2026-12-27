using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.MirrorHall;

namespace DnfPixel.MirrorTrace
{
    // A command survives newer commands, and a pact can be replaced in the same attempt.
    // Action is a local serial; Pact, Command, Pet and Attack are the original battle keys.
    internal readonly struct Origin
    {
        internal readonly string Skill;
        internal readonly long Action, Pact, Command, Pet;
        internal Origin(string skill, long action, long pact = 0, long command = 0, long pet = 0)
        { Skill = skill; Action = action; Pact = pact; Command = command; Pet = pet; }
    }

    public readonly struct TraceEvent
    {
        public readonly long Run, Action, Pact, Command, Pet, Attack;
        public readonly int Seat, Tick;
        public readonly string Actor, Skill, Segment, Target, Kind, Phase;
        public readonly float Amount, X, Y;
        internal TraceEvent(long run, int seat, int tick, Origin from, string actor, string kind,
            string phase, string segment, long pet, long attack, string target, float amount, float x, float y)
        {
            Run = run; Seat = seat; Tick = tick; Action = from.Action; Skill = from.Skill;
            Pact = from.Pact; Command = from.Command; Pet = pet; Attack = attack;
            Actor = actor; Kind = kind; Phase = phase; Segment = segment; Target = target;
            Amount = amount; X = x; Y = y;
        }
    }

    public readonly struct TraceFrame
    {
        public readonly int Tick, Facing, FirstEvent, EventCount;
        public readonly float X, Y, Hp, Mp;
        public readonly bool CanMove, Walking, Frozen;
        public readonly string Segment, Frame;
        internal TraceFrame(BattleSimulation room, int tick, bool move, SkillTimeline time, int first, int count)
        {
            Tick = tick; Facing = room.Facing; X = room.X; Y = room.Y; Hp = room.Hp; Mp = room.Mp;
            CanMove = move; Walking = room.Walking && move; Frozen = time?.IsFrozen == true;
            Segment = time?.SegmentId; Frame = time?.FrameName; FirstEvent = first; EventCount = count;
        }
    }

    public sealed class ReviewTrack
    {
        public long Run { get; }
        public int Seat { get; }
        public IReadOnlyList<TraceFrame> Frames { get; }
        public IReadOnlyList<TraceEvent> Events { get; }
        public IReadOnlyDictionary<int, MirrorFrame> Mirrors { get; }
        internal ReviewTrack(long run, int seat, List<TraceFrame> frames, List<TraceEvent> events,
            Dictionary<int, MirrorFrame> mirrors)
        {
            Run = run; Seat = seat; Frames = frames.AsReadOnly(); Events = events.AsReadOnly();
            Mirrors = new System.Collections.ObjectModel.ReadOnlyDictionary<int, MirrorFrame>(mirrors);
        }
    }
}
