using System;
using System.Security.Cryptography;

namespace DnfPixel.MistCrossing
{
    internal enum MistPhase { Walk, Confirm, Crew, Pilot, Retry, Record, Complete, Left }
    internal enum MistSite { None, Cable, Reed, Lamp, Board, Quay }

    // One instance per ferry trip. Nothing here is a character flag or an inventory item.
    internal sealed class MistVoyage : IDisposable
    {
        const string West = "F8FD8DEAE82366EC60E824B01A9C4F57629BD94E02842CF16AAA38725C2AB36B";
        const string East = "F92E4787AD0A149C26592721D269882CCA20C9600EF1E8D7FC4AF5A97F1B5F6A";
        readonly byte[] west, east;
        internal double X { get; private set; } = 320;
        internal double Y { get; private set; } = 248;
        internal MistPhase Phase { get; private set; }
        internal MistSite Prompt { get; private set; }
        internal Route Route { get; private set; }
        internal Signal Signal { get; private set; }
        internal Exit Exit { get; private set; }
        internal bool LampTested { get; private set; }
        internal int Attempt { get; private set; }
        internal bool Fighting => Phase == MistPhase.Crew || Phase == MistPhase.Pilot;
        bool release = true;

        internal MistVoyage(byte[] west, byte[] east, bool artReady)
        {
            if (!artReady || west?.Length != 640*360 || east?.Length != 640*360)
            { Leave(Exit.Town); return; }
            this.west = (byte[])west.Clone(); this.east = (byte[])east.Clone();
            using var hash = SHA256.Create();
            string Digest(byte[] data) => BitConverter.ToString(hash.ComputeHash(data)).Replace("-", "");
            if (Digest(this.west) != West || Digest(this.east) != East) Leave(Exit.Town);
        }

        internal bool Open(int x, int y)
        {
            if (Exit != Exit.None || (uint)x >= 640 || (uint)y >= 360) return false;
            int i = 640*y + x;
            if (Signal == Signal.None) return y >= 172 && (west[i] != 0 || east[i] != 0);
            return (LampTested || y >= 124) && (Route == Route.Cable ? west[i] : east[i]) != 0;
        }

        internal bool Move(double dx, double dy)
        {
            if (Phase != MistPhase.Walk || !(Math.Abs(dx) <= 640 && Math.Abs(dy) <= 360)) return false;
            double ox = X, oy = Y;
            int steps = (int)Math.Ceiling(Math.Max(Math.Abs(dx), Math.Abs(dy)));
            for (int i=0; i<steps; ++i)
            {
                double nx = X + dx/steps, ny = Y + dy/steps;
                if (Open((int)nx, (int)Y)) X = nx;
                if (Open((int)X, (int)ny)) Y = ny;
            }
            return X != ox || Y != oy;
        }

        // A diagonal passing exactly through a corner must clear BOTH edge cells.
        internal static bool InReach(double x, double y, int tx, int ty, Func<int,int,bool> floor)
        {
            double dx = tx-x, dy = ty-y;
            if (!(dx*dx + dy*dy < 32*32)) return false;
            int a = (int)x, b = (int)y, sx = Math.Sign(dx), sy = Math.Sign(dy);
            if (!floor(a,b)) return false;
            while (a != tx || b != ty)
            {
                double u = a == tx ? double.PositiveInfinity : (a + (sx>0 ? 1 : 0) - x)/dx;
                double v = b == ty ? double.PositiveInfinity : (b + (sy>0 ? 1 : 0) - y)/dy;
                if (u <= v && !floor(a+sx,b) || v <= u && !floor(a,b+sy)) return false;
                if (u <= v) a += sx;
                if (v <= u) b += sy;
                if (!floor(a,b)) return false;
            }
            return true;
        }

        internal MistSite Nearby()
        {
            if (Phase != MistPhase.Walk && Phase != MistPhase.Confirm) return MistSite.None;
            bool Near(int x,int y) => InReach(X,Y,x,y,Open);
            if (Near(320,296)) return MistSite.Quay;
            if (Route == Route.None && Near(144,192)) return MistSite.Cable;
            if (Route == Route.None && Near(496,192)) return MistSite.Reed;
            if (Signal != Signal.None && Near(320,144)) return MistSite.Lamp;
            if (LampTested && Near(320,80)) return MistSite.Board;
            return MistSite.None;
        }

        // Called once per input frame, never for a companion or an OnGUI repaint.
        internal void Input(bool pressed, bool held, bool cancel = false, bool retry = false)
        {
            if (Phase == MistPhase.Left || Phase == MistPhase.Record || Fighting) return;
            if (release && held) return;
            release = held;
            if (cancel)
            {
                if (Phase == MistPhase.Confirm) { Phase = MistPhase.Walk; Prompt = MistSite.None; }
                else if (Phase == MistPhase.Walk) { Prompt = MistSite.Quay; Phase = MistPhase.Confirm; }
                else Leave(Exit.Quay);
                return;
            }
            if (!pressed && !(retry && Phase == MistPhase.Retry)) return;
            if (Phase == MistPhase.Complete) { Leave(Exit.Quay); return; }
            if (Phase == MistPhase.Retry) { StartRoom(); return; }
            if (Phase == MistPhase.Walk)
            {
                var site = Nearby();
                if (site == MistSite.Lamp) { LampTested = true; return; }
                if (site != MistSite.None) { Prompt = site; Phase = MistPhase.Confirm; }
                return;
            }
            if (Prompt == MistSite.Quay) { Leave(Exit.Quay); return; }
            if (Nearby() != Prompt || Prompt == MistSite.None) return;
            if (Prompt == MistSite.Cable || Prompt == MistSite.Reed)
                Route = Prompt == MistSite.Cable ? Route.Cable : Route.Reed;
            StartRoom();
        }

        void StartRoom()
        {
            Prompt = MistSite.None;
            Phase = LampTested ? MistPhase.Pilot : MistPhase.Crew;
            ++Attempt;
        }

        internal bool ResolveCrew(int attempt, Route route, bool won, Signal signal)
        {
            if (Phase != MistPhase.Crew || attempt != Attempt || route != Route) return false;
            var expected = Route == Route.Cable ? Signal.ShortFlash : Signal.LongLight;
            if (signal != (won ? expected : Signal.None)) return false;
            Signal = signal;
            if (won) { X = Route == Route.Cable ? 144 : 496; Y = 192; }
            Phase = won ? MistPhase.Walk : MistPhase.Retry;
            release = true;
            return true;
        }

        internal bool ResolvePilot(int attempt, bool won)
        {
            if (Phase != MistPhase.Pilot || attempt != Attempt) return false;
            Phase = won ? MistPhase.Record : MistPhase.Retry;
            release = true;
            return true;
        }

        internal void Recorded()
        {
            if (Phase == MistPhase.Record) Phase = MistPhase.Complete;
        }

        void Leave(Exit target)
        {
            if (Exit != Exit.None) return;
            Phase = MistPhase.Left; Prompt = MistSite.None;
            Route = Route.None; Signal = Signal.None; LampTested = false;
            Exit = target;
        }

        public void Dispose() => Leave(Exit.Quay);
    }
}
