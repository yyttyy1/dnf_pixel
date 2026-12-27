using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Input;
using DnfPixel.MirrorHall;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.MirrorTrace
{
    public readonly partial struct TraceFrame
    {
        internal TraceFrame(MirrorFrame f,int seat,bool walking,int first,int count)
        {
            var pawn=f.Pawn(seat);
            Tick=f.Tick; Facing=pawn.Facing; X=pawn.X; Y=pawn.Y; Hp=pawn.Hp; Mp=0;
            CanMove=!f.Ended && pawn.CanMove; Walking=walking; Frozen=false;
            Segment=Frame=null; FirstEvent=first; EventCount=count;
        }
    }

    public sealed partial class TraceRecorder
    {
        // MirrorRun is not BattleSimulation. Preserve actual feet and cues, never invent
        // a skill segment, summon, MP cost or an attack from a rejected input.
        internal static ReviewTrack Hall(IReadOnlyList<MirrorMoment> rows,long run,int seat)
        {
            var frames=new List<TraceFrame>(rows.Count);
            var events=new List<TraceEvent>();
            var mirrors=new Dictionary<int,MirrorFrame>(rows.Count);
            int attack=0;
            for (int i=0;i<rows.Count;i++)
            {
                var f=rows[i].Frame;
                var p=f.Pawn(seat);
                var prior=i==0 ? default : rows[i-1].Frame;
                var old=prior.Pawn(seat);
                bool adjacent=i>0 && prior.Tick+1==f.Tick && prior.Round==f.Round;
                int first=events.Count;
                void Add(string kind,string target=null,float amount=0) => events.Add(new TraceEvent(run,seat,
                    i+1,new Origin("mirror",f.Tick),"owner",kind,null,null,0,attack,target,amount,p.X,p.Y));
                if (p.Recovery==36 && rows[i].Bits(seat)>=0 && (rows[i].Bits(seat)&32)!=0) { attack++; Add("accept"); }
                if (adjacent && p.CanMove && old.Recovery==1 && !f.Ended) Add("free");
                foreach (var e in f.Events)
                    if (e.Cue==MirrorCue.Hit && e.Seat==seat) Add("hit","摹影匠",1);
                bool walking=adjacent && p.Hp>0 && old.Hp>0 && (old.X!=p.X || old.Y!=p.Y);
                frames.Add(new TraceFrame(f,seat,walking,first,events.Count-first));
                // P50 cursor addresses recorded samples. Frame.Tick preserves the actual
                // tick even when the guest missed more than one history window.
                mirrors.Add(i+1,f);
            }
            return new ReviewTrack(run,seat,frames,events,mirrors);
        }
    }

    internal sealed class HallReview : IDisposable
    {
        internal const int Capacity=120*120;
        readonly Queue<MirrorMoment> pending=new Queue<MirrorMoment>();
        readonly MirrorSounds audio;
        readonly ReviewPanel[] panels=new ReviewPanel[2];
        MirrorMoment[] tape;
        int tick,seat,attempt;
        bool disposed,paired;
        string runId;
        static long serial;
        internal bool Ready => tape!=null;
        internal bool Visible => Panel?.Visible==true;
        internal ReviewPanel Panel => panels[seat];
        internal MirrorMoment Current => tape[Panel.Tick-1];
        internal int Missing { get; private set; }
        internal int LastTick => tick;
        internal bool Paired => paired;
        internal HallReview(MirrorSounds audio) { this.audio=audio; }
        internal TraceFrame Frame(int index) => panels[index].Track.Frames[Panel.Tick-1];
        internal IEnumerable<TraceEvent> Events()
        {
            var f=Panel.Frame;
            for (int i=0;i<f.EventCount;i++) yield return Panel.Track.Events[f.FirstEvent+i];
        }
        internal bool Hurt(int index)
        {
            var f=Current.Frame;
            if (f.Pawn(index).Recovery==0) return false;
            for (int i=Panel.Tick-1;i>=0 && tape[i].Frame.Tick>f.Tick-24;i--)
                foreach (var e in tape[i].Frame.Events)
                    if (e.Cue==MirrorCue.Hurt && e.Seat==index) return true;
            return false;
        }

        internal void Solo(MirrorFrame f,MirrorInput input)
        {
            if (disposed || paired || f.Attempt<attempt) return;
            if (f.Attempt>attempt) { Reset(); attempt=f.Attempt; }
            Record(new MirrorMoment(f,MirrorPair.Encode(input),0));
        }

        internal void Pair(MirrorView view)
        {
            if (disposed || view==null || !view.Frame.HasValue || string.IsNullOrEmpty(view.Quay.RunId)) return;
            if (runId!=null && runId!=view.Quay.RunId) return;
            var f=view.Frame.Value;
            if (runId==null)
            {
                runId=view.Quay.RunId; seat=view.Quay.Ticket.Seat; paired=true; attempt=f.Attempt;
            }
            if (f.Tick<tick || f.Attempt!=attempt || Ready) return;
            audio.Push(f,view.Recent);
            if (view.History!=null)
                foreach (var row in view.History)
                    if (row.Frame.Tick<=f.Tick && row.Frame.Attempt==attempt) Record(row);
            // Old peers carrying only samples still yield a labelled sparse review.
            if (tick<f.Tick) Record(new MirrorMoment(f,-1,-1));
        }

        void Record(MirrorMoment row)
        {
            var f=row.Frame;
            if (f.Tick<=tick || Ready) return;
            tick=f.Tick;
            if (pending.Count==Capacity) pending.Dequeue();
            pending.Enqueue(row);
            if (!f.Ended) return;
            tape=pending.ToArray(); pending.Clear();
            Missing=tick-tape.Length;
            long run=System.Threading.Interlocked.Increment(ref serial);
            for (int i=0;i<(paired?2:1);i++) panels[i]=new ReviewPanel(TraceRecorder.Hall(tape,run,i));
        }

        internal void Open()
        {
            if (!Ready || Visible) return;
            audio.Bind(Panel); Panel.Open();
        }

        internal void Close()
        {
            if (!Visible) return;
            Panel.Close(); audio.Bind(null);
        }

        internal void Switch()
        {
            if (!Visible || !paired) return;
            var old=Panel;
            audio.Bind(null); old.Close(); seat=1-seat;
            Panel.Open(); Panel.Seek(old.Tick);
            if (Panel.Slow!=old.Slow) Panel.ChangeSpeed();
            audio.Bind(Panel);
        }

        internal bool Step(Func<InputActionId,bool> down,double seconds)
        {
            if (!Ready) return false;
            if (!Visible)
            {
                if (!down(BasicAttack)) return false;
                Open();
            }
            else if (down(Pause)) Close();
            else if (down(Jump)) Switch();
            else if (down(MoveLeft)) Panel.Seek(Panel.Tick-1);
            else if (down(MoveRight)) Panel.Seek(Panel.Tick+1);
            else if (down(MoveUp)) Panel.Seek(Panel.Tick-120);
            else if (down(MoveDown)) Panel.Seek(Panel.Tick+120);
            else if (down(Chase)) Panel.Jump(false);
            else if (down(Break)) Panel.Jump(true);
            else if (down(Interact)) Panel.Toggle();
            else if (down(Guard)) Panel.ChangeSpeed();
            else Panel.Advance(seconds);
            return true;
        }

        internal void Reset()
        {
            Close(); tick=0; Missing=0; tape=null; pending.Clear();
            panels[0]=panels[1]=null;
        }

        public void Dispose() { if (!disposed) { Reset(); disposed=true; } }
    }
}
