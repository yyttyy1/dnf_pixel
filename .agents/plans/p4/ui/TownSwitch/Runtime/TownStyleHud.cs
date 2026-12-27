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
            Panel(0,0,1280,720);
            Label(38,21,180,"城镇风格",title);
            for (int i = 0; i < TownStyle.Names.Length; ++i)
            {
                int x = 222 + 166*i;
                if (Button(x,17,158,TownStyle.Names[i],selected == i)) { PreviewTownStyle(i); return; }
                if (selected == i) TrialLine(x,70,158,4,Gold);
            }
            if (Button(1118,17,124,"取消")) { SetAtlas(AtlasPage.Closed); return; }

            // Same seven state layers, chapter decorations and landmarks as the street map.
            TrialLine(158,88,964,544,Gold);
            canvas.Overview(world, true);
            if (Button(19,335,122,"上一款")) { PreviewTownStyle(TownStyle.Next(selected,-1)); return; }
            if (Button(1139,335,122,"下一款")) { PreviewTownStyle(TownStyle.Next(selected,1)); return; }

            string hint = MenuKeys.Rescue(keys) ? "左右切换    Enter 使用    Esc 取消" :
                $"{Key(MoveLeft)} {Key(MoveRight)} 切换    {Key(Interact)} 使用    {Key(Pause)} 取消";
            Label(160,636,611,$"{selected+1} / {TownStyle.Names.Length}    {TownStyle.Names[selected]}     ·     使用中：{TownStyle.Names[canvas.CurrentStyle]}",body,36);
            Label(160,672,611,styleNotice ?? hint,small,34);
            if (Button(782,648,155,"还原原貌")) { ApplyTownStyle(true); return; }
            if (Button(947,648,173,"使用并返回",true)) ApplyTownStyle(false);
        }
    }
}
