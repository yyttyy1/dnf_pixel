using System;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed class TownModArt : IDisposable
    {
        readonly Texture2D[] tiles = new Texture2D[TownModSlot.Count];
        TownModPack source;
        internal bool Failed { get; private set; }
        public void Dispose()
        {
            for (int i = 0; i < tiles.Length; ++i)
            {
                if (tiles[i]) UnityEngine.Object.Destroy(tiles[i]);
                tiles[i] = null;
            }
            source = null;
            Failed = false;
        }

        internal bool Prepare(TownModPack pack)
        {
            if (source == pack) return !Failed;
            Dispose();
            if (pack == null) return true;
            try
            {
                for (int i = 0; i < tiles.Length; ++i)
                {
                    var png = pack.Tiles[i];
                    if (png == null) continue;
                    int stride = png.Width * 4;
                    var upload = new byte[png.Rgba.Length];
                    for (int y = 0; y < png.Height; ++y)
                        Buffer.BlockCopy(png.Rgba, y * stride, upload, (png.Height - 1 - y) * stride, stride);
                    var t = tiles[i] = new Texture2D(png.Width, png.Height, TextureFormat.RGBA32, false);
                    t.filterMode = FilterMode.Point;
                    t.wrapMode = TextureWrapMode.Clamp;
                    t.LoadRawTextureData(upload);
                    t.Apply(false, true);
                }
            }
            catch (Exception) { Dispose(); Failed = true; }
            source = pack;
            return !Failed;
        }

        internal void Tile(int i, bool lampDrawn, Rect target)
        {
            if (tiles[i] && TownModSlot.At(i).Visible(lampDrawn)) GUI.DrawTexture(target, tiles[i]);
        }

        internal void Draw(TownModPack pack, string mapId, bool lampDrawn, float left, float top, float scale)
        {
            if (mapId != "dusk_town" || !Prepare(pack) || pack == null) return;
            for (int i = 0; i < tiles.Length; ++i)
            {
                var p = TownModSlot.At(i);
                var r = new Rect(left + p.X*scale, top + p.Y*scale, TownModSlot.Width*scale, TownModSlot.Height*scale);
                if (r.x < 1280 && r.y < 720 && r.xMax > 0 && r.yMax > 0) Tile(i, lampDrawn, r);
            }
        }
    }

    internal sealed partial class TownCanvas
    {
        internal TownModStore Scenery { get; private set; }
        readonly TownModArt townArt = new TownModArt();
        internal bool SceneryFailed => townArt.Failed;
        internal readonly TownModArt Sample = new TownModArt();

        void LoadScenery()
        {
            try { Scenery = new TownModStore(Bytes("town_base")); }
            catch (Exception) { Debug.LogWarning("本机布景不可用，暂用原街景。"); }
        }

        internal void ClearScenery() { townArt.Dispose(); Sample.Dispose(); }

        internal void SampleTile(int i, Rect rect, bool lamps)
        {
            if (Event.current.type != EventType.Repaint) return;
            var p = TownModSlot.At(i);
            var uv = new Rect(p.X/1536f, (864 - p.Y - TownModSlot.Height)/864f,
                TownModSlot.Width/1536f, TownModSlot.Height/864f);
            GUI.DrawTextureWithTexCoords(rect, maps[0], uv, true);
            Sample.Tile(i, lamps, rect);
        }
    }
}
