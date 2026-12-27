using System;
using System.Globalization;

namespace DnfPixel.Expedition
{
    // Match the trial camera: contain the complete 1194 × 672 field, including both depth exits.
    // Screen coordinates are snapped once, using shared edges rather than accumulated widths.
    public static partial class RaidHud
    {
        const int W = 1194, H = 672;
        const uint Ink = 0x111329ff, Panel = 0x202238fa, Bevel = 0x55506bff, White = 0xfff3daff,
            Gold = 0xffcf78ff, Cyan = 0x87eafaff, Mint = 0x8af0b7ff, Red = 0xff847fff, Dim = 0xc4bfd7ff;
        static readonly string[] Stages = Array.ConvertAll(Adventure.CampaignTables.Cues, cue => cue.Name);

        public static void Render(RaidHudFrame frame, int width, int height, RaidHudCanvas canvas)
        {
            if (canvas == null) throw new ArgumentNullException(nameof(canvas));
            canvas.Commands.Clear();
            if (width <= 0 || height <= 0) return;
            if (frame == null || frame.Keys == null || frame.Seats == null || frame.Step < 0 || frame.Step >= Stages.Length ||
                frame.Seats.Length > 2 || frame.Seat < 0 || frame.Seat >= frame.Seats.Length)
                throw new ArgumentException("Missing raid frame / seat / key labels");
            var p = new Painter(canvas, width, height, frame);
            p.Draw();
        }

        static string Count(float n) => n.ToString("0.#", CultureInfo.InvariantCulture);
        // Keep the final playable tick visible and positive (1/120 s -> 0.01).
        static string Time(int ticks) => ((Math.Max(0, ticks) * 100L + 119) / 120 / 100m)
            .ToString("0.00", CultureInfo.InvariantCulture) + "秒";

        sealed partial class Painter
        {
            readonly RaidHudCanvas canvas;
            readonly RaidHudFrame f;
            readonly RaidHudMember me, mate;
            readonly RaidHudKeys key;
            readonly double scale, left, top;
            readonly int width, height;
            bool Fold => f.Step == 3 || f.Step == 4;
            bool Locked => f.LockedSeat >= 0 && f.PulseIn > 0;
            bool Open => f.LocalTick >= f.OpenTick;
            bool Live => f.State == RaidHudOutcome.Fighting;
            bool Connected => f.Link == RaidHudLink.Offline || f.Link == RaidHudLink.Online;
            bool HostPlaying => f.IsHost && f.Link == RaidHudLink.Reconnecting && Live;
            // On small portrait windows borrow the letterbox space for controls, not camera zoom.
            bool Tall => width<640 && top>=scale*235;
            RaidHudMember Fallen => me.Down ? me : mate != null && mate.Down ? mate : null;

            internal Painter(RaidHudCanvas sink, int width, int height, RaidHudFrame frame)
            {
                canvas = sink; f = frame; me = f.Player; mate = f.Mate; key = f.Keys;
                this.width = width; this.height = height;
                scale = Math.Min(width / (double)W, height / (double)H);
                left = (width - W * scale) * .5;
                top = (height - H * scale) * .5;
            }

            RaidHudCommand Box(int x, int y, int w, int h, uint color)
            {
                int x1 = (int)Math.Round(left + x * scale), y1 = (int)Math.Round(top + y * scale);
                return new RaidHudCommand { X = x1, Y = y1, Color = color,
                    Width = Math.Max(1, (int)Math.Round(left + (x+w) * scale) - x1),
                    Height = Math.Max(1, (int)Math.Round(top + (y+h) * scale) - y1) };
            }

            void Block(int x, int y, int w, int h, uint tint)
            {
                if (w > 0 && h > 0) canvas.Commands.Add(Box(x,y,w,h,tint));
            }

            void Label(int x, int y, int w, int h, string s, uint color, int size = 21, bool bold = false)
            {
                if (string.IsNullOrEmpty(s)) return;
                var c = Box(x,y,w,h,color);
                c.Kind = RaidHudKind.Text; c.Value = s; c.Bold = bold;
                c.Size = Math.Max(1, (int)Math.Round(size * scale));
                canvas.Commands.Add(c);
            }

            void Sprite(string path, int x, int y, int w, int h, int sw, int sh, int col = 0, int row = 0,
                uint tint = 0xffffffff, bool flip = false)
            {
                var c = Box(x,y,w,h,tint);
                c.Kind = RaidHudKind.Sprite; c.Value = path; c.Flip = flip;
                c.SourceX = col * sw; c.SourceY = row * sh; c.SourceW = sw; c.SourceH = sh;
                canvas.Commands.Add(c);
            }

            void Bar(int x, int y, int w, int h, float value, float max, uint color)
            {
                Block(x,y,w,h,Ink);
                if (max <= 0 || value <= 0) return;
                Block(x,y,Math.Max(1,(int)Math.Round(Math.Min(1f,value/max)*w)),h,color);
            }

            void Card(int x, int y, int w, int h, uint edge)
            {
                Block(x+4,y,w-8,h,Ink); Block(x,y+4,w,h-8,Ink);
                Block(x+3,y+4,w-6,h-8,Panel);
                Block(x+6,y+2,w-12,2,edge); Block(x+6,y+h-5,w-12,2,Bevel);
            }

            public void Draw()
            {
                canvas.Commands.Add(new RaidHudCommand { Width = width, Height = height, Color = Ink });
                Stage();
                Header();
                if (!Connected && !HostPlaying) Connection();
                else if (Live) Instruction();
                if (Live && (Connected || HostPlaying)) Hotbar();
                if (!Live) Results();
            }
        }
    }
}
