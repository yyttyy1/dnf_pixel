using System;
using System.IO;
using System.Linq;
using System.Threading;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Expedition.QuayCommand;

sealed partial class Replay
{
    void Live(ExpeditionSeat host, ExpeditionSeat guest, ExpeditionLedger book)
    {
        var H = host.Link; var G = guest.Link;
        var room = host.Authority;
        var before = profiles.Select(p => ProfileCodec.Encode(p.Profile)).ToArray();
        var edges = new int[2];
        void Wait(Func<bool> ok, string label) => Pump(H, G, ok, label);
        void Sync(int count, string label)
        {
            Wait(() => room.Accepted == count, label);
            long min = host.View.Quay.Revision;
            Wait(() => guest.View?.Quay.Revision >= min && !G.WaitingRelease && !H.WaitingRelease, label);
        }
        foreach (var action in new[] { Ready, NearRing, ConfirmRing, Loaded, Arrived, NearGate, Open })
        {
            int next = room.Accepted + 2;
            trace.Observe(h, "travel", action.ToString(), true, host.Send(action) && guest.Send(action), "J28:ExpeditionSeat.Send");
            Sync(next, action.ToString());
        }
        string run = H.RunId;
        int Key(ExpeditionSeat seat, int i)
        {
            var view = seat.View;
            int bits = ExpeditionIntent.Encode(RaidPilot.Next(view.Battle, i), view.Slots);
            int mask = bits & ~(edges[i] & ExpeditionIntent.Taps);
            edges[i] = bits;
            return mask;
        }
        void Drop(string stage)
        {
            G.Interrupt();
            Wait(() => H.Reconnecting, stage);
            trace.Observe(g, stage, "reconnect", true, guest.View == null && G.Reconnect(), "J28:ExpeditionSeat.View");
            Wait(() => G.Joined && H.Joined && !G.WaitingRelease && !H.WaitingRelease, stage);
            int target = room.Accepted + 1;
            trace.Observe(g, stage, "arrived", true, G.RunId == run && H.RunId == run && guest.Send(Arrived), "P19:ExpeditionSession.Online");
            Sync(target, stage);
        }
        using (Block(Journal))
        {
            for (int n = 0; n < 6000 && room.Party.Phase == QuayPhase.Battle && !room.JournalBlocked; ++n)
            {
                G.Advance(1d / 120, Key(guest, g));
                H.Advance(1d / 120, Key(host, h));
                if ((n & 63) == 0) Thread.Sleep(1);
            }
            trace.Observe(h, "battle", "terminal", TrialState.Cleared, room.Frame.State, "P13:EraserRaid.Step");
            Drop("pre-commit");
            trace.Observe(h, "pre-commit", "nothing-published", true, room.JournalBlocked &&
                host.View.Receipt == null && guest.View.Receipt == null && room.Party.Phase == QuayPhase.Battle, Commit);
        }
        Wait(() => guest.View?.Receipt != null && host.View.Receipt != null, "commit after unlock");
        string ticket = guest.View.Receipt;
        Drop("pre-claim");
        trace.Observe(g, "pre-claim", "same-ticket", true, ticket == guest.View.Receipt &&
            book.Pending(run, owners[g]) == ticket && book.Pending(run, owners[h]) == host.View.Receipt, Pending);
        trace.Observe(g, "pre-claim", "wrong-seat", ExpeditionClaim.Rejected,
            guest.View.Claim(G, profiles[h], owners[h]), "J29:ExpeditionView.Claim");
        trace.Observe(g, "pre-claim", "wrong-ack", false,
            guest.View.Confirm(G, profiles[g], ExpeditionClaim.FirstWin), Confirm);
        var own = host.View.Claim(H, profiles[h], owners[h], room);
        trace.Observe(h, "claim", "host", ExpeditionClaim.FirstWin, own, Resume);
        int ack = room.Accepted + 1;
        trace.Observe(h, "claim", "host-confirm", true, host.View.Confirm(H, profiles[h], own), Confirm);
        Sync(ack, "host ack");
        trace.Observe(g, "claim", "guest", ExpeditionClaim.FirstWin, guest.View.Claim(G, profiles[g], owners[g]), Resume);
        string saved = Disk(g);
        Drop("pre-ack");
        var reloaded = Reload(g);
        var repeat = guest.View.Claim(G, reloaded, owners[g]);
        trace.Observe(g, "pre-ack", "retransmit", ExpeditionClaim.AlreadyCompleted, repeat, Resume);
        trace.Observe(g, "pre-ack", "committed-once", true, guest.View.Receipt == ticket && Disk(g) == saved &&
            !book.Undelivered(owners[h]).Any() && book.Undelivered(owners[g]).Single() == ticket, Pending);
        ack = room.Accepted + 1;
        trace.Observe(g, "ack", "guest-confirm", true, guest.View.Confirm(G, reloaded, repeat), Confirm);
        Sync(ack, "guest ack");
        trace.Observe(h, "ack", "one-run-three-resumes", true, room.Starts == 1 && room.Resumes == 3 &&
            owners.All(o => !book.Undelivered(o).Any()) && Directory.GetFiles(Journal, "*.ack").Length == 2 &&
            Directory.GetFiles(Journal, "*.win").Length == 1, "P19:ExpeditionSession.Dispatch");
        foreach (var action in new[] { Loaded, Arrived })
        {
            int next = room.Accepted + 2;
            trace.Observe(h, "return", action.ToString(), true, host.Send(action) && guest.Send(action), "J28:ExpeditionSeat.Send");
            Sync(next, action.ToString());
        }
        var rows = File.ReadAllLines(Directory.GetFiles(Journal, "*.win").Single());
        foreach (var seat in new[] { host, guest })
        {
            int i = seat.Link.LocalSeat;
            var q = seat.View.Quay;
            trace.Observe(i, "return", "first-door", true, q.FirstWin && q.Phase == QuayPhase.Lobby &&
                q.MapId == QuayParty.Town && q.X == 720 && q.Y == 728 && profiles[i].ActiveAdventures == 0,
                "P17:QuayParty.Settled");
            VerifyFirst(i, rows[i], before[i]);
        }
    }
}
