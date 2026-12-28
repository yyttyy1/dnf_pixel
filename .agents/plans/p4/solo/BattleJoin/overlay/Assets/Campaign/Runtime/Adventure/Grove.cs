using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // A hanging waystone, with a brass wick and a sprig pointing into the field.
        // The ten hearts and ten dew beads read the actual resource fractions, not level.
        static class GroveInk
        {
            internal static readonly Color Edge = new Color32(28,21,32,255),
                Bark = new Color32(69,42,38,255), Oak = new Color32(142,81,47,255),
                Honey = new Color32(216,145,73,255), Sun = new Color32(255,206,105,255),
                Ivory = new Color32(255,244,204,255), Pine = new Color32(23,46,46,255),
                Spruce = new Color32(34,83,62,255), Moss = new Color32(89,151,67,255),
                Lime = new Color32(180,223,91,255), Pit = new Color32(16,28,35,255),
                Ash = new Color32(64,74,77,255), Mist = new Color32(171,192,179,255),
                Wine = new Color32(150,45,59,255), Rose = new Color32(251,81,81,255),
                Peach = new Color32(255,163,130,255), Lake = new Color32(40,100,160,255),
                Rain = new Color32(50,178,219,255), Ice = new Color32(147,246,245,255);
        }

        void GroveCut(int x,int y,int w,int h,Color c,int step=4)
        {
            FRect(x+step,y,w-2*step,h,c);
            FRect(x,y+step,w,h-2*step,c);
        }

        void GroveSprig(int x,int y,int side)
        {
            void Leaf(int u,int v,int w,int h,Color c) => FRect(x+(side>0?u:-u-w),y+v,w,h,c);
            Leaf(0,12,12,8,GroveInk.Edge); Leaf(6,6,14,10,GroveInk.Edge); Leaf(12,0,14,12,GroveInk.Edge);
            Leaf(4,12,10,4,GroveInk.Spruce); Leaf(10,8,8,6,GroveInk.Moss); Leaf(14,4,10,6,GroveInk.Moss);
            Leaf(16,2,8,4,GroveInk.Lime); Leaf(10,6,6,4,GroveInk.Lime); Leaf(6,10,6,4,GroveInk.Lime);
            Leaf(10,16,14,8,GroveInk.Edge); Leaf(16,20,12,8,GroveInk.Edge);
            Leaf(12,18,10,4,GroveInk.Moss); Leaf(18,22,8,4,GroveInk.Spruce); Leaf(14,18,6,2,GroveInk.Lime);
        }

        void GroveLamp()
        {
            GroveCut(26,36,48,48,GroveInk.Edge,8);
            GroveCut(30,40,40,40,GroveInk.Oak,6);
            GroveCut(34,44,32,32,GroveInk.Sun);
            FRect(40,46,20,24,GroveInk.Honey);
            FRect(42,54,16,16,GroveInk.Sun); FRect(46,50,6,14,GroveInk.Sun);
            FRect(46,58,8,12,GroveInk.Ivory); FRect(50,54,4,8,GroveInk.Ivory);
            FRect(36,44,4,32,GroveInk.Bark); FRect(60,44,4,32,GroveInk.Bark);
            GroveCut(26,32,48,14,GroveInk.Edge); FRect(30,36,40,6,GroveInk.Oak);
            FRect(32,36,36,2,GroveInk.Sun); FRect(34,38,10,2,GroveInk.Honey);
            GroveCut(26,74,48,14,GroveInk.Edge); FRect(30,78,40,6,GroveInk.Oak);
            FRect(32,78,36,2,GroveInk.Honey); FRect(42,86,16,8,GroveInk.Edge);
            FRect(46,86,8,6,GroveInk.Honey); FRect(48,92,4,6,GroveInk.Edge);
            FRect(44,98,12,8,GroveInk.Edge); FRect(46,100,8,4,GroveInk.Sun);
            GroveSprig(46,12,-1); GroveSprig(50,8,1);
            FRect(44,24,12,12,GroveInk.Edge); FRect(46,26,8,8,GroveInk.Honey);
            FRect(48,28,4,4,GroveInk.Ivory);
        }

        // Reserve column eleven for a complete segment, including the very last heart.
        static int GroveFill(float amount) => amount<=0 ? 0 : amount>=1 ? 22 :
            2*Mathf.Clamp(Mathf.CeilToInt(amount*11f),1,10);

        void GroveHeart(int x,int y,float amount)
        {
            int fill = GroveFill(amount);
            void Band(int u,int v,int w,int h,Color c)
            {
                FRect(x+u,y+v,w,h,GroveInk.Ash);
                if (fill>u) FRect(x+u,y+v,Mathf.Min(w,fill-u),h,c);
            }
            Band(2,0,6,2,GroveInk.Peach); Band(14,0,6,2,GroveInk.Peach);
            Band(0,2,10,2,GroveInk.Rose); Band(12,2,10,2,GroveInk.Rose);
            Band(0,4,22,6,GroveInk.Rose); Band(2,10,18,2,GroveInk.Rose);
            Band(4,12,14,2,GroveInk.Wine); Band(6,14,10,2,GroveInk.Wine);
            Band(8,16,6,2,GroveInk.Wine); Band(10,18,2,2,GroveInk.Wine);
            if (fill>=8) FRect(x+4,y+4,4,4,GroveInk.Ivory);
        }

        void GroveVitals(FightRead f)
        {
            GroveCut(44,12,258,42,GroveInk.Edge,6);
            GroveCut(48,16,250,36,GroveInk.Spruce);
            FRect(70,16,216,2,GroveInk.Moss); FRect(76,16,36,2,GroveInk.Lime);
            FRect(146,22,2,16,GroveInk.Moss);
            FText(78,16,64,26,$"Lv.{f.Level}",16,GroveInk.Sun,TextAnchor.MiddleCenter,true);
            FText(156,16,132,26,f.Name,17,GroveInk.Ivory,TextAnchor.MiddleLeft,true);
            GroveCut(40,40,410,64,GroveInk.Edge,6); GroveCut(44,44,402,54,GroveInk.Oak);
            FRect(70,44,368,2,GroveInk.Honey); FRect(78,44,66,2,GroveInk.Sun);
            FRect(66,98,370,2,GroveInk.Bark);
            GroveCut(54,48,388,46,GroveInk.Bark); GroveCut(58,50,382,42,GroveInk.Pit);
            float hp=Mathf.Clamp01(f.Hp/Mathf.Max(1f,f.MaxHp)), mp=Mathf.Clamp01(f.Mp/Mathf.Max(1f,f.MaxMp));
            for (int i=0;i<10;++i)
            {
                int x=82+i*26;
                GroveHeart(x,54,hp*10-i);
                int width=GroveFill(mp*10-i);
                FRect(x,78,22,8,GroveInk.Ash);
                if (width==0) continue;
                FRect(x,78,width,10,GroveInk.Lake); FRect(x,78,width,8,GroveInk.Rain);
                FRect(x,78,width,2,GroveInk.Ice);
                if (width>=6) FRect(x+2,80,4,2,GroveInk.Ivory);
            }
            FText(342,51,90,22,$"{Mathf.CeilToInt(f.Hp)}/{f.MaxHp:0}",16,hp<=.25f ? GroveInk.Peach : GroveInk.Ivory,TextAnchor.MiddleRight,true);
            FText(342,72,90,20,$"{Mathf.FloorToInt(f.Mp)}/{f.MaxMp:0}",16,GroveInk.Ice,TextAnchor.MiddleRight);
            GroveLamp(); GroveSprig(428,26,1);
        }

        void GroveFoe(FightRead f)
        {
            if (string.IsNullOrEmpty(f.Foe)) return;
            int w=f.Boss?400:352, x=698-w/2;
            GroveCut(x,20,w,54,GroveInk.Edge,6); GroveCut(x+4,24,w-8,46,GroveInk.Bark);
            FRect(x+10,24,w-20,2,GroveInk.Oak);
            Color accent=f.Boss?GroveInk.Sun:GroveInk.Lime;
            int extra=f.More>0?52:0;
            FText(x+22,26,w-144-extra,26,f.Foe,18,accent,TextAnchor.MiddleLeft,true);
            if (extra!=0) FText(x+w-120-extra,26,extra,26,"+"+f.More,16,GroveInk.Mist);
            FText(x+w-120,26,100,26,$"{Mathf.CeilToInt(f.Life)}/{f.MaxLife:0}",16,GroveInk.Ivory,TextAnchor.MiddleRight);
            FRect(x+12,52,w-24,16,GroveInk.Pit);
            float ratio=Mathf.Clamp01(f.Life/Mathf.Max(1f,f.MaxLife));
            int fill=ratio<=0 ? 0 : ratio>=1 ? w-28 : Mathf.Clamp(Mathf.RoundToInt(ratio*(w-28)),2,w-30);
            if (fill>0)
            {
                FRect(x+14,54,fill,12,GroveInk.Wine); FRect(x+14,54,fill,8,GroveInk.Rose);
                FRect(x+14,54,fill,2,GroveInk.Peach);
            }
            for (int i=1;i<4;++i) FRect(x+14+i*(w-28)/4,54,2,12,GroveInk.Pit);
            for (int s=-1;s<=1;s+=2)
            {
                int end=698+s*w/2;
                GroveCut(end-12,34,24,24,GroveInk.Edge,6); GroveCut(end-8,38,16,16,GroveInk.Oak);
                FRect(end-4,42,8,8,accent); FRect(end-2,42,4,4,GroveInk.Ivory);
                if (f.Boss) GroveSprig(end+6*s,22,s);
            }
        }

        void GroveBelt(FightSlot[] slots,int start,int count,bool right,int inset=28)
        {
            if (count<=0) return;
            int width=count*72-6, left=right?1280-inset-width:inset;
            int end=right?left:left+width;
            GroveCut(left-10,628,width+20,18,GroveInk.Edge);
            FRect(left-6,632,width+12,8,GroveInk.Oak); FRect(left-6,632,width+12,2,GroveInk.Honey);
            GroveSprig(end,616,right?-1:1);
            for (int i=0;i<count;i++)
            {
                int index=start+i, x=left+i*72;
                var slot=slots[index];
                Color trim=slot.Active?GroveInk.Lime:slot.Disabled?GroveInk.Ash:GroveInk.Honey;
                GroveCut(x,618,66,86,GroveInk.Edge,6);
                GroveCut(x+4,622,58,78,slot.Active?GroveInk.Spruce:GroveInk.Bark);
                FRect(x+6,622,54,2,trim); FRect(x+4,624,2,48,trim); FRect(x+60,624,2,48,trim);
                FRect(x+6,624,54,50,GroveInk.Pit);
                FIcon(slot.Icon,x+10,624,48,slot.Disabled);
                FRect(x+6,674,54,4,GroveInk.Ash);
                int fill=slot.Ready>=1 ? 54 : Mathf.Min(52,Mathf.RoundToInt(Mathf.Clamp01(slot.Ready)*54f));
                if (fill>0) FRect(x+6,674,fill,4,slot.Active?GroveInk.Lime:slot.Disabled?GroveInk.Rain:GroveInk.Honey);
                FText(x+4,678,58,22,slot.Key,17,slot.Disabled?GroveInk.Mist:GroveInk.Ivory,TextAnchor.MiddleCenter,true);
                FRect(x+24,702,18,6,GroveInk.Edge); FRect(x+28,706,10,6,GroveInk.Edge);
                FRect(x+26,702,14,4,trim); FRect(x+30,706,6,4,trim);
                bool note=!string.IsNullOrEmpty(slot.Note);
                if (note)
                {
                    GroveCut(x-2,592,70,26,GroveInk.Edge);
                    FText(x,592,66,26,slot.Note,15,slot.Active?GroveInk.Lime:slot.Disabled?GroveInk.Ice:GroveInk.Sun);
                }
                FHover(index,note?x-2:x,note?592:618,note?70:66,note?120:94);
            }
        }

        void DrawGrove(FightRead f)
        {
            GroveVitals(f);
            GroveFoe(f);
            // Grow the attack belt inward. Mobility always stays at the right corner.
            GroveBelt(f.Slots,0,4,false);
            GroveBelt(f.Slots,4,3,true);
            GroveBelt(f.Slots,7,f.Slots.Length-7,false,348);
        }
    }
}
