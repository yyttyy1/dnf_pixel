using System;
using System.Globalization;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] WardrobeNames = { "行旅原装", "霜蓝阔袖", "嵌金宽脊剑", "霜蓝阔袖 · 嵌金宽脊剑" };
        readonly TownMotion wardrobeIdle = new TownMotion();
        WardrobeStore wardrobeStore;
        int wardrobeDraft, wardrobeMotion, wardrobeFace = 1, wardrobeLastFrame = -2;
        string wardrobeNotice;

        void InitWardrobe()
        {
            wardrobeStore = new WardrobeStore(RosterSavePath());
            int look = wardrobeStore.Load(out wardrobeNotice);
            try
            {
                if (look != 0) canvas.Outfit(look);
                world.Look = look;
            }
            catch (Exception)
            {
                world.Look = 0;
                wardrobeNotice = "服装资源不可用，暂用原装。";
            }
            wardrobeDraft = BattleHeroArt.Outfit = world.Look;
        }

        void WearWardrobe(int look)
        {
            try
            {
                canvas.Outfit(look, () => wardrobeStore.Save(look));
                world.Look = wardrobeDraft = BattleHeroArt.Outfit = look;
                wardrobeNotice = "已为此角色保存，装备属性不变。";
                game.Message = "已穿戴「" + WardrobeNames[look] + "」，装备属性不变。";
            }
            catch (Exception)
            {
                game.Message = wardrobeNotice = "穿戴失败，已保留原搭配。请检查资源和目录权限。";
            }
        }

        string WardrobeFrame()
        {
            if (wardrobeMotion == 0) return wardrobeIdle.Step(Time.unscaledDeltaTime * 1000,0,false).FrameId;
            bool run = wardrobeMotion == 2;
            int index = (int)(Time.unscaledTimeAsDouble * 1000 / (run ? 30 : 50) % (run ? 14 : 24));
            return (run ? "r" : "w") + index.ToString("D2",CultureInfo.InvariantCulture);
        }

        void TryWardrobe(int look)
        {
            wardrobeDraft = look;
            wardrobeNotice = null;
        }

        void DrawWardrobe(Rect area)
        {
            // Only the committed look survives leaving this page. The preview never steps world.Motion.
            if (Time.frameCount - wardrobeLastFrame > 1) wardrobeDraft = world.Look;
            wardrobeLastFrame = Time.frameCount;
            Panel(6,5,388,436);
            Label(24,10,354,"试衣镜",title);
            if (Event.current.type == EventType.Repaint)
            {
                try { canvas.WardrobePreview(new Rect(24,56,352,248),wardrobeDraft,WardrobeFrame(),wardrobeFace); }
                catch (Exception)
                {
                    Label(48,158,306,"暂时无法显示这套外观。",body);
                    wardrobeNotice = "服装预览不可用，请检查资源。";
                }
            }
            if (Button(24,316,82,"站立",wardrobeMotion == 0)) wardrobeMotion = 0;
            if (Button(114,316,82,"行走",wardrobeMotion == 1)) wardrobeMotion = 1;
            if (Button(204,316,82,"奔跑",wardrobeMotion == 2)) wardrobeMotion = 2;
            if (Button(294,316,82,"转身")) wardrobeFace = -wardrobeFace;
            Label(24,378,358,"身上  /  " + WardrobeNames[world.Look],small);

            Panel(406,5,488,436);
            Label(430,11,442,"衣橱   /   " + RosterName,title);
            Label(430,64,439,"衣袖",body);
            if (Button(430,107,212,"行旅束袖",(wardrobeDraft & 1) == 0)) TryWardrobe(wardrobeDraft & 2);
            if (Button(655,107,212,"霜蓝阔袖",(wardrobeDraft & 1) != 0)) TryWardrobe(wardrobeDraft | 1);
            Label(430,170,439,"佩剑",body);
            if (Button(430,213,212,"旅人直剑",(wardrobeDraft & 2) == 0)) TryWardrobe(wardrobeDraft & 1);
            if (Button(655,213,212,"嵌金宽脊剑",(wardrobeDraft & 2) != 0)) TryWardrobe(wardrobeDraft | 2);
            Label(430,282,440,wardrobeNotice ?? (world.Look == wardrobeDraft
                ? "换装只改变外观，不影响装备属性。"
                : "试穿中，点击穿戴后为此角色保存。"),small,64);
            if (Button(430,365,212,"还原试穿")) TryWardrobe(world.Look);
            if (Button(655,365,212,"穿戴并保存",true)) WearWardrobe(wardrobeDraft);
        }
    }
}
