// V14 compatibility only. The V13 candidate intentionally does not contain 06A.
using System;
using System.Linq;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class WorldDriver { internal bool GuardInFestivalDress; }
    internal static partial class ResidentStreet
    {
        internal static void UnloadTestDress() { dress=null; triedDress=false; }
    }
    public sealed partial class M4Game
    {
        void CheckFestival()
        {
            void Inspect(bool festive,string key,bool custom)
            {
                Clear();
                world.GuardInFestivalDress=festive;
                var slot=ResidentModSlot.Find("guard",key);
                Check(ResidentStreet.ActiveSkin("guard",festive)==key,"active guard variant");
                Check(ResidentStreet.ShowGuard(festive,default)==(key!=null),"festival availability");
                var image=GUI.calls.Single().t;
                Check(custom ? image.pixels==ResidentModView.Store.Selected(slot).Pixels :
                     image.name=="P4/idle/"+(key??"06B") && !Overlay(image),"costume cross-read");
                if(key==null) return;
                Press("居民外观");
                Check(residentSlot==slot && residentLooks.Count==1 && residentLooks[0].Slot==slot,"panel mismatch");
                Press(custom?"恢复原版":"启用"); Press("回到交谈");
            }
            SetAtlas(AtlasPage.Residents); VisitResident(5);
            Inspect(false,"06B",false); Inspect(true,"06A",false);
            ResidentModView.Bind(LocalClothesRoot);
            ResidentStreet.UnloadTestDress(); Resources.missing="P4/idle/06A";
            Inspect(true,null,false);
            Resources.missing=null; ResidentStreet.UnloadTestDress();
            Inspect(true,"06A",true); Inspect(false,"06B",true);
            ResidentModView.Bind(LocalClothesRoot);
            Check(!ResidentModView.Store.Packs.Any(p=>ResidentModView.Store.Selected(p.Slot)!=null),"persistent reset");
            SetAtlas(AtlasPage.Closed); ResidentModView.Release(); ReleaseSkinMods();
            Check(Texture2D.live==0 && Sprite.live==0,"shutdown");
            Console.WriteLine("PASS V14 street and resident panel: 06A and 06B previews, independent enable/reload/disable, missing festival art -> native 06B without its mod; no live generated textures");
        }
    }
}
