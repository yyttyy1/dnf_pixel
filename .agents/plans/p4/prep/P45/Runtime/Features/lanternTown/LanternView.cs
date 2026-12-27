using DnfPixel.LanternWalk;
using DnfPixel.SideAdventures;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        readonly Texture2D[] flowerLamps = new Texture2D[2];
        readonly bool[] lampTried = new bool[2];

        internal Texture2D FestivalTexture(LanternScene scene)
        {
            int i = (int)scene - 1;
            if ((uint)i >= flowerLamps.Length) return null;
            if (!lampTried[i])
            {
                lampTried[i] = true;
                try { flowerLamps[i] = Load(i == 0 ? "Festival/copper_leaf" : "Festival/paper_kite", 1536, 864); }
                catch (System.InvalidOperationException e) { Debug.LogWarning(e.Message); }
            }
            return flowerLamps[i];
        }

        void DrawFestival(LanternScene scene, Rect target, Rect uv)
        {
            var lamp = FestivalTexture(scene);
            if (lamp) GUI.DrawTextureWithTexCoords(target, lamp, uv, true);
        }
    }

    internal static partial class ResidentStreet
    {
        static Texture2D dress;
        static bool triedDress;
        static Texture2D Dress()
        {
            if (!triedDress)
            {
                triedDress = true;
                var image = Resources.Load<Texture2D>("P4/idle/06A");
                if (image && image.width == 64 * IdleCount && image.height == 64)
                {
                    image.filterMode = FilterMode.Point;
                    image.wrapMode = TextureWrapMode.Clamp;
                    dress = image;
                }
            }
            return dress;
        }

        internal static string ActiveSkin(string id, bool festive) => id != "guard" || !festive
            ? DefaultSkin(id) : Dress() ? "06A" : null;

        static Texture2D StreetImage(int i, bool festive, out bool idle)
        {
            var id = ResidentStories.People[i].id;
            var skin = ActiveSkin(id, festive);
            var image = skin == "06A" ? dress : Art(i, false);
            idle = skin == "06A" || HasIdle[i];
            // P51 optional skin resolver
            return image;
        }

        static void DrawIdle(int i, Texture2D image, bool idle, Rect rect)
        {
            int count = idle ? IdleCount : 4;
            int frame = idle ? ((int)(Time.unscaledTimeAsDouble / .120) + i * 3) % IdleCount
                : ((int)(Time.unscaledTimeAsDouble * 4) + i) % 4;
            GUI.DrawTextureWithTexCoords(rect, image, new Rect(frame / (float)count, 0, 1f / count, 1));
        }

        internal static bool ShowGuard(bool festive, Rect rect)
        {
            int i = System.Array.FindIndex(ResidentStories.People, p => p.id == "guard");
            if (i < 0) return false;
            var image = StreetImage(i, festive, out bool idle);
            if (image) DrawIdle(i, image, idle, rect);
            return image && (!festive || dress);
        }
    }

    public sealed partial class M4Game
    {
        void DrawLanternNotice()
        {
            var f = game.Festival;
            Panel(36, 28, 1208, 664);
            Label(70, 52, 700, f.Decorating ? "百工灯会   /   布置暮铃镇" : "百工灯会   /   严砧与青棠", title);
            Label(800, 52, 420, Key(MoveUp) + " / " + Key(MoveDown) + " 选择    " + Key(Interact) + " 确认    " + Key(Pause) + " 返回", small);
            Label(70, 116, 505, f.Decorating ? "青棠：花灯和衣裳，随你怎么配。" : "严砧：灯车做好了，还缺个领路人。", body);
            Label(70, 164, 513, f.Decorating ? "确认后留在这位旅人的暮铃镇。" : "青棠：引车点亮两台，丢了火也能夺回。", small);
            for (int i = 0; i < game.SiteCount; i++)
            {
                bool selected = game.SiteIndex == i;
                if (Button(70, 235 + 60*i, 500, (selected ? "›   " : "") + game.SiteRow(i).title, selected))
                {
                    game.PickSiteRow(i); controls.Flush(); SyncPanel(); DrawStage(); return;
                }
            }
            Label(70, 546, 501, game.SiteRow(game.SiteIndex).hint, small, 84);
            canvas.Overview(world, f.Scene, true);
            bool sceneOk = f.Scene == LanternScene.Off || canvas.FestivalTexture(f.Scene);
            bool dressOk = ResidentStreet.ShowGuard(f.Suit, new Rect(622, 472, 192, 192));
            Label(825, 498, 380, (f.Failed ? "已恢复" : "预览") + "   /   " + (sceneOk ? LanternTown.Name(f.Scene) : "原街景"), body);
            Label(825, 542, 380, "青棠   /   " + LanternTown.Outfit(f.Suit && dressOk), body);
            Label(825, 588, 388, f.Failed ? "未能保存。可重试或返回。" : !sceneOk || !dressOk ? "图像缺失，暂用原貌。" :
                f.Unlocked ? "街饰与巡灯顺序可分别设置。" : "完成一次巡灯，即可保存布置。", small, 65);
        }
    }
}
