using UnityEngine;

namespace DnfPixel.Adventure
{
    // The shop and combat share one point-filtered atlas. Each design has its own
    // strokes, raised highlights and contour; only the default follows the HUD hue.
    internal sealed class ArtDigits
    {
        const int W = 20, H = 24, Step = 16, Rows = 8, Columns = 12;
        const int Outline = Rows-1;
        static readonly int AtlasRows = ArtDigitForms.Faces.Length * Rows;
        static readonly string[] Signs = {
            "011110110011110011110011110011110011110011110011011110", // 0
            "001100011100111100001100001100001100001100001100111111", // 1
            "011110110011000011000011001110011100110000110000111111", // 2
            "111110000011000011000011011110000011000011000011111110", // 3
            "000110001110011110110110110110111111000110000110000110", // 4
            "111111110000110000111110000011000011000011110011011110", // 5
            "001111011000110000111110110011110011110011110011011110", // 6
            "111111110011000011000110000110001100001100011000011000", // 7
            "011110110011110011110011011110110011110011110011011110", // 8
            "011110110011110011110011110011011111000011000110111100", // 9
            "000000000000000000000000111111111111000000000000000000", // minus
            "000000000011000110011100110000011100000110000011000000"  // <1
        };

        // Edge light, enamel, lower bevel, reflected light. Heavy strikes use hot amber,
        // lime or electric yellow against the corresponding normal numeral colour.
        static readonly uint[,] Ramps = {
            { 0xfffef2, 0xffedab, 0xffbf52, 0xb75c24 },
            { 0xffffec, 0xe4ffb4, 0x91eaa8, 0x387974 },
            { 0xf3ffff, 0xacfaff, 0x58d9ff, 0x4260d6 },
            { 0xfffed1, 0xffcf41, 0xff8726, 0xd43c25 },
            { 0xffffdf, 0xffeb65, 0xffaf38, 0xc35a26 },
            { 0xffffec, 0xfff066, 0xff9e42, 0xd23c8e },
            { 0xfff5e9, 0xff9f8a, 0xff495c, 0xbc2550 }
        };
        // Paired normal and heavy surfaces, followed by the dark separator colour.
        static readonly uint[,] Enamels = {
            { 0xf8ffff, 0xb6fcff, 0x52dffc, 0x237cd2, 0xffffff, 0xe2ffff, 0x85f8ff, 0x238bf6, 0x10233e }, // Frost
            { 0xe1faff, 0xc9b1ff, 0xa882ff, 0x5534b2, 0xffffff, 0xffdafe, 0xdc95ff, 0x6844ed, 0x201637 }, // Astral
            { 0xfff3cf, 0xffcc59, 0xff8f32, 0xcd3b18, 0xffffe8, 0xfff768, 0xffb00d, 0xef3a0d, 0x391320 }, // Flame
            { 0xfff4ff, 0xffc8ec, 0xff91d5, 0xc14989, 0xffffff, 0xffefd2, 0xffb6ea, 0xc63d92, 0x381632 }, // Pearl
            { 0xebff92, 0xebff92, 0x7de773, 0x7de773, 0xfffcc2, 0xfffcc2, 0xbcff4e, 0xbcff4e, 0x112330 }  // Arcade
        };
        Texture2D atlas;

        static char Ink(int style, int glyph, int x, int y)
        {
            if (y < 2 || y >= 20) return '.';
            x -= style == 0 || style == 3 ? 2 + (19-y)/5 : style <= 2 ? 3 + (19-y)/7 : 4;
            if (x < 0 || x >= 12) return '.';
            if (style == 0) return Signs[glyph][(y-2)/2*6 + x/2] == '1' ? '#' : '.';
            return ArtDigitForms.Faces[style][glyph][(y-2)*12+x];
        }

        static int Shade(int style, int glyph, int x, int y)
        {
            char ink = Ink(style,glyph,x,y);
            if (ink != '.')
            {
                if (ink == '*') return 0;
                if (ink == '+') return 3;
                if (style == 0 || style == 3)
                {
                    if (Ink(style,glyph,x,y-1) == '.' || y <= 3) return 0;
                    if (Ink(style,glyph,x,y+1) == '.') return 3;
                }
                return y < 10 ? 1 : 2;
            }
            for (int dy=-2; dy<=2; dy++)
            for (int dx=-2; dx<=2; dx++)
                if (dx*dx+dy*dy <= 5 && Ink(style,glyph,x+dx,y+dy) != '.') return 4;
            return Ink(style,glyph,x-1,y-4) != '.' || Ink(style,glyph,x-2,y-4) != '.' ? 5 : 6;
        }

        static uint Colour(int style, int row, int shade)
        {
            if (shade == 5) return 0x150f26;
            if (shade == 4) return style == 0 ? 0x251727u : Enamels[style-1,8];
            if (style == 0 || row == 6) return Ramps[row,shade];
            return Enamels[style-1,(row >= 3 ? 4 : 0)+shade];
        }

        void Bake()
        {
            var pixels = new Color32[Columns*W*AtlasRows*H];
            for (int style=0; style<ArtDigitForms.Faces.Length; style++)
            for (int glyph=0; glyph<Columns; glyph++)
            for (int y=0; y<H; y++)
            for (int x=0; x<W; x++)
            {
                int shade = Shade(style,glyph,x,y);
                if (shade == 6) continue;
                // Keep the full outline under the word. Only a one-pixel leading seam
                // travels with each face, separating overlapping strokes such as 88.
                bool seam = shade == 4 && Ink(style,glyph,x+1,y) != '.';
                for (int left=x-1; seam && left>=0; --left)
                    seam = Ink(style,glyph,left,y) == '.';
                int first = shade >= 4 && !seam ? Outline : 0;
                for (int r=first; r<(shade >= 4 ? Rows : Outline); r++)
                {
                    uint rgb = Colour(style,r,shade);
                    pixels[((style*Rows+r+1)*H-1-y)*W*Columns + glyph*W+x] = new Color32(
                        (byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb,shade==5 ? (byte)171 : (byte)255);
                }
            }
            atlas = new Texture2D(W*Columns,H*AtlasRows,TextureFormat.RGBA32,false) {
                name = "Clockwork digits", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            atlas.SetPixels32(pixels);
            atlas.Apply(false,true);
        }

        // Reserve the widest pop, not the current scale. Every digit lands on integer
        // boundaries so held numbers never shimmer even as their neighbours animate.
        static int Peak(BattleReport.Pop p) => p.Heavy ? 22 : 19;
        // Overlap the 12px faces by one pixel at rest; scale the pitch with the pop.
        static int Advance(int size) => Mathf.RoundToInt(11f*size/Step);
        static int CellWidth(int size) => Mathf.RoundToInt(W*size/(float)Step);
        static int Span(int length, int size) => (length-1)*Advance(size)+CellWidth(size);
        internal static int HalfWidth(BattleReport.Pop p) => (Span(p.Label.Length,Peak(p))+1)/2 + 2;

        internal void Draw(BattleReport.Pop p, int theme, int rise) => Draw(p,theme,rise,0);

        internal void Draw(BattleReport.Pop p, int theme, int rise, int style)
        {
            float t = p.Age;
            int rest = p.Heavy ? 19 : Step;
            int size = Mathf.RoundToInt(t < .05f ? Mathf.Lerp(rest,Peak(p),t/.05f) :
                Mathf.Lerp(Peak(p),rest,(t-.05f)/.078f));
            int pitch = Advance(size), w = CellWidth(size), h = Mathf.RoundToInt(H*size/(float)Step);
            int x = p.LabelX - Span(p.Label.Length,size)/2;
            float fade = Mathf.Clamp01((BattleReport.FloatLife-t)/.24f);
            float shift = 6*Mathf.Clamp01(t/.095f) + (rise-6)*Mathf.Clamp01((t-.315f)/(BattleReport.FloatLife-.315f));
            int y = p.LabelY - Mathf.RoundToInt(shift) - h/2;
            Paint(p.Label,style,Row(theme,p.Heavy,p.Actor < 0),x,y,w,h,pitch,fade);
        }

        static int Row(int theme, bool heavy, bool hurt) => hurt ? 6 : (heavy ? 3 : 0) + (theme >= 0 && theme < 3 ? theme : 0);

        internal void Preview(Rect bounds, int style, int theme, string text, bool heavy = false, bool hurt = false)
        {
            if (Event.current.type != EventType.Repaint || string.IsNullOrEmpty(text)) return;
            int size = heavy ? 19 : Step;
            int height = Mathf.RoundToInt(H*size/(float)Step);
            float scale = Mathf.Min(2f, Mathf.Min(bounds.width/Span(text.Length,size),bounds.height/height));
            if (scale <= 0) return;
            int w = Mathf.RoundToInt(CellWidth(size)*scale), h = Mathf.RoundToInt(height*scale);
            int pitch = Mathf.RoundToInt(Advance(size)*scale);
            int span = (text.Length-1)*pitch+w;
            if (span > bounds.width && text.Length > 1)
            {
                pitch--;
                span = (text.Length-1)*pitch+w;
            }
            if (w < 1 || h < 1 || pitch < 1) return;
            int x = Mathf.RoundToInt(bounds.x+(bounds.width-span)*.5f);
            int y = Mathf.RoundToInt(bounds.y+(bounds.height-h)*.5f);
            Paint(text,style,Row(theme,heavy,hurt),x,y,w,h,pitch,1);
        }

        void Paint(string text, int style, int row, int x, int y, int w, int h, int pitch, float fade)
        {
            if (!atlas) Bake();
            int first = style >= 0 && style < ArtDigitForms.Faces.Length ? style*Rows : 0;
            var old = GUI.color;
            GUI.color = new Color(1,1,1,fade);
            for (int layer=0; layer<2; ++layer)
            for (int i=0; i<text.Length; ++i)
            {
                char c = text[i];
                int glyph = c >= '0' && c <= '9' ? c-'0' : c=='<' ? 11 : 10;
                GUI.DrawTextureWithTexCoords(new Rect(x+pitch*i,y,w,h),atlas,
                    new Rect(glyph/(float)Columns,(first+(layer==0 ? Outline : row))/(float)AtlasRows,1f/Columns,1f/AtlasRows));
            }
            GUI.color = old;
        }

        internal void Dispose()
        {
            if (atlas) Object.Destroy(atlas);
            atlas = null;
        }
    }
}
