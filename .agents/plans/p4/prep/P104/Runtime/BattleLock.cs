using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.P102;
using DnfPixel.P71;

namespace DnfPixel.P104
{
    // Disposable local rehearsal. Neither the caller's StoneState nor an inventory writer is retained.
    public sealed class BattleLock
    {
        public const bool Authorized = false;
        public const int Hz = StoneDesk.Hz, SwitchTicks = StoneDesk.SwitchTicks;
        public const int TickQ = 3000 / Hz; // P53 uses 1/3 ms, including absolute hitstop.

        public sealed record Item(string Instance, string Kind);
        public sealed record Row(Item Left, Item Middle, Item Right);
        public sealed record Book(string Player, string Character, string Job, long Revision, Row A, Row B);
        public sealed record Source(string Run, int Seat, string Player, string Character, int Cast,
            string Skill, string Carrier, int Preset, Row Slots);
        public sealed record Ticket(Source Origin, string Segment, int Event, string Target);
        public sealed record Due(long AtQ, int StopQ, Ticket Id);
        public sealed record Hit(long AtQ, Ticket Id);
        public sealed record Timer(string Skill, long LeftQ, long FrozenQ);
        public sealed record SeatFrame(Book Locked, int Active, int Remaining, long Sequence,
            int Casts, int Mp, long BusyQ, Timer[] Cooldowns);
        public sealed record Frame(string Run, long Tick, SeatFrame[] Seats, Due[] Pending, Hit[] History);

        sealed class Seat
        {
            public readonly Book Locked;
            public int Active, Remaining, Casts, Mp = 100;
            public long Sequence, BusyQ;
            public readonly SortedDictionary<string, Timer> Timers = new(StringComparer.Ordinal);
            public Seat(Book locked, int active) { Locked = locked; Active = active; }
            public Row Equipped => Active == 0 ? Locked.A : Locked.B;
            public SeatFrame Capture() => new(Locked, Active, Remaining, Sequence, Casts, Mp, BusyQ, Timers.Values.ToArray());
        }

        readonly string run;
        readonly Seat[] seats;
        readonly List<Due> pending = new();
        readonly List<Hit> history = new();
        readonly HashSet<Ticket> settled = new();
        long tick;
        bool closed;

        static Seat Freeze(StoneState state)
        {
            if (state == null || !state.Locked || string.IsNullOrWhiteSpace(state.Player) ||
                string.IsNullOrWhiteSpace(state.Character) || state.Revision < 0 || state.Inventory == null ||
                state.Pool == null || (uint)state.Active >= StoneDesk.PresetCount ||
                state.Presets?.Length != StoneDesk.PresetCount)
                throw new ArgumentException("Expected locked sample state");

            // SkillOf groups the first two P71 kinds by index, so order matters as well as membership.
            var allowed = StoneDesk.Rehearse(state.Job).Inventory.Select(x => x.StoneId).Distinct().ToArray();
            if (!state.Pool.SequenceEqual(allowed))
                throw new ArgumentException("Outside the P71 sample pool");
            var items = new Dictionary<string, Item>(StringComparer.Ordinal);
            foreach (var item in state.Inventory)
            {
                if (string.IsNullOrWhiteSpace(item.InstanceId) || !allowed.Contains(item.StoneId))
                    throw new ArgumentException("Invalid sample item");
                items.Add(item.InstanceId, new Item(item.InstanceId, item.StoneId));
            }
            Row ReadRow(string[] ids)
            {
                if (ids?.Length != StoneDesk.Width) throw new ArgumentException("Expected three slots");
                var skills = new HashSet<string>(StringComparer.Ordinal);
                Item Read(string id)
                {
                    if (id == null) return null;
                    var skill = state.SkillOf(id);
                    if (!items.TryGetValue(id, out var item) || string.IsNullOrEmpty(skill) || !skills.Add(skill))
                        throw new ArgumentException("Missing or conflicting slot");
                    return item;
                }
                return new Row(Read(ids[0]), Read(ids[1]), Read(ids[2]));
            }
            return new Seat(new Book(state.Player, state.Character, state.Job, state.Revision,
                ReadRow(state.Presets[0]), ReadRow(state.Presets[1])), state.Active);
        }

        BattleLock(string run, Seat[] seats) { this.run = run; this.seats = seats; }

        public static BattleLock Open(string runId, StoneState first, StoneState second = null, bool samples = false)
        {
            if (!samples) throw new InvalidOperationException("Sample mode is off");
            if (string.IsNullOrWhiteSpace(runId) || (second != null && first?.Player == second.Player))
                throw new ArgumentException("Expected a run and distinct players");
            var rows = second == null ? new[] { Freeze(first) } : new[] { Freeze(first), Freeze(second) };
            return new BattleLock(runId, rows);
        }

        void EnsureOpen()
        {
            if (closed) throw new InvalidOperationException("Run is closed or superseded");
        }

        public int Active(int seat) { EnsureOpen(); return seats[seat].Active; }
        public int Remaining(int seat) { EnsureOpen(); return seats[seat].Remaining; }

        // A denied key press is consumed too. It must not become an accepted switch on replay.
        string Accept(int seat, long sequence, out Seat row)
        {
            EnsureOpen();
            row = null;
            if ((uint)seat >= seats.Length) return "seat";
            row = seats[seat];
            if (sequence <= row.Sequence) return "stale";
            row.Sequence = sequence;
            return row.BusyQ > 0 ? "busy" : "ok";
        }

        public string TrySwitch(int seat, int preset, long sequence)
        {
            string result = Accept(seat, sequence, out var row);
            if (result != "ok") return result;
            if ((uint)preset >= StoneDesk.PresetCount) return "preset";
            if (row.Active == preset) return "same";
            if (row.Remaining > 0) return "cooling";
            row.Active = preset;
            row.Remaining = SwitchTicks;
            return "ok";
        }

        // Host test fixture only. The replay injects the original timeline's intervals, never damage.
        internal sealed record Pulse(int AtQ, int StopQ, string Segment, int Event, string[] Targets);
        internal sealed record Sample(string Skill, string Carrier, int Cost, int CooldownQ, int FreeQ, Pulse[] Pulses);

        internal string Cast(int seat, long sequence, Sample move)
        {
            string result = Accept(seat, sequence, out var row);
            if (result != "ok") return result;
            if (move == null || string.IsNullOrWhiteSpace(move.Skill) || string.IsNullOrWhiteSpace(move.Carrier) ||
                move.Cost < 0 || move.CooldownQ <= 0 || move.FreeQ <= 0 || move.Pulses == null) return "invalid";
            if (row.Timers.ContainsKey(move.Skill) || pending.Any(x => x.Id.Origin.Seat == seat &&
                x.Id.Origin.Skill == move.Skill)) return "skill_cd";
            if (row.Mp < move.Cost) return "mp";

            var src = new Source(run, seat, row.Locked.Player, row.Locked.Character, checked(row.Casts + 1),
                move.Skill, move.Carrier, row.Active, row.Equipped);
            var batch = new List<Due>();
            var events = new HashSet<(string, int)>();
            long next = 1;
            foreach (var pulse in move.Pulses)
            {
                if (pulse == null || pulse.AtQ < next || pulse.StopQ < 0 || pulse.Event < 0 ||
                    string.IsNullOrWhiteSpace(pulse.Segment) || !events.Add((pulse.Segment, pulse.Event)) ||
                    pulse.Targets == null || pulse.Targets.Any(string.IsNullOrWhiteSpace) ||
                    pulse.Targets.Distinct().Count() != pulse.Targets.Length) return "invalid";
                next = (long)pulse.AtQ + pulse.StopQ;
                // A multi-target hit stops its source clock once, regardless of the number of contacts.
                int stop = pulse.StopQ;
                foreach (var target in pulse.Targets)
                {
                    var key = new Ticket(src, pulse.Segment, pulse.Event, target);
                    batch.Add(new Due(checked(tick * TickQ + pulse.AtQ), stop, key));
                    stop = 0;
                }
            }
            row.Mp -= move.Cost;
            row.Casts++;
            row.BusyQ = move.FreeQ;
            row.Timers.Add(move.Skill, new Timer(move.Skill, move.CooldownQ, 0));
            pending.AddRange(batch);
            return "ok";
        }

        void Elapse(long q)
        {
            foreach (var row in seats)
            {
                row.BusyQ = Math.Max(0, row.BusyQ - q);
                foreach (var timer in row.Timers.Values.ToArray())
                {
                    long left = timer.LeftQ - Math.Max(0, q - timer.FrozenQ);
                    if (left <= 0) row.Timers.Remove(timer.Skill);
                    else row.Timers[timer.Skill] = new Timer(timer.Skill, left, Math.Max(0, timer.FrozenQ - q));
                }
            }
        }

        public void Advance(int ticks)
        {
            EnsureOpen();
            if (ticks < 0) throw new ArgumentOutOfRangeException(nameof(ticks));
            long from = tick * TickQ, to = checked((tick + ticks) * TickQ);
            foreach (var due in pending.Where(x => x.AtQ <= to).OrderBy(x => x.AtQ)
                .ThenBy(x => x.Id.Origin.Seat).ThenBy(x => x.Id.Origin.Cast))
            {
                Elapse(due.AtQ - from);
                from = due.AtQ;
                var origin = due.Id.Origin;
                if (!settled.Add(due.Id)) throw new InvalidOperationException("Duplicate host ticket");
                history.Add(new Hit(due.AtQ, due.Id));
                var timers = seats[origin.Seat].Timers;
                if (due.StopQ > 0 && timers.TryGetValue(origin.Skill, out var timer))
                    timers[origin.Skill] = timer with { FrozenQ = due.StopQ };
            }
            pending.RemoveAll(x => x.AtQ <= to);
            Elapse(to - from);
            foreach (var row in seats) row.Remaining = Math.Max(0, row.Remaining - ticks);
            tick += ticks;
        }

        public Frame Capture()
        {
            EnsureOpen();
            return new Frame(run, tick, seats.Select(row => row.Capture()).ToArray(), pending.ToArray(), history.ToArray());
        }

        // Only a matching current checkpoint can take over. No event callback runs during reconstruction.
        public BattleLock Resume(Frame checkpoint)
        {
            EnsureOpen();
            if (checkpoint == null || checkpoint.Run != run || checkpoint.Tick != tick ||
                checkpoint.Seats?.Length != seats.Length || checkpoint.Pending == null || checkpoint.History == null ||
                !pending.SequenceEqual(checkpoint.Pending) || !history.SequenceEqual(checkpoint.History))
                throw new InvalidOperationException("Stale room or changed event stream");
            var restored = new Seat[seats.Length];
            for (int i = 0; i < seats.Length; ++i)
            {
                var saved = checkpoint.Seats[i];
                var current = seats[i].Capture();
                if (saved?.Cooldowns == null || current != (saved with { Cooldowns = current.Cooldowns }) ||
                    !current.Cooldowns.SequenceEqual(saved.Cooldowns))
                    throw new InvalidOperationException("Changed roster, presets or resources");
                var row = new Seat(saved.Locked, saved.Active) { Remaining = saved.Remaining, Mp = saved.Mp,
                    Sequence = saved.Sequence, Casts = saved.Casts, BusyQ = saved.BusyQ };
                foreach (var timer in saved.Cooldowns) row.Timers.Add(timer.Skill, timer);
                restored[i] = row;
            }
            var next = new BattleLock(run, restored) { tick = checkpoint.Tick };
            next.pending.AddRange(checkpoint.Pending);
            next.history.AddRange(checkpoint.History);
            foreach (var hit in next.history) next.settled.Add(hit.Id);
            Close();
            return next;
        }

        public void Close()
        {
            closed = true;
            pending.Clear();
            history.Clear();
            settled.Clear();
        }
    }
}
