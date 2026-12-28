using UnityEngine;

namespace DnfPixel.Adventure
{
    // Twelve hand-lettered 6 x 9 cells. One reusable point-filtered atlas for the three
    // sword HUDs, their heavy variants and a shared negative palette for player damage.
    internal sealed class ArtDigits
    {
        const int W = 20, H = 24, Step = 16, Rows = 8, Columns = 12;
        const int Outline = Rows-1;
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
        Texture2D atlas;

        static bool Face(int glyph, int x, int y)
        {
            if (y < 2 || y >= 20) return false;
            x -= 2 + (19-y) / 5;
            return x >= 0 && x < 12 && Signs[glyph][(y-2)/2*6 + x/2] == '1';
        }

        static int Shade(int glyph, int x, int y)
        {
            if (Face(glyph,x,y))
            {
                if (!Face(glyph,x,y-1) || y <= 3) return 0;
                if (!Face(glyph,x,y+1)) return 3;
                return y < 10 ? 1 : 2;
            }
            for (int dy=-2; dy<=2; dy++)
            for (int dx=-2; dx<=2; dx++)
                if (dx*dx+dy*dy <= 5 && Face(glyph,x+dx,y+dy)) return 4;
            return Face(glyph,x-1,y-4) || Face(glyph,x-2,y-4) ? 5 : 6;
        }

        void Bake()
        {
            var pixels = new Color32[Columns*W*Rows*H];
            for (int glyph=0; glyph<Columns; glyph++)
            for (int y=0; y<H; y++)
            for (int x=0; x<W; x++)
            {
                int shade = Shade(glyph,x,y);
                if (shade == 6) continue;
                // Put the shared edge and shadow below all faces. At compact spacing
                // the next glyph's left edge would otherwise nick the slanted strokes.
                for (int r=shade >= 4 ? Outline : 0; r<(shade >= 4 ? Rows : Outline); r++)
                {
                    uint rgb = shade == 5 ? 0x150f26u : shade == 4 ? 0x251727u : Ramps[r,shade];
                    pixels[((r+1)*H-1-y)*W*Columns + glyph*W+x] = new Color32(
                        (byte)(rgb>>16),(byte)(rgb>>8),(byte)rgb,shade==5 ? (byte)171 : (byte)255);
                }
            }
            atlas = new Texture2D(W*Columns,H*Rows,TextureFormat.RGBA32,false) {
                name = "Clockwork digits", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            atlas.SetPixels32(pixels);
            atlas.Apply(false,true);
        }

        // Reserve the widest pop, not the current scale. Every digit lands on integer
        // boundaries so held numbers never shimmer even as their neighbours animate.
        static int Peak(BattleReport.Pop p) => p.Heavy ? 22 : 19;
        static int Advance(int size) => size - 2;
        static int CellWidth(int size) => Mathf.RoundToInt(W*size/(float)Step);
        static int Span(int length, int size) => (length-1)*Advance(size)+CellWidth(size);
        internal static int HalfWidth(BattleReport.Pop p) => (Span(p.Label.Length,Peak(p))+1)/2 + 2;

        internal void Draw(BattleReport.Pop p, int theme, int rise)
        {
            if (!atlas) Bake();
            float t = p.Age;
            int rest = p.Heavy ? 19 : Step;
            int size = Mathf.RoundToInt(t < .05f ? Mathf.Lerp(rest,Peak(p),t/.05f) :
                Mathf.Lerp(Peak(p),rest,(t-.05f)/.078f));
            int pitch = Advance(size), w = CellWidth(size), h = Mathf.RoundToInt(H*size/(float)Step);
            int x = p.LabelX - Span(p.Label.Length,size)/2;
            float fade = Mathf.Clamp01((BattleReport.FloatLife-t)/.24f);
            float shift = 6*Mathf.Clamp01(t/.095f) + (rise-6)*Mathf.Clamp01((t-.315f)/(BattleReport.FloatLife-.315f));
            int y = p.LabelY - Mathf.RoundToInt(shift) - h/2;
            int row = p.Actor < 0 ? 6 : p.Heavy ? theme+3 : theme;
            var old = GUI.color;
            GUI.color = new Color(1,1,1,fade);
            for (int layer=0; layer<2; ++layer)
            for (int i=0; i<p.Label.Length; ++i)
            {
                char c = p.Label[i];
                int glyph = c >= '0' && c <= '9' ? c-'0' : c=='<' ? 11 : 10;
                GUI.DrawTextureWithTexCoords(new Rect(x+pitch*i,y,w,h),atlas,
                    new Rect(glyph/(float)Columns,(layer==0 ? Outline : row)/(float)Rows,1f/Columns,1f/Rows));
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
