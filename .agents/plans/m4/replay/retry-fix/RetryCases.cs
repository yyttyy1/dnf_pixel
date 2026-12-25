using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace M4.Replay
{
    public static class RetryCases
    {
        static void Check(bool ok, string reason)
        {
            if (!ok) throw new InvalidOperationException(reason);
        }

        static CombatEvent[] Read(AdventureSession session)
        {
            var events = new List<CombatEvent>();
            while (session.TryDrainEvent(out var e)) events.Add(e);
            return events.ToArray();
        }

        public static void CheckPending(CombatConfig config, Tape tape, bool patched)
        {
            var trials = new Trials();
            var service = new ProgressionService(config, new MemoryStore());
            service.Profile.seed = tape.seed;
            var session = trials.Enter(service, tape.rooms[0]);
            var basic = new CombatCommand(basicAttack: true);
            session.Tick(basic);
            Check(session.LeaveDungeon(out _) && !session.RetryRoom(), "Inactive retry must fail");
            var pending = Read(session);
            Check(pending.Select(e => e.Type).SequenceEqual(new[] { CombatEventType.ActionStarted,
                CombatEventType.Swing }), "Inactive retry lost or reordered pending events");

            session = trials.Enter(service, tape.rooms[0]);
            session.Tick(basic);
            Check(session.RetryRoom(), "Active retry must succeed");
            var old = Read(session);
            Check(patched ? old.Length == 0 : old.SequenceEqual(pending), "Unexpected pending queue after retry");
            session.Tick(basic);
            Check(Read(session).SequenceEqual(pending), "New attack did not emit fresh events");
        }

        static CombatEvent[] Finish(CombatConfig config, Tape tape, bool attemptRetry)
        {
            var service = new ProgressionService(config, new MemoryStore());
            service.Profile.seed = tape.seed;
            var trials = new Trials();
            AdventureSession session = null;
            foreach (var room in tape.rooms)
            {
                session = trials.Enter(service, room);
                foreach (var command in room.Commands()) session.Tick(command);
                trials.CheckResult(session, service, room);
                if (!session.Completed) Check(session.LeaveDungeon(out _), "Cannot leave cleared room");
            }
            Check(session.Completed, "Expected a finished session");
            if (attemptRetry) Check(!session.RetryRoom(), "Completed retry must fail");
            return Read(session);
        }

        public static int CheckCompleted(CombatConfig config, Tape tape)
        {
            var expected = Finish(config, tape, false);
            Check(expected.Last().Type == CombatEventType.Victory && expected.SequenceEqual(Finish(config, tape, true)),
                "Failed retry lost or changed final-room events");
            return expected.Length;
        }
    }
}
