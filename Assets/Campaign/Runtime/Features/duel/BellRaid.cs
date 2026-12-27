using System;

namespace DnfPixel.Adventure
{
    // Fixed-step practice encounter. This state is owned by the host, never by a save file.
    internal sealed class BellRaid
    {
        internal const int Hz = 120, MaxTime = 90 * Hz, Core = 860, X = 450, Y = 265;
        internal const int Shield = 12 * Hz, Open = 8 * Hz, Charge = Hz, Revive = Hz;
        internal const int Left = 1, Right = 2, Up = 4, Down = 8, Slash = 16, Heavy = 32,
            Jump = 64, Guard = 128, Help = 256, All = 511;
        internal const int SlashTime = 54, HeavyTime = 72, LeapTime = 84, HeavyWait = 300, LeapWait = 180;
        internal const int BeamPeriod = 360, Warning = 144, HalfWidth = 33;

        internal sealed class Fighter
        {
            internal int X, Y, Hp = 100, Swing, Smash, Leap, Hurt, Rescue, Damage, Saves, Input;
            internal bool Airborne => Leap > LeapWait - LeapTime;
            internal bool Guarding => (Input & Guard) != 0 && !Airborne && Hp > 0;
            internal bool InRange => Math.Abs(X - BellRaid.X) <= 132 && Math.Abs(Y - BellRaid.Y) <= 52;

            internal void Hit(int damage)
            {
                if (Hp == 0) return;
                Hp = Math.Max(0, Hp - damage);
                Hurt = 28;
                if (Hp == 0) Swing = Leap = Input = 0;
            }

            internal void Move(int input)
            {
                if (Hurt > 0) Hurt--;
                if (Smash > 0) Smash--;
                if (Swing > 0) Swing--;
                if (Leap > 0) Leap--;
                if (Hp == 0) return;
                Input = input;
                if ((input & Jump) != 0 && Leap == 0) Leap = LeapWait;
                int speed = Guarding ? 1 : 2;
                int dx = ((input & Right) != 0 ? 1 : 0) - ((input & Left) != 0 ? 1 : 0);
                int dy = ((input & Down) != 0 ? 1 : 0) - ((input & Up) != 0 ? 1 : 0);
                X = Math.Max(48, Math.Min(852, X + dx * speed));
                Y = Math.Max(205, Math.Min(330, Y + dy));
            }
        }

        internal readonly Fighter[] Team = { new Fighter { X = 312, Y = Y }, new Fighter { X = 588, Y = Y } };
        internal int Time, Hp = Core, Timer = Shield, Pairs, Hold, Lane = Y, Flash, Votes;
        internal bool Exposed;
        internal bool Over => Hp == 0 || Time >= MaxTime || (Team[0].Hp == 0 && Team[1].Hp == 0);
        internal int BeamIn => BeamPeriod - Time % BeamPeriod;
        internal int PadX(int index) => index == 0 ? 170 : 730;
        internal int PadY(int index) => Y + ((Pairs + index) % 2 == 0 ? -36 : 36);
        internal bool Lit(int index)
        {
            foreach (var p in Team)
                if (p.Hp > 0 && Math.Abs(p.X - PadX(index)) <= 50 && Math.Abs(p.Y - PadY(index)) <= 28)
                    return true;
            return false;
        }

        internal void Step(int first, int second)
        {
            if (Over) return;
            Time++;
            if (Flash > 0) Flash--;
            Team[0].Move(first);
            Team[1].Move(second);
            // Lock to one player's depth before impact. The telegraph never follows a dodge.
            if (BeamIn == Warning)
            {
                int pick = (Time / BeamPeriod) % 2;
                Lane = Team[Team[pick].Hp > 0 ? pick : 1 - pick].Y;
            }
            if (Time % BeamPeriod == 0)
                foreach (var p in Team)
                    if (Math.Abs(p.Y - Lane) <= HalfWidth && !p.Airborne)
                        p.Hit(p.Guarding ? 4 : 23);

            for (int i = 0; i < 2; i++)
            {
                var fallen = Team[i];
                var ally = Team[1 - i];
                bool helping = fallen.Hp == 0 && ally.Hp > 0 && (ally.Input & Help) != 0 &&
                    Math.Abs(ally.X - fallen.X) <= 66 && Math.Abs(ally.Y - fallen.Y) <= 40;
                fallen.Rescue = helping ? fallen.Rescue + 1 : 0;
                if (fallen.Rescue == Revive)
                {
                    fallen.Hp = 60;
                    fallen.Rescue = 0;
                    ally.Saves++;
                }
            }

            if (!Exposed)
            {
                Hold = Lit(0) && Lit(1) ? Hold + 1 : 0;
                if (Hold == Charge)
                {
                    Pairs++;
                    Hold = 0;
                    Timer = Open;
                    Exposed = true;
                    return;
                }
            }
            else
            {
                bool flank = Team[0].Hp > 0 && Team[1].Hp > 0 && Team[0].InRange && Team[1].InRange &&
                    (Team[0].X - X) * (Team[1].X - X) < 0;
                foreach (var p in Team)
                {
                    if (p.Hp == 0 || !p.InRange || p.Guarding || p.Swing > 0 || Hp == 0) continue;
                    bool heavy = (p.Input & Heavy) != 0 && p.Smash == 0;
                    if (!heavy && (p.Input & Slash) == 0) continue;
                    p.Swing = heavy ? HeavyTime : SlashTime;
                    if (heavy) p.Smash = HeavyWait;
                    int hit = Math.Min(Hp, (heavy ? 32 : 9) * (flank ? 4 : 3) / 3);
                    Hp -= hit;
                    p.Damage += hit;
                    Flash = 15;
                }
            }
            if (--Timer == 0)
            {
                if (!Exposed) foreach (var p in Team) p.Hit(35);
                Exposed = false;
                Timer = Shield;
                Hold = 0;
            }
        }
    }
}
