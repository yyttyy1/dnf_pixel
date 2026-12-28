using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // A single stamp under the player portrait. It follows the combat clock,
        // not wall time: pausing or changing skins cannot restart the impact.
        readonly ComboArt comboArt = new ComboArt();
        void OnDisable() => comboArt.Release();

        void DrawCombo(int count, float age)
        {
            float fade = Mathf.Clamp01((BattleReport.WindowMs-age)/260f);
            if (fade <= 0) return;
            float impact = age < 42 ? Mathf.Clamp01(age/42) : Mathf.Clamp01((180-age)/138);
            float kick = impact*impact;
            float scale = Mathf.Min(2f + .35f*kick, 212f/comboArt.Width(count));
            int lift = Mathf.RoundToInt(4*kick+8*(1-fade));
            comboArt.Draw(22,181-lift,scale,fade);
        }
    }

    internal sealed class ComboArt
    {
        // 11 x 15 bronze cuts, most significant bit at the left. The stepped
        // shear and keyed overlap are shared by the count and the lettering.
        static readonly int[,] Numerals = {
            { 0x1fc,0x3fe,0x7ff,0x78f,0x78f,0x78f,0x78f,0x78f,0x78f,0x78f,0x78f,0x78f,0x7ff,0x3fe,0x1fc },
            { 0x03c,0x07c,0x0fc,0x1fc,0x1fc,0x13c,0x03c,0x03c,0x03c,0x03c,0x03c,0x03c,0x1ff,0x1ff,0x1ff },
            { 0x3fe,0x7ff,0x7ff,0x70f,0x00f,0x01f,0x03e,0x07c,0x0f8,0x1f0,0x3e0,0x7c0,0x7ff,0x7ff,0x7ff },
            { 0x7fe,0x7ff,0x7ff,0x00f,0x00f,0x01f,0x1fe,0x1fc,0x1fe,0x00f,0x00f,0x00f,0x7ff,0x7ff,0x7fe },
            { 0x03e,0x07e,0x0fe,0x1fe,0x3de,0x79e,0x71e,0x71e,0x7ff,0x7ff,0x7ff,0x01e,0x01e,0x01e,0x01e },
            { 0x7ff,0x7ff,0x7ff,0x780,0x780,0x7fe,0x7ff,0x7ff,0x00f,0x00f,0x00f,0x70f,0x7ff,0x3fe,0x1fc },
            { 0x1fe,0x3fe,0x7fe,0x780,0x780,0x7fe,0x7ff,0x7ff,0x78f,0x78f,0x78f,0x78f,0x7ff,0x3fe,0x1fc },
            { 0x7ff,0x7ff,0x7ff,0x70f,0x01f,0x01e,0x03e,0x03c,0x07c,0x078,0x0f8,0x0f0,0x1f0,0x1e0,0x1e0 },
            { 0x1fc,0x3fe,0x7ff,0x78f,0x78f,0x78f,0x3fe,0x1fc,0x3fe,0x78f,0x78f,0x78f,0x7ff,0x3fe,0x1fc },
            { 0x1fc,0x3fe,0x7ff,0x78f,0x78f,0x78f,0x78f,0x7ff,0x3ff,0x1ff,0x00f,0x00f,0x3ff,0x3fe,0x3fc }
        };
        static readonly int[,] Letters = {
            { 31,63,48,48,48,63,31 }, { 30,63,51,51,51,63,30 }, { 99,119,127,127,107,99,99 },
            { 62,51,51,62,51,51,62 }, { 30,63,51,51,51,63,30 }
        };
        // Top light, enamel, lower facet, ground edge and spark.
        static readonly uint[,] Ramp = {
            { 0xfffee0,0xffda62,0xff9837,0xc33f21,0xffe591 },
            { 0xffffcc,0xffbc36,0xff6325,0xc51043,0xffd740 },
            { 0xfff8ff,0xffa5ec,0xff468a,0xa61968,0xffcfe4 },
            { 0xf9ffff,0x88ffff,0x4aa4ff,0x773be1,0xa7fcff }
        };
        const int W=168, H=26;
        const uint Edge=0x211423;
        readonly uint[] ink = new uint[W*H];
        readonly Color32[] image = new Color32[W*H];
        Texture2D texture;
        int current, width;

        void Star(int x, int y, uint colour)
        {
            int p=y*W+x;
            ink[p-2*W]=ink[p+2*W]=ink[p-1]=ink[p+1]=colour;
            ink[p-W]=ink[p]=ink[p+W]=0xfffce1;
        }

        // Upload once per changed count. A single quad per repaint keeps the
        // outline, drop shadow and letter spacing together during the bounce.
        internal int Width(int count)
        {
            if (texture && current==count) return width;
            if (!texture) texture = new Texture2D(W,H,TextureFormat.RGBA32,false) {
                name="Bell strike", filterMode=FilterMode.Point, wrapMode=TextureWrapMode.Clamp
            };
            System.Array.Clear(ink,0,ink.Length);
            int tier=count>=100 ? 3 : count>=30 ? 2 : count>=10 ? 1 : 0;
            int cursor=4;
            foreach (char ch in count.ToString())
            {
                int digit=ch-'0';
                if (digit==1) cursor-=2;
                for (int y=0;y<15;y++)
                {
                    int line=Numerals[digit,y];
                    int row=(4+y)*W+cursor+(14-y)/3;
                    bool leading=true;
                    for (int x=0;x<11;x++)
                    {
                        int bit=1<<(10-x);
                        if ((line&bit)==0) continue;
                        if (leading) { ink[row+x-1]=Edge; leading=false; }
                        int tint=y==0 || (y<12 && (Numerals[digit,y-1]&bit)==0) ? 0 :
                            y==14 || (Numerals[digit,y+1]&bit)==0 ? 3 : y<7 ? 1 : 2;
                        ink[row+x]=Ramp[tier,tint];
                    }
                }
                cursor+=11;
            }
            cursor+=3;
            for (int i=0;i<5;i++)
            for (int y=0;y<7;y++)
            for (int x=0;x<(i==2 ? 7 : 6);x++)
                if ((Letters[i,y] & ((i==2 ? 64 : 32)>>x))!=0)
                    ink[(11+y)*W+cursor+i*7+(i>2 ? 1 : 0)+x+(6-y)/3]=y<4 ? 0xfffbeau : Ramp[tier,y==6 ? 2 : 4];
            for (int x=0;x<36;x++)
                ink[19*W+cursor+x-2]=Ramp[tier,x<22 ? 2 : 1];
            if (tier>=1)
            {
                for (int x=0;x<21;x++)
                    if (x<15 || x==17 || x==20) ink[9*W+cursor+x+4]=Ramp[tier,1];
                Star(cursor+35,7,Ramp[tier,4]);
            }
            if (tier>=2) Star(cursor+29,5,Ramp[tier,1]);
            if (tier>=3) Star(cursor+24,7,Ramp[tier,2]);
            width=cursor+41;
            for (int y=0;y<H;y++)
            for (int x=0;x<width;x++)
            {
                int p=y*W+x;
                uint c=ink[p];
                if (c==0 && x>0 && y>0 && y<H-1)
                {
                    if ((ink[p-1]|ink[p+1]|ink[p-W]|ink[p+W]|ink[p-W-1]|ink[p+W+1]|ink[p+W-1]|ink[p-W+1])!=0) c=Edge;
                    else if (y>=3 && (ink[p-2*W]|ink[p-2*W-1]|ink[p-3*W-1])!=0) c=0x120f1a;
                }
                image[(H-1-y)*W+x]=new Color32((byte)(c>>16),(byte)(c>>8),(byte)c,c==0 ? (byte)0 : (byte)255);
            }
            texture.SetPixels32(image);
            texture.Apply(false,false);
            current=count;
            return width;
        }

        internal void Draw(int x, int center, float scale, float fade)
        {
            int h=Mathf.RoundToInt(H*scale);
            var old=GUI.color;
            GUI.color=new Color(1,1,1,fade);
            GUI.DrawTextureWithTexCoords(new Rect(x,center-h/2,Mathf.RoundToInt(width*scale),h),texture,new Rect(0,0,width/(float)W,1));
            GUI.color=old;
        }

        internal void Release()
        {
            if (texture) Object.Destroy(texture);
            texture=null;
        }
    }
}
