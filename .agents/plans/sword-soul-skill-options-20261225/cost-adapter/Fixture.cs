using System;
using System.Linq;
using System.Collections.Generic;
using static CandidateReplay.CostAdapter;

namespace CandidateReplay
{
    // TEST ONLY. Synthetic room, balances and pairs; never used by the adapter as defaults.
    public static class Fixture
    {
        private static void Check(bool ok, string label)
        {
            if (!ok) throw new InvalidOperationException(label);
        }

        private static void Reject(CostAdapter actor, string id, Intent intent, Result expected)
        {
            var before = (actor.Mp, actor.ActiveId, actor.CooldownMs(id), actor.Starts(id));
            var actual = actor.TryStart(id, intent);
            Check(actual == expected && before == (actor.Mp, actor.ActiveId, actor.CooldownMs(id), actor.Starts(id)),
                  $"{id}/{intent}: expected unchanged {expected}, got {actual}");
        }

        private static void Invalid(Action attempt)
        {
            try { attempt(); }
            catch (ArgumentException) { return; }
            throw new InvalidOperationException("Invalid fixture accepted");
        }

        private static void Unexpected(EventBridge.Delivery d) =>
            throw new InvalidOperationException("Unexpected event: " + d.SkillId);

        private static object Exercise(Entry row, Entry peer, decimal cost, float seconds)
        {
            var id = row.id;
            var intent = id == "ss_flow_stance" ? Intent.EnterStance : id == "ss_li_gui" ? Intent.AttackChain :
                         id == "ss_kazan_field" ? Intent.PlaceField : Intent.Cast;
            float cd = seconds * 1000;
            var entries = new[] { row, peer };
            var pairs = new Dictionary<string, Binding> { [id] = new Binding(cost, seconds),
                                                         [peer.id] = new Binding(7, 0.5f) };
            CostAdapter Actor(decimal budget) => new CostAdapter(entries, budget, pairs);
            foreach (var partial in new[] { default(Binding), new Binding(null, seconds), new Binding(cost, null) })
            {
                var unbound = new CostAdapter(entries, cost, new Dictionary<string, Binding> { [id] = partial });
                Reject(unbound, id, intent, Result.UNBOUND);
                Check(!unbound.CooldownMs(id).HasValue && unbound.Starts(id) == 0, id + " implicit free cast");
            }
            Reject(new CostAdapter(entries, cost), id, intent, Result.UNBOUND);
            var poor = Actor(cost - 1);
            Reject(poor, id, intent, Result.INSUFFICIENT_MP);
            poor.Advance(cd, null, Unexpected);

            var a = Actor(2 * cost);
            foreach (Intent other in Enum.GetValues(typeof(Intent)))
                if (other != intent) Reject(a, id, other, Result.WRONG_INTENT);
            Check(a.TryStart(id, intent) == Result.STARTED && a.Starts(id) == 1 && a.CooldownMs(id) == cd &&
                  a.Mp == cost && a.ActiveId == id, id + " initial charge");
            Reject(a, id, intent, Result.COOLDOWN);
            Reject(a, peer.id, Intent.Cast, Result.BUSY);
            a.Advance(1, d => false, d => {});
            a.CancelCurrent();
            a.CancelCurrent();
            var cancelMs = a.CooldownMs(id);
            Check(a.ActiveId == null && cancelMs == cd - 1 && a.Mp == cost, id + " cancel");
            a.Advance(cd - 2, d => { Unexpected(d); return false; }, Unexpected);
            Check(a.CooldownMs(id) == 1, id + " early expiry");
            Reject(a, id, intent, Result.COOLDOWN);
            a.Advance(1, null, Unexpected);
            Check(a.TryStart(id, intent) == Result.STARTED && a.Starts(id) == 2 && a.Mp == 0, id + " expiry");
            a.Retry();
            a.Advance(cd, d => { Unexpected(d); return false; }, Unexpected);
            Check(a.Mp == 2 * cost && a.ActiveId == null && a.CooldownMs(id) == 0, id + " retry");
            Check(a.TryStart(id, intent) == Result.STARTED && a.Starts(id) == 3, id + " generation");
            var events = new List<string>();
            void Record(EventBridge.Delivery d)
            {
                Check(d.SkillId == row.sourceId && d.Cast == 3 && a.Mp == cost, id + " callback");
                events.Add($"{d.SegmentIndex}/{d.Index}/{d.Source.type}");
            }
            a.Advance(cd - 1, d => { Record(d); return true; }, Record);
            var afterHits = a.CooldownMs(id);
            Check(a.ActiveId == null && a.Mp == cost && a.Starts(id) == 3, id + " extra charge");
            Reject(a, id, intent, Result.COOLDOWN);

            var b = Actor(cost + 7);
            Check(b.TryStart(id, intent) == Result.STARTED, id + " before disable");
            b.SetEnabled(id, false);
            Check(b.ActiveId == null && b.Mp == 7 && b.CooldownMs(id) == cd, id + " disabled in flight");
            Reject(b, id, intent, Result.DISABLED);
            Check(b.TryStart(peer.id, Intent.Cast) == Result.STARTED && b.Mp == 0 &&
                  b.CooldownMs(peer.id) == 500, id + " independent peer");
            b.SetEnabled(id, true);
            Reject(b, id, intent, Result.COOLDOWN);
            b.SetEnabled(id, false);
            b.Advance(1, null, d => Check(d.SkillId == peer.sourceId, id + " leaked event"));
            Check(b.ActiveId == peer.id && b.CooldownMs(peer.id) == 499 && b.CooldownMs(id) == cd - 1,
                  id + " stale cooldown");
            b.Retry();
            Reject(b, id, intent, Result.DISABLED);
            b.SetEnabled(id, true);
            Check(b.TryStart(id, intent) == Result.STARTED && b.Mp == 7, id + " re-enable");

            // Explicit zero CD isolates a timeline refusal from a cooldown refusal.
            pairs[id] = new Binding(cost, 0);
            var fast = Actor(2 * cost);
            Check(fast.TryStart(id, intent) == Result.STARTED, id + " zero CD");
            Reject(fast, id, intent, Result.BUSY);
            pairs[id] = new Binding(0, 0);
            var free = Actor(0);
            Check(free.TryStart(id, intent) == Result.STARTED && free.Mp == 0 && free.CooldownMs(id) == 0,
                  id + " explicit zero");
            return new { id, intent = intent.ToString(), peer = peer.id, cancelMs, afterHits,
                         starts = a.Starts(id), remainingMp = a.Mp, events };
        }

        public static object Run(Entry[] rows, decimal fixtureMp, float fixtureSeconds)
        {
            var actor = new CostAdapter(rows, fixtureMp);
            var support = rows.Where(r => r.batch == "D").Select(r => r.id).ToArray();
            foreach (string id in support)
                foreach (Intent intent in Enum.GetValues(typeof(Intent))) Reject(actor, id, intent, Result.SUPPORT_ONLY);
            foreach (string id in new[] { rows[0].sourceId, "ss_not_in_catalog" })
                Check(actor.TryStart(id, Intent.Cast) == Result.UNKNOWN_ID, id);
            foreach (string id in new[] { rows[0].sourceId, support[0] })
                Invalid(() => new CostAdapter(rows, fixtureMp, new Dictionary<string, Binding> { [id] = new Binding(0,0) }));
            foreach (float cd in new[] { -1f, float.NaN, float.PositiveInfinity, float.MaxValue })
                Invalid(() => new Binding(0, cd));
            Invalid(() => new Binding(-1, 0));
            var peers = rows.Where(r => r.batch == "A" && r.type == "action").Take(2).ToArray();
            var tests = rows.Where(r => r.batch != "D").Select(r =>
                Exercise(r, peers.First(p => p.id != r.id), fixtureMp, fixtureSeconds)).ToArray();
            return new { fixtureOnly = true, fixtureMp, fixtureSeconds, support, tests };
        }
    }
}
