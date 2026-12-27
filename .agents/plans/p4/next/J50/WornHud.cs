using System;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly AppearanceSession appearances = new AppearanceSession();
        readonly WornBook cards = new WornBook();
        GameProfile portraitOwner;
        WornAppearance portraitLook;

        // A scene reload changes RosterId before the new campaign is bound. Do not project
        // the old service onto the new ID during that frame, even for a same-class switch.
        WornAppearance Appearance => wardrobeSeat != RosterId ? default :
            appearances.Read(RosterId, game.Service, WornLook, WornSkinId, game.InRoom || game.Pending);

        void RosterAppearance(bool active, GameProfile profile, string classId)
        {
            if (Event.current.type != EventType.Repaint) return;
            if (profile != null && profile.classId == classId)
            {
                if (active) portraitLook = Appearance;
                else if (profile != portraitOwner || rosterTarget != portraitLook.Hand.Seat)
                {
                    var look = new WardrobeStore(roster.SavePath(rosterTarget)).Load(out _);
                    portraitLook = appearances.Preview(rosterTarget,profile,roster.CatalogFor(rosterTarget,config),look);
                }
                portraitOwner = profile;
                if (cards.Paint(new Rect(334,9,256,192),portraitLook,"idle",0,1)) return;
            }
            Label(425,90,105,CharacterClassCatalog.Name(classId),rosterHeading,80);
        }

        void WeaponPreview(ItemInstance candidate)
        {
            if (gearSlot != "weapon" || Event.current.type != EventType.Repaint) return;
            Panel(28,605,592,111);
            Label(52,611,546,game.Message,body,99);
            if (wardrobeSeat != RosterId) return;
            Panel(634,605,572,111);
            void Show(int x, string label, WornAppearance look)
            {
                bool visible = cards.Paint(new Rect(x-56,548,224,168),look,"idle",0,1);
                string state = !visible || cards.Status == WornBook.Result.Unarmed ? "图像缺失" :
                    look.Hand.State == "empty" ? "空手" : game.Service.Catalog.Item(look.Hand.Item).name;
                Label(x+116,613,150,label,small,35);
                Label(x+116,649,150,state,body,47);
            }
            Show(642,"当前",Appearance);
            if (candidate != null && game.Service.Catalog.CheckEquipment(game.P,game.Service.Catalog.Item(candidate.itemId),
                "weapon",out _) == ProgressionCode.Ok)
                Show(929,"候选 · 试穿",appearances.Preview(RosterId,game.P,game.Service.Catalog,WornLook,candidate));
        }
    }

    internal sealed partial class TownCanvas
    {
        readonly WornBook walker = new WornBook();
        internal Func<WornAppearance> Appearance;

        internal void PaintWalker(WorldDriver world, Rect rect)
        {
            var worn = Appearance();
            var staff = world.SummonMotion;
            bool visible;
            if (staff != null)
                visible = walker.Paint(rect,worn,staff.Page,staff.Slot,staff.Face);
            else
            {
                var frame = world.Motion.Frame;
                int slot = TownMotion.Look(frame.FrameId,world.Look).Slot;
                visible = slot >= 38 && slot <= 43 ? walker.Paint(rect,worn,"idle",slot-38,frame.Face) :
                    walker.Paint(rect,worn,"town",slot,frame.Face);
            }
            if (!visible || walker.Status == WornBook.Result.Unarmed)
                GUI.Label(new Rect(rect.x+70,rect.y+22,108,30),visible ? "武器图像缺失" : "角色图像缺失");
        }
    }
}
