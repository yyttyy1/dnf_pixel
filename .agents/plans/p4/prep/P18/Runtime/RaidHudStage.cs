using System;

namespace DnfPixel.Expedition
{
    public static partial class RaidHud
    {
        sealed partial class Painter
        {
            void Stage()
            {
                bool won = f.State == RaidHudOutcome.Cleared;
                Sprite(won ? "P4/finale/dawn" : "P4/finale/twilight", 0,0,W,H,W,H);
                if (won) return;
                int x = f.TargetX, y = f.TargetY;
                if (Locked && Live)
                {
                    // The two edges and closing bars remain legible with audio off and without hue.
                    int lane = f.LaneY;
                    Block(0,lane-32,W,65,0xfb405653);
                    Block(0,lane-32,W,3,Red); Block(0,lane+30,W,3,Red);
                    int extent = (W/2) * Charge / 100;
                    Block(0,lane-2,extent,4,White); Block(W-extent,lane-2,extent,4,White);
                    for (int a=24; a<W; a+=96)
                    {
                        Block(a,lane-29,12,5,White); Block(a,lane+25,12,5,White);
                    }
                }
                if (Fold)
                {
                    if (mate != null) Pad(mate,false);
                    Pad(me,true);
                }
                else Sprite("P4/finale/ring",x-66,y-23,132,46,72,72,tint: Open ? Mint : Gold);

                // CoopDuel's 8×6 raidart: closed/open shell and the raised hammers are independent.
                // Hover above the marked foot line so the actual pad edges stay visible.
                int row = f.Step == 5 && Open ? 3 : 0;
                int col = (f.Elapsed / 12) % 8;
                if (Locked) { row++; col = Math.Min(7, Charge * 8 / 100); }
                Sprite("P4/duel/eraser", x-200,y-266,400,240,160,96,col,row);
                if (mate != null && me.Y < mate.Y && !Overlap) { Fighter(me,true); Fighter(mate,false); }
                else { if (mate != null) Fighter(mate,false); Fighter(me,true); }
                if (mate != null) Marker(mate,false);
                Marker(me,true);
            }

            int Charge => Math.Max(0,100 - f.PulseIn*100/(f.Step == 2 ? 120 : 144));
            bool Overlap => mate != null && Math.Abs(me.X-mate.X)<56 && Math.Abs(me.Y-mate.Y)<74;

            void Pad(RaidHudMember p, bool local)
            {
                int x = p.PadX, y = p.PadY;
                uint color = p.Marked ? Mint : local ? Cyan : Gold;
                Block(x-50,y-28,101,57,(color & 0xffffff00) | 0x33);
                Block(x-50,y-28,101,3,color); Block(x-50,y+26,101,3,color);
                Block(x-50,y-28,3,57,color); Block(x+48,y-28,3,57,color);
                if (p.Lit) Block(x-38,y+19,77,3,White);
                // One notch denotes the local pad, two the partner's. The central tick marks its aim point.
                Block(x-2,y-12,5,24,color);
                Block(x-10,y-2,21,4,color);
                Block(x-50,y+30,101,12,Ink);
                if (local) Block(x-22,y+33,45,6,color);
                else { Block(x-29,y+33,22,6,color); Block(x+8,y+33,22,6,color); }
            }

            void Fighter(RaidHudMember p, bool local)
            {
                int x = (int)Math.Round(p.X), y = (int)Math.Round(p.Y);
                Sprite("P4/finale/shade",x-35,y-7,70,14,144,32);
                if (p.Down) return;
                int ground = y - (p.Airborne ? 42 : 0);
                uint tint = local ? 0xffffffff : Overlap ? 0xffe3b686 : 0xffe3b6ff;
                if (p.Summoner)
                    Sprite("P4/mageart/hero",x-48,ground-90,96,96,64,64,(f.Elapsed/24)%4,0,tint,p.Facing < 0);
                else Sprite("P4/duel/actors",x-80,ground-113,160,120,128,96,(f.Elapsed/12)%8,0,tint,p.Facing < 0);
            }

            void Marker(RaidHudMember p, bool local)
            {
                int x = (int)Math.Round(p.X), y = (int)Math.Round(p.Y);
                uint color = local ? Cyan : Gold;
                if (p.Down)
                {
                    // Lead the cross out of the rescuer's silhouette. Progress stays at the real foot.
                    int cross = x;
                    if (Overlap)
                    {
                        cross += x > W-108 || x>=108 && (local ? mate.X : me.X)>=x ? -72 : 72;
                        Block(Math.Min(cross,x),y+2,72,3,Red);
                        Block(cross-2,y-10,4,15,Red);
                    }
                    Block(cross-21,y-42,42,42,Ink);
                    Block(cross-15,y-26,30,10,Red); Block(cross-5,y-36,10,30,Red);
                    Bar(x-42,y+9,84,8,p.Rescue,f.RescueRequired,Mint);
                    return;
                }
                Block(x-22,y+6,44,7,Ink); Block(x-19,y+8,38,3,color);
                int a = y - (p.Airborne ? 42 : 0) - 108;
                // Split coincident markers, never shift the players or the ground shadow.
                if (Overlap && !mate.Down && !me.Down)
                {
                    int side = me.X<=mate.X ? 1 : -1;
                    x += local ? -side*20 : side*20;
                }
                if (local)
                {
                    Block(x-16,a,32,6,color); Block(x-10,a+6,20,5,color); Block(x-5,a+11,10,5,color);
                }
                else { Block(x-12,a,9,12,color); Block(x+3,a,9,12,color); }
            }
        }
    }
}
