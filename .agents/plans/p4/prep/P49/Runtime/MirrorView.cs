using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Expedition;

namespace DnfPixel.MirrorHall
{
    // The same immutable frame drives the host renderer and guest renderer. No client simulation.
    [Serializable]
    internal sealed class MirrorSample
    {
        public int Attempt, Tick, Round, RoundTick, ActiveMask, LeavingMask;
        public int Owner, MarkX, MarkY, Direction, Screen, Operator, LitTick, BreakTicks;
        public int BossHp, BossMaxHp, BrokenMask;
        public bool Locked;
        public MirrorMode Mode;
        public MirrorPhase Phase;
        public MirrorStop Stop;
        public int[] First, Second, Cues;

        static int[] Pack(MirrorPawn p) => new[] { p.X, p.Y, p.Facing, p.Hp, p.Recovery };
        static MirrorPawn Pawn(int[] a) => new MirrorPawn(a[0], a[1], a[2], a[3], a[4]);

        internal MirrorSample(MirrorFrame f)
        {
            Attempt=f.Attempt; Tick=f.Tick; Round=f.Round; RoundTick=f.RoundTick;
            ActiveMask=f.ActiveMask; LeavingMask=f.LeavingMask; Owner=f.Owner; MarkX=f.MarkX;
            MarkY=f.MarkY; Direction=f.Direction; Screen=f.Screen; Operator=f.Operator; LitTick=f.LitTick;
            BreakTicks=f.BreakTicks; BossHp=f.BossHp; BossMaxHp=f.BossMaxHp; BrokenMask=f.BrokenMask;
            Locked=f.Locked; Mode=f.Mode; Phase=f.Phase; Stop=f.Stop;
            First=Pack(f.First); Second=Pack(f.Second); Cues=new int[f.Events.Count*2];
            for (int i=0;i<f.Events.Count;i++)
            {
                Cues[2*i]=(int)f.Events[i].Cue; Cues[2*i+1]=f.Events[i].Seat;
            }
        }

        internal bool Decode(out MirrorFrame frame)
        {
            frame=default;
            if (Mode!=MirrorMode.Full || ActiveMask!=3 || LeavingMask!=0 || First?.Length!=5 || Second?.Length!=5 ||
                Cues==null || Cues.Length>32 || Cues.Length%2!=0 || Attempt<1 || Tick<0 || Round<1 ||
                RoundTick<0 || RoundTick>MirrorHallMap.RayTick+MirrorHallMap.OpenTicks ||
                (uint)Owner>1 || (Screen!=-1 && Screen!=1) || (Direction!=-1 && Direction!=1) ||
                (Operator!=-1 && Operator!=1-Owner) || (Operator==-1 ? LitTick!=-1 : LitTick<1 || LitTick>Tick) ||
                !Enum.IsDefined(typeof(MirrorPhase),Phase) || !Enum.IsDefined(typeof(MirrorStop),Stop)) return false;
            var events=new MirrorEvent[Cues.Length/2];
            for(int i=0;i<events.Length;++i)
            {
                if (!Enum.IsDefined(typeof(MirrorCue), Cues[2*i]) || Cues[2*i+1]<-1 || Cues[2*i+1]>1) return false;
                events[i]=new MirrorEvent(Tick,Cues[2*i+1],(MirrorCue)Cues[2*i]);
            }
            frame=new MirrorFrame(new MirrorState {
                Attempt=Attempt, Tick=Tick, Round=Round, RoundTick=RoundTick, ActiveMask=ActiveMask,
                LeavingMask=LeavingMask, Owner=Owner, MarkX=MarkX, MarkY=MarkY, Direction=Direction,
                Screen=Screen, Operator=Operator, LitTick=LitTick, BreakTicks=BreakTicks,
                BossHp=BossHp, BossMaxHp=BossMaxHp, BrokenMask=BrokenMask,
                Locked=Locked, Mode=Mode, Phase=Phase, Stop=Stop
            }, Pawn(First), Pawn(Second), Array.AsReadOnly(events));
            return true;
        }
    }

    [Serializable]
    internal sealed class MirrorPacket
    {
        public string Kind, Ticket;
        public QuaySnapshot Quay;
        public MirrorSample Sample;
        public int[] Recent;
    }

    [Serializable]
    internal sealed class MirrorOrder
    {
        public string Kind, Ticket;
        public ExpeditionRequest Travel;
        public double X, Y;
    }

    public sealed class MirrorView
    {
        public readonly QuaySnapshot Quay;
        public readonly MirrorFrame? Frame;
        public readonly string Ticket;
        public readonly IReadOnlyList<MirrorEvent> Recent;
        public string Map => Quay.Phase==QuayPhase.Battle || Quay.Phase==QuayPhase.Settlement
            ? FerryBoard.Mirror : Quay.MapId;

        internal MirrorView(QuaySnapshot q, MirrorFrame? frame, string ticket, MirrorEvent[] recent)
        { Quay=q; Frame=frame; Ticket=ticket; Recent=Array.AsReadOnly(recent); }

        int[] PackEvents()
        {
            var values=new int[3*Recent.Count];
            for (int i=0;i<Recent.Count;i++)
            { values[i*3]=Recent[i].Tick; values[i*3+1]=Recent[i].Seat; values[i*3+2]=(int)Recent[i].Cue; }
            return values;
        }

        internal string Encode() => ExpeditionJson<MirrorPacket>.Write(new MirrorPacket {
            Kind=MirrorPair.Kind, Ticket=Ticket, Quay=Quay, Recent=PackEvents(),
            Sample=Frame.HasValue ? new MirrorSample(Frame.Value) : null
        });

        internal static MirrorView Read(ExpeditionLink link, ExpeditionOwner owner, MirrorView previous)
        {
            if (link.Host || !link.Joined || !ExpeditionJson<MirrorPacket>.Read(link.Snapshot, out var data) ||
                data.Kind!=MirrorPair.Kind) return null;
            var q=data.Quay;
            var t=q.Ticket;
            if (t.RoomId!=link.RoomId || t.Seat!=link.LocalSeat || t.PlayerId!=owner.PlayerId ||
                previous!=null && (q.Revision<previous.Quay.Revision || t.Epoch<previous.Quay.Ticket.Epoch ||
                t.Transfer<previous.Quay.Ticket.Transfer || q.Landing<previous.Quay.Landing)) return null;
            MirrorFrame? frame=null;
            if (data.Sample!=null)
            {
                if (q.RunId!=link.RunId || !data.Sample.Decode(out var f) || previous?.Quay.RunId==q.RunId &&
                    previous.Frame?.Tick>f.Tick) return null;
                frame=f;
            }
            if (q.Phase==QuayPhase.Battle && !frame.HasValue || q.Phase==QuayPhase.Settlement &&
                (frame?.Eligible!=true || frame?.BossHp!=0 || !q.Settled && data.Ticket==null)) return null;
            if (data.Ticket!=null)
            {
                bool recover=q.Phase==QuayPhase.Lobby && q.RunId==null && frame==null;
                string run=recover ? ExpeditionReceipt.Read(data.Ticket,true)?.RunId : q.RunId;
                if (!recover && q.Phase!=QuayPhase.Settlement || q.Settled || !MirrorClaim.Matches(owner,run,data.Ticket))
                    return null;
            }
            var values=data.Recent;
            if (values==null || values.Length>300 || values.Length%3!=0 || !frame.HasValue && values.Length!=0) return null;
            var recent=new MirrorEvent[values.Length/3];
            int last=Math.Max(0,(frame?.Tick ?? 0)-12);
            for(int i=0;i<recent.Length;++i)
            {
                int tick=values[i*3], seat=values[i*3+1], cue=values[i*3+2];
                if (tick<last || tick>frame.Value.Tick || seat< -1 || seat>1 || !Enum.IsDefined(typeof(MirrorCue),cue)) return null;
                last=tick;
                recent[i]=new MirrorEvent(tick,seat,(MirrorCue)cue);
            }
            return new MirrorView(q,frame,data.Ticket,recent);
        }
    }
}
