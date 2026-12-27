using System;
using System.Collections.Generic;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // A selection owns its generated sprites. Shared resource atlases are never read back,
    // edited, cloned or unloaded. The tiny cloth data assets have no other consumers.
    internal sealed class SkinModView : IDisposable
    {
        internal static byte[] Read(string name)
        {
            var file = Resources.Load<TextAsset>("P4/cloth-" + name);
            if (!file) throw new InvalidOperationException();
            try { return file.bytes; }
            finally { Resources.UnloadAsset(file); }
        }

        internal sealed class Tile
        {
            internal Texture2D Texture;
            internal Sprite Sprite;
            internal void Destroy()
            {
                if (Sprite) Object.Destroy(Sprite);
                if (Texture) Object.Destroy(Texture);
            }
        }

        readonly Dictionary<SkinCloth.Family,(Tile tile, LinkedListNode<SkinCloth.Family> node)> cache = new();
        readonly LinkedList<SkinCloth.Family> order = new();
        SkinCloth.Dye dye;
        internal SkinModPack Pack => dye?.Pack;
        internal bool Failed { get; private set; }

        internal SkinModView(SkinCloth cloth, SkinModPack pack) { dye = new SkinCloth.Dye(cloth,pack); }

        internal Tile Get(WardrobeMirror.Atlas atlas, int layer, int id)
        {
            if (dye == null || Failed || atlas.actor != Pack.Actor || id < 1 || atlas.Cloth == null ||
                (layer != WornBook.Body && layer != 2 && layer != 4)) return null;
            Tile tile = null;
            try
            {
                var family = dye.Find(atlas.Cloth,id);
                if (family == null) return null;
                var cell = atlas.cells[id-1];
                if (cell.w != family.W || cell.h != family.H) throw new InvalidOperationException();
                // A stride frame can reuse the oldest leg and introduce a new coat. Keep the
                // leg alive until this pose has finished drawing on both render paths.
                if (cache.TryGetValue(family,out var entry))
                {
                    order.Remove(entry.node); order.AddLast(entry.node);
                    return entry.tile;
                }
                var pixels = dye.Draw(atlas.Cloth,family);
                if (pixels != null)
                {
                    tile = new Tile();
                    tile.Texture = new Texture2D(cell.w,cell.h,TextureFormat.RGBA32,false);
                    tile.Texture.filterMode = FilterMode.Point;
                    tile.Texture.wrapMode = TextureWrapMode.Clamp;
                    tile.Texture.LoadRawTextureData(pixels);
                    tile.Texture.Apply(false,true);
                    tile.Sprite = Sprite.Create(tile.Texture,new Rect(0,0,cell.w,cell.h),Vector2.zero,32,0,SpriteMeshType.FullRect);
                    if (!tile.Sprite) throw new InvalidOperationException();
                }
                if (order.Count >= 64)
                {
                    var first = order.First.Value;
                    order.RemoveFirst(); cache[first].tile?.Destroy(); cache.Remove(first);
                }
                cache.Add(family,(tile,order.AddLast(family)));
                return tile;
            }
            catch (Exception)
            {
                tile?.Destroy(); Failed = true;
                Clear();
                return null;
            }
        }

        void Clear()
        {
            foreach (var entry in cache.Values) entry.tile?.Destroy();
            cache.Clear(); order.Clear();
        }

        public void Dispose() { Clear(); dye = null; }
    }
}
