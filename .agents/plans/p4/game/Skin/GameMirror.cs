using System.IO;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // The editor's synthetic profiles and local clothes are siblings, not player settings.
        string LocalClothesRoot => Application.isEditor
            ? Path.Combine(Path.GetDirectoryName(DataFolder), "local-appearance") : null;

        void OpenFittingRoom()
        {
            if (ModLocked || world.Party != null || world.AtQuay || world.TravelOpen) return;
            world.Close();
            game.CloseSite();
            SyncPanel();
            SetAtlas(AtlasPage.Wardrobe);
        }

        // Natural skin is saved per character. A local costume belongs to this machine/class.
        // Never write both stores as a single confirmation.
        bool tonePage;
        void DrawMirrorTabs()
        {
            void Tab(int x, string text, bool mod, bool tone)
            {
                bool selected = modPage == mod && tonePage == tone;
                if (!Button(x,11,140,text,selected) || selected) return;
                if (mod != modPage) SwitchModPage(mod);
                tonePage = tone;
            }
            Tab(438,"服装",false,false);
            Tab(588,"皮肤颜色",false,true);
            Tab(738,"皮肤 Mod",true,false);
        }

        void DrawEquippedLook()
        {
            var hand = Appearance.Hand;
            string weapon = hand.State == "empty" ? "空手" : hand.Item == null ? "未识别" :
                hand.State == "item" ? game.Service.Catalog.Item(hand.Item).name : "图像缺失";
            Label(26,325,372,"实装武器   /   " + weapon,small,34);
            Label(26,359,372,WornLabel,small,35);
            Label(26,394,372,"身上衣装   /   " + (wornMod?.Failed == true ? "原装（包失效）" :
                wornMod?.Pack.Name ?? "原装"),small,42);
        }
    }

    internal sealed partial class WornBook
    {
        readonly SkinModView.Tile[] overlays = new SkinModView.Tile[Count];

        // Resolve every clothing layer BEFORE drawing. A late bad sleeve invalidates the
        // whole overlay, including a body tile that the failing read has just released.
        internal void PrepareCloth(SkinModView mod)
        {
            if (mod != null && !mod.Failed)
            {
                overlays[Body] = mod.Get(Source, Body, Id[Body]);
                overlays[2] = mod.Get(Source, 2, Id[2]);
                overlays[4] = mod.Get(Source, 4, Id[4]);
                if (!mod.Failed) return;
            }
            overlays[Body] = overlays[2] = overlays[4] = null;
        }
        internal SkinModView.Tile ClothLayer(int i) => overlays[i];
    }
}
