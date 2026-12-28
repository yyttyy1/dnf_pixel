using System;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas : IDisposable
    {
        static readonly string[] Layers = {"base", "bridge_open", "clock_stopped", "clock_ringing", "lamp_gate_on", "lamps_all_on", "inn_open", "lamplighter_rescued"};
        readonly Texture2D[] maps = new Texture2D[8];
#if UNITY_EDITOR || DEVELOPMENT_BUILD
        readonly Texture2D[,] atlas = new Texture2D[4,5];
#endif
        internal static byte[] Bytes(string path)
        {
            var asset = Resources.Load<TextAsset>("TownV02/" + path);
            if (!asset) throw new InvalidOperationException("城镇资源缺失：" + path);
            var data = asset.bytes;
            Resources.UnloadAsset(asset);
            return data;
        }
        static Texture2D Load(string path, int w, int h)
        {
            var bytes = Bytes(path);
            var t = new Texture2D(2,2,TextureFormat.RGBA32,false);
            if (!t.LoadImage(bytes,true) || t.width != w || t.height != h)
            {
                UnityEngine.Object.Destroy(t);
                throw new InvalidOperationException("城镇图像尺寸不符：" + path);
            }
            t.filterMode = FilterMode.Point;
            t.wrapMode = TextureWrapMode.Clamp;
            t.name = path;
            return t;
        }
        internal TownCanvas()
        {
            for (int i=0;i<maps.Length;i++) maps[i]=Load("town_"+Layers[i],1536,864);
        }
#if UNITY_EDITOR || DEVELOPMENT_BUILD
        static readonly string[] WardrobeLooks = { "base", "sleeve", "sword", "both" };
        int equipped;
        Texture2D HeroPage(int look, int page)
        {
            if (!atlas[look,page])
            {
                string key = "Hero/" + WardrobeLooks[look] + (page == 0 ? "" : "-" + page);
                atlas[look,page] = Load(key, 2048, page == 0 ? 1152 : 1536);
            }
            return atlas[look,page];
        }
        void ReleaseUnused(int preview = -1)
        {
            for (int i = 0; i < 4; i++)
            {
                if (i == equipped || i == preview) continue;
                for (int p = 0; p < 5; p++)
                {
                    if (atlas[i,p]) UnityEngine.Object.Destroy(atlas[i,p]);
                    atlas[i,p] = null;
                }
            }
        }
#endif
        internal void Outfit(int look, Action save = null)
        {
            if ((uint)look >= 2) throw new ArgumentOutOfRangeException(nameof(look));
            save?.Invoke();
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            equipped = look;
            ReleaseUnused();
#endif
        }
        internal void Draw(WorldDriver world)
        {
            if (Event.current.type != EventType.Repaint) return;
            if (world.AtQuay) { DrawQuay(world); return; }
            var f = world.Nav.Lens;
            var s = world.Visual;
            var dest = new Rect(0,0,1280,720);
            var uv = new Rect(f.X/1536f,(504-f.Y)/864f,640f/1536f,360f/864f);
            void Paint(int i) => GUI.DrawTextureWithTexCoords(dest,i == 0 ? StyleBase() : maps[i],uv,true);
            Paint(0);
            if (s.BridgeOpen) Paint(1);
            Paint(s.ClockRinging ? 3 : 2);
            if (s.GateLit) Paint(4);
            if (s.AllLit) Paint(5);
            if (s.InnOpen) Paint(6);
            if (s.LamplighterRescued) Paint(7);
            DrawChapterDecorations(world, -2*f.X, -2*f.Y, 2);
            DrawLandmarks(world.Rumors, -2*f.X, -2*f.Y, 2);
            DrawSouth(world, -2*f.X, -2*f.Y, 2);
            DrawGate(f);
            ResidentStreet.Draw(world, false);
            DrawWalker(world, 2*f.FootX, 2*f.FootY);
            ResidentStreet.Draw(world, true);
        }
        internal void DrawWalker(WorldDriver world, int px, int py)
        {
            GUI.color=new Color32(55,35,37,82);
            GUI.DrawTexture(new Rect(px-20,py-4,40,8),Texture2D.whiteTexture);
            GUI.DrawTexture(new Rect(px-26,py-2,52,4),Texture2D.whiteTexture);
            GUI.color=Color.white;
            var rect=new Rect(px-2*TownMotion.FootX,py-2*TownMotion.FootY,2*TownMotion.DrawWidth,2*TownMotion.DrawHeight);
            PaintWalker(world,rect);
        }
        internal void Overview(WorldDriver world, bool preview = false)
        {
            if (Event.current.type != EventType.Repaint) return;
            var s=world.Visual;
            var r=new Rect(160,90,960,540);
            void Paint(int i) => GUI.DrawTexture(r,i == 0 ? StyleBase(preview) : maps[i]);
            Paint(0);
            if(s.BridgeOpen) Paint(1);
            Paint(s.ClockRinging ? 3 : 2);
            if(s.GateLit) Paint(4);
            if(s.AllLit) Paint(5);
            if(s.InnOpen) Paint(6);
            if(s.LamplighterRescued) Paint(7);
            DrawChapterDecorations(world, 160, 90, .625f);
            DrawLandmarks(world.Rumors, 160, 90, .625f);
            if (preview) return;
            GUI.color=new Color32(22,29,42,91);
            GUI.DrawTexture(r,Texture2D.whiteTexture);
            GUI.color=Color.white;
        }
        public void Dispose()
        {
            if (gateImage) UnityEngine.Object.Destroy(gateImage);
            if (chapterDecor) UnityEngine.Object.Destroy(chapterDecor);
            ReleasePreviews(true);
            DisposeQuay();
            foreach(var image in landmarks.Values) if(image) UnityEngine.Object.Destroy(image);
            foreach(var image in maps) if(image) UnityEngine.Object.Destroy(image);
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            foreach(var image in atlas) if(image) UnityEngine.Object.Destroy(image);
#endif
        }
    }
}
