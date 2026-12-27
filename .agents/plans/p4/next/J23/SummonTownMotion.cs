using System;
using System.Collections.Generic;
using UnityEngine;

namespace DnfPixel.Adventure
{
    // J38 authored two directions with different hand depths. Never flip or reuse sword slots.
    internal sealed class SummonTownMotion
    {
        internal string State { get; private set; } = "idle";
        internal string Page => State == "idle" ? "idle" : State == "walk" || State == "run" ? "motion" : "bridge";
        internal int Slot { get; private set; }
        internal int Face { get; private set; } = 1;
        int index, blockedX, blockedY;
        double left = 100;
        int WalkSupport => Face > 0 ? 4 : 0;
        int RunSupport => Face > 0 ? 0 : 4;
        bool Moving => State == "walk" || State == "run" || State == "accelerate" || State == "start";

        internal void Reset(int facing = 1)
        {
            Face = facing < 0 ? -1 : 1;
            blockedX = blockedY = 0;
            Show("idle", 0);
        }

        void Show(string state, int i)
        {
            State = state;
            index = i;
            bool right = Face > 0;
            Slot = i + (state switch {
                "idle" => 0, "walk" => right ? 0 : 8, "run" => right ? 16 : 24,
                "start" => right ? 0 : 28, "stop" => right ? 9 : 32,
                "accelerate" => right ? 18 : 36, "brake" => right ? 23 : 41,
                "turn" => right ? 46 : 55, _ => throw new InvalidOperationException(state)
            });
            // 28 native pixels per walking cycle at the same 40 px/s as TownMotion.
            left = state switch { "idle" => 100, "walk" => 87.5, "run" => 30, _ => 25 };
        }

        // A release or reversal interrupts the current stride immediately: never keep
        // walking in the old direction while waiting for a planted foot.
        void Intent(int dir)
        {
            if (dir == 0)
            {
                if (State == "run" || State == "accelerate") Show("brake", 1);
                else if (Moving || State == "turn") Show("stop", 1);
                return;
            }
            if (State == "idle" || State == "stop")
            {
                Face = dir;
                Show("start", 1);
            }
            else if (State == "turn")
            {
                // A second reversal retraces the current poses, without queuing an old turn.
                if (dir == Face) { Face = -Face; Show("turn", 8 - index); }
            }
            else if (dir != Face) Show("turn", 1);
        }

        // The final pose of every bridge is the first pose of the next clip. Display it once.
        int Next(int dir, bool run)
        {
            int n = index + 1;
            switch (State)
            {
                case "idle": Show("idle", n % 60); break;
                case "start":
                    if (n == (Face > 0 ? 8 : 3)) Show("walk", Face > 0 ? 1 : 0);
                    else Show("start", n);
                    return Face < 0 || n < 4 ? 0 : 4 - n % 2;
                case "walk":
                    if (run && index == WalkSupport) { Show("accelerate", 1); return 5; }
                    Show("walk", n % 8);
                    return 3 + n % 2;
                case "accelerate":
                    if (n == 4) Show("run", RunSupport); else Show("accelerate", n);
                    return n == 4 ? 6 : 5;
                case "run":
                    if (!run && index == RunSupport) { Show("brake", 1); return 5; }
                    Show("run", n % 8);
                    return 6;
                case "brake":
                    if (n == 4) Show("walk", WalkSupport); else Show("brake", n);
                    return dir == 0 ? 0 : 4;
                case "stop":
                    if (n == (Face > 0 ? 8 : 3)) Show("idle", 0); else Show("stop", n);
                    break;
                case "turn":
                    if (n == 8) { Face = -Face; Show("walk", WalkSupport); }
                    else Show("turn", n);
                    break;
            }
            return 0;
        }

        internal void Advance(double ms, int x, int y, bool run, Func<double, double, bool> move)
        {
            if (ms < 0 || double.IsNaN(ms) || double.IsInfinity(ms)) throw new ArgumentOutOfRangeException(nameof(ms));
            if (move == null) throw new ArgumentNullException(nameof(move));
            x = Math.Sign(x); y = Math.Sign(y);
            if (x != blockedX || y != blockedY) blockedX = blockedY = 0;
            int dir = x == blockedX && y == blockedY ? 0 : x != 0 ? x : State == "turn" ? -Face : Face;
            Intent(dir);
            ms = Math.Min(50, ms);
            while (ms >= left)
            {
                ms -= left;
                int dx = Next(dir, run);
                if (dir != 0 && dx != 0)
                {
                    // Only the navigation callback moves the world. Blocked feet return to rest.
                    double distance = dx * TownMotion.Scale / Math.Sqrt(x*x + y*y);
                    if (!move(x * distance, y * distance * .68))
                    {
                        Reset(Face); blockedX = x; blockedY = y;
                        return;
                    }
                }
                Intent(dir);
            }
            left -= ms;
        }
    }

    internal sealed partial class TownCanvas
    {
        readonly Dictionary<string,Texture2D> summonPages = new Dictionary<string,Texture2D>();

        Texture2D SummonPage(string name, int height)
        {
            if (!summonPages.TryGetValue(name, out var image))
            {
                image = Resources.Load<Texture2D>("P4/J38/" + name);
                if (!image || image.width != 2048 || image.height != height) image = null;
                else image.filterMode = FilterMode.Point;
                summonPages.Add(name, image);
            }
            return image;
        }

        void DrawSummoner(SummonTownMotion motion, Rect rect)
        {
            string page = motion.Page;
            int slot = motion.Slot;
            int height = page == "motion" ? 768 : 1536;
            var hero = SummonPage(page, height);
            if (!hero)
            {
                page = "idle"; height = 1536; slot = 0;
                hero = SummonPage(page, height);
                if (!hero) { GUI.Label(rect, "召唤师"); return; }
            }
            string prefix = page == "motion" ? "" : page + "-";
            var uv = new Rect(slot % 8 / 8f, 1 - (slot / 8 + 1) * 192f / height, 1f / 8, 192f / height);
            void Layer(Texture2D image) { if (image) GUI.DrawTextureWithTexCoords(rect, image, uv, true); }
            Layer(SummonPage(prefix + "spirit", height));
            Layer(hero);
            Layer(SummonPage(prefix + "fx", height));
        }
    }
}
