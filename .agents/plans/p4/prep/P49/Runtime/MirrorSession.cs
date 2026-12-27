using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.MirrorHall;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    // Mirror uses the E2 admission, G10 freeze/resume and J44 ticket pump. This overload never
    // constructs an EraserRaid, a shared world delivery or the formal payout path.
    public sealed partial class ExpeditionSession
    {
        readonly byte[] ferryMask;
        MirrorRun mirror;
        readonly Queue<MirrorEvent> cues=new Queue<MirrorEvent>();
        internal bool Detached { get; private set; }
        internal MirrorFrame? Mirror => mirror?.Frame;

        internal ExpeditionSession(ExpeditionLink link, string room, string rules, ProgressionCatalog catalog,
            ProgressionService service, ExpeditionOwner[] roster, ExpeditionLedger journal, byte[] mask)
        {
            if (!link.Host || !journal.IsMirror || roster[link.LocalSeat].PlayerId!=link.PlayerId)
                throw new ArgumentException("双影房型与名册不符。");
            host=link; this.rules=rules; this.catalog=catalog; local=service;
            owners=roster; ledger=journal; ferryMask=mask;
            lobby=new RaidBuildLock(catalog,rules,room);
            Party=new QuayParty(room,owners[0].PlayerId,owners[1].PlayerId,i=>admitted[i]!=null,StartMirror);
            host.ValidateBuild=Admit;
            host.Step=MirrorStep;
            host.Command=MirrorCommand;
            host.GuestOnlineChanged=Online;
            host.Capture=()=>MirrorFor(host.PeerSeat).Encode();
            RestoreOutbox();
        }

        void RestoreOutbox()
        {
            for (int i=0;i<2;i++)
            {
                if (pending[i]!=null) continue;
                foreach (var token in ledger.Undelivered(owners[i]))
                {
                    var row=ExpeditionReceipt.Read(token,true);
                    if (!ledger.SameMirrorParty(row.RunId,owners)) continue;
                    pending[i]=token;
                    break;
                }
            }
        }

        internal MirrorView MirrorFor(int seat)
        {
            var q=Party.Snapshot(seat);
            // J44's north-yard return point belongs only to the Eraser. Land outside the board.
            if (q.MapId==FerryBoard.Quay && q.Landing!=0)
            { q.X=FerryBoard.ReturnSeatX(seat); q.Y=FerryBoard.ReturnY; }
            return new MirrorView(q,q.RunId==null ? null : Mirror,pending[seat],
                q.RunId==null ? Array.Empty<MirrorEvent>() : cues.ToArray());
        }

        bool StartMirror(string run)
        {
            if (!lobby.TryFreeze(run,2,host.LocalSeat,local,out var guard,out _,out _)) return false;
            if (!host.SetRun(run)) { guard.Dispose(); return false; }
            frozen=guard;
            mirror=new MirrorRun(2,MirrorMode.Full);
            cues.Clear(); CaptureCues();
            Starts++;
            return true;
        }

        void CaptureCues()
        {
            var f=mirror.Frame;
            while (cues.Count>0 && cues.Peek().Tick<f.Tick-12) cues.Dequeue();
            foreach (var e in f.Events) cues.Enqueue(e);
        }

        internal void MirrorStep(int a,int b)
        {
            if (!Detached) Party.Advance(host.Tick%3==0 ? 9 : 8);
            if (Party.Phase!=QuayPhase.Battle) return;
            if (!mirror.Frame.Ended)
            {
                if (Detached || !Party.Snapshot(host.PeerSeat).Arrived)
                {
                    if (host.PeerSeat==0) a=0; else b=0;
                }
                mirror.Step(MirrorPair.Decode(a),MirrorPair.Decode(b));
                CaptureCues();
                if (!mirror.Frame.Ended) return;
            }
            bool win=mirror.Frame.Eligible;
            if (win && Detached)
            {
                // Voluntary departure removes the guest from this award. Continue on the host's
                // original seat, then use the solo keepsake transaction, never a second pair ticket.
                win=false;
            }
            if (win)
            {
                if (JournalBlocked && host.Tick%120!=0) return;
                JournalBlocked=!ExpeditionSettlement.CommitPair(ledger,host.RunId,false,true,owners,out var pair);
                if (JournalBlocked) return;
                pending=pair;
            }
            frozen.Dispose(); frozen=null;
            Party.Finish(host.RunId,win);
        }

        void MirrorCommand(int seat,string body)
        {
            if (!Detached && ExpeditionJson<MirrorOrder>.Read(body,out var order) && order.Kind==MirrorPair.Kind &&
                order.Travel!=null && order.Travel.Ticket.Seat==seat && Party.Current(order.Travel.Ticket) &&
                HandleMirror(order)) Accepted++;
            else Rejected++;
        }

        bool HandleMirror(MirrorOrder order)
        {
            var req=order.Travel;
            var t=req.Ticket;
            int seat=t.Seat;
            if (req.Action!=ExpeditionAction.Travel || req.WorldId!=null || req.Receipt!=null) return false;
            if (order.Ticket!=null)
            {
                var q=Party.Snapshot(seat);
                if (q.Phase==QuayPhase.Lobby && pending[seat]==order.Ticket && ledger.Acknowledge(owners[seat],order.Ticket))
                {
                    pending[seat]=null;
                    try { RestoreOutbox(); }
                    catch (Exception e) when (e is IOException || e is InvalidDataException || e is UnauthorizedAccessException)
                    { host.Leave(); return false; }
                    return true;
                }
                if (q.Phase!=QuayPhase.Settlement || !q.Arrived || q.Settled || pending[seat]!=order.Ticket ||
                    !ledger.Acknowledge(owners[seat],order.Ticket) || !Party.Settled(t,false)) return false;
                pending[seat]=null;
                return true;
            }
            if (Party.Phase==QuayPhase.Lobby && (pending[0]!=null || pending[1]!=null) &&
                req.Command!=QuayCommand.Arrived) return false;
            if (req.Command==QuayCommand.NearGate || req.Command==QuayCommand.Open)
            {
                if (!FerryBoard.CanTouch(order.X,order.Y,ferryMask))
                { if (Party.Phase==QuayPhase.Quay) Party.AtGate(t,false); return false; }
            }
            if (req.Command==QuayCommand.Leave && Party.Phase==QuayPhase.Battle)
            {
                if (seat!=host.PeerSeat || !mirror.Leave(seat)) return false;
                Detached=true;
                host.Leave();
                return true;
            }
            return Dispatch(req);
        }
    }
}
