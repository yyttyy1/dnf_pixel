using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Hammered brass and blue-black iron. All coordinates are on the 1280 x 720 HUD.
        static readonly Color32 ForgeInk = new Color32(16,13,28,255), ForgeIron = new Color32(37,33,51,255),
            ForgeSteel = new Color32(75,69,87,255), ForgeBronze = new Color32(121,65,42,255),
            ForgeBrass = new Color32(211,139,61,255), ForgeLight = new Color32(255,216,126,255),
            ForgeIvory = new Color32(255,247,214,255), ForgeRuby = new Color32(217,49,60,255),
            ForgeFlame = new Color32(255,121,81,255), ForgeSea = new Color32(39,119,215,255),
            ForgeIce = new Color32(99,223,255,255);

        // Empty glass and full glass share a silhouette. Clip the full version at its
        // meniscus instead of regenerating art or drawing one GUI quad per pixel.
        readonly Texture2D[] forgeGlass = new Texture2D[4];

        void DisposeForge()
        {
            for (int i=0;i<forgeGlass.Length;i++)
            {
                if (forgeGlass[i]) UnityEngine.Object.Destroy(forgeGlass[i]);
                forgeGlass[i]=null;
            }
        }

        static Color32 ForgePixel(int u,int v,bool mp,bool full)
        {
            int x=u-54,y=v-30, ax=Mathf.Abs(x),ay=Mathf.Abs(y), d=x*x+y*y;
            int facing=mp ? -x : x;
            bool light=facing+y<0;
            Color32 liquid=mp ? ForgeSea : ForgeRuby, shine=mp ? ForgeIce : ForgeFlame;
            Color32 deep=mp ? new Color32(37,50,126,255) : new Color32(127,23,55,255);
            Color32 rim=mp ? new Color32(190,248,255,255) : new Color32(255,199,137,255);
            if (d<=400)
            {
                // Glass lens: dark horizon, bevel, reflected upper window and lower caustic.
                Color32 c=full ? (d>326 || y< -13 ? deep : y>8 ? shine : liquid) :
                    (d>326 || y< -10 ? ForgeInk : ForgeIron);
                if (full && y>11 && d<290 && facing<8) c=rim;
                if (d>304 && d<363 && facing>5 && y>4) c=full ? shine : ForgeSteel;
                if (d>227 && d<309 && facing< -4 && y< -3) c=full ? rim : ForgeSteel;
                if ((facing+10)*(facing+10)+(y+12)*(y+12)<10 ||
                    (facing>=-16 && facing<=-14 && y>=-7 && y<=-4)) c=ForgeIvory;
                return c;
            }
            // Lugs at the poles, crossed flutes on the four diagonal shoulders.
            if (ax+Mathf.Abs(ay-25)<=4 || ay+Mathf.Abs(ax-25)<=4)
            {
                int edge=Mathf.Min(ax+Mathf.Abs(ay-25),ay+Mathf.Abs(ax-25));
                return edge==4 ? ForgeInk : edge==3 ? ForgeLight : edge==2 ? ForgeBronze : edge==0 ? ForgeIvory : liquid;
            }
            if (d<752 && Mathf.Abs(ax-ay)<=4 && d>510)
                return d>690 ? ForgeInk : Mathf.Abs(ax-ay)<2 ? ForgeLight : ForgeBrass;
            if (d<470) return ForgeInk;
            if (d<507) return light ? ForgeBronze : ForgeLight;
            if (d<591) return (ax%5==0 && ay>ax || ay%5==0 && ax>ay) ? ForgeBrass : ForgeIron;
            if (d<642) return light ? ForgeLight : ForgeBrass;
            if (d<687) return light ? ForgeBrass : ForgeBronze;
            if (d<736) return ForgeInk;
            // Three swept, stepped vanes point away from the hotbar.
            if (x<=-17)
            {
                for (int i=0;i<3;i++)
                {
                    int w=54-i*6, t=w+x;
                    if (t<0) continue;
                    int depth=y+18-i*9-t/3;
                    if (depth<0 || depth>8 || depth>t+1) continue;
                    if (depth==0 || depth==8 || depth>=t) return ForgeInk;
                    if (depth==1) return ForgeLight;
                    if (depth==2 || depth==6) return ForgeBrass;
                    return depth==7 ? ForgeBronze : ForgeSteel;
                }
            }
            return default;
        }

        Texture2D ForgeGlass(bool mp,bool full)
        {
            int id=(mp?2:0)+(full?1:0);
            if (forgeGlass[id]) return forgeGlass[id];
            const int w=84,h=60;
            var tex=new Texture2D(w,h,TextureFormat.RGBA32,false) {
                name="Forge lens "+id,filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp
            };
            var pixels=new Color32[w*h];
            for (int y=0;y<h;y++) for (int x=0;x<w;x++)
                pixels[(h-1-y)*w+(mp?w-1-x:x)]=ForgePixel(x,y,mp,full);
            tex.SetPixels32(pixels); tex.Apply(false,true);
            return forgeGlass[id]=tex;
        }

        void ForgeMeter(int x,int y,int width,float ratio,bool mp,int ticks)
        {
            // Reserve one pixel pair at each end for truly empty/full meters.
            int n=ratio<=0 ? 0 : ratio>=1 ? width : Mathf.Clamp(Mathf.RoundToInt(width*ratio),2,width-2);
            FRect(x-2,y-2,width+4,12,ForgeInk);
            FRect(x,y,width,8,ForgeSteel);
            if (n>0)
            {
                FRect(x,y,n,8,mp ? ForgeSea : ForgeRuby);
                FRect(x,y,n,2,mp ? ForgeIce : ForgeFlame);
                if (n>=2) FRect(x+n-2,y,2,8,ForgeIvory);
            }
            for (int i=1;i<ticks;i++) FRect(x+width*i/ticks-1,y,2,4,ForgeInk);
        }

        void ForgeOrb(int cx,bool mp,float amount,float max,float ratio)
        {
            int x=mp ? cx-58 : cx-110;
            GUI.DrawTexture(new Rect(x,594,168,120),ForgeGlass(mp,false));
            if (ratio>0)
            {
                int filled=ratio>=1 ? 120 : 18+2*Mathf.Clamp(Mathf.RoundToInt(41*ratio),1,40);
                GUI.DrawTextureWithTexCoords(new Rect(x,714-filled,168,filled),ForgeGlass(mp,true),
                    new Rect(0,0,1,filled/120f));
                if (ratio<1)
                {
                    int delta=59-filled;
                    int half=Mathf.FloorToInt(Mathf.Sqrt(Mathf.Max(0,1600-delta*delta)))-2;
                    if (half>0) FRect(cx-half,714-filled,2*half,2,mp ? ForgeIce : ForgeFlame);
                }
            }
            // Seat the readout inside the bezel, leaving the surface and the last
            // two rows of liquid visible. A low-life warning never blinks the digits.
            bool low=!mp && ratio<=.25f;
            Color32 rim=low ? ForgeFlame : mp ? ForgeIce : ForgeLight;
            FRect(cx-41,642,82,30,low ? ForgeRuby : ForgeBronze);
            FRect(cx-45,646,90,22,ForgeInk);
            FRect(cx-41,644,82,26,ForgeInk);
            FRect(cx-39,642,78,2,rim);
            FRect(cx-45,652,2,10,rim); FRect(cx+43,652,2,10,rim);
            int shown=mp ? Mathf.FloorToInt(amount) : Mathf.CeilToInt(amount);
            FText(cx-41,642,82,26,$"{shown}/{max:0}",18,low ? ForgeFlame : ForgeIvory,TextAnchor.MiddleCenter,true);
            string label=mp ? "魔力" : low ? "危急" : "生命";
            FText(cx-29,620,58,24,label,15,ForgeInk,TextAnchor.MiddleCenter,true);
            FText(cx-29,618,58,24,label,15,low ? ForgeFlame : ForgeIvory,TextAnchor.MiddleCenter,true);
        }

        void ForgeSlot(FightSlot slot,int i,int x)
        {
            bool note=!string.IsNullOrEmpty(slot.Note);
            bool timer=note && char.IsDigit(slot.Note[0]);
            Color32 metal=slot.Active ? ForgeIce : slot.Disabled ? ForgeSteel : ForgeBrass;
            Color32 key=slot.Active ? ForgeInk : slot.Disabled ? new Color32(212,209,222,255) : ForgeLight;
            FRect(x+2,622,60,82,ForgeInk);
            FRect(x+6,620,52,86,ForgeInk);
            FRect(x+4,624,56,56,metal);
            FRect(x+6,622,52,2,slot.Active ? ForgeIvory : slot.Disabled ? ForgeSteel : ForgeLight);
            FRect(x+6,626,52,52,ForgeIron);
            FRect(x+8,628,48,48,ForgeInk);
            // The disabled atlas is already desaturated; a second dark wipe hid the
            // icon during cooldown. Keep its silhouette above the countdown instead.
            FIcon(slot.Icon,x+8,628,48,slot.Disabled);
            float ready=Mathf.Clamp01(slot.Ready);
            if (note)
            {
                Color32 hint=slot.Active ? ForgeIce : timer ? ForgeIvory : slot.Disabled ? ForgeFlame : ForgeLight;
                FRect(x+5,652,54,24,new Color32(16,13,28,237));
                FText(x+5,650,54,26,slot.Note,timer ? 19 : 16,hint,TextAnchor.MiddleCenter,true);
            }
            if (ready<1 || slot.Active)
            {
                FRect(x+4,676,56,4,ForgeIron);
                int charge=ready>=1 ? 56 : Mathf.Min(27,Mathf.RoundToInt(28*ready))*2;
                if (charge>0) FRect(x+4,676,charge,4,timer || slot.Active ? ForgeIce : ForgeLight);
            }
            FRect(x+6,680,52,22,slot.Active ? ForgeIce : ForgeIron);
            FRect(x+10,702,44,2,slot.Active ? ForgeIvory : slot.Disabled ? ForgeSteel : ForgeBronze);
            FText(x+5,676,54,26,slot.Key,19,key,TextAnchor.MiddleCenter,true);
            FHover(i,x+2,620,60,86);
        }

        void ForgeTarget(FightRead f)
        {
            if (string.IsNullOrEmpty(f.Foe)) return;
            int half=f.Boss ? 256 : 184, x=640-half, width=half*2;
            FRect(x,16,width,56,ForgeInk);
            FRect(x-8,24,width+16,40,ForgeInk);
            FRect(x+2,18,width-4,52,ForgeBronze);
            FRect(x+4,20,width-8,48,ForgeIron);
            FRect(x+8,18,width-16,2,ForgeLight);
            for (int i=0;i<2;i++)
            {
                int cx=i==0?x:x+width;
                FRect(cx-8,30,16,28,ForgeBrass);
                FRect(cx-6,26,12,36,ForgeBrass);
                FRect(cx-4,30,8,28,ForgeBronze);
                FRect(cx-4,40,8,8,f.Boss ? ForgeFlame : ForgeLight);
                FRect(cx-2,40,4,4,ForgeIvory);
            }
            if (f.Boss)
            {
                // A three-prong crown replaces a text-heavy boss badge.
                FRect(x+20,33,24,10,ForgeBrass);
                FRect(x+20,29,4,8,ForgeLight); FRect(x+40,29,4,8,ForgeLight);
                FRect(x+30,25,4,12,ForgeLight); FRect(x+30,37,4,4,ForgeRuby);
            }
            int tx=x+(f.Boss ? 54 : 18);
            FText(tx,21,x+width-158-tx,30,f.Foe,20,ForgeIvory,TextAnchor.MiddleLeft,true);
            FText(x+width-158,21,140,30,$"{Mathf.CeilToInt(f.Life)} / {f.MaxLife:0}",17,ForgeLight,TextAnchor.MiddleRight);
            ForgeMeter(x+18,54,width-36,Mathf.Clamp01(f.Life/Mathf.Max(1f,f.MaxLife)),false,f.Boss?10:4);
            if (f.More>0)
            {
                FRect(x+width+12,26,48,32,ForgeInk);
                FRect(x+width+14,28,44,2,ForgeBrass);
                FText(x+width+12,26,48,32,"+"+f.More,16,ForgeIvory);
            }
        }

        void DrawForge(FightRead f)
        {
            FRect(24,22,236,36,ForgeInk); FRect(30,18,224,44,ForgeInk);
            FRect(30,20,224,2,ForgeBrass); FRect(30,58,224,2,ForgeBronze);
            FRect(28,24,68,32,ForgeBronze); FRect(96,24,160,32,ForgeIron);
            FRect(30,24,64,2,ForgeLight);
            FText(29,24,66,32,"Lv."+f.Level,16,ForgeIvory,TextAnchor.MiddleCenter,true);
            FText(105,24,142,32,f.Name,17,ForgeIvory,TextAnchor.MiddleLeft);
            ForgeTarget(f);
            int count=f.Slots.Length;
            // Extra gaps separate movement and the optional equipped skills.
            int width=count*64+8+(count>7 ? 8 : 0), left=640-width/2;
            float hp=Mathf.Clamp01(f.Hp/Mathf.Max(1f,f.MaxHp)), mp=Mathf.Clamp01(f.Mp/Mathf.Max(1f,f.MaxMp));
            FRect(left-18,598,width+36,112,ForgeInk);
            FRect(left-20,600,width+40,108,ForgeBrass);
            FRect(left-20,602,width+40,104,ForgeIron);
            FRect(left-16,616,width+32,86,ForgeSteel);
            ForgeMeter(left,604,width/2-10,hp,false,5);
            ForgeMeter(650,604,width/2-10,mp,true,5);
            FRect(632,604,16,8,ForgeBrass); FRect(636,600,8,16,ForgeBrass);
            FRect(636,604,8,8,ForgeLight); FRect(638,606,4,4,ForgeIvory);
            for (int i=0;i<count;i++) ForgeSlot(f.Slots[i],i,left+64*i+(i>=5?8:0)+(i>=7?8:0));
            ForgeOrb(left-62,false,f.Hp,f.MaxHp,hp);
            ForgeOrb(1280-left+62,true,f.Mp,f.MaxMp,mp);
        }
    }
}
