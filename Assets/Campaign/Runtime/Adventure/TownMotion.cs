using System;
using System.Collections.Generic;
using System.Globalization;

namespace DnfPixel.Adventure
{
    // motion-link-v01 in native pixels. Advance projects each stride onto the town floor.
    internal sealed class TownMotion
    {
        internal const double Scale = 7.0 / 16, GroundX = 128, GroundY = 179.5;
        internal const int DrawWidth = 112, DrawHeight = 84, FootX = 56, FootY = 79;
        const double Depth = 0.68, FrameCap = 50, Slice = 10;

        internal readonly struct Sample
        {
            internal readonly string FrameId, State;
            internal readonly int Face;
            internal readonly double X, Dx, Ms, Remaining;

            internal Sample(string id, string state, int face, double x, double dx, double ms, double remaining)
            {
                FrameId = id; State = state; Face = face; X = x; Dx = dx; Ms = ms; Remaining = remaining;
            }
        }

        internal readonly struct Region
        {
            internal readonly string Path;
            internal readonly int Slot, Page, X, Y;
            internal int Width => 256;
            internal int Height => 192;
            internal int PageWidth => 2048;
            internal int PageHeight => Page == 0 ? 1152 : 1536;
            internal int BottomY => PageHeight - Y - Height;

            internal Region(int slot, int look)
            {
                Slot = slot; Page = slot / 64;
                Path = Files[Page, look];
                X = slot % 8 * 256; Y = slot % 64 / 8 * 192; // PNG origin: top left
            }
        }

        // Build once. The sheet has a gap after the three loops; brake poses exist only at support phases.
        static readonly Dictionary<string, int> Slots = new Dictionary<string, int>(StringComparer.Ordinal);
        static readonly string[] Ids = new string[316];
        static readonly string[,] Files = new string[5, 4];
        static readonly string[] Looks = { "base", "sleeve", "sword", "both" };
        static readonly int[] IdleMs = { 700, 180, 400, 70, 110, 220 };
        static readonly int[] StartDx = { 0, 0, 2, 3 }, AccelDx = { 2, 3, 4, 5, 7 };
        static readonly int[] BrakeDx = { 6, 5, 3, 2 }, LateBrakeDx = { 3, 2, 1, 1 };
        static readonly int[] BrakeToWalk = { 6, 9, 14, 14 }, BrakeExitDx = { 2, 2, 2, 1 };

        static TownMotion()
        {
            string Two(int n) => n.ToString("D2", CultureInfo.InvariantCulture);
            for (int page = 0; page < 5; ++page)
                for (int look = 0; look < 4; ++look)
                    Files[page, look] = Looks[look] + (page == 0 ? "" : "-" + page) + ".png";
            for (int i = 0; i < 24; ++i)
            {
                Ids[i] = "w" + Two(i);
                for (int k = 0; k < 4; ++k) Ids[StopSlot(i) + k] = "p" + Two(i) + "_" + (k + 1);
                for (int k = 0; k < 5; ++k) Ids[StopSlot(i) + 4 + k] = "a" + Two(i) + "_" + (k + 1);
            }
            for (int i = 0; i < 14; ++i)
            {
                Ids[24 + i] = "r" + Two(i);
                if (i % 7 < 4)
                    for (int k = 0; k < 4; ++k) Ids[BrakeSlot(i) + k] = "b" + Two(i) + "_" + (k + 1);
            }
            for (int i = 0; i < 6; ++i) Ids[38 + i] = "i" + Two(i);
            for (int i = 0; i < 4; ++i) Ids[64 + i] = "s" + (i + 1);
            for (int i = 0; i < Ids.Length; ++i) if (Ids[i] != null) Slots.Add(Ids[i], i);
        }

        static int StopSlot(int i) => 68 + 9 * i;
        static int BrakeSlot(int i) => 284 + 16 * (i / 7) + 4 * (i % 7);

        internal static Region Look(string frameId, int look)
        {
            if (look < 0 || look >= Looks.Length) throw new ArgumentOutOfRangeException(nameof(look));
            return new Region(Slots[frameId], look);
        }

        internal static Region Look(string frameId, string look) => Look(frameId, Array.IndexOf(Looks, look));

        string state;
        int face, slot, index, sub, blockedX, blockedY;
        double position, elapsed, left, bearingX, bearingY;
        internal Sample Frame { get; private set; }

        internal TownMotion(int facing = 1) { Reset(facing); }

        internal Sample Reset() => Reset(face);

        internal Sample Reset(int facing)
        {
            face = facing < 0 ? -1 : 1;
            blockedX = blockedY = 0;
            position = elapsed = bearingX = bearingY = 0;
            Idle(0);
            return Snapshot(0);
        }

        Sample Snapshot(double dx) => Frame = new Sample(Ids[slot], state, face, position, dx, elapsed, left);

        void Show(string name, int cell, int i, int k, int dx, int hold = 30)
        {
            state = name; slot = cell; index = i; sub = k; left = hold; position += face * dx;
        }

        void Idle(int i) => Show("idle", 38 + i, i, 0, 0, IdleMs[i]);
        void Walk(int i, int dx = 2) => Show("walk", i, i, 0, dx, 50);
        void Run(int i, int dx = 10) => Show("run", 24 + i, i, 0, dx);
        void Start(int k) => Show("start", 64 + k, 0, k, StartDx[k]);
        void Stop(int k) => Show("stop", StopSlot(index) + k, index, k, 0);
        void Accel(int k) => Show("accel", StopSlot(index) + 4 + k, index, k, AccelDx[k]);
        void Brake(int k) => Show("brake", BrakeSlot(index) + k, index, k, (index % 7 == 3 ? LateBrakeDx : BrakeDx)[k]);

        void Launch(int dir)
        {
            if (dir == 0) Idle(0);
            else if (face == dir) Start(0);
            else { face = dir; Show("turn", 38, 0, 0, 0, 40); }
        }

        void Next(int dir, bool run)
        {
            switch (state)
            {
                case "idle": Idle((index + 1) % 6); break;
                case "turn": Launch(dir); break;
                case "start":
                    if (sub < 3) Start(sub + 1); else Walk(15, 3);
                    break;
                case "walk":
                    if (dir != face) Stop(0);
                    else if (run) Accel(0);
                    else Walk((index + 1) % 24);
                    break;
                case "accel":
                    if (sub < 4) Accel(sub + 1); else Run(index < 12 ? 7 : 0, 9);
                    break;
                case "run":
                    // Finish flight before braking, retaining the original foot and heading.
                    if ((dir != face || !run) && index % 7 < 4) Brake(0);
                    else Run((index + 1) % 14);
                    break;
                case "brake":
                    if (sub < 3) Brake(sub + 1);
                    else Walk((BrakeToWalk[index % 7] + (index < 7 ? 0 : 12)) % 24, BrakeExitDx[index % 7]);
                    break;
                case "stop":
                    if (sub < 3) Stop(sub + 1); else Launch(dir);
                    break;
            }
        }

        static void Validate(double ms)
        {
            if (ms < 0 || double.IsNaN(ms) || double.IsInfinity(ms)) throw new ArgumentOutOfRangeException(nameof(ms));
        }

        internal Sample Step(double ms, int dir, bool run)
        {
            Validate(ms);
            double before = position;
            dir = Math.Sign(dir);
            if (state == "idle" && dir != 0) Launch(dir);
            elapsed += ms;
            while (ms >= left)
            {
                ms -= left;
                Next(dir, run);
            }
            left -= ms;
            return Snapshot(position - before);
        }

        // One stroll-v02 render interval. The callback accepts right/down world deltas and reports actual movement.
        internal Sample Advance(double ms, int x, int y, bool run, Func<double, double, bool> move)
        {
            Validate(ms);
            if (move == null) throw new ArgumentNullException(nameof(move));
            x = Math.Sign(x); y = Math.Sign(y);
            ms = Math.Min(FrameCap, ms);
            do
            {
                double dt = Math.Min(Slice, ms);
                ms -= dt;
                if (x != blockedX || y != blockedY) blockedX = blockedY = 0;
                int dir = x == blockedX && y == blockedY ? 0 : x != 0 ? x : face;
                var frame = Step(dt, dir, run);
                if (dir == face)
                {
                    double length = Math.Sqrt(x * x + y * y);
                    bearingX = x / length; bearingY = y * Depth / length;
                }
                if (state == "idle") bearingX = bearingY = 0;
                if (frame.Dx == 0 || (bearingX == 0 && bearingY == 0)) continue;
                double travel = Math.Abs(frame.Dx) * Scale;
                if (!move(bearingX * travel, bearingY * travel))
                {
                    bool block = dir == face;
                    Reset();
                    if (block) { blockedX = x; blockedY = y; }
                }
            } while (ms > 0);
            return Frame;
        }
    }
}
