using System;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        WardrobeStore wardrobeStore;
        WardrobeLook wardrobeWorn, wardrobeDraft;
        WardrobeMirror mirror;
        string wardrobeNotice, wardrobeSeat;
        bool previewReady;
        internal WardrobeLook WornLook => wardrobeSeat == RosterId ? wardrobeWorn : default;
        internal string WornSkinId => WornLook.SkinId;
        bool IsSwordLook => game.P.classId == "swordsman";

        void InitWardrobe()
        {
            CloseWardrobe();
            wardrobeStore = new WardrobeStore(RosterSavePath());
            wardrobeSeat = RosterId;
            var saved = wardrobeStore.Load(out wardrobeNotice);
            try
            {
                int sleeve = IsSwordLook ? saved.Sleeve : 0;
                canvas.Outfit(sleeve);
                world.Look = sleeve;
                wardrobeWorn = saved;
            }
            catch (Exception)
            {
                world.Look = 0;
                wardrobeWorn = default;
                wardrobeNotice = "服装资源不可用，暂用原装原色。";
            }
            wardrobeDraft = wardrobeWorn;
        }

        // Called even when leaving and returning in the same frame. Never derive session state from time.
        void CloseWardrobe()
        {
            if (mirror != null) wardrobeNotice = null;
            wardrobeDraft = wardrobeWorn;
            mirror = null;
            previewReady = false;
        }

        void SwitchWardrobeSleeve()
        {
            if (!IsSwordLook) { SetAtlas(AtlasPage.Wardrobe); return; }
            WearWardrobe(wardrobeWorn.WithSleeve(1 - wardrobeWorn.Sleeve));
        }

        void WearWardrobe(WardrobeLook candidate)
        {
            if (wardrobeSeat != RosterId || game.InRoom || game.Pending || game.Trail.Active) return;
            try
            {
                int sleeve = IsSwordLook ? candidate.Sleeve : 0;
                var check = new WornBook();
                var worn = appearances.Preview(RosterId,game.P,game.Service.Catalog,candidate);
                if (!check.Prepare(worn,"idle",0,1) || check.Status != WornBook.Result.Exact)
                    throw new InvalidOperationException();
                canvas.Outfit(sleeve, () => wardrobeStore.Save(candidate));
                wardrobeWorn = wardrobeDraft = candidate;
                world.Look = sleeve;
                game.Message = wardrobeNotice = "已为此角色保存外观，装备属性不变。";
            }
            catch (Exception)
            {
                wardrobeDraft = wardrobeWorn;
                game.Message = wardrobeNotice = "穿戴失败，已恢复原搭配。请检查目录权限或重新读档。";
            }
        }

        void TryWardrobe(WardrobeLook look)
        {
            wardrobeDraft = look;
            wardrobeNotice = null;
            previewReady = false;
        }

        string MirrorWeapon() => Appearance.Hand.Visual;

        static readonly Color32[] SkinSwatches = {
            new Color32(255,203,168,255), new Color32(255,234,217,255), new Color32(255,187,161,255),
            new Color32(235,170,112,255), new Color32(207,132,86,255), new Color32(153,94,70,255)
        };

        string WornLabel => "身上   /   " + (IsSwordLook ? (wardrobeWorn.Sleeve == 0 ? "行旅束袖" : "霜蓝阔袖") : "星钥裙装")
            + "   ·   " + WardrobeLook.Names[wardrobeWorn.Tone];

        void DrawWardrobe(Rect area)
        {
            if (wardrobeSeat != RosterId) { CloseWardrobe(); return; }
            Panel(6,5,404,436);
            Label(26,12,260,"试衣镜",title);
            try
            {
                if (mirror == null)
                {
                    mirror = new WardrobeMirror(game.P.classId);
#if UNITY_EDITOR || DEVELOPMENT_BUILD
                    mirror.TownPage = canvas.MirrorPage;
#endif
                }
                if (Event.current.type == EventType.Repaint)
                {
                    mirror.Advance(Time.frameCount, Time.unscaledDeltaTime * 1000.0);
                    mirror.Draw(new Rect(80,61,256,192), wardrobeDraft, MirrorWeapon());
                    previewReady = true;
                }
#if UNITY_EDITOR || DEVELOPMENT_BUILD
                if (Button(260,9,136,mirror.Lab ? "返回试穿" : "动作检查")) mirror.ToggleLab();
                if (mirror.Lab) DrawWardrobeLab();
                else
#endif
                {
                    if (Button(26,279,118,"向左转")) mirror.Rotate(-1);
                    Label(181,284,80,WardrobeMirror.Views[mirror.View],body);
                    if (Button(272,279,118,"向右转")) mirror.Rotate(1);
                    Label(26,359,360,WornLabel,small);
                }
            }
            catch (Exception)
            {
                previewReady = false;
                Label(42,145,334,"暂时无法显示这套外观。",body);
                wardrobeNotice = "试穿图像不可用。请检查外观资源。";
            }
            DrawWardrobeOptions();
        }

        void DrawWardrobeOptions()
        {
            Panel(422,5,472,436);
            Label(438,11,440,"衣橱   /   " + RosterName,RosterName.Length > 9 ? body : title);
            if (IsSwordLook)
            {
                if (Button(438,68,214,"行旅束袖", wardrobeDraft.Sleeve == 0)) TryWardrobe(wardrobeDraft.WithSleeve(0));
                if (Button(664,68,214,"霜蓝阔袖", wardrobeDraft.Sleeve == 1)) TryWardrobe(wardrobeDraft.WithSleeve(1));
            }
            else Label(438,72,440,"星钥裙装   ·   手杖跟随装备",body);
            Label(438,125,440,"皮肤颜色",body);
            for (int i = 0; i < WardrobeLook.Ids.Length; ++i)
            {
                int x = 438 + i % 3 * 150, y = 172 + i / 3 * 58;
                if (Button(x,y,140,"   " + WardrobeLook.Names[i],wardrobeDraft.Tone == i))
                    TryWardrobe(wardrobeDraft.WithTone(i));
                var old = GUI.color;
                GUI.color = i == 0 && !IsSwordLook ? new Color32(255,226,184,255) : SkinSwatches[i];
                GUI.DrawTexture(new Rect(x+17,y+15,20,20),Texture2D.whiteTexture);
                GUI.color = old;
            }
            bool dirty = wardrobeWorn.Tone != wardrobeDraft.Tone || wardrobeWorn.Bits != wardrobeDraft.Bits;
            Label(438,289,440,wardrobeNotice ?? (dirty ? "试穿中，离开衣橱将取消本次改动。" : "外观仅对当前角色生效，不改变装备属性。"),small,67);
            if (Button(438,366,214,"重置试穿")) TryWardrobe(wardrobeWorn);
            bool enabled = GUI.enabled;
            try
            {
                GUI.enabled = enabled && previewReady;
                if (Button(664,366,214,"确认穿戴",true) && previewReady) WearWardrobe(wardrobeDraft);
            }
            finally { GUI.enabled = enabled; }
        }

#if UNITY_EDITOR || DEVELOPMENT_BUILD
        void DrawWardrobeLab()
        {
            Label(25,54,380,mirror.StepText + "    " + mirror.LayerHint,small,29);
            if (Button(18,258,65,"◀")) mirror.Action(-1);
            Label(94,262,240,mirror.ActionId,body);
            if (Button(334,258,64,"▶")) mirror.Action(1);
            if (Button(18,316,90,"前一帧")) mirror.Step(-1);
            if (Button(114,316,90,mirror.Paused ? "播放" : "暂停")) mirror.TogglePlay();
            if (Button(210,316,90,"后一帧")) mirror.Step(1);
            if (Button(306,316,92,"¼ 速",mirror.Slow)) mirror.ToggleSlow();
            if (Button(18,374,90,"转身")) mirror.TurnLab();
            if (Button(114,374,90,"握点",mirror.Grip)) mirror.ToggleGrip();
            if (mirror.Layered && Button(210,374,188,"遮挡 · " + mirror.Layers)) mirror.ToggleLayers();
        }
#endif
    }
}
