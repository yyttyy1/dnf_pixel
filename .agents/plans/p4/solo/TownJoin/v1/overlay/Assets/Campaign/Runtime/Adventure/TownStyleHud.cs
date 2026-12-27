using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        // Keep a single extra base while walking. The other previews only live while comparing.
        readonly Texture2D[] scenery = new Texture2D[TownStyle.Names.Length];
        TownStyle styles;
        internal int CurrentStyle { get; private set; }
        internal int PreviewStyle { get; private set; }
        internal bool StyleReady => PreviewStyle == 0 || scenery[PreviewStyle];
        Texture2D StyleBase(bool preview = false)
        {
            var texture = scenery[preview ? PreviewStyle : CurrentStyle];
            return texture ? texture : maps[0];
        }

        internal void LoadStyle(string folder)
        {
            styles = new TownStyle(folder);
            LoadStylePreview(styles.Applied);
            CurrentStyle = PreviewStyle = StyleReady ? PreviewStyle : 0;
        }

        internal void LoadStylePreview(int index)
        {
            PreviewStyle = index;
            if (StyleReady) return;
            try { scenery[index] = Load(TownStyle.Resource(index), 1536, 864); }
            catch (System.Exception e) { Debug.LogWarning("城景未载入：" + e.Message); }
        }

        internal bool ApplyStyle()
        {
            if (!StyleReady || !styles.Save(PreviewStyle)) return false;
            CurrentStyle = PreviewStyle;
            return true;
        }

        internal void ReleasePreviews(bool dispose = false)
        {
            PreviewStyle = CurrentStyle;
            for (int i = 1; i < scenery.Length; ++i)
            {
                if ((!dispose && i == CurrentStyle) || !scenery[i]) continue;
                UnityEngine.Object.Destroy(scenery[i]);
                scenery[i] = null;
            }
        }
    }

    public sealed partial class M4Game
    {
        const AtlasPage TownStylePage = (AtlasPage)190;
        string styleNotice;

        void PreviewTownStyle(int index)
        {
            canvas.LoadStylePreview(index);
            styleNotice = canvas.StyleReady ? null : "这套城景暂不可用，当前预览为原貌。";
            game.Sound(canvas.StyleReady ? "UiConfirm" : "UiError");
        }

        void ApplyTownStyle(bool restore)
        {
            if (restore) canvas.LoadStylePreview(0);
            if (canvas.ApplyStyle()) SetAtlas(AtlasPage.Closed);
            else
            {
                if (canvas.StyleReady) styleNotice = "风格未保存。请检查存档目录后重试，或取消。";
                game.Sound("UiError");
                Fence();
            }
        }

        void TownStyleKeys()
        {
            if (UnityEngine.Input.compositionString.Length != 0) return;
            switch (MenuKeys.Read(keys))
            {
                case Pause: SetAtlas(AtlasPage.Closed); return;
                case Interact: ApplyTownStyle(false); return;
                case MoveLeft: PreviewTownStyle(TownStyle.Next(canvas.PreviewStyle,-1)); break;
                case MoveRight: PreviewTownStyle(TownStyle.Next(canvas.PreviewStyle,1)); break;
                default: return;
            }
            Fence();
        }

        void DrawTownStyle()
        {
            int selected = canvas.PreviewStyle;
            TownFrames.Plate(new Rect(0,0,1280,720),true);
            TownHeading(33,18,179,"style","城镇风格");
            for (int i = 0; i < TownStyle.Names.Length; ++i)
            {
                int x = 222 + 166*i;
                if (Button(x,17,158,TownStyle.Names[i],selected == i)) { PreviewTownStyle(i); return; }
            }
            if (Button(1066,17,176,"返回街上")) { SetAtlas(AtlasPage.Closed); return; }

            // Same seven state layers, chapter decorations and landmarks as the street map.
            TrialLine(158,88,964,544,Gold);
            canvas.Overview(world, true);
            if (DrawLookPicker()) return;
            if (Button(19,335,122,"上一款")) { PreviewTownStyle(TownStyle.Next(selected,-1)); return; }
            if (Button(1139,335,122,"下一款")) { PreviewTownStyle(TownStyle.Next(selected,1)); return; }

            string hint = MenuKeys.Rescue(keys) ? "左右切换    Enter 使用    Esc 取消" :
                $"{Key(MoveLeft)} {Key(MoveRight)} 切换    {Key(Interact)} 使用    {Key(Pause)} 取消";
            TownFrames.Text(new Rect(50,636,796,35),$"预览：{TownStyle.Names[selected]}    现用：{TownStyle.Names[canvas.CurrentStyle]}    ·    界面点选即换，本次有效",font,22,Ivory);
            TownFrames.Text(new Rect(50,672,796,32),styleNotice ?? hint,font,19,Jade);
            if (Button(863,648,155,"还原原貌")) { ApplyTownStyle(true); return; }
            if (Button(1028,648,198,"应用城景并返回",true)) ApplyTownStyle(false);
        }
    }
}
