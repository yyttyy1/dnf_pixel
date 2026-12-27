using System;
using System.Collections.Generic;
using DnfPixel.MirrorHall;
using DnfPixel.MirrorTrace;

namespace DnfPixel.Adventure
{
    // One local listener per visit / pair RunId. Only consume published live frames.
    internal sealed class MirrorSounds : IDisposable
    {
        const int Window = 12;
        readonly Action<string,int> queue;
        ReviewPanel panel;
        bool disposed;
        int attempt, through = -1, lockedAt = -2;

        internal MirrorSounds(Action<string,int> queue) => this.queue = queue;

        internal void Push(MirrorFrame frame, IReadOnlyList<MirrorEvent> recent = null)
        {
            if (disposed || frame.Attempt < 1 || frame.Tick < 0 || frame.Attempt < attempt) return;
            if (frame.Attempt > attempt)
            {
                if (attempt != 0) Clear();
                attempt = frame.Attempt; through = -1; lockedAt = -2;
            }
            if (frame.Tick <= through) return;
            int first = Math.Max(through + 1, frame.Tick - Window);
            through = frame.Tick; // Consume muted frames too. Reconnect never replays earlier history.
            if (panel?.Visible == true || queue == null) return;
            if (frame.Events.Count == 0 && (recent == null || recent.Count == 0)) return;

            Span<int> masks = stackalloc int[Window+1];
            masks.Clear();
            Add(masks, frame.Events, first, frame.Tick);
            if (recent != null) Add(masks, recent, first, frame.Tick);
            for (int i = 0; i <= frame.Tick-first; i++)
            {
                if (masks[i] == 0) continue;
                string id = Select(masks[i], first+i);
                if (id != null) queue(id, id == "MirrorLock" ?
                    Math.Max(0, MirrorHallMap.RayTick - frame.RoundTick)*1000/MirrorHallMap.Hz : 0);
            }
        }

        static void Add(Span<int> masks, IReadOnlyList<MirrorEvent> events, int first, int last)
        {
            for (int i=0; i<events.Count; i++)
            {
                MirrorEvent e = events[i];
                if (e.Tick >= first && e.Tick <= last && (uint)e.Cue <= (uint)MirrorCue.Retry)
                    masks[e.Tick-first] |= 1 << (int)e.Cue;
            }
        }

        string Select(int mask, int tick)
        {
            bool Has(MirrorCue cue) => (mask & (1 << (int)cue)) != 0;
            if (Has(MirrorCue.Defeat)) return "MirrorDefeat";
            // The live success packet contains Ray, Reflect, Break and possibly Hurt/Clear.
            // One printed sound already includes the sweep out, reversal and glass scatter.
            if (Has(MirrorCue.Break)) return Has(MirrorCue.Reflect) ? "MirrorRebound" : "MirrorBreak";
            if (Has(MirrorCue.Miss)) return "MirrorMiss";
            if (Has(MirrorCue.Turn)) return "MirrorTurn";
            if (Has(MirrorCue.Lock)) { lockedAt = tick; return "MirrorLock"; }
            if (Has(MirrorCue.Ray) || Has(MirrorCue.Reflect)) return "MirrorRay";
            if (Has(MirrorCue.Clear)) return "MirrorClear";
            if (Has(MirrorCue.Hit)) return "MirrorHit";
            if (Has(MirrorCue.Sample)) return "MirrorSample";
            // The aperture click and the very next tick's Warning share a single envelope.
            return Has(MirrorCue.Warning) && tick-1 != lockedAt ? "MirrorLock" : null;
        }

        internal void Bind(ReviewPanel current)
        {
            if (disposed || panel == current) return;
            if (panel != null) panel.Cue -= OnReview;
            panel = current;
            if (panel != null) panel.Cue += OnReview;
        }

        void OnReview(ReviewCue cue)
        {
            string id = cue switch {
                ReviewCue.Open => "UiMirrorOpen", ReviewCue.Seek => "UiMirrorSeek",
                ReviewCue.Play => "UiMirrorPlay", ReviewCue.Pause => "UiMirrorPause",
                ReviewCue.Close => "UiMirrorClose", _ => null
            };
            if (id != null) queue?.Invoke(id, 0);
        }

        internal void Clear()
        {
            if (!disposed) queue?.Invoke("StopMirror", 0);
        }

        public void Dispose()
        {
            if (disposed) return;
            Bind(null); Clear(); disposed = true;
        }

        static bool Hall(string id) => id.StartsWith("Mirror", StringComparison.Ordinal);
        static bool Review(string id) => id.StartsWith("UiMirror", StringComparison.Ordinal);

        // Pairs of short tails may coexist (e.g. lock then immediate turn). A scrub cannot
        // consume all four ordinary voices. Other game cues retain their reservations.
        internal static bool TakeVoice(CampaignMixer mixer, string id)
        {
            bool ui = Review(id);
            if (!ui && !Hall(id)) return true;
            int count = 0;
            CampaignMixer.Voice oldest = null;
            foreach (var v in mixer.Voices)
            {
                if (v == null || !(ui ? Review(v.Id) : Hall(v.Id))) continue;
                if (v.Id == id) return false;
                if (oldest == null || v.Serial < oldest.Serial) oldest = v;
                count++;
            }
            if (count >= 2) mixer.Stop(oldest.Id);
            return true;
        }

        internal static void Stop(CampaignMixer mixer)
        {
            foreach (var v in mixer.Voices)
                if (v != null && (Hall(v.Id) || Review(v.Id))) mixer.Stop(v.Id);
        }
    }
}
